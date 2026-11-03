"""Narrow administrative authorization for one descriptive corrected execution.

Historical actual decisions never enter the prospective v1 admission parser.
The old unknown work is not a deductible remainder of the original time cap.
"""
import hashlib
import json
from pathlib import Path

from .artifacts import IntegrityError, _atomic_write
from .configuration import fields,read_json
from .provenance import digest,build_provenance,write_evidence
from .trajectory_config import validate_trajectory_config
from .trajectory_evidence import (file_reference,verify_file,read_receipt,publish_receipt,
                                  verify_admission_snapshot)

KIND='trajectory_execution_recovery_v1'
RUNTIME_NS=7200000000000
STORAGE_BYTES=8589934592
AMENDMENT_FIELDS={'schema_version','kind','decision_id','prior_decision_id','prior_record_sha256',
    'prior_link_encoding','previous_attempt_executed','corrected_execution_started','corrected_attempts',
    'additional_runtime_ns','shared_storage_budget_bytes','descriptive_only','original_admission',
    'previous_report_input','previous_report_audit','repaired_source_tree_hash','repaired_source_manifest'}
FIELDS={'schema_version','kind','original_admission','previous_report_input','actual_decision_records',
    'allocation','amendment','run_id','replication_id','previous_run_id','previous_replication_id',
    'provenance','provenance_evidence','corrected_root','stage_roots','prior_storage_roots','storage_inventory',
    'prior_retained_artifact_bytes','additional_runtime_ns','shared_storage_budget_bytes',
    'aggregate_original_ceiling_certified','claim_eligible','allocation_binding','standalone_storage_files'}


def check_recovery_purpose(config,purpose):
    if (config['stage'] not in ('development','frontier') or config['replication']['is_replication']
            or config['replication_id']!=0 or purpose not in ('calibration','selection','study')):
        raise IntegrityError('recovery permits descriptive development/frontier only; no pilot/protected/replication')
    if purpose=='calibration' and not config['resources']['profiling']['enabled']:
        raise IntegrityError('recovery calibration requires dedicated profiling config')


def _amendment(ref,original,previous,actual,*,report_read=None):
    value=(read_json(verify_file(ref)) if report_read is None else report_read.json(ref,retain=True));fields(value,AMENDMENT_FIELDS,'recovery amendment')
    fixed=dict(schema_version=1,kind='trajectory_execution_recovery_amendment_v1',decision_id='TRAJ-007',
        prior_decision_id='TRAJ-006',prior_record_sha256=digest(actual[-1]),prior_link_encoding='canonical',
        previous_attempt_executed=True,corrected_execution_started=False,corrected_attempts=1,
        additional_runtime_ns=RUNTIME_NS,shared_storage_budget_bytes=STORAGE_BYTES,descriptive_only=True,
        original_admission=original,previous_report_input=previous)
    if any(type(value[k]) is not type(v) or value[k]!=v for k,v in fixed.items()):
        raise IntegrityError('recovery amendment must prospectively authorize exactly one bounded descriptive attempt')
    audit=(read_json(verify_file(value['previous_report_audit'])) if report_read is None else report_read.json(value['previous_report_audit'],retain=True))
    fields(audit,{'schema_version','passed','references','historical_evidence_only','resampling_repeated',
        'operation_receipt','report_input','report_manifest'},'bound prior report audit')
    operation=audit['operation_receipt']
    if (audit['schema_version']!=1 or operation.get('kind')!='trajectory_audit_operation_v1' or
            operation.get('within_allowance') is not True or operation.get('allowance_seconds')!=600 or
            type(operation.get('elapsed_ns')) is not int or not 0<=operation['elapsed_ns']<=600*10**9):
        raise IntegrityError('old report audit did not finish within its fixed allowance')
    if (audit.get('passed') is not True or audit.get('historical_evidence_only') is not True or
            audit.get('report_input')!=previous or audit.get('resampling_repeated') is not False):
        raise IntegrityError('recovery requires a passed audit bound to the exact old report input')
    manifest=(read_json(verify_file(audit['report_manifest'])) if report_read is None else report_read.json(audit['report_manifest'],retain=True))
    if manifest.get('kind')!='trajectory_report_manifest_v1' or previous not in manifest['references']:
        raise IntegrityError('old audit report manifest does not bind old input')
    if digest((read_json(verify_file(value['repaired_source_manifest'])) if report_read is None else report_read.json(value['repaired_source_manifest'],retain=True)))!=value['repaired_source_tree_hash']:
        raise IntegrityError('amendment repaired source manifest changed')
    return value


def _actual_records(records):
    if not isinstance(records,list) or len(records)!=2:raise IntegrityError('require exact actual TRAJ-005/006 records')
    values=[]
    for i,raw in enumerate(records):
        if not isinstance(raw,str) or raw.endswith(('\r','\n')):raise IntegrityError('supply exact actual record bytes without newline')
        value=json.loads(raw)
        if value.get('decision_id')!=f'TRAJ-{i+5:03d}' or value.get('schema_version')!=1:
            raise IntegrityError('actual decision order/identity changed')
        values.append(value)
    if (values[0].get('primary_eligible') is not False or
            values[1].get('accounting_status')!='lower_bound_unknown_unfinished_work' or
            any(v.get('protected_results_inspected') is not False for v in values) or
            any(v.get('run_id')!=values[0].get('run_id') or v.get('replication_id')!=values[0].get('replication_id') for v in values)):
        raise IntegrityError('actual history cannot be relabeled prospective, exact or claim eligible')
    return values


def _roots(paths):
    roots=[Path(p).resolve() for p in paths]
    if len(set(roots))!=len(roots) or any(a!=b and a.is_relative_to(b) for a in roots for b in roots):
        raise IntegrityError('storage inventory roots overlap')
    return roots


def prepare_execution_recovery(config, *, original_admission, previous_report_input,
        actual_decision_records, allocation, prior_storage_roots, amendment):
    config=validate_trajectory_config(config)
    from .execution_policy import require_trajectory_producer
    require_trajectory_producer(config)
    check_recovery_purpose(config,'calibration')
    if Path(config['artifact_root']).name!='calibration':raise IntegrityError('initial recovery config must use calibration child root')
    verify_admission_snapshot(original_admission)
    original,_=read_receipt(original_admission,'trajectory_admission_v1')
    if [v['decision_id'] for v in original['decisions']]!=['TRAJ-001','TRAJ-002','TRAJ-003','TRAJ-004']:
        raise IntegrityError('recovery links original prospective admission 001 through 004 only')
    from .trajectory_report_inputs import load_trajectory_report_inputs
    previous=verify_file(previous_report_input)
    index,_,old_roots=load_trajectory_report_inputs([previous.parent])
    if previous.name!='report-input.json':raise IntegrityError('old input must be the frozen complete report index')
    actual=_actual_records(actual_decision_records)
    change=_amendment(amendment,original_admission,previous_report_input,actual)
    allocated,_=read_receipt(allocation,'trajectory_allocation_v1')
    if (allocated['run_id']!=config['run_id'] or allocated['replication_id']!=0 or
            config['run_id']==actual[0]['run_id'] or allocated['allocated_replication_ids']!=[0]):
        raise IntegrityError('recovery requires fresh allocated run / replication zero')
    old_protocols=[read_json(verify_file(r)) for entry in index['stages'].values() for r in entry['protocols']]
    if not old_protocols or any(p['config']['run_id']!=actual[0]['run_id'] for p in old_protocols):
        raise IntegrityError('old report does not bind the actual stopped run')
    if index['stages']['development']['status']!='incomplete' or not index['stages']['development']['attempts']:
        raise IntegrityError('recovery requires frozen genuine unfinished development evidence')
    prov,evidence=build_provenance(config)
    if prov['source_tree_hash']!=change['repaired_source_tree_hash'] or any(p['provenance']['source_tree_hash']==prov['source_tree_hash'] for p in old_protocols):
        raise IntegrityError('recovery requires the freshly reviewed repaired source')
    supplied=_roots(prior_storage_roots)
    if any(not p.is_dir() and not p.is_file() for p in supplied):raise IntegrityError('stopped storage path missing')
    roots=[p for p in supplied if p.is_dir()]
    if not all(any(Path(root).is_relative_to(r) for r in roots) for root in old_roots):
        raise IntegrityError('shared storage inventory omitted a stopped scientific root')
    audit=read_json(verify_file(change['previous_report_audit']))
    manifest_path=verify_file(audit['report_manifest']);manifest=read_json(manifest_path)
    named={p for p in supplied if p.is_file()}
    # Exact historical/admin files outside scientific roots never freeze their
    # broad parents (which may later contain the corrected run's files).
    for ref in index['references']+[previous_report_input,change['previous_report_audit'],original_admission,
            amendment,change['repaired_source_manifest'],allocation,audit['report_manifest']]:
        named.add(Path(ref['path']).resolve())
    for relative,sha in manifest['outputs'].items():
        path=Path(relative)
        if path.is_absolute() or '..' in path.parts:raise IntegrityError('unsafe prior report output path')
        named.add(verify_file(dict(path=str(manifest_path.parent/path),sha256=sha)))
    operation=manifest_path.parent/'report-operation.json'
    if operation.is_file():named.add(operation)
    corrected=Path(config['artifact_root']).resolve().parent
    if any(corrected.is_relative_to(r) or r.is_relative_to(corrected) for r in supplied):
        raise IntegrityError('corrected and stopped storage paths must be disjoint')
    for name in ('calibration','eta-controls','selection','development','frontier'):
        if any(p.is_file() for p in (corrected/name).rglob('*')):
            raise IntegrityError('corrected execution must not have started before recovery authorization')
    # The prospective amendment can bind one corrected allocation/root only.
    # This administrative marker contains no scientific success assertion.
    from .artifacts import _locked
    binding_path=Path(amendment['path']).with_name(Path(amendment['path']).stem+'-execution-binding.json')
    binding=dict(schema_version=1,amendment=amendment,allocation=allocation,run_id=config['run_id'],
                 replication_id=0,corrected_root=str(corrected),source_tree_hash=prov['source_tree_hash'])
    from .provenance import canonical
    with _locked(binding_path.with_suffix('.lock')):
        if binding_path.exists() and read_json(binding_path)!=binding:
            raise IntegrityError('amendment is already bound to one corrected attempt')
        _atomic_write(binding_path,canonical(binding),immutable=True)
    named.add(binding_path.resolve())
    named.add(binding_path.with_suffix('.lock').resolve())
    standalone=sorted(p for p in named if not p.is_relative_to(corrected) and not any(p.is_relative_to(r) for r in roots))
    inventory=[dict(origin_path=str(path),observed_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
               for path in _inventory_files(roots,standalone)]
    total=sum(v['bytes'] for v in inventory)
    if total+65536>=STORAGE_BYTES:raise IntegrityError('stopped retained storage exhausts shared allowance')
    root=corrected/'recovery-authorization';root.mkdir(parents=True,exist_ok=True)
    record_refs=[]
    for raw in actual_decision_records:
        path=root/(hashlib.sha256(raw.encode()).hexdigest()+'.json');_atomic_write(path,raw.encode(),immutable=True)
        record_refs.append(file_reference(path))
    value=dict(schema_version=1,kind=KIND,original_admission=original_admission,previous_report_input=previous_report_input,
        actual_decision_records=record_refs,allocation=allocation,amendment=amendment,
        run_id=config['run_id'],replication_id=0,previous_run_id=actual[0]['run_id'],previous_replication_id=actual[0]['replication_id'],
        provenance=prov,provenance_evidence=file_reference(write_evidence(root,evidence)),corrected_root=str(corrected),
        stage_roots={name:str(corrected/name) for name in ('calibration','eta-controls','selection','development','frontier')},
        prior_storage_roots=[str(r) for r in roots],standalone_storage_files=[str(p) for p in standalone],storage_inventory=inventory,prior_retained_artifact_bytes=total,
        additional_runtime_ns=RUNTIME_NS,shared_storage_budget_bytes=STORAGE_BYTES,
        aggregate_original_ceiling_certified=False,claim_eligible=False,allocation_binding=file_reference(binding_path))
    ref=publish_receipt(root,KIND,value);read_execution_recovery(ref)
    return ref


def read_execution_recovery(ref):
    return _read_execution_recovery(ref)


def _read_execution_recovery(ref,*,report_read=None):
    value=(read_receipt(ref,KIND)[0] if report_read is None else report_read.receipt_payload(ref,kind=KIND));fields(value,FIELDS,'execution recovery')
    if value['schema_version']!=1 or value['kind']!=KIND or value['additional_runtime_ns']!=RUNTIME_NS or value['shared_storage_budget_bytes']!=STORAGE_BYTES or value['aggregate_original_ceiling_certified'] is not False or value['claim_eligible'] is not False:
        raise IntegrityError('recovery resource/claim contract changed')
    from .trajectory_evidence import _verify_admission_snapshot
    _verify_admission_snapshot(value['original_admission'],report_read=report_read)
    raw=[(verify_file(r).read_text() if report_read is None else report_read.bytes(r).decode()) for r in value['actual_decision_records']];actual=_actual_records(raw)
    change=_amendment(value['amendment'],value['original_admission'],value['previous_report_input'],actual,report_read=report_read)
    previous=(read_json(verify_file(value['previous_report_input'])) if report_read is None else report_read.json(value['previous_report_input'],retain=True))
    if previous.get('kind')!='trajectory_report_input_v1':raise IntegrityError('recovery previous report input changed')
    allocated=(read_receipt(value['allocation'],'trajectory_allocation_v1')[0] if report_read is None else report_read.receipt_payload(value['allocation'],kind='trajectory_allocation_v1'))
    if (value['previous_run_id']!=actual[0]['run_id'] or value['previous_replication_id']!=actual[0]['replication_id'] or
            value['run_id']==value['previous_run_id'] or value['run_id']!=allocated['run_id'] or value['replication_id']!=0 or
            allocated['replication_id']!=0 or allocated['allocated_replication_ids']!=[0]):
        raise IntegrityError('recovery fresh allocation/actual identity changed')
    source=(read_json(verify_file(value['provenance_evidence'])) if report_read is None else report_read.json(value['provenance_evidence'],retain=True))
    if (digest(source['source_manifest'])!=value['provenance']['source_tree_hash'] or
            digest(source['generator_manifest'])!=value['provenance']['generator_hash'] or
            value['provenance']['source_tree_hash']!=change['repaired_source_tree_hash'] or
            digest(source['dependencies'])!=value['provenance']['dependencies_hash'] or
            digest(source['stable_environment'])!=value['provenance']['environment_hash']):
        raise IntegrityError('recovery repaired provenance changed')
    roots=_declared_paths(value['prior_storage_roots']);standalone=_declared_paths(value['standalone_storage_files'])
    corrected=_declared_paths([value['corrected_root']])[0]
    if any(p.is_relative_to(corrected) or any(p.is_relative_to(r) for r in roots) for p in standalone):
        raise IntegrityError('standalone storage would double count a declared root')
    binding=(read_json(verify_file(value['allocation_binding'])) if report_read is None else report_read.json(value['allocation_binding'],retain=True))
    if binding!=dict(schema_version=1,amendment=value['amendment'],allocation=value['allocation'],run_id=value['run_id'],
            replication_id=0,corrected_root=str(corrected),source_tree_hash=value['provenance']['source_tree_hash']):
        raise IntegrityError('recovery allocation binding changed')
    if value['stage_roots']!={name:str(corrected/name) for name in ('calibration','eta-controls','selection','development','frontier')}:
        raise IntegrityError('recovery stage roots changed')
    if any(corrected.is_relative_to(r) or r.is_relative_to(corrected) for r in roots):raise IntegrityError('recovery roots overlap')
    seen=set();total=0
    for item in value['storage_inventory']:
        fields(item,{'origin_path','observed_sha256','bytes'},'frozen storage item');path=_declared_paths([item['origin_path']])[0]
        if str(path) in seen or not (any(path.is_relative_to(r) for r in roots) or path in standalone) or type(item['bytes']) is not int or item['bytes']<0:
            raise IntegrityError('invalid frozen storage inventory')
        if not isinstance(item['observed_sha256'],str) or len(item['observed_sha256'])!=64 or any(c not in '0123456789abcdef' for c in item['observed_sha256']):
            raise IntegrityError('invalid frozen storage hash')
        seen.add(str(path));total+=item['bytes']
    if total!=value['prior_retained_artifact_bytes'] or total+65536>=STORAGE_BYTES:
        raise IntegrityError('recovery storage arithmetic changed')
    return value


def _declared_paths(paths):
    """Pure lexical validation: historical inventory is not a live dependency."""
    if not isinstance(paths,list):raise IntegrityError('storage paths require a list')
    result=[Path(p) for p in paths]
    if (len(set(result))!=len(result) or any(not p.is_absolute() or '..' in p.parts or str(p)!=raw for p,raw in zip(result,paths))
            or any(a!=b and a.is_relative_to(b) for a in result for b in result)):
        raise IntegrityError('invalid declared storage membership')
    return result


def _inventory_files(roots,standalone):
    """Live, bounded storage inventory; called only at capture/admission."""
    paths=[];seen=set()
    for root in roots:
        if not root.is_dir():raise IntegrityError('stopped storage root missing')
        paths.extend(sorted(root.rglob('*')))
    paths.extend(standalone)
    result=[]
    for path in paths:
        if path.is_symlink():raise IntegrityError('symlink in stopped storage inventory')
        if not path.is_file():
            if path in standalone:raise IntegrityError('standalone stopped storage file missing')
            continue
        stat=path.stat();inode=(stat.st_dev,stat.st_ino)
        if inode in seen:continue
        seen.add(inode);result.append(path)
    return result


def _validate_live_storage(value):
    current={str(p):p.stat().st_size for p in _inventory_files(
        [Path(r) for r in value['prior_storage_roots']],[Path(p) for p in value['standalone_storage_files']])}
    if current!={item['origin_path']:item['bytes'] for item in value['storage_inventory']}:
        raise IntegrityError('frozen stopped storage membership/size changed')


def validate_recovery_binding(protocol,*,live=False):
    return _validate_recovery_binding(protocol,live=live)


def _validate_recovery_binding(protocol,*,live=False,report_read=None):
    c=protocol['config'];check_recovery_purpose(c,protocol['purpose'])
    if report_read is not None and live:raise IntegrityError('owned recovery cannot read live inventory')
    value=(read_execution_recovery(protocol['execution_recovery']) if report_read is None else report_read.recovery(protocol['execution_recovery']))
    if live:_validate_live_storage(value)
    if (protocol['allocation']!=value['allocation'] or protocol['admission']!=value['original_admission'] or
            c['run_id']!=value['run_id'] or c['replication_id']!=value['replication_id'] or
            protocol['state']!='authorized' or protocol['claim_eligible'] is not False or
            protocol['parent'] is not None or protocol['pilot'] is not None or protocol['reservation'] is not None):
        raise IntegrityError('recovery protocol exceeds its descriptive authorization')
    from .trajectory_protocol import _verify_stage_source
    _verify_stage_source(value,protocol['provenance'])
    if not (Path(c['protocol_path']).resolve() if report_read is None else report_read.location(c['protocol_path'])).is_relative_to(Path(value['corrected_root'])):
        raise IntegrityError('recovery protocol metadata must live in the corrected storage root')
    root=str(Path(c['artifact_root']).resolve() if report_read is None else report_read.location(c['artifact_root']))
    if protocol['purpose']=='calibration':expected=['calibration']
    elif protocol['purpose']=='selection':expected=['eta-controls','selection']
    else:expected=[c['stage']]
    if root not in [value['stage_roots'][name] for name in expected]:raise IntegrityError('recovery attempted an unauthorized or retry root')
    order=['calibration','eta-controls','selection','development','frontier']
    child=Path(root).name;required=order[:order.index(child)]
    from .trajectory_evidence import read_stage_receipt
    kinds={'calibration':'trajectory_calibration_v1','eta-controls':'trajectory_eta_controls_v1',
           'selection':'trajectory_selection_v1','development':'trajectory_stage_v1'}
    actual=[]
    for ref in protocol['prior_stages']:
        prior=(read_stage_receipt(ref)[0] if report_read is None else report_read.stage_payload(ref))
        prior_root=(Path(prior['artifact_root']).resolve() if report_read is None else report_read.location(prior['artifact_root']));name=prior_root.name
        if name not in required or str(prior_root)!=value['stage_roots'][name] or ref['kind']!=kinds[name]:
            raise IntegrityError('recovery prior stage root/kind outside prescribed prefix')
        if prior['accounting_status']!='exact' or not prior['resource_passed']:
            raise IntegrityError('recovery prior stage has unresolved resource accounting')
        _verify_stage_source(prior,protocol['provenance']);actual.append(name)
    if actual!=required:raise IntegrityError('recovery requires the exact fresh calibration/eta/selection/development prior prefix')
    if child in ('development','frontier') and protocol['selection']!=protocol['prior_stages'][2]:
        raise IntegrityError('recovery selected-stage settings do not bind fresh selection')
    return value
