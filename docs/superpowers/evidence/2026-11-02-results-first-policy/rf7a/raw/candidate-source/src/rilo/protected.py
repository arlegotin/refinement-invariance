"""Frozen fixed-N execution and linked replication, using the suite executor."""
import copy
from pathlib import Path

from . import runner as r
from .analysis import (validate_frozen_run, summarize_pairs, analyze_suites,
                       expected_row_keys, freeze_protocol, _validate_protocol_contract)
from .artifacts import SuiteStore, IntegrityError, load_checkpoint, save_checkpoint, allocate_ids, _atomic_write
from .configuration import validate_config, fields
from .provenance import build_provenance, write_evidence, digest, canonical, file_hash


def retained_confirmation(store,protocol,paired):
    path=store.root/'confirmation.json'
    state,arrays=load_checkpoint(path,store.provenance)
    try:
        inference=state['confirmation']['inference']
        fields(inference,{'primary_interval','bootstrap_interval'},'retained confirmation inference')
        eligible=(protocol['primary']['distinct_candidate'] and protocol['planning_status']=='feasible'
                  and paired['complete_pairs']==paired['planned_suites'])
        if eligible:
            if not isinstance(inference['primary_interval'],dict) or not isinstance(inference['bootstrap_interval'],dict):raise ValueError('missing complete inference')
            if inference['primary_interval']['n']!=protocol['planned_n']:raise ValueError('retained inference N differs from freeze')
        elif inference!={'primary_interval':None,'bootstrap_interval':None}:raise ValueError('unqualified inference for unresolved primary/planning branch')
    except (ValueError,TypeError,KeyError) as error:raise IntegrityError(f'invalid retained confirmation inference: {error}') from error
    expected=dict(schema_version=1,freeze_hash=protocol['freeze_hash'],config_hash=digest(protocol['config']),
                  paired_summary=paired,paired_summary_hash=digest(paired),
                  independent_oracle_sha256=file_hash(store.root/'independent-oracle.json') if 'replication' in protocol else None,
                  inference=inference)
    if arrays or state!=dict(schema_version=1,provenance=store.provenance,confirmation=expected):
        raise IntegrityError('confirmation artifact differs from frozen config or completed observations')
    return expected


def confirmation_artifact(store,protocol,paired):
    retained_confirmation(store,protocol,paired)
    return store.root/'confirmation.json'


def run_confirmation(config,protocol):
    config=validate_config(config,expected_phase='confirmatory')
    from .execution_policy import require_execution_supported
    require_execution_supported(config)
    started=r.perf_counter_ns();provenance,evidence=build_provenance(config)
    # Validate source, config, upstream primary/cost/admission bytes before any RNG.
    validate_frozen_run(config,protocol,provenance);r._registry_admits(config)
    if not evidence['discovery']['capabilities']['passed']:raise r.GateError('required CPU float64 capability checks failed')
    root=Path(config['artifact_root']);primary=protocol['primary']
    with SuiteStore(root,provenance) as store:
        evidence_path=write_evidence(root,evidence);r._storage_admits(config,root)
        historical=r._retained_case_time(config,store)
        retained=(root/'calibration.json').exists()
        calibration=r._calibration(config,store,evidence['discovery'])
        if retained:historical+=calibration['elapsed_ns']
        path=root/'confirmation.json';cost=None
        if path.exists():
            paired=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
            confirmation_artifact(store,protocol,paired)
            cost=r._stage_cost(store,path,'confirmation',r.CONFIRMATION_COST_BOUNDARY);historical+=cost['elapsed_ns']
        else:
            if (root/'confirmation-cost.json').exists():raise IntegrityError('confirmation cost lacks primary artifact')
            oracle_ns=0
            if 'replication' in protocol:
                retained_oracle=(root/'independent-oracle.json').exists()
                if not retained_oracle:
                    from .robustness import replication_oracle
                    oracle=replication_oracle(config)
                    save_checkpoint(root/'independent-oracle.json',dict(schema_version=1,provenance=provenance,independent_oracle=oracle),{})
                oracle=completed_oracle(store,config)
                oracle_ns=oracle['elapsed_ns']
                if retained_oracle:historical+=oracle_ns
            # Exact prospective N: no interim inference, significance or mean-sign stopping.
            for suite in config['suite_ids']:
                r._execute_suite(config,suite,store,evidence['discovery'],(started,historical))
            segment=r.perf_counter_ns()
            paired=summarize_pairs(store,config,primary['candidate_id'],primary['comparator_id'])
            # Compute both intervals before the final admitted publication boundary.
            # Interpretation stays unresolved until the completed receipt exists.
            provisional=analyze_suites(store,protocol,'confirmatory')
            payload=dict(schema_version=1,freeze_hash=protocol['freeze_hash'],config_hash=digest(config),
                         paired_summary=paired,paired_summary_hash=digest(paired),
                         independent_oracle_sha256=file_hash(root/'independent-oracle.json') if 'replication' in protocol else None,
                         inference={name:provisional[name] for name in ('primary_interval','bootstrap_interval')})
            save_checkpoint(path,dict(schema_version=1,provenance=provenance,confirmation=payload),{})
            admission=r._memory_admission(config,evidence['discovery']);peak=r._whole_peak()
            cost=dict(schema_version=1,elapsed_ns=oracle_ns+r.perf_counter_ns()-segment,boundary=r.CONFIRMATION_COST_BOUNDARY,
                whole_run_peak_rss_bytes=peak,memory_admission=admission,memory_budget_satisfied=peak<=admission['allowance_bytes'],
                confirmation_artifact_hash=file_hash(path))
            save_checkpoint(root/'confirmation-cost.json',dict(schema_version=1,provenance=provenance,confirmation_cost=cost),{})
        prior=r._resource_failure(store)
        admission_reused=(root/'confirmation-admission.json').exists()
        gate,invocation_ns,accounted,within=r._complete_admission(config,store,calibration,evidence['discovery'],cost,prior,started,historical)
        admission=r._publish_completed_admission(config,store,'confirmation',path,gate,accounted,within,calibration['elapsed_ns'])
        analysis=analyze_suites(store,protocol,'confirmatory')
        resolved=analysis['claim_status'] in ('robust_superiority','no_superiority','degenerate','inference_sensitive','no_distinct_candidate')
        return dict(schema_version=1,phase='confirmatory',passed=gate['status']=='passed' and paired['failure_rows']==0 and resolved,
            protected_data_consumed=config['execution_scope']=='production',execution_scope=config['execution_scope'],
            completed_suites=paired['completed_suites'],planned_suites=protocol['planned_n'],analysis=analysis,
            provenance=provenance,provenance_evidence=evidence_path,confirmation_artifact=str(path),confirmation_artifact_hash=file_hash(path),
            completed_admission=admission,completed_admission_artifact=str(root/'confirmation-admission.json'),
            completed_admission_hash=file_hash(root/'confirmation-admission.json'),resource_gate=gate,
            completed_admission_reused=admission_reused,resource_gate_scope='archived_completed_experiment_admission',
            invocation_cost_scope='current invocation observation; excluded from archived experiment accounting on completed-admission reuse',
            accounted_experiment_ns=accounted,total_invocation_ns=invocation_ns,runtime_budget_satisfied=within,
            admission_boundary=r.ADMISSION_BOUNDARY,
            inference_boundary='both intervals computed and persisted before completed final admission; subsequent reads reuse admitted inference')


def confirm_replication(protocol,*,registry):
    parent_config=_validate_protocol_contract(protocol)
    from .execution_policy import require_execution_supported
    require_execution_supported(parent_config)
    actual,_=build_provenance(parent_config)
    validate_frozen_run(parent_config,protocol,actual)
    if Path(registry).resolve()!=Path(parent_config['registry_path']).resolve():raise ValueError('replication must use parent allocated-ID registry')
    r._registry_admits(parent_config)
    run_id,replication_id=allocate_ids(Path(registry),new_run=False,run_id=parent_config['run_id'])
    root=Path(parent_config['artifact_root']).parent/f'replication-{run_id}-{replication_id}'
    root.mkdir(parents=True,exist_ok=False)
    parent_path=root/'parent-protocol.json';_atomic_write(parent_path,canonical(protocol),immutable=True)
    child=copy.deepcopy(protocol);child.update(state='draft',freeze_hash=None)
    child['config'].update(replication_id=replication_id,artifact_root=str(root))
    child['bootstrap']['rng_spec']['replication_id']=replication_id
    child['provenance'],evidence=build_provenance(child['config']);child['source_revision']=evidence['git_revision']
    child['expected_row_keys']=expected_row_keys(child['config'])
    child['replication']=dict(parent_artifact=str(parent_path),parent_sha256=file_hash(parent_path),parent_freeze_hash=protocol['freeze_hash'])
    path=root/'protocol.json';child=freeze_protocol(child,path)
    _atomic_write(root/'config.json',canonical(child['config']),immutable=True)
    result=run_confirmation(child['config'],child)
    # Algebra uses the actual frozen blend definitions, under the suite owner lock.
    with SuiteStore(root,child['provenance']) as store:oracle=completed_oracle(store,child['config'])
    if not oracle['passed']:
        result['analysis'].update(claim_status='independent_oracle_failed',robust_superiority=False)
        result['passed']=False
    result.update(protocol_artifact=str(path),protocol_sha256=file_hash(path),independent_oracle=oracle,
                  independent_oracle_artifact=str(root/'independent-oracle.json'))
    return result


def completed_oracle(store,config):
    state,arrays=load_checkpoint(store.root/'independent-oracle.json',store.provenance)
    if arrays or set(state)!={'schema_version','provenance','independent_oracle'}:raise IntegrityError('invalid independent oracle checkpoint')
    oracle=state['independent_oracle']
    if (oracle['config_hash']!=digest(config) or oracle['methods']!=config['method_configs'] or
        type(oracle['elapsed_ns']) is not int or oracle['elapsed_ns']<0 or type(oracle['passed']) is not bool or
        not oracle['rows'] or oracle['passed']!=all(row['status']=='ok' and row['oracle_passed'] for row in oracle['rows'])):
        raise IntegrityError('independent oracle configuration/outcome binding changed')
    return oracle
