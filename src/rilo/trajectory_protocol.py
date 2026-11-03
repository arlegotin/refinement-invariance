"""Strict stage authorization, sealed fixed-N execution and historical inference.

Production low-level driver calls enter admit_execution before data draws.
Fixtures exercise the same controllers but can never become claim eligible.
"""
import copy
from pathlib import Path
from time import perf_counter_ns
import numpy as np
from .artifacts import IntegrityError, SuiteStore, SuiteKey, _atomic_write, _locked
from .configuration import fields, read_json
from .provenance import build_provenance, digest, canonical, write_evidence
from .trajectory_config import validate_trajectory_config
from .trajectory_evidence import (publish_receipt,read_receipt,write_pointer,verify_file,file_reference,
    finalized_suites,suite_endpoints,resource_totals,read_stage_receipt,finalize_stage_receipt,FINALIZED_KINDS,finalization_references,suite_resource_measurements,begin_producer_attempt,verify_producer_attempt)
from .trajectory_analysis import pilot_sd,infer_endpoints,bootstrap_budget
from .runner import GateError
from .execution_policy import require_execution_supported, require_trajectory_producer

PROTOCOL_FIELDS={'schema_version','kind','state','seal_hash','claim_eligible','purpose','config','provenance',
    'provenance_evidence','allocation','admission','selection','pilot','prior_stages','reservation','parent','finalization_evidence'}
RESERVATION_FIELDS={'status','fixed_n','prior_elapsed_ns','suite_elapsed_ns','suite_bytes','peak_rss_bytes',
    'reserved_seconds','reserved_bytes','inference_seconds','oracle_seconds','report_seconds',
    'inference_oracle_report_bytes','equal_n_replication','multiplier','prior_retained_bytes','protected_batches'}


def _selection_ref(config):
    binding=config['selection_binding']
    if binding['receipt_path'] is None:return None
    return dict(path=binding['receipt_path'],sha256=binding['receipt_sha256'],kind='trajectory_selection_v2' if config['schema_version']==2 else 'trajectory_selection_v1')


def _hash_protocol(protocol):
    return digest({k:v for k,v in protocol.items() if k!='seal_hash'})


def _verify_selection(config,ref,*,report_read=None):
    if ref is None:raise ValueError('selected-stage execution requires immutable training selection')
    kind='trajectory_selection_v2' if config['schema_version']==2 else 'trajectory_selection_v1'
    receipt=(read_stage_receipt(ref,kind)[0] if report_read is None else report_read.stage_payload(ref,kind=kind));source=receipt['search_config']
    validate_trajectory_config(source,expected_stage='development')
    if config['run_id']!=source['run_id'] or (not config['replication']['is_replication'] and config['replication_id']!=source['replication_id']):
        raise IntegrityError('selection belongs to a different study identity')
    if config['selection_binding']!=dict(receipt_path=ref['path'],receipt_sha256=ref['sha256'],selected_rates_hash=receipt['selected_rates_hash']):
        raise IntegrityError('selection configuration binding changed')
    if receipt['selected_rates_hash']!=digest(receipt['selected_methods']):raise IntegrityError('selected methods hash mismatch')
    methods={m['method_id']:m for m in receipt['selected_methods']}
    if any(m!=methods.get(m['method_id']) for m in config['method_configs']):
        raise IntegrityError('protected methods/rates differ from development selection')
    if any(config[k]!=source[k] for k in ('population','stratum_ids','execution_scope','numerics','horizon','rewrites','seed_maps','tuning')):
        raise IntegrityError('selected population/numerics/search grammar changed')
    for profile in receipt['profiles']:
        for trial in profile['trials']:
            saved=(read_receipt(trial['receipt'],'trajectory_trial_v1')[0] if report_read is None else report_read.receipt_payload(trial['receipt'],kind='trajectory_trial_v1'))
            if saved['summary']!={k:v for k,v in trial.items() if k!='receipt'}:
                raise IntegrityError('selection trial summary changed')
    return receipt


def _verify_stage_source(value,provenance):
    actual=value.get('provenance',{})
    for key in ('source_tree_hash','generator_hash','dependencies_hash','environment_hash'):
        if actual.get(key)!=provenance.get(key) or key not in actual:
            raise IntegrityError('stage source/dependency/environment differs from frozen execution')


def verify_pilot_plan(ref,config,provenance,*,require_feasible=True):
    """Read SD draws and exact finalized prefix; verify planning without new RNG."""
    if config['schema_version']==2:return _verify_pilot_plan_v2(ref,config,provenance,require_feasible=require_feasible)
    planning,_=read_stage_receipt(ref,'trajectory_pilot_v1');pilot=validate_trajectory_config(planning['config'],expected_stage='pilot')
    _verify_stage_source(planning,provenance)
    for key in ('run_id','population','execution_scope','stratum_ids','method_configs','numerics','seed_maps','horizon','rewrites','selection_binding'):
        if pilot[key]!=config[key]:raise IntegrityError('pilot settings/population/selection differ from protected plan')
    from .trajectory_oracle import audit_pilot_samples
    previous=None
    for item in planning['checks']:
        check,arrays=read_receipt(item,'trajectory_pilot_check_v1')
        if check['configuration_hash']!=digest(pilot):raise IntegrityError('pilot check configuration changed')
        n=check['used_suites'];settings=pilot['statistics']['pilot']
        if (previous is None and n!=settings['initial_suites']) or (previous is not None and
                (not previous['expand_for_sd'] or n!=settings['max_suites'])):
            raise IntegrityError('pilot expanded without an initial SD precision decision')
        snapshot=finalized_suites(pilot,planning['provenance'],suite_ids=pilot['suite_ids'][:n])
        values,_=suite_endpoints(snapshot,pilot)
        if values!=check['values']:raise IntegrityError('pilot check does not use its complete planned prefix')
        for evidence in check['evidence']:verify_file(evidence)
        if 'resamples' in check:audit_pilot_samples(check,arrays['sd_samples'],pilot)
        elif check['required_n'] is not None or check['expand_for_sd']:raise IntegrityError('failed pilot acquired a plan')
        previous=check
    if previous is not None:
        measured=suite_resource_measurements(snapshot,memory_budget=pilot['resources']['memory_budget_bytes'])
        if any(planning[k]!=v for k,v in measured.items()):raise IntegrityError('pilot suite resource measurement changed')
    if previous is None or planning['required_n']!=previous['required_n']:
        raise IntegrityError('pilot plan has no matching retained SD check')
    if require_feasible and (planning['planning_status']!='feasible' or not planning['resource_passed'] or
                            planning['required_n']!=config['statistics']['fixed_n']):
        raise GateError('pilot precision/fixed N unresolved')
    return planning


def _verify_provenance(protocol,*,live=False,report_read=None):
    if report_read is not None and live:raise IntegrityError('owned historical validation cannot read live source')
    evidence=(read_json(verify_file(protocol['provenance_evidence'])) if report_read is None else report_read.json(protocol['provenance_evidence'],retain=True));prov=protocol['provenance']
    if digest(evidence['source_manifest'])!=prov['source_tree_hash'] or digest(evidence['generator_manifest'])!=prov['generator_hash']:
        raise IntegrityError('source/generator provenance evidence changed')
    if digest(evidence['dependencies'])!=prov['dependencies_hash'] or digest(evidence['stable_environment'])!=prov['environment_hash']:
        raise IntegrityError('dependency/environment provenance evidence changed')
    if live:_verify_live_source(evidence['source_manifest'])
    return evidence


def _verify_live_source(manifest):
    from .provenance import ROOT,file_hash
    paths=sorted(set(ROOT.glob('src/rilo/**/*.py'))|set(ROOT.glob('tests/**/*.py'))|{ROOT/'bootstrap_smoke.py',ROOT/'pyproject.toml'})
    current={str(p.relative_to(ROOT)):file_hash(p) for p in paths}
    if current!=manifest:raise IntegrityError('source changed since trajectory authorization')


def prepare_trajectory_protocol(config,*,purpose='study',allocation=None,admission=None,
                                prior_stages=None,pilot=None,parent=None,execution_recovery=None,
                                results_first_authorization=None,resource_provision=None):
    """Prepare owned exact-config authorization; does not allocate or draw.

    Production receives immutable allocation/admission receipt refs and a full
    nonoverlapping list of prior scientific stage receipts. Fixture defaults
    deliberately have no production eligibility or synthetic allocation receipt.
    """
    config=validate_trajectory_config(config)
    require_trajectory_producer(config)
    new=config['schema_version']==2
    if new:
        if execution_recovery is not None:raise ValueError('results-first cannot wrap capped recovery')
        _new_planning_references([] if prior_stages is None else prior_stages,pilot)
        if results_first_authorization is None:
            if any(v is not None for v in (allocation,admission)):
                raise ValueError('results-first explicit authority required for allocation; pending RF7 integration')
            if config['execution_scope']=='production':require_execution_supported(config)
        else:
            from .trajectory_results_first import validate_results_first_authorization,_allocation
            authority=validate_results_first_authorization(results_first_authorization,config=config,live=True)
            _allocation(allocation,config)
            if admission is not None:raise IntegrityError('new authority requires null admission')
            from .trajectory_results_first import _validate_authority_protocol
            _validate_authority_protocol(dict(config=config,results_first_authorization=results_first_authorization,
                provenance=authority['provenance'],allocation=allocation,admission=admission,resource_provision=resource_provision,
                parent=parent,purpose=purpose,prior_stages=[] if prior_stages is None else prior_stages,
                selection=_selection_ref(config),pilot=pilot))
        if resource_provision is not None:
            from .resource_provision import _require_resource_provision_v2
            _require_resource_provision_v2(resource_provision,config=config,live=True)
        # Validate any present upstream science before environment discovery.
        # Exact new kinds cannot be wrappers around capped payloads or sources.
        upstream=([] if prior_stages is None else prior_stages)+([] if pilot is None else [pilot])
        selection_ref=_selection_ref(config)
        if selection_ref is not None and Path(selection_ref['path']).exists():upstream=upstream+[selection_ref]
        for ref in upstream:
            stage=read_stage_receipt(ref)[0]
            stage_config=stage.get('config',stage.get('search_config',stage.get('execution_owner',{}).get('config',{})))
            if stage_config.get('schema_version')!=2:raise IntegrityError('results-first cannot adopt capped upstream science')
            _validate_protocol(read_json(verify_file(stage['finalization']['protocol'])),live=True)
    else:
        if results_first_authorization is not None or resource_provision is not None:raise ValueError('legacy protocol cannot carry results-first authorization/provision')
        bootstrap_budget(config)
    if purpose not in ('study','selection','calibration'):raise ValueError('unknown purpose')
    if config['resources']['profiling']['enabled']!=(purpose=='calibration'):
        raise ValueError('profiling is calibration only')
    prov,evidence=build_provenance(config);root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
    evidence_ref=file_reference(write_evidence(root,evidence))
    protocol=dict(schema_version=1,kind='trajectory_protocol_v1',state='authorized',seal_hash=None,
        claim_eligible=False,purpose=purpose,config=config,provenance=prov,provenance_evidence=evidence_ref,
        allocation=allocation,admission=admission,selection=_selection_ref(config),pilot=pilot,
        prior_stages=[] if prior_stages is None else copy.deepcopy(prior_stages),reservation=None,parent=parent)
    if new:
        protocol.update(schema_version=3,kind='trajectory_protocol_v3',results_first_authorization=copy.deepcopy(results_first_authorization),resource_provision=resource_provision)
    if execution_recovery is not None:
        protocol.update(schema_version=2,kind='trajectory_protocol_v2',execution_recovery=copy.deepcopy(execution_recovery))
    # Fixture config helpers carry placeholder selection hashes; no claim can use them.
    if config['execution_scope']=='fixture' and protocol['selection'] and not Path(protocol['selection']['path']).exists():
        protocol['selection']=None
    protocol['finalization_evidence']=finalization_references(protocol['prior_stages']+[protocol['selection'],protocol['pilot']])
    protocol['seal_hash']=_hash_protocol(protocol)
    validate_protocol(protocol)
    return protocol


def validate_protocol(protocol,*,sealed=False,live=False):
    return _validate_protocol(protocol,sealed=sealed,live=live)


def _validate_protocol(protocol,*,sealed=False,live=False,report_read=None):
    """Closed shapes first, hash and historical closure next, live source last."""
    if report_read is not None and live:raise IntegrityError('owned historical validation cannot be live')
    if report_read is not None and (sealed or protocol.get('state')=='sealed' or protocol.get('parent') is not None or protocol.get('pilot') is not None):
        report_read.mark_nonreusable('opaque protected/pilot/completed-suite protocol')
    new=protocol.get('kind')=='trajectory_protocol_v3'
    recovery=protocol.get('kind')=='trajectory_protocol_v2'
    fields(protocol,PROTOCOL_FIELDS|({'execution_recovery'} if recovery else set())|
           ({'results_first_authorization','resource_provision'} if new else set()),'trajectory protocol')
    if type(protocol['schema_version']) is not int or (protocol['schema_version'],protocol['kind']) not in (
            (1,'trajectory_protocol_v1'),(2,'trajectory_protocol_v2'),(3,'trajectory_protocol_v3')):
        raise ValueError('unknown trajectory protocol')
    config=validate_trajectory_config(protocol['config']);production=config['execution_scope']=='production'
    if new!=(config['schema_version']==2):raise ValueError('protocol/config version mismatch; capped payload promotion forbidden')
    if recovery:
        from .trajectory_recovery import _validate_recovery_binding
        _validate_recovery_binding(protocol,live=live,report_read=report_read)
    if new:
        if type(protocol['claim_eligible']) is not bool:raise ValueError('claim eligibility must be boolean')
        explicit=protocol['results_first_authorization'] is not None
        if production and not explicit:require_execution_supported(config)
        if not production and protocol['claim_eligible']:raise ValueError('fixture is never claim eligible')
        if protocol['resource_provision'] is None:
            if live or sealed or protocol['state']=='sealed':raise ValueError('results-first operations/seals require a resource provision')
        else:
            from .resource_provision import _read_resource_provision
            provision=_read_resource_provision(protocol['resource_provision'],config=config,live=live,require_v2=live,report_read=report_read)
            if provision['source_tree_hash']!=protocol['provenance']['source_tree_hash']:
                raise IntegrityError('protocol/provision source mismatch')
            if report_read is not None:report_read.mark_nonreusable('results-first physical provision cold validation')
        if not explicit and any(protocol[k] is not None for k in ('allocation','admission')):
            raise ValueError('results-first explicit authority required for allocation; pending RF7 integration')
        if explicit:
            from .trajectory_results_first import _validate_authority_protocol
            _validate_authority_protocol(protocol,live=live,reader=report_read)
        _new_planning_references(protocol['prior_stages'],protocol['pilot'])
        if protocol['reservation'] is not None and (protocol['state']!='sealed' or protocol['pilot'] is None):
            raise ValueError('reservation requires a sealed SD-derived protected plan')
        if protocol['state']=='sealed' and (config['stage']!='confirmatory' or protocol['purpose']!='study'):
            raise ValueError('only protected fixture study can seal')
        if protocol['state']=='sealed':
            if provision['schema_version']!=2:raise ValueError('new fixture seal requires released provision2')
            _validate_protected_forecast(config,provision)
        if config['replication']['is_replication']!=(protocol['parent'] is not None):
            raise IntegrityError('replication parent protocol binding required exactly for a child')
    else:bootstrap_budget(config)
    if protocol['state'] not in ('authorized','sealed') or sealed and protocol['state']!='sealed':raise ValueError('fixed-N execution requires sealed protocol')
    if protocol['purpose'] not in ('study','selection','calibration'):raise ValueError('unknown protocol purpose')
    if config['resources']['profiling']['enabled']!=(protocol['purpose']=='calibration'):
        raise ValueError('profiling cannot enter ordinary protocol routes')
    if protocol['purpose']=='selection' and (config['stage']!='development' or protocol['selection'] is not None):
        raise ValueError('selection is only immutable starting development')
    from .artifacts import _provenance
    _provenance(protocol['provenance'])
    if digest(config)!=protocol['provenance']['configuration_hash'] or protocol['seal_hash']!=_hash_protocol(protocol):
        raise IntegrityError('trajectory protocol/config seal changed')
    if protocol['claim_eligible']!=(production and protocol['state']=='sealed'):
        raise IntegrityError('protocol claim eligibility changed')
    if not isinstance(protocol['prior_stages'],list):raise ValueError('prior stages require ordered references')
    for ref in protocol['finalization_evidence']:
        verify_file(ref) if report_read is None else report_read.bytes(ref)
    from .trajectory_evidence import _finalization_references
    if protocol['finalization_evidence']!=_finalization_references(protocol['prior_stages']+[protocol['selection'],protocol['pilot']],report_read=report_read):
        raise IntegrityError('frozen stage finalization closure changed')
    selection=_verify_selection(config,protocol['selection'],report_read=report_read) if protocol['selection'] is not None else None
    if new and selection is not None:
        _verify_stage_source(selection,protocol['provenance'])
        if config['stage'] in ('pilot','confirmatory') and not selection['primary_eligible']:
            raise GateError('primary development tuning unresolved')
    if new and protocol['pilot'] is not None:
        planning=_verify_pilot_plan_v2(protocol['pilot'],config,protocol['provenance'],require_feasible=protocol['state']=='sealed',report_read=report_read)
        if protocol['state']=='sealed':
            _validate_frozen_plan_v2(config,planning,provision)
            if protocol['reservation'] is not None:_validate_reservation_v2(protocol['reservation'],config,planning,report_read=report_read)
    if production and not new:
        allocation=(read_receipt(protocol['allocation'],'trajectory_allocation_v1')[0] if report_read is None else report_read.receipt_payload(protocol['allocation'],kind='trajectory_allocation_v1'))
        if allocation['run_id']!=config['run_id'] or allocation['replication_id']!=config['replication_id'] or config['replication_id'] not in allocation['allocated_replication_ids']:
            raise IntegrityError('immutable allocation does not admit this identity')
        from .trajectory_evidence import _verify_admission_snapshot
        _verify_admission_snapshot(protocol['admission'],report_read=report_read)
        if protocol['purpose']=='study':
            if selection is None:raise ValueError('study requires selection')
            _verify_stage_source(selection,protocol['provenance'])
            if config['stage'] in ('pilot','confirmatory') and not selection['primary_eligible']:
                raise GateError('primary development tuning unresolved')
        if protocol['state']=='sealed':
            if config['stage']!='confirmatory' or protocol['purpose']!='study':raise ValueError('only protected study can freeze')
            planning=verify_pilot_plan(protocol['pilot'],config,protocol['provenance'])
            validate_reservation(protocol['reservation'],config,planning)
            if protocol['reservation']['status']!='feasible':raise GateError('confirmation and equal-N replication not reserved')
    elif not (new and protocol['results_first_authorization'] is not None) and (protocol['allocation'] is not None or protocol['admission'] is not None):
        raise ValueError('fixtures cannot carry production allocation/admission')
    for ref in protocol['prior_stages']:
        prior=((read_stage_receipt(ref) if ref['kind'] in FINALIZED_KINDS else read_receipt(ref))[0] if report_read is None else
               report_read.stage_payload(ref) if ref['kind'] in FINALIZED_KINDS else report_read.receipt_payload(ref))
        if production or new:_verify_stage_source(prior,protocol['provenance'])
        if new and prior.get('config',prior.get('search_config',prior.get('execution_owner',{}).get('config',{}))).get('schema_version')!=2:
            raise IntegrityError('results-first predecessor cannot wrap capped source/config')
        for evidence in prior.get('evidence',[]):
            verify_file(evidence) if report_read is None else report_read.bytes(evidence)
    if protocol['parent'] is not None:
        parent=(validate_protocol(read_json(verify_file(protocol['parent'])),sealed=True) if report_read is None else report_read.protocol(protocol['parent'],sealed=True))
        _validate_replication_config(config,parent['config'])
        if new:_verify_stage_source(protocol,parent['provenance'])
    _verify_provenance(protocol,live=live,report_read=report_read)
    return protocol


def _reservation(protocol):
    if protocol['config']['schema_version']==2:return _reservation_v2(protocol)
    config=protocol['config'];resources=config['resources'];n=config['statistics']['fixed_n']
    totals=resource_totals(protocol['prior_stages']);planning=verify_pilot_plan(protocol['pilot'],config,protocol['provenance'])
    seconds=planning['measured_suite_elapsed_ns']/1e9;size=planning['measured_suite_bytes']
    fixed=2*3*config['statistics']['bootstrap']['max_seconds']+2*resources['audit_budget_seconds']+resources['report_budget_seconds']
    batches=1 if config['replication']['is_replication'] else 2
    reserved=totals['prior_scientific_elapsed_ns']/1e9+batches*n*resources['reserve_suite_cost_multiplier']*seconds+fixed
    reserved_bytes=totals['prior_retained_artifact_bytes']+math_ceil(batches*n*resources['reserve_suite_cost_multiplier']*size)+64*2**20
    feasible=(totals['accounting_complete'] and reserved<=resources['runtime_budget_seconds'] and
        reserved_bytes<=resources['storage_budget_bytes'] and totals['prior_peak_rss_bytes']<=planning['memory_allowance_bytes'])
    return dict(status='feasible' if feasible else 'resource_limited',fixed_n=n,
        prior_elapsed_ns=totals['prior_scientific_elapsed_ns'],suite_elapsed_ns=planning['measured_suite_elapsed_ns'],
        suite_bytes=size,peak_rss_bytes=totals['prior_peak_rss_bytes'],reserved_seconds=reserved,reserved_bytes=reserved_bytes,
        inference_seconds=2*3*config['statistics']['bootstrap']['max_seconds'],oracle_seconds=2*resources['audit_budget_seconds'],
        report_seconds=resources['report_budget_seconds'],inference_oracle_report_bytes=64*2**20,
        equal_n_replication=True,multiplier=resources['reserve_suite_cost_multiplier'],
        prior_retained_bytes=totals['prior_retained_artifact_bytes'],protected_batches=batches)


def validate_reservation(value,config,pilot):
    if config['schema_version']==2 or value.get('kind')=='trajectory_reservation_v2':
        return _validate_reservation_v2(value,config,pilot)
    fields(value,RESERVATION_FIELDS,'trajectory reservation')
    resources=config['resources'];n=config['statistics']['fixed_n']
    batches=1 if config['replication']['is_replication'] else 2
    fixed=2*3*config['statistics']['bootstrap']['max_seconds']+2*resources['audit_budget_seconds']+resources['report_budget_seconds']
    if (value['fixed_n']!=n or value['protected_batches']!=batches or value['multiplier']!=1.5
            or value['equal_n_replication'] is not True or value['suite_elapsed_ns']!=pilot['measured_suite_elapsed_ns']
            or value['suite_bytes']!=pilot['measured_suite_bytes'] or value['inference_oracle_report_bytes']!=64*2**20
            or value['inference_seconds']!=720. or value['oracle_seconds']!=1200. or value['report_seconds']!=600.):
        raise IntegrityError('reservation differs from fixed population/count/allowances')
    seconds=value['prior_elapsed_ns']/1e9+batches*n*1.5*(value['suite_elapsed_ns']/1e9)+fixed
    size=value['prior_retained_bytes']+math_ceil(batches*n*1.5*value['suite_bytes'])+64*2**20
    if seconds!=value['reserved_seconds'] or size!=value['reserved_bytes']:
        raise IntegrityError('frozen resource reservation arithmetic changed')
    if value['status']=='feasible' and (seconds>resources['runtime_budget_seconds'] or size>resources['storage_budget_bytes'] or value['peak_rss_bytes']>pilot['memory_allowance_bytes']):
        raise IntegrityError('infeasible reservation labelled feasible')


RESERVATION_V2_FIELDS={'schema_version','kind','configuration_hash','source_tree_hash','provenance','execution_policy','resource_provision','pilot',
    'status','fixed_n','protected_batches','multiplier','equal_n_replication','prior_elapsed_ns','suite_elapsed_ns','suite_bytes',
    'prior_retained_bytes','peak_rss_bytes','reserved_suite_bytes','accounting_complete'}


def _reservation_v2(protocol):
    from .resource_provision import _require_resource_provision_v2
    config=protocol['config']
    _require_resource_provision_v2(protocol['resource_provision'],config=config,live=True)
    planning=verify_pilot_plan(protocol['pilot'],config,protocol['provenance'])
    totals=resource_totals(protocol['prior_stages'])
    n=config['statistics']['fixed_n'];batches=1 if config['replication']['is_replication'] else 2
    value=dict(schema_version=2,kind='trajectory_reservation_v2',configuration_hash=digest(config),
        source_tree_hash=protocol['provenance']['source_tree_hash'],provenance=protocol['provenance'],execution_policy=config['execution_policy'],
        resource_provision=protocol['resource_provision'],pilot=protocol['pilot'],fixed_n=n,protected_batches=batches,
        multiplier=1.5,equal_n_replication=True,prior_elapsed_ns=totals['prior_scientific_elapsed_ns'],
        suite_elapsed_ns=planning['measured_suite_elapsed_ns'],suite_bytes=planning['measured_suite_bytes'],
        prior_retained_bytes=totals['prior_retained_artifact_bytes'],peak_rss_bytes=totals['prior_peak_rss_bytes'],
        reserved_suite_bytes=math_ceil(batches*n*1.5*planning['measured_suite_bytes']),accounting_complete=totals['accounting_complete'])
    value['status']=_reservation_v2_status(value,config,planning)
    _validate_reservation_v2(value,config,planning)
    return value


def _reservation_v2_status(value,config,pilot,*,report_read=None):
    from .resource_provision import _read_resource_provision
    provision=_read_resource_provision(value['resource_provision'],config=config,report_read=report_read)
    plan=provision['planned_bytes'];n=config['statistics']['fixed_n']
    if plan['stage']!='protected' or plan['fixed_n']!=n:raise IntegrityError('reservation requires complete fixed-N provision')
    if provision['source_tree_hash']!=value['source_tree_hash']:raise IntegrityError('reservation/provision source mismatch')
    estimates={e['purpose']:e['bytes'] for e in plan['estimates']}
    per_batch=math_ceil(n*1.5*value['suite_bytes'])
    storage=estimates['confirmation']>=per_batch and (value['protected_batches']==1 or estimates['equal_n_replication']>=per_batch)
    memory=value['peak_rss_bytes']<=min(provision['memory']['allowance_bytes'],pilot['memory_allowance_bytes'])
    return 'feasible' if value['accounting_complete'] and storage and memory else 'resource_limited'


def _validate_reservation_v2(value,config,pilot,*,report_read=None):
    from .resource_provision import _integer
    config=validate_trajectory_config(config)
    fields(value,RESERVATION_V2_FIELDS,'results-first reservation')
    if (config['schema_version']!=2 or type(value['schema_version']) is not int or value['schema_version']!=2 or
        value['kind']!='trajectory_reservation_v2' or value['configuration_hash']!=digest(config) or
        value['execution_policy']!=config['execution_policy']):raise IntegrityError('reservation cannot promote capped policy/config')
    if value['pilot'].get('kind')!='trajectory_pilot_v2':raise IntegrityError('reservation requires results-first pilot')
    verified=_verify_pilot_plan_v2(value['pilot'],config,value['provenance'],report_read=report_read)
    if verified!=pilot:raise IntegrityError('reservation pilot payload differs from immutable evidence')
    for key in ('fixed_n','protected_batches','prior_elapsed_ns','suite_elapsed_ns','suite_bytes','prior_retained_bytes','peak_rss_bytes','reserved_suite_bytes'):_integer(value[key],key)
    n=config['statistics']['fixed_n'];batches=1 if config['replication']['is_replication'] else 2
    if (value['fixed_n']!=n or value['protected_batches']!=batches or value['multiplier']!=1.5 or value['equal_n_replication'] is not True or
        type(value['accounting_complete']) is not bool or value['suite_elapsed_ns']!=pilot['measured_suite_elapsed_ns'] or
        value['suite_bytes']!=pilot['measured_suite_bytes'] or value['reserved_suite_bytes']!=math_ceil(batches*n*1.5*value['suite_bytes']) or
        value['status']!=_reservation_v2_status(value,config,pilot,report_read=report_read)):
        raise IntegrityError('reservation exact N/resource arithmetic changed')
    return value


def math_ceil(value):
    import math
    return math.ceil(value)


def freeze_trajectory_protocol(protocol,output):
    validate_trajectory_config(protocol['config']);require_trajectory_producer(protocol['config'])
    if protocol.get('results_first_authorization') is not None:raise GateError('explicit authority protected freeze closed pending RF7B integration')
    if protocol.get('kind')=='trajectory_protocol_v3':
        if protocol['config']['stage']!='confirmatory':raise ValueError('only confirmation is frozen')
        if protocol['config']['execution_scope']!='fixture':raise GateError('results-first production freeze closed pending RF7 integration')
        from .resource_provision import _require_resource_provision_v2
        provision=_require_resource_provision_v2(protocol['resource_provision'],config=protocol['config'],live=True)
        _validate_protected_forecast(protocol['config'],provision)
        if protocol['pilot'] is not None:
            planning=_verify_pilot_plan_v2(protocol['pilot'],protocol['config'],protocol['provenance'])
            _validate_frozen_plan_v2(protocol['config'],planning,provision)
    if protocol.get('kind')=='trajectory_protocol_v2':raise GateError('recovery forbids protected freeze')
    validate_protocol(protocol,live=True);result=copy.deepcopy(protocol);config=result['config']
    actual,_=build_provenance(config)
    if actual!=protocol['provenance']:raise IntegrityError('freeze source/dependency/environment differs from authorization')
    if config['stage']!='confirmatory' or result['purpose']!='study':raise ValueError('only confirmation is frozen')
    if config['resources']['profiling']['enabled']:raise ValueError('profiling is not a statistical study')
    if Path(output).resolve()!=Path(config['protocol_path']).resolve():raise ValueError('frozen protocol destination differs from config')
    if config['execution_scope']=='production':
        if result['pilot'] is None:raise GateError('pilot evidence required before freeze')
        prior=[(read_stage_receipt(ref) if ref['kind'] in FINALIZED_KINDS else read_receipt(ref))[0] for ref in result['prior_stages']]
        kinds={ref['kind'] for ref in result['prior_stages']}
        stages={v.get('stage') for v in prior}
        if not {'trajectory_selection_v1','trajectory_calibration_v1','trajectory_pilot_v1'}<=kinds or not {'development','frontier','pilot'}<=stages:
            raise GateError('freeze requires retained selection, calibration, development, frontier and pilot costs')
        if any(v.get('resource_passed') is False or v.get('accounting_status')!='exact' for v in prior):
            raise GateError('prior stage resource accounting unresolved')
        result['reservation']=_reservation(result)
        if result['reservation']['status']!='feasible':raise GateError('confirmation plus replication resource reserve unresolved')
    result.update(state='sealed',claim_eligible=config['execution_scope']=='production')
    result['seal_hash']=_hash_protocol(result);validate_protocol(result,sealed=True)
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with _locked(output.with_name(output.name+'.lock')):
        if output.is_symlink():raise IntegrityError('protocol must not be a symlink')
        if output.exists():
            existing=read_json(output)
            if existing==result:return result
            if existing!=protocol or protocol['state']!='authorized':
                raise IntegrityError('existing seal differs; use an append-only amendment and a fresh linked freeze')
        _atomic_write(output,canonical(result),immutable=not output.exists())
    return result


def _admit_pilot_expansion(config,provenance,suite_id):
    if config['stage']!='pilot' or suite_id is None:return
    if config['schema_version']==2:
        from .trajectory_planning import _pilot_membership
        _pilot_membership(config,suite_id);return
    initial=config['statistics']['pilot']['initial_suites']
    if suite_id in config['suite_ids'][:initial]:return
    pointer=Path(config['artifact_root'])/f'pilot-check-{initial}.json'
    if not pointer.exists():raise GateError('pilot expansion requires retained initial SD check')
    check,arrays=read_receipt(read_json(pointer),'trajectory_pilot_check_v1')
    if check['configuration_hash']!=digest(config) or check['expand_for_sd'] is not True:
        raise GateError('pilot expansion is SD precision only')
    snapshot=finalized_suites(config,provenance,suite_ids=config['suite_ids'][:initial])
    values,_=suite_endpoints(snapshot,config)
    if values!=check['values'] or any(s['receipt']['status']!='passed' for s in snapshot['suites']):
        raise IntegrityError('pilot expansion evidence differs from initial completed prefix')
    from .trajectory_oracle import audit_pilot_samples
    audit_pilot_samples(check,arrays['sd_samples'],config)


def preflight_execution(config,*,purpose='study',suite_id=None):
    """Static production gate before environment discovery on every driver route."""
    config=validate_trajectory_config(config)
    require_trajectory_producer(config)
    if config['schema_version']==1:bootstrap_budget(config)
    if purpose not in ('study','selection','calibration'):raise ValueError('unknown execution purpose')
    path=Path(config['protocol_path'])
    if not path.is_file():raise ValueError('trajectory production protocol verifier requires authorization')
    protocol=read_json(path)
    validate_protocol(protocol,sealed=config['stage']=='confirmatory',live=True)
    if protocol['config']!=config or protocol['purpose']!=purpose:
        raise IntegrityError('execution differs from exact authorization')
    if suite_id is not None:
        from .trajectory_planning import _pilot_membership
        _pilot_membership(config,suite_id)
    _admit_pilot_expansion(config,protocol['provenance'],suite_id)
    return protocol


def admit_execution(config,provenance,*,purpose='study',suite_id=None):
    """Exact Task5 production seam; no discovery or draw is performed here."""
    config=validate_trajectory_config(config)
    require_trajectory_producer(config)
    if config['schema_version']==1:bootstrap_budget(config)
    if purpose not in ('study','selection','calibration'):raise ValueError('unknown execution purpose')
    protocol=read_json(Path(config['protocol_path']))
    if protocol.get('results_first_authorization') is not None:raise GateError('explicit authority lifecycle closed pending RF7B integration')
    validate_protocol(protocol,sealed=config['stage']=='confirmatory',live=True)
    if protocol['config']!=config or protocol['provenance']!=provenance or protocol['purpose']!=purpose:
        raise IntegrityError('execution differs from exact authorized configuration/provenance/purpose')
    if suite_id is not None:
        from .trajectory_planning import _pilot_membership
        _pilot_membership(config,suite_id)
    from .runner import _registry_admits
    _registry_admits(config)
    totals=resource_totals(protocol['prior_stages'],exclude_root=config['artifact_root'])
    if not totals.pop('accounting_complete'):raise GateError('prior physical accounting is incomplete')
    if config['schema_version']==2:
        # Actual v3 authorization remains closed above until RF7. No elapsed
        # admission arithmetic belongs to its future integrated route.
        return dict(schema_version=2,admitted=True,claim_eligible=protocol['claim_eligible'] and purpose=='study',
            configuration_hash=digest(config),purpose=purpose,suite_id=suite_id,protocol_hash=protocol['seal_hash'],
            protocol=file_reference(config['protocol_path']),execution_policy=config['execution_policy'],
            resource_provision=protocol['resource_provision'],allocation=protocol['allocation'],admission=protocol['admission'],**totals)
    runtime_limit_ns=int(config['resources']['runtime_budget_seconds']*1e9);extra={}
    if protocol['kind']=='trajectory_protocol_v2':
        from .trajectory_recovery import validate_recovery_binding,RUNTIME_NS
        recovery=validate_recovery_binding(protocol);runtime_limit_ns=RUNTIME_NS
        from .runner import _storage_bytes
        corrected=Path(recovery['corrected_root'])
        totals['prior_retained_artifact_bytes']=recovery['prior_retained_artifact_bytes']+_storage_bytes(corrected)-_storage_bytes(Path(config['artifact_root']))
        extra=dict(runtime_limit_ns=runtime_limit_ns,execution_recovery=protocol['execution_recovery'],
            storage_root=str(corrected),frozen_storage_bytes=recovery['prior_retained_artifact_bytes'])
    if totals['prior_scientific_elapsed_ns']>=runtime_limit_ns:
        raise GateError('cumulative runtime exhausted')
    _admit_pilot_expansion(config,provenance,suite_id)
    return dict(schema_version=1,admitted=True,claim_eligible=protocol['claim_eligible'] and purpose=='study',
        configuration_hash=digest(config),purpose=purpose,suite_id=suite_id,protocol_hash=protocol['seal_hash'],
        allocation=protocol['allocation'],admission=protocol['admission'],**totals,**extra)


def authorize_trajectory_protocol(protocol,output):
    """Publish nonprotected exact-stage authorization before scientific work."""
    validate_trajectory_config(protocol['config']);require_trajectory_producer(protocol['config'])
    validate_protocol(protocol,live=True)
    if protocol['config']['stage']=='confirmatory':raise ValueError('protected authorization requires freeze')
    if Path(output).resolve()!=Path(protocol['config']['protocol_path']).resolve():raise ValueError('authorization path differs')
    Path(output).parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(Path(output),canonical(protocol),immutable=True)
    return protocol


def _stage_receipt(config,prov,snapshot,*,extra_elapsed_ns=0):
    from .trajectories import _receipt_elapsed_allowance
    receipts=[s['receipt'] for s in snapshot['suites']]
    evidence=[r for s in snapshot['suites'] for r in s['evidence']]
    peak=max([0]+[r['finalization']['measured_peak_rss_bytes'] for r in receipts])
    elapsed=sum(r['finalized_elapsed_ns']+_receipt_elapsed_allowance(r) for r in receipts)+extra_elapsed_ns
    exact=all(r['accounting_status']=='exact' for r in receipts)
    passed=not snapshot['missing_suite_ids'] and all(r['status']=='passed' for r in receipts) and exact
    return dict(schema_version=1,config=config,provenance=prov,stage=config['stage'],
        artifact_root=str(Path(config['artifact_root']).resolve()),elapsed_ns=elapsed,peak_rss_bytes=peak,
        accounting_status='exact' if exact else 'lower_bound',evidence=evidence,
        planned_suite_ids=snapshot['planned_suite_ids'],missing_suite_ids=snapshot['missing_suite_ids'],
        resource_passed=passed,claim_eligible=False,passed=passed,
        status='completed' if passed else 'resource_or_completion_unresolved')


def _pilot_check(config,prov,n):
    root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True);pointer=root/f'pilot-check-{n}.json'
    if pointer.exists():return read_receipt(read_json(pointer),'trajectory_pilot_check_v1')[0]
    require_trajectory_producer(config)
    marker=root/f'pilot-check-{n}-start.json'
    if marker.exists():raise GateError('interrupted pilot SD check has unknown physical cost; no redraw')
    _atomic_write(marker,canonical(dict(configuration_hash=digest(config),n=n)),immutable=True)
    snapshot=finalized_suites(config,prov,suite_ids=config['suite_ids'][:n]);values,detail=suite_endpoints(snapshot,config)
    resource_failed=any(s['receipt']['status']!='passed' for s in snapshot['suites'])
    if resource_failed or any(v is None for v in values['primary']):
        check=dict(schema_version=1,used_suites=n,sd_precision_satisfied=False,expand_for_sd=False,
            required_n=None,planning_status='resource_limited' if resource_failed else 'missing_or_failed_primary_rows',elapsed_ns=0)
        samples=np.empty(0,dtype=np.float64)
    else:check,samples=pilot_sd(values['primary'],config)
    check.update(configuration_hash=digest(config),suite_ids=config['suite_ids'][:n],values=values,details=detail,
                 evidence=[r for s in snapshot['suites'] for r in s['evidence']])
    ref=publish_receipt(root,'trajectory_pilot_check_v1',check,{'sd_samples':samples});write_pointer(pointer,ref)
    return check


def run_trajectory_phase(config,*,protocol=None):
    from .trajectory_execution_scope import _open_stage_execution
    purpose="selection" if config["stage"]=="development" and config["selection_binding"]["receipt_path"] is None else "study"
    with _open_stage_execution(config,purpose=purpose,operation_kind="phase") as execution:
        return _run_phase_in_execution(config,protocol,execution)


def _run_phase_in_execution(config,protocol,execution):
    controller_started=execution.started;executing_ns=0
    if config['schema_version']==2 and config['stage']=='confirmatory':
        raise GateError('results-first protected execution closed pending RF7 integration')
    config=validate_trajectory_config(config)
    if config['schema_version']==1:bootstrap_budget(config)
    if config['resources']['profiling']['enabled']:raise ValueError('ordinary run rejects calibration profiling')
    root=Path(config['artifact_root']);stage=config['stage']
    if protocol is None and config['execution_scope']=='production':protocol=read_json(Path(config['protocol_path']))
    if protocol is not None:
        validate_protocol(protocol,sealed=stage=='confirmatory',live=True)
        if protocol['config']!=config:raise IntegrityError('run configuration differs from authorization')
    elif stage=='confirmatory':raise ValueError('protected trajectory execution requires protocol')
    prov,evidence=execution.provenance,execution.evidence
    if protocol is not None and protocol['provenance']!=prov:raise IntegrityError('live source/config/dependency/environment differs')
    from .trajectories import _execute_trajectory_suite_in_execution
    with SuiteStore(root,prov,row_schema='trajectory_v1') as store:
        if stage=='development' and config['selection_binding']['receipt_path'] is None:
            from .trajectory_tuning import _select_trajectory_rates_in_execution
            selection=_select_trajectory_rates_in_execution(config,store,execution)
            return dict(kind='trajectory_selection_result_v1',passed=selection['primary_eligible'],
                claim_eligible=False,selection=read_json(root/'selection.json'),limitations=selection['limitations'])
        if (root/'run-result.json').exists():
            return analyze_trajectories(protocol) if stage=='confirmatory' else read_stage_receipt(read_json(root/'run-result.json'))[0]
        marker=root/'stage-start.json';interrupted=False
        if not interrupted:_atomic_write(marker,canonical(dict(configuration_hash=digest(config))),immutable=True)
        def execute(sid):
            nonlocal executing_ns
            key=SuiteKey(config['run_id'],config['replication_id'],'trajectories',sid)
            cached=(root/('completed-finalization-'+digest(key.to_json())+'.json')).exists()
            started=perf_counter_ns()
            try:receipt=_execute_trajectory_suite_in_execution(config,sid,store,execution)
            except ValueError as error:
                if (root/('completed-admission-'+digest(key.to_json())+'.overrun.json')).exists():
                    raise GateError('completed suite finalization resource allowance exceeded') from error
                raise
            if not cached:executing_ns+=perf_counter_ns()-started
            return receipt
        ids=config['suite_ids'];initial=config['statistics']['pilot']['initial_suites']
        if stage=='pilot':ids=ids[:initial]
        for sid in ([] if stage=='pilot' and config['schema_version']==2 else ids):
            receipt=execute(sid)
            if receipt['status']!='passed':break
        checks=[]
        if stage=='pilot' and config['schema_version']==2:
            result,snapshot=_run_pilot_v2(config,prov,execution,execute)
        elif stage=='pilot':
            check=_pilot_check(config,prov,initial);checks.append(check)
            if check['expand_for_sd']:
                for sid in config['suite_ids'][initial:]:
                    receipt=execute(sid)
                    if receipt['status']!='passed':break
                check=_pilot_check(config,prov,config['statistics']['pilot']['max_suites']);checks.append(check)
            snapshot=finalized_suites(config,prov,suite_ids=config['suite_ids'][:check['used_suites']])
            result=_stage_receipt(config,prov,snapshot)
            receipts=[s['receipt'] for s in snapshot['suites']]
            from .runner import _storage_bytes
            result.update(kind='trajectory_pilot_v1',planning_status=check['planning_status'],required_n=check['required_n'],
                sd_precision_satisfied=check['sd_precision_satisfied'],checks=[read_json(root/f"pilot-check-{c['used_suites']}.json") for c in checks],
                **suite_resource_measurements(snapshot,memory_budget=config['resources']['memory_budget_bytes']))
            result['passed']=result['passed'] and result['planning_status']=='feasible'
            if not result['resource_passed']:result['planning_status']='resource_limited'
        else:
            snapshot=finalized_suites(config,prov);result=_stage_receipt(config,prov,snapshot)
            result['kind']='trajectory_stage_v1'
        result['controller_elapsed_ns']=perf_counter_ns()-controller_started-executing_ns
        result['publication_reserve_ns']=0
        result['elapsed_ns']=execution.elapsed_ns
        if interrupted:result['accounting_status']='lower_bound'
        prior=resource_totals([] if protocol is None else protocol['prior_stages'],exclude_root=root)
        from .runner import _whole_peak,_storage_bytes
        result['peak_rss_bytes']=max(result['peak_rss_bytes'],_whole_peak())
        memory=min([execution.memory if execution.results_first else config['resources']['memory_budget_bytes']]+[suite['receipt']['resource_gate']['memory_admission']['allowance_bytes'] for suite in snapshot['suites']])
        if execution.results_first:execution.check_boundary('phase_completion')
        if not execution.results_first and (interrupted or not prior['accounting_complete'] or result['elapsed_ns']+prior['prior_scientific_elapsed_ns']>config['resources']['runtime_budget_seconds']*1e9
                or result['peak_rss_bytes']>memory or _storage_bytes(root)+prior['prior_retained_artifact_bytes']+65536>config['resources']['storage_budget_bytes']):
            result.update(resource_passed=False,passed=False,status='resource_or_completion_unresolved')
            if stage=='pilot':result['planning_status']='resource_limited'
        result=finalize_stage_receipt(root,result['kind'],result,root/'run-result.json',config=config,prior=prior,execution=execution)
    if stage=='confirmatory':return analyze_trajectories(protocol)
    return result


def _cached_inference(protocol,*,reference=None):
    pointer=Path(protocol['config']['artifact_root'])/'inference.json'
    if reference is None and not pointer.exists():return None
    kind='trajectory_inference_v2' if protocol['config']['schema_version']==2 else 'trajectory_inference_v1'
    result,arrays=read_stage_receipt(read_json(pointer) if reference is None else reference,kind)
    if result['protocol_hash']!=protocol['seal_hash']:raise IntegrityError('cached inference belongs to another protocol')
    for ref in result['evidence']:verify_file(ref)
    # Algebraic readback verifies percentiles/MCSE without RNG or new inference.
    from .trajectory_oracle import audit_resamples
    snapshot=finalized_suites(protocol['config'],protocol['provenance'])
    values,_=suite_endpoints(snapshot,protocol['config'])
    if values!=result['values']:raise IntegrityError('cached suite endpoint values changed')
    audit_resamples(result['inference'],arrays,values)
    return dict(result,admission=result['finalization'])


def analyze_trajectories(protocol):
    """Historical only: immutable results survive reader runtime/source changes."""
    if protocol.get("kind")=="trajectory_protocol_v2":raise GateError("descriptive recovery forbids inference")
    if protocol['config']['stage']=='pilot':
        validate_protocol(protocol)
        config=protocol['config'];ref=read_json(Path(config['artifact_root'])/'run-result.json')
        return verify_pilot_plan(ref,config,protocol['provenance'],require_feasible=False)
    validate_protocol(protocol,sealed=True)
    if protocol['config']['schema_version']==2:raise GateError('results-first protected inference closed pending RF7 integration')
    if protocol['purpose']!='study':raise ValueError('only study inference')
    cached=_cached_inference(protocol)
    if cached is not None:return _join_linked_inference(protocol,cached)
    require_trajectory_producer(protocol['config'])
    if not (Path(protocol['config']['artifact_root'])/'run-result.json').exists():
        raise GateError('fixed-N execution must finish before inference')
    began=perf_counter_ns();config=protocol['config'];root=Path(config['artifact_root'])
    validate_protocol(protocol,sealed=True,live=True)
    actual,_=build_provenance(config)
    if actual!=protocol['provenance']:raise IntegrityError('first inference source/dependency/environment changed')
    start_marker=root/'inference-start.json'
    if start_marker.exists():raise GateError('interrupted inference has unknown cost; saved samples are never redrawn')
    root.mkdir(parents=True,exist_ok=True)
    _atomic_write(start_marker,canonical(dict(protocol_hash=protocol['seal_hash'])),immutable=True)
    snapshot=finalized_suites(config,protocol['provenance']);values,detail=suite_endpoints(snapshot,config)
    inference,arrays=infer_endpoints(values,config)
    resource_ok=not snapshot['missing_suite_ids'] and all(s['receipt']['status']=='passed' for s in snapshot['suites'])
    if not resource_ok:
        inference.update(primary_positive=False,material=False,claim_status='resource_or_completion_unresolved')
    cost_differences=[cell['actual_costs']['right_raw']['rewritten']['elapsed_ns']-
                      cell['actual_costs']['gd_raw']['rewritten']['elapsed_ns']
                      for suite in detail for cell in suite['cells']]
    cost_tradeoff=dict(metric='actual rewritten optimizer elapsed_ns including recovery',
        mean_right_minus_gd_ns=sum(cost_differences)/len(cost_differences) if cost_differences else None,
        right_slower=bool(cost_differences and sum(cost_differences)>0),
        interpretation='descriptive measured cost, not a wall-time speedup claim')
    result=dict(schema_version=1,kind='trajectory_inference_v1',protocol_hash=protocol['seal_hash'],
        config=config,provenance=protocol['provenance'],values=values,details=detail,inference=inference,cost_tradeoff=cost_tradeoff,
        evidence=[r for s in snapshot['suites'] for r in s['evidence']],
        claim_eligible=False,passed=inference['claim_status'] in ('nonpositive','positive_pending_replication'),
        claim_status=inference['claim_status'],artifact_root=str(root.resolve()),elapsed_ns=perf_counter_ns()-began,
        peak_rss_bytes=0,accounting_status='exact')
    # Publish all numerical intervals/arrays before measured final admission.
    prior=resource_totals(protocol['prior_stages'],exclude_root=root)
    stage_cost,_=read_stage_receipt(read_json(root/'run-result.json'))
    prior['prior_scientific_elapsed_ns']+=stage_cost['elapsed_ns']
    result['resource_passed']=resource_ok and stage_cost['resource_passed']
    if protocol['pilot'] is not None:result['memory_allowance_bytes']=read_stage_receipt(protocol['pilot'])[0]['memory_allowance_bytes']
    finalize_stage_receipt(root,'trajectory_inference_v1',result,root/'inference.json',config=config,prior=prior,arrays=arrays)
    return load_trajectory_inference(protocol)


def _validate_replication_config(child,parent):
    if child['run_id']!=parent['run_id'] or child['replication_id']==parent['replication_id']:
        raise IntegrityError('replication requires the same run and a fresh independent replication ID')
    expected=copy.deepcopy(parent)
    for key in ('replication_id','artifact_root','protocol_path','replication'):expected[key]=child[key]
    if expected!=child or child['suite_ids']!=parent['suite_ids']:
        raise IntegrityError('replication may change only identity/root/protocol path and parent metadata')
    metadata=child['replication']
    if metadata!=dict(is_replication=True,parent_run_id=parent['run_id'],parent_replication_id=parent['replication_id'],parent_configuration_hash=digest(parent)):
        raise IntegrityError('replication parent binding mismatch')
    if Path(child['artifact_root']).resolve()==Path(parent['artifact_root']).resolve():raise IntegrityError('replication needs a fresh root')


def replication_consensus(parent,children):
    """Every linked outcome stays visible, including unfinished/ineligible children."""
    all_results=[parent]+children
    completed=bool(children and all(r.get('eligible') and r.get('oracle_passed') for r in all_results))
    eligible=bool(children and all(r.get('eligible') and r.get('primary_positive') and r.get('oracle_passed') for r in all_results))
    return dict(schema_version=1,claim_eligible=eligible,positive=eligible,passed=completed,
                status=('replicated_positive' if eligible else 'ineligible_or_unfinished_replication' if not completed else
                        'replicated_nonpositive' if all(not r.get('primary_positive') for r in all_results) else 'mixed_replication'),outcomes=all_results)


def replicate_trajectories(protocol):
    validate_trajectory_config(protocol['config']);require_trajectory_producer(protocol['config'])
    if protocol.get('kind')=='trajectory_protocol_v3':raise GateError('results-first protected replication closed pending RF7 integration')
    if protocol.get("kind")=="trajectory_protocol_v2":raise GateError("descriptive recovery forbids replication")
    validate_protocol(protocol,sealed=True,live=True)
    if protocol['config']['replication']['is_replication']:raise ValueError('replication children link from original parent')
    parent_result=analyze_trajectories(protocol);parent_config=protocol['config'];root=Path(parent_config['artifact_root'])
    from .trajectory_oracle import audit_trajectory_oracle
    parent_oracle=_retain_oracle(parent_config)
    links=root/'replications';links.mkdir(exist_ok=True)
    existing=sorted(links.glob('link-*.json'))
    if existing:
        # Repeated invocation resumes the same recorded child; never best-of-replica selection.
        link=read_json(existing[-1]);child_protocol=read_json(verify_file(link['protocol']))
    else:
        from .artifacts import allocate_ids
        from .trajectory_evidence import allocation_snapshot
        child=copy.deepcopy(parent_config)
        if child['execution_scope']=='fixture':replication_id=child['replication_id']+1
        else:_,replication_id=allocate_ids(Path(child['registry_path']),new_run=False,run_id=child['run_id'])
        child.update(replication_id=replication_id,artifact_root=str(root.parent/f'{root.name}-replication-{replication_id}'),
                     protocol_path=str(links/f'protocol-{replication_id}.json'),
                     replication=dict(is_replication=True,parent_run_id=parent_config['run_id'],
                         parent_replication_id=parent_config['replication_id'],parent_configuration_hash=digest(parent_config)))
        allocation=None if child['execution_scope']=='fixture' else allocation_snapshot(child,Path(child['artifact_root']))
        child_protocol=prepare_trajectory_protocol(child,allocation=allocation,admission=protocol['admission'],
            prior_stages=protocol['prior_stages']+[read_json(root/name) for name in ('run-result.json','inference.json','oracle.json')],
            pilot=protocol['pilot'],parent=file_reference(parent_config['protocol_path']))
        child_protocol=freeze_trajectory_protocol(child_protocol,Path(child['protocol_path']))
        link=dict(schema_version=1,replication_id=replication_id,protocol=file_reference(child['protocol_path']))
        _atomic_write(links/f'link-{replication_id}.json',canonical(link),immutable=True)
    try:run_trajectory_phase(child_protocol['config'],protocol=child_protocol)
    except (GateError,IntegrityError,OSError,ValueError):pass  # linked child is retained and classified below
    outcomes=[]
    for path in sorted(links.glob('link-*.json')):
        linked=read_json(path);p=read_json(verify_file(linked['protocol']));validate_protocol(p,sealed=True)
        try:
            result=load_trajectory_inference(p);oracle=_retain_oracle(p['config'])
            outcome=dict(replication_id=p['config']['replication_id'],eligible=p['claim_eligible'] and result['passed'],
                         primary_positive=result['inference']['primary_positive'],oracle_passed=oracle['passed'],status=result['claim_status'])
        except (OSError,IntegrityError,ValueError,GateError) as error:
            outcome=dict(replication_id=p['config']['replication_id'],eligible=False,primary_positive=False,oracle_passed=False,status='unfinished_or_integrity_failure',reason=str(error))
        outcomes.append(outcome)
    parent=dict(replication_id=parent_config['replication_id'],eligible=protocol['claim_eligible'] and parent_result['passed'],
        primary_positive=parent_result['inference']['primary_positive'],oracle_passed=parent_oracle['passed'],status=parent_result['claim_status'])
    return load_trajectory_inference(protocol)['replication']


def collect_trajectory_oracle(config):
    """Explicit Task8 protected oracle producer; finalized cache remains historical."""
    validate_trajectory_config(config,expected_stage='confirmatory')
    return _retain_oracle(config)


def _retain_oracle(config,*,operation_policy=None):
    if config.get('schema_version')==2:raise GateError('results-first protected oracle execution closed pending RF7 integration')
    from .execution_policy import operation_policy as normalize_operation_policy, elapsed_gate
    from .trajectory_oracle_operations import publish_oracle_operation
    policy=normalize_operation_policy(operation_policy)
    began=perf_counter_ns()
    from .trajectory_oracle import audit_trajectory_oracle
    from .runner import _whole_peak
    root=Path(config['artifact_root']);pointer=root/'oracle.json'
    if pointer.exists():
        result,_=read_stage_receipt(read_json(pointer),'trajectory_oracle_v1')
        if result['configuration_hash']!=digest(config):raise IntegrityError('oracle configuration changed')
        for ref in result['evidence']:verify_file(ref)
        if not policy.wall_clock_termination:
            publish_oracle_operation(config,read_json(pointer),mode='cached_receipt_readback',started=began,clock=perf_counter_ns)
        return result
    require_trajectory_producer(config)
    protocol=read_json(Path(config['protocol_path']));validate_protocol(protocol,sealed=True,live=True)
    if protocol['config']!=config:raise IntegrityError('oracle protocol/config mismatch')
    attempt=begin_producer_attempt(config,pointer,'trajectory_oracle_v1')
    try:result=audit_trajectory_oracle(root,config)
    except IntegrityError as error:
        result=dict(schema_version=1,kind='trajectory_oracle_v1',configuration_hash=digest(config),
            passed=False,failure_reason=str(error),elapsed_ns=perf_counter_ns()-began)
    if not elapsed_gate(policy,elapsed_ns=result['elapsed_ns'],legacy_limit_ns=600*10**9):result['passed']=False
    from .artifacts import _read
    snapshot=finalized_suites(config,_read(root/'manifest.json','manifest')['provenance'])
    result.update(artifact_root=str(root.resolve()),peak_rss_bytes=_whole_peak(),accounting_status='exact',attempt=attempt,
                  provenance=_read(root/'manifest.json','manifest')['provenance'],
                  evidence=[r for suite in snapshot['suites'] for r in suite['evidence']])
    result['elapsed_ns']=perf_counter_ns()-began
    prior=resource_totals(protocol['prior_stages'],exclude_root=root)
    for name in ('run-result.json','inference.json'):
        prior['prior_scientific_elapsed_ns']+=read_stage_receipt(read_json(root/name))[0]['elapsed_ns']
    result=finalize_stage_receipt(root,'trajectory_oracle_v1',result,pointer,config=config,prior=prior)
    if not policy.wall_clock_termination:
        publish_oracle_operation(config,read_json(pointer),mode='fresh_independent_audit',started=began,clock=perf_counter_ns)
    return result


def load_trajectory_inference(protocol,*,linked_children=None,qualification_snapshot=None):
    """Pure historical reader; optional exact link refs freeze the report's child set.

    Default snapshots every current link into replication_links. Reports retain
    those refs and pass them back for later audit; future appends are then ignored.
    No cold bootstrap, oracle execution, live discovery or mutable-head lookup.
    """
    validate_protocol(protocol,sealed=True)
    if protocol['config']['schema_version']==2:
        if linked_children is not None:raise ValueError('results-first qualification requires complete immutable capture')
        if qualification_snapshot is None:
            qualification_snapshot=_capture_qualification_v2(protocol,output=Path(protocol['config']['artifact_root'])/'qualification.json',operation_references=[])
        if qualification_snapshot['parent_inference'] is None:raise GateError('no completed retained parent inference')
        consensus=_validate_qualification_v2(protocol,qualification_snapshot)
        result=_cached_inference(protocol,reference=qualification_snapshot['parent_inference'])
        return dict(result,replication_links=[c['link'] for c in qualification_snapshot['children']],replication_snapshot=qualification_snapshot,replication=consensus)
    reference=None if qualification_snapshot is None else qualification_snapshot['parent_inference']
    result=_cached_inference(protocol,reference=reference)
    if result is None:raise GateError('no completed retained inference; historical readers do not bootstrap')
    return _join_linked_inference(protocol,result,linked_children=linked_children,qualification_snapshot=qualification_snapshot)


def _join_linked_inference(protocol,result,*,linked_children=None,qualification_snapshot=None):
    if protocol['config']['replication']['is_replication']:return result
    root=Path(protocol['config']['artifact_root'])
    if linked_children is not None and qualification_snapshot is not None:raise ValueError('choose current links or a complete historical qualification snapshot')
    def child_protocol(link_ref):
        path=verify_file(link_ref)
        if path.parent.resolve()!=(root/'replications').resolve():raise IntegrityError('linked child outside parent root')
        link=read_json(path);fields(link,{'schema_version','replication_id','protocol'},'replication link')
        if path.name!=f"link-{link['replication_id']}.json":raise IntegrityError('replication link filename/identity mismatch')
        child=read_json(verify_file(link['protocol']));validate_protocol(child,sealed=True)
        _validate_replication_config(child['config'],protocol['config'])
        if child['config']['replication_id']!=link['replication_id']:raise IntegrityError('linked child identity changed')
        return child
    def optional_receipt(config,name):
        path=Path(config['artifact_root'])/name
        if not path.exists():return None
        ref=read_json(path);raw,_=read_receipt(ref)
        receipt_root=Path(ref['path']).parent.parent;seal=receipt_root/raw['finalization_pointer']
        if not seal.exists() or (receipt_root/(raw['finalization_pointer']+'.overrun')).exists():return None
        read_stage_receipt(ref)
        return ref
    if qualification_snapshot is None:
        links=([file_reference(path) for path in sorted((root/'replications').glob('link-*.json'))]
               if linked_children is None else copy.deepcopy(linked_children))
        if not isinstance(links,list) or len({r['path'] for r in links})!=len(links):raise ValueError('linked-child snapshot requires unique references')
        snapshot=dict(schema_version=1,parent_inference=read_json(root/'inference.json'),parent_oracle=None,parent_error=None,children=[],finalizations=[],attempt_evidence=[])
        def unresolved_oracle(config):
            pointer=Path(config['artifact_root'])/'oracle.json';marker=pointer.with_name('oracle-attempt.json')
            if not marker.exists():return None
            ref=file_reference(marker);verify_producer_attempt(ref,digest(config),'trajectory_oracle_v1',pointer)
            snapshot['attempt_evidence'].append(ref)
            return 'unfinished oracle attempt; unknown work, accounting lower_bound'
        try:snapshot['parent_oracle']=optional_receipt(protocol['config'],'oracle.json')
        except IntegrityError:raise
        except (OSError,ValueError,KeyError,TypeError) as error:raise IntegrityError('invalid parent oracle evidence') from error
        if snapshot['parent_oracle'] is None:snapshot['parent_error']=unresolved_oracle(protocol['config'])
        for link in links:
            item=dict(link=link,inference=None,oracle=None,error=None)
            try:
                child=child_protocol(link)
                item['inference']=optional_receipt(child['config'],'inference.json')
                item['oracle']=optional_receipt(child['config'],'oracle.json')
                if item['oracle'] is None:item['error']=unresolved_oracle(child['config'])
            except IntegrityError:raise
            except (OSError,ValueError,KeyError,TypeError) as error:raise IntegrityError('invalid linked child evidence') from error
            except GateError as error:item.update(inference=None,oracle=None,error=str(error))
            snapshot['children'].append(item)
        refs=[snapshot['parent_inference'],snapshot['parent_oracle']]+[item[k] for item in snapshot['children'] for k in ('inference','oracle')]
        snapshot['finalizations']=finalization_references(refs)
    else:snapshot=copy.deepcopy(qualification_snapshot)
    fields(snapshot,{'schema_version','parent_inference','parent_oracle','parent_error','children','finalizations','attempt_evidence'},'qualification snapshot')
    if snapshot['schema_version']!=1:raise ValueError('unknown qualification snapshot')
    for ref in snapshot['finalizations']+snapshot['attempt_evidence']:verify_file(ref)
    refs=[snapshot['parent_inference'],snapshot['parent_oracle']]+[item[k] for item in snapshot['children'] for k in ('inference','oracle')]
    if snapshot['finalizations']!=finalization_references(refs):raise IntegrityError('historical qualification finalization closure changed')
    def outcome(p,cached,oracle_ref,error=None):
        oracle_passed=False;oracle_reason=error
        if oracle_ref is not None:
            oracle,_=read_stage_receipt(oracle_ref,'trajectory_oracle_v1')
            if oracle['configuration_hash']!=digest(p['config']):raise IntegrityError('linked oracle identity changed')
            for evidence in oracle['evidence']:verify_file(evidence)
            oracle_passed=oracle['passed'] and oracle['resource_passed'];oracle_reason=oracle.get('failure_reason')
        return dict(replication_id=p['config']['replication_id'],eligible=bool(cached and p['claim_eligible'] and cached['passed']),
            primary_positive=bool(cached and cached['inference']['primary_positive']),oracle_passed=oracle_passed,
            oracle_failure_reason=oracle_reason,status=cached['claim_status'] if cached else 'unfinished_or_ineligible')
    parent=outcome(protocol,result,snapshot['parent_oracle'],snapshot['parent_error']);children=[]
    for item in snapshot['children']:
        fields(item,{'link','inference','oracle','error'},'child qualification snapshot')
        if item['error'] is not None and item['inference'] is None:
            verify_file(item['link'])
            children.append(dict(replication_id=None,eligible=False,primary_positive=False,oracle_passed=False,
                status='unfinished_or_ineligible',reason=item['error'],link_path=item['link']['path']));continue
        child=child_protocol(item['link'])
        cached=None if item['inference'] is None else _cached_inference(child,reference=item['inference'])
        children.append(outcome(child,cached,item['oracle'],item['error']))
    return dict(result,replication_links=[item['link'] for item in snapshot['children']],replication_snapshot=snapshot,
                replication=replication_consensus(parent,children))


def retain_results_first_inference(protocol,*,values,details,execution,resource_passed=True):
    """Owned RF5 numerical producer. RF6/7 retain protected controller authority.

    A valid admitted owner is mandatory; public protected execution remains
    closed until its pilot/freeze/qualification graph is released.
    """
    from .trajectory_analysis import infer_endpoints
    config=protocol['config'];root=Path(config['artifact_root']).resolve()
    if config['schema_version']!=2 or protocol['kind']!='trajectory_protocol_v3':raise IntegrityError('new inference requires results-first protocol')
    execution.fresh(config,execution.store)
    if read_json(execution.protocol_path)!=protocol:raise IntegrityError('inference protocol differs from admitted owner')
    if execution.provenance!=protocol['provenance'] or execution.root!=root:raise IntegrityError('inference owner identity differs from protocol')
    inference,arrays=infer_endpoints(values,config,samples_root=root/'bootstrap-samples',
        source_tree_hash=protocol['provenance']['source_tree_hash'],protocol_hash=protocol['seal_hash'],
        boundary=execution.check_boundary)
    differences=[cell['actual_costs']['right_raw']['rewritten']['elapsed_ns']-
                 cell['actual_costs']['gd_raw']['rewritten']['elapsed_ns'] for suite in details for cell in suite['cells']]
    cost=dict(metric='actual rewritten optimizer elapsed_ns including recovery',
        mean_right_minus_gd_ns=sum(differences)/len(differences) if differences else None,
        right_slower=bool(differences and sum(differences)>0),
        interpretation='descriptive measured cost, not a wall-time speedup claim')
    value=dict(schema_version=2,kind='trajectory_inference_v2',protocol_hash=protocol['seal_hash'],config=config,
        provenance=protocol['provenance'],values=values,details=details,inference=inference,cost_tradeoff=cost,evidence=[],
        claim_eligible=False,passed=bool(resource_passed and inference['claim_status'] in ('nonpositive','positive_pending_replication')),
        claim_status=inference['claim_status'],artifact_root=str(root),elapsed_ns=execution.elapsed_ns,
        peak_rss_bytes=0,accounting_status='exact',resource_passed=resource_passed)
    return finalize_stage_receipt(root,'trajectory_inference_v2',value,root/'inference.json',config=config,
                                  arrays=arrays,execution=execution)


PILOT_V2_FIELDS=set('schema_version kind config provenance stage artifact_root elapsed_ns peak_rss_bytes accounting_status evidence planned_suite_ids missing_suite_ids resource_passed claim_eligible passed status controller_elapsed_ns publication_reserve_ns planning_status required_n sd_precision_satisfied checks extensions admitted_prefix measured_suite_bytes measured_suite_elapsed_ns memory_allowance_bytes suite_storage_increments'.split())


def _pilot_check_v2(config,provenance,n,*,extensions,execution):
    from .trajectory_analysis import _pilot_sd_v2,_failed_pilot_sd_v2
    from .trajectory_planning import admitted_pilot_ids,_read_pilot_check,CHECK_KIND
    from .trajectory_execution_scope import _StageExecution
    if type(execution) is not _StageExecution:raise GateError('pilot check requires an actual phase owner')
    execution.fresh(config,execution.store)
    if execution.operation_kind!='phase' or execution.config['stage']!='pilot' or execution.provenance!=provenance:
        raise IntegrityError('pilot check requires its genuine phase owner')
    ids=admitted_pilot_ids(config,extensions)
    if n!=len(ids):raise IntegrityError('pilot check must use the full admitted prefix')
    root=execution.root;pointer=root/f'pilot-check-{n}.json';marker=root/f'pilot-check-{n}-start.json'
    if pointer.exists():
        ref=read_json(pointer);_read_pilot_check(ref,config=config);return ref
    if marker.exists():raise GateError('interrupted pilot SD check has unknown work; no redraw')
    execution.check_boundary('pilot_sd_start')
    _atomic_write(marker,canonical(dict(configuration_hash=digest(config),n=n)),immutable=True)
    snapshot=finalized_suites(config,provenance,suite_ids=list(ids),pilot_extensions=extensions)
    values,details=suite_endpoints(snapshot,config)
    failed=any(s['receipt']['status']!='passed' for s in snapshot['suites'])
    if snapshot['missing_suite_ids'] or failed or any(v is None for v in values['primary']):
        value=_failed_pilot_sd_v2(config,n,reason='completed_suite_resource_failure' if failed else None,resource=failed)
        samples=np.empty(0,dtype=np.float64)
    else:value,samples=_pilot_sd_v2(values['primary'],config,boundary=execution.check_boundary)
    value.update(kind=CHECK_KIND,configuration_hash=digest(config),provenance=provenance,protocol=file_reference(execution.protocol_path),
        previous_extension=extensions[-1] if extensions else None,suite_range=config['statistics']['pilot']['suite_range'],suite_ids=list(ids),
        values=values,details=details,evidence=[r for s in snapshot['suites'] for r in s['evidence']])
    execution.publication();ref=publish_receipt(root,CHECK_KIND,value,{'sd_samples':samples})
    execution.check_boundary('pilot_check_pointer');write_pointer(pointer,ref)
    return ref


def _run_pilot_v2(config,provenance,execution,execute):
    from .trajectory_planning import _pilot_owner,authorize_pilot_extension,admitted_pilot_ids,_read_pilot_check
    extensions=[];checks=[];executed=0
    with _pilot_owner(execution):
        while True:
            ids=admitted_pilot_ids(config,extensions)
            for sid in list(ids)[executed:]:
                receipt=execute(sid)
                if receipt['status']!='passed':break
            ref=_pilot_check_v2(config,provenance,len(ids),extensions=extensions,execution=execution)
            checks.append(ref);check=_read_pilot_check(ref,config=config)
            if not check['expand_for_sd']:break
            from .trajectory_planning import next_pilot_prefix
            following=next_pilot_prefix(len(ids),precision_satisfied=False,suite_range=tuple(config['statistics']['pilot']['suite_range']))
            extensions.append(authorize_pilot_extension(config,ref,execution.root/f'pilot-extension-{following}.json'))
            executed=len(ids)
    snapshot=finalized_suites(config,provenance,suite_ids=list(ids),pilot_extensions=extensions)
    result=_stage_receipt(config,provenance,snapshot)
    result.update(schema_version=2,kind='trajectory_pilot_v2',planning_status=check['planning_status'],required_n=check['required_n'],
        sd_precision_satisfied=check['sd_precision_satisfied'],checks=checks,extensions=extensions,admitted_prefix=len(ids),
        **suite_resource_measurements(snapshot,memory_budget=execution.memory))
    result['passed']=result['resource_passed'] and check['planning_status']=='feasible'
    return result,snapshot


def _validate_pilot_v2_payload(value,*,report_read=None):
    from .trajectory_planning import _admitted_pilot_ids,_read_pilot_check,_read_pilot_extension
    optional={'execution_owner','finalization_pointer'} if 'execution_owner' in value else set()
    fields(value,PILOT_V2_FIELDS|optional,'pilot2')
    config=validate_trajectory_config(value['config'],expected_stage='pilot')
    if (config['schema_version']!=2 or type(value['schema_version']) is not int or value['schema_version']!=2 or value['kind']!='trajectory_pilot_v2' or
        value['stage']!='pilot' or value['artifact_root']!=str(Path(config['artifact_root']).resolve()) or value['claim_eligible'] is not False):
        raise IntegrityError('pilot2 policy/root changed')
    for key in ('passed','resource_passed','sd_precision_satisfied'):
        if type(value[key]) is not bool:raise IntegrityError('pilot2 flags must be boolean')
    for key in ('elapsed_ns','peak_rss_bytes','controller_elapsed_ns','publication_reserve_ns','admitted_prefix','measured_suite_bytes','measured_suite_elapsed_ns','memory_allowance_bytes'):
        if type(value[key]) is not int or value[key]<0:raise IntegrityError('pilot2 observation/count changed')
    if value['publication_reserve_ns']!=0:raise IntegrityError('results-first has no elapsed publication reserve')
    ids=_admitted_pilot_ids(config,value['extensions'],report_read=report_read)
    if value['admitted_prefix']!=len(ids) or value['planned_suite_ids']!=list(ids):raise IntegrityError('pilot2 admitted prefix changed')
    if type(value['checks']) is not list or len(value['checks'])!=len(value['extensions'])+1:raise IntegrityError('pilot2 must retain every complete or failed check')
    count=config['statistics']['pilot']['initial_suites'];previous=None;last=None
    for index,ref in enumerate(value['checks']):
        check=_read_pilot_check(ref,config=config,report_read=report_read)
        if check['used_suites']!=count or check['previous_extension']!=previous or check['provenance']!=value['provenance']:
            raise IntegrityError('pilot2 check chain changed')
        if index<len(value['extensions']):
            extension=_read_pilot_extension(value['extensions'][index],config=config,report_read=report_read)
            if extension['prior_check']!=ref:raise IntegrityError('pilot2 hides the extension-authorizing check')
            count=extension['next_count'];previous=value['extensions'][index]
        last=check
    from .trajectory_evidence import _finalized_suites
    snapshot=_finalized_suites(config,value['provenance'],list(ids))
    # Use the check's immutable protocol/provision, never the live resource head.
    protocol=(_validate_protocol(read_json(verify_file(last['protocol']))) if report_read is None else report_read.protocol(last['protocol']))
    from .resource_provision import _read_resource_provision
    provision=_read_resource_provision(protocol['resource_provision'],config=config,report_read=report_read)
    measured=suite_resource_measurements(snapshot,memory_budget=provision['memory']['allowance_bytes'])
    expected=_stage_receipt(config,value['provenance'],snapshot)
    for key in ('evidence','missing_suite_ids','resource_passed','accounting_status','status'):
        if value[key]!=expected[key]:raise IntegrityError('pilot2 completed suite summary changed')
    for key,number in measured.items():
        if value[key]!=number:raise IntegrityError('pilot2 measured physical forecast changed')
    for key in ('planning_status','required_n','sd_precision_satisfied'):
        if value[key]!=last[key]:raise IntegrityError('pilot2 final SD planning decision changed')
    if value['passed']!=bool(expected['resource_passed'] and last['planning_status']=='feasible'):
        raise IntegrityError('pilot2 physical pass cannot replace precision pass')
    return value


def _verify_pilot_plan_v2(ref,config,provenance,*,require_feasible=True,report_read=None):
    planning=(read_stage_receipt(ref,'trajectory_pilot_v2')[0] if report_read is None else report_read.stage_payload(ref,kind='trajectory_pilot_v2'))
    pilot=planning['config'];_verify_stage_source(planning,provenance)
    for key in ('run_id','population','execution_scope','stratum_ids','method_configs','numerics','seed_maps','horizon','rewrites','selection_binding'):
        if pilot[key]!=config[key]:raise IntegrityError('pilot settings/population/selection differ from protected plan')
    if not config['replication']['is_replication'] and pilot['replication_id']!=config['replication_id']:
        raise IntegrityError('pilot belongs to another replication identity')
    if require_feasible and (planning['planning_status']!='feasible' or not planning['resource_passed'] or planning['required_n']!=config['statistics']['fixed_n']):
        raise GateError('pilot precision/fixed N unresolved')
    return planning


def _validate_frozen_plan_v2(config,planning,provision):
    """Pure already-validated SD/forecast join; no authority or live promotion."""
    config=validate_trajectory_config(config,expected_stage='confirmatory');n=config['statistics']['fixed_n']
    if (config['schema_version']!=2 or type(planning['required_n']) is not int or n!=planning['required_n'] or
        planning['planning_status']!='feasible' or planning['sd_precision_satisfied'] is not True or planning['resource_passed'] is not True):
        raise GateError('fixed N must equal the complete feasible SD-only plan')
    if config['execution_scope']=='fixture' and n!=2:raise IntegrityError('fixture protected N remains two')
    estimates=_validate_protected_forecast(config,provision)
    required=math_ceil(1.5*n*planning['measured_suite_bytes'])
    if any(type(b) is not int or b<=0 for b in estimates.values()) or min(estimates['confirmation'],estimates['equal_n_replication'])<required:
        raise GateError('protected and equal-N replication storage forecast is insufficient')
    if min(provision['memory']['allowance_bytes'],planning['memory_allowance_bytes'])<=0:raise GateError('protected memory allowance unavailable')


QUALIFICATION_V2_FIELDS=set('schema_version kind parent_protocol parent_inference parent_oracle parent_oracle_operation parent_error link_set children finalizations attempt_evidence'.split())
LINK_SET_FIELDS={'schema_version','kind','parent_protocol','links','policy'}


def _qualification_protocol(ref,*,report_read=None):
    return (_validate_protocol(read_json(verify_file(ref)),sealed=True) if report_read is None else report_read.protocol(ref,sealed=True))


def _qualification_link(ref,parent,*,report_read=None):
    path=verify_file(ref) if report_read is None else report_read.location(ref['path'])
    link=read_json(path) if report_read is None else report_read.json(ref,retain=True)
    fields(link,{'schema_version','replication_id','protocol'},'replication link')
    rid=link['replication_id']
    if (type(link['schema_version']) is not int or link['schema_version']!=1 or type(rid) is not int or not 0<=rid<2**32 or
        path.parent!=Path(parent['config']['artifact_root']).resolve()/'replications' or path.name!=f'link-{rid}.json'):
        raise IntegrityError('replication link namespace/identity changed')
    child=_qualification_protocol(link['protocol'],report_read=report_read)
    _validate_replication_config(child['config'],parent['config'])
    parent_ref=file_reference(parent['config']['protocol_path']) if report_read is None else report_read.pin(parent['config']['protocol_path'])
    if child['config']['replication_id']!=rid or child['parent']!=parent_ref or child['kind']!=parent['kind']:
        raise IntegrityError('linked child protocol parent/identity changed')
    _verify_stage_source(child,parent['provenance'])
    return child


def _read_replication_links_v1(ref,*,parent,report_read=None):
    from .trajectory_evidence import _decode_receipt
    value,arrays=_decode_receipt(ref,'trajectory_replication_links_v1',report_read=report_read)
    if parent['kind']!='trajectory_protocol_v3':raise IntegrityError('new link set requires a results-first parent')
    fields(value,LINK_SET_FIELDS,'replication link set')
    if (arrays or type(value['schema_version']) is not int or value['schema_version']!=1 or value['kind']!='trajectory_replication_links_v1' or
        value['policy']!='all_registered_parent_links_at_capture_v1' or type(value['links']) is not list):
        raise IntegrityError('unknown immutable replication link set')
    if _qualification_protocol(value['parent_protocol'],report_read=report_read)!=parent:
        raise IntegrityError('link set belongs to another parent protocol')
    if Path(ref['path']).parent.parent!=Path(parent['config']['artifact_root']).resolve():raise IntegrityError('link set outside parent root')
    children=[_qualification_link(link,parent,report_read=report_read) for link in value['links']]
    ids=[p['config']['replication_id'] for p in children]
    if ids!=sorted(set(ids)):raise IntegrityError('replication link set must be unique in numeric identity order')
    return value,children


def _qualification_science(protocol,inference_ref,oracle_ref,operation_ref,*,report_read=None):
    """Exact RF6 dispatch. RF7 adds inference3/owned operation3 explicitly here."""
    cached=None;oracle=None;operation=None
    if inference_ref is not None:
        fields(inference_ref,{'path','sha256','kind'},'qualification inference')
        if inference_ref['kind']!='trajectory_inference_v2':raise IntegrityError('unsupported qualification inference kind')
        if report_read is not None:report_read.stage_payload(inference_ref,kind='trajectory_inference_v2')
        cached=_cached_inference(protocol,reference=inference_ref)
        if cached['config']!=protocol['config'] or cached['provenance']!=protocol['provenance']:
            raise IntegrityError('qualification inference N/rates/source/identity mismatch')
    if oracle_ref is not None:
        oracle=(read_stage_receipt(oracle_ref,'trajectory_oracle_v1')[0] if report_read is None else report_read.stage_payload(oracle_ref,kind='trajectory_oracle_v1'))
        if oracle['configuration_hash']!=digest(protocol['config']) or oracle['provenance']!=protocol['provenance']:
            raise IntegrityError('qualification oracle source/config mismatch')
    if operation_ref is not None:
        from .trajectory_oracle_operations import read_oracle_operation
        if operation_ref.get('kind')!='trajectory_oracle_operation_v2':raise IntegrityError('unsupported qualification oracle operation kind')
        operation=read_oracle_operation(operation_ref,report_read=report_read)
        if operation['oracle']!=oracle_ref or operation['config']!=protocol['config'] or _qualification_protocol(operation['protocol'],report_read=report_read)!=protocol:
            raise IntegrityError('qualification operation differs from exact science/protocol')
    fresh=bool(operation and operation['mode']=='fresh_independent_audit')
    result=dict(replication_id=protocol['config']['replication_id'],eligible=bool(cached and protocol['claim_eligible'] and cached['passed']),
        primary_positive=bool(cached and cached['inference']['primary_positive']),oracle_passed=bool(oracle and oracle['passed'] and oracle['resource_passed'] and fresh),
        status=cached['claim_status'] if cached else 'unfinished_or_ineligible')
    error=('inference_not_retained' if cached is None else 'oracle_not_retained' if oracle is None else
           'oracle_operation_not_retained' if operation is None else 'oracle_not_independently_executed' if not fresh else None)
    return result,error


def _capture_qualification_v2(protocol,*,output,operation_references):
    validate_protocol(protocol,sealed=True)
    if protocol['kind']!='trajectory_protocol_v3' or protocol['config']['replication']['is_replication']:
        raise ValueError('qualification2 requires an original results-first protected parent')
    if type(operation_references) is not list:raise ValueError('qualification operations must be explicit references')
    root=Path(protocol['config']['artifact_root']).resolve();parent_ref=file_reference(protocol['config']['protocol_path'])
    links=[]
    for path in (root/'replications').glob('link-*.json'):
        if path.is_symlink():raise IntegrityError('replication link cannot be a symlink')
        ref=file_reference(path);child=_qualification_link(ref,protocol)
        links.append((child['config']['replication_id'],ref,child))
    links.sort(key=lambda entry:entry[0])
    if len({entry[0] for entry in links})!=len(links):raise IntegrityError('duplicate replication identity')
    link_value=dict(schema_version=1,kind='trajectory_replication_links_v1',parent_protocol=parent_ref,
        links=[entry[1] for entry in links],policy='all_registered_parent_links_at_capture_v1')
    link_ref=publish_receipt(root,'trajectory_replication_links_v1',link_value)
    snapshot=dict(schema_version=2,kind='trajectory_qualification_snapshot_v2',parent_protocol=parent_ref,
        parent_inference=None,parent_oracle=None,parent_oracle_operation=None,parent_error=None,link_set=link_ref,
        children=[],finalizations=[],attempt_evidence=[])
    operations=[]
    from .trajectory_oracle_operations import read_oracle_operation
    for ref in operation_references:
        if ref in [r for r,_ in operations]:raise IntegrityError('duplicate qualification operation')
        operations.append((ref,read_oracle_operation(ref)))
    consumed=[];scientific=[]
    def capture(p):
        config=p['config'];directory=Path(config['artifact_root'])
        def pointer(name):
            path=directory/name
            if path.is_symlink():raise IntegrityError('qualification science pointer cannot be a symlink')
            return read_json(path) if path.exists() else None
        inference=pointer('inference.json');oracle=pointer('oracle.json')
        matching=[ref for ref,value in operations if value['config']==config]
        if len(matching)>1:raise IntegrityError('ambiguous qualification oracle operations')
        operation=matching[0] if matching else None
        if operation is not None:consumed.append(operation)
        _,error=_qualification_science(p,inference,oracle,operation)
        marker=directory/'oracle-attempt.json'
        if marker.exists():
            attempt=file_reference(marker);verify_producer_attempt(attempt,digest(config),'trajectory_oracle_v1',directory/'oracle.json')
            snapshot['attempt_evidence'].append(attempt)
        scientific.extend([inference,oracle])
        return dict(inference=inference,oracle=oracle,oracle_operation=operation,error=error)
    parent=capture(protocol)
    for key,val in parent.items():snapshot['parent_'+key]=val
    for _,link,child in links:snapshot['children'].append(dict(link=link,**capture(child)))
    if len(consumed)!=len(operations):raise IntegrityError('qualification operation has no declared parent/child')
    snapshot['finalizations']=finalization_references(scientific)
    _validate_qualification_v2(protocol,snapshot)
    if Path(output).resolve().parent!=root:raise ValueError('qualification output must belong to the parent root')
    ref=publish_receipt(root,'trajectory_qualification_snapshot_v2',snapshot);write_pointer(output,ref)
    return snapshot


def _validate_qualification_v2(protocol,snapshot,*,report_read=None):
    _validate_protocol(protocol,sealed=True,report_read=report_read)
    if protocol['kind']!='trajectory_protocol_v3' or protocol['config']['replication']['is_replication']:
        raise IntegrityError('qualification2 requires an original results-first parent')
    fields(snapshot,QUALIFICATION_V2_FIELDS,'qualification2')
    if type(snapshot['schema_version']) is not int or snapshot['schema_version']!=2 or snapshot['kind']!='trajectory_qualification_snapshot_v2':
        raise IntegrityError('qualification kind/version changed')
    if _qualification_protocol(snapshot['parent_protocol'],report_read=report_read)!=protocol:
        raise IntegrityError('qualification parent protocol changed')
    link_set,children=_read_replication_links_v1(snapshot['link_set'],parent=protocol,report_read=report_read)
    if type(snapshot['children']) is not list:raise IntegrityError('qualification requires every linked child')
    for row in snapshot['children']:fields(row,{'link','inference','oracle','oracle_operation','error'},'child qualification2')
    if [r['link'] for r in snapshot['children']]!=link_set['links']:
        raise IntegrityError('qualification omitted, duplicated or reordered frozen children')
    outcomes=[];refs=[]
    rows=[dict(inference=snapshot['parent_inference'],oracle=snapshot['parent_oracle'],oracle_operation=snapshot['parent_oracle_operation'],error=snapshot['parent_error'])]+snapshot['children']
    for p,row in zip([protocol]+children,rows):
        outcome,error=_qualification_science(p,row['inference'],row['oracle'],row['oracle_operation'],report_read=report_read)
        if row['error']!=error:raise IntegrityError('qualification error is not derived from retained evidence')
        outcomes.append(outcome);refs.extend([row['inference'],row['oracle']])
    from .trajectory_evidence import _finalization_references,_verify_producer_attempt
    if snapshot['finalizations']!=_finalization_references(refs,report_read=report_read):raise IntegrityError('qualification finalization closure changed')
    if type(snapshot['attempt_evidence']) is not list or len({r['path'] for r in snapshot['attempt_evidence']})!=len(snapshot['attempt_evidence']):
        raise IntegrityError('qualification attempts must be unique')
    for ref in snapshot['attempt_evidence']:
        matched=[p for p in [protocol]+children if Path(ref['path'])==Path(p['config']['artifact_root'])/'oracle-attempt.json']
        if len(matched)!=1:raise IntegrityError('qualification attempt has no exact parent/child')
        config=matched[0]['config'];_verify_producer_attempt(ref,digest(config),'trajectory_oracle_v1',Path(config['artifact_root'])/'oracle.json',report_read=report_read)
    for ref in snapshot['finalizations']:
        verify_file(ref) if report_read is None else report_read.bytes(ref)
    return replication_consensus(outcomes[0],outcomes[1:])


def _new_planning_references(prior_stages,pilot):
    if type(prior_stages) is not list:raise ValueError('prior stages require ordered references')
    for ref in prior_stages:
        fields(ref,{'path','sha256','kind'},'new prior stage reference')
        if ref['kind'] not in ('trajectory_selection_v2','trajectory_pilot_v2','trajectory_stage_v1','trajectory_calibration_v1','trajectory_eta_controls_v1'):
            raise ValueError('unsupported results-first predecessor stage')
    if pilot is not None:
        fields(pilot,{'path','sha256','kind'},'results-first pilot reference')
        if pilot['kind']!='trajectory_pilot_v2':raise ValueError('results-first requires exact pilot2')


def _validate_protected_forecast(config,provision):
    plan=provision['planned_bytes'];n=config['statistics']['fixed_n']
    if plan['stage']!='protected' or type(plan['fixed_n']) is not int or plan['fixed_n']!=n or plan['unknown']:
        raise IntegrityError('fixed N requires a complete protected physical forecast')
    estimates={r['purpose']:r['bytes'] for r in plan['estimates']}
    if (set(estimates)!={'confirmation','equal_n_replication','inference','publication'} or len(estimates)!=len(plan['estimates']) or
        any(type(b) is not int or b<=0 for b in estimates.values())):
        raise IntegrityError('protected provision must estimate both batches and retained inference/publication')
    return estimates
