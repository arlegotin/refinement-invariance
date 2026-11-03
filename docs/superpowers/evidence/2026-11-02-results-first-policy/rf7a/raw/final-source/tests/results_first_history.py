"""Cold-only stopped archives. No prepare/authorize/freeze/execute producer.

Every byte is synthetic historical evidence from its first publication. These
archives assert interruption, never completed science or permission for new work.
"""
import hashlib
import json
from pathlib import Path
from rilo.artifacts import allocate_ids, _atomic_write
from rilo.provenance import canonical, digest, write_evidence
from rilo.trajectory_config import default_config
from rilo.trajectory_evidence import (file_reference, allocation_snapshot, admission_snapshot,
    publish_receipt, read_receipt, ADMISSION_ENCODINGS)
from rilo.trajectory_protocol import _hash_protocol, validate_protocol
from rilo.trajectory_report_inputs import REPORT_STAGES, build_trajectory_report_input, load_trajectory_report_inputs
from rilo.trajectory_unfinished import snapshot_unfinished_stage, read_unfinished_stage


def put(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(path,canonical(value),immutable=True)
    return file_reference(path)


def historical_provenance(config, label):
    # Source identity is intentionally distinct from both current source and the
    # other stopped attempt; exact retained evidence passes the ordinary readers.
    source=Path(config['artifact_root']).parent/'source-snapshots'/(label+'.py')
    source.parent.mkdir(parents=True,exist_ok=True)
    _atomic_write(source,('# Historical synthetic source: '+label+'\n').encode(),immutable=True)
    evidence=dict(schema_version=1,historical_source_snapshot=file_reference(source),source_manifest={label+'.py':file_reference(source)['sha256']},
        generator_manifest={'historical-generators.py':digest(label)},dependencies={'historical-lock':digest(label)},
        stable_environment={'historical-runtime':label})
    prov=dict(schema_version=1,configuration_hash=digest(config),row_schema='trajectory_v1',
        **{k:digest(evidence[v]) for k,v in [('source_tree_hash','source_manifest'),('generator_hash','generator_manifest'),
        ('dependencies_hash','dependencies'),('environment_hash','stable_environment')]})
    return prov,evidence


def cold_protocol(config, *, allocation, admission, recovery=None, provenance=None, evidence=None):
    root=Path(config['artifact_root']);root.mkdir(parents=True,exist_ok=True)
    if provenance is None:provenance,evidence=historical_provenance(config,'original-stopped')
    value=dict(schema_version=1,kind='trajectory_protocol_v1',state='authorized',seal_hash=None,
        claim_eligible=False,purpose='calibration' if config['resources']['profiling']['enabled'] else 'selection',
        config=config,provenance=provenance,provenance_evidence=file_reference(write_evidence(root,evidence)),
        allocation=allocation,admission=admission,selection=None,pilot=None,prior_stages=[],reservation=None,
        parent=None,finalization_evidence=[])
    if recovery is not None:value.update(schema_version=2,kind='trajectory_protocol_v2',execution_recovery=recovery)
    value['seal_hash']=_hash_protocol(value)
    validate_protocol(value)
    put(config['protocol_path'],value)
    return value


def stopped_input(config, root):
    artifact=Path(config['artifact_root']);marker=put(artifact/'stage-start.json',dict(configuration_hash=digest(config)))
    journal=artifact/'execution-phase.jsonl'
    _atomic_write(journal,canonical(dict(kind='start',configuration_hash=digest(config)))+b'\n',immutable=True)
    from rilo.artifacts import SuiteKey
    suite=artifact/('suite-cost-'+digest(SuiteKey(config['run_id'],config['replication_id'],'trajectories',config['suite_ids'][0]).to_json())+'.jsonl')
    _atomic_write(suite,b'{"kind":"start"}\n',immutable=True)
    pref=file_reference(config['protocol_path'])
    attempt=snapshot_unfinished_stage(Path(root)/'unfinished.json',protocol=pref,reason='synthetic historical interruption',
        stage_start=marker,suite_journals=[file_reference(suite)],terminal_rows=[])
    read_unfinished_stage(attempt)
    stages={s:dict(status='not_run',reason='never run',receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
    role=config['stage']
    stages[role]=dict(status='incomplete',reason='stopped with unknown work',receipts=[],protocols=[pref],attempts=[attempt])
    ref=build_trajectory_report_input(Path(root)/'report-input.json',stages=stages,controls_reason='never run')
    load_trajectory_report_inputs([Path(root)])
    return ref


def historical_archive(tmp):
    from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
    from rilo.trajectory_recovery import KIND,RUNTIME_NS,STORAGE_BYTES,read_execution_recovery,_inventory_files
    from rilo.execution_policy import policy_for_config
    tmp=Path(tmp).resolve();admin=tmp/'admin';admin.mkdir(parents=True)
    document=put(admin/'reviewed-document.json',dict(context='historical prospective fixture'))
    records=[];snapshots=[]
    for i in range(3):
        record=dict(schema_version=1,decision_id=f'TRAJ-{i+1:03d}',trajectories_executed=False)
        if i:record.update(prior_decision_id=f'TRAJ-{i:03d}',prior_record_sha256=hashlib.sha256(records[-1].encode()).hexdigest() if i==1 else digest(json.loads(records[-1])))
        raw=json.dumps(record,indent=2) if i<2 else canonical(record).decode();records.append(raw)
        path=admin/f'record-{i}.json';_atomic_write(path,raw.encode(),immutable=True)
        snapshots.append(dict(decision_id=record['decision_id'],canonical_record_sha256=digest(record),immutable_snapshot=file_reference(path)))
    records.append(canonical(dict(schema_version=1,decision_id='TRAJ-004',actual_study_trajectories_executed=False,
        prior_decision_id='TRAJ-003',prior_record_sha256=digest(json.loads(records[-1])),prior_link_encoding='canonical',
        historical_prior_link_encodings={'TRAJ-002':'raw','TRAJ-003':'canonical'},future_prior_link_encoding='canonical',
        prior_link_encoding_definitions=ADMISSION_ENCODINGS,decision_record_snapshots=snapshots,
        current_prospective_documents=[dict(immutable_snapshot=document)])).decode())
    original=admission_snapshot(records,admin)
    old=default_config(tmp/'old','development',policy='legacy_capped')
    for _ in range(12):old['run_id'],old['replication_id']=allocate_ids(Path(old['registry_path']),new_run=True)
    for method in old['method_configs']:
        if 'rate' in method:method['rate']=.01
    old_allocation=allocation_snapshot(old,admin/'original-allocation')
    cold_protocol(old,allocation=old_allocation,admission=original)
    (Path(old['artifact_root'])/'checkpoint-orphan.bin').write_bytes(b'unreferenced physical space')
    previous=stopped_input(old,tmp/'old-input')
    legacy=policy_for_config(old)
    build_trajectory_report([tmp/'old-input'],tmp/'old-report',operation_policy=legacy)
    audit=audit_trajectory_report(tmp/'old-report',operation_policy=legacy)
    audit_ref=put(admin/'audit.json',audit)
    config=default_config(tmp/'new','development',policy='legacy_capped')
    config['run_id'],config['replication_id']=allocate_ids(Path(config['registry_path']),new_run=True)
    config.update(suite_ids=[10000000],artifact_root=str(tmp/'corrected'/'calibration'),protocol_path=str(tmp/'corrected'/'calibration-protocol.json'))
    config['resources']['profiling']['enabled']=True
    for method in config['method_configs']:
        if 'rate' in method:method['rate']=.01
    allocation=allocation_snapshot(config,admin/'corrected-allocation')
    prov,evidence=historical_provenance(config,'corrected-stopped')
    manifest=put(admin/'repaired-manifest.json',evidence['source_manifest'])
    actual=[]
    for number in (5,6):
        record=dict(schema_version=1,decision_id=f'TRAJ-{number:03d}',run_id=11,replication_id=0,protected_results_inspected=False,
            prior_decision_id=f'TRAJ-{number-1:03d}',prior_record_sha256=digest(json.loads(records[-1])),prior_link_encoding='canonical')
        if number==5:record['primary_eligible']=False
        else:record['accounting_status']='lower_bound_unknown_unfinished_work'
        actual.append(record);records.append(canonical(record).decode())
    change=dict(schema_version=1,kind='trajectory_execution_recovery_amendment_v1',decision_id='TRAJ-007',
        prior_decision_id='TRAJ-006',prior_record_sha256=digest(actual[-1]),prior_link_encoding='canonical',previous_attempt_executed=True,
        corrected_execution_started=False,corrected_attempts=1,additional_runtime_ns=RUNTIME_NS,shared_storage_budget_bytes=STORAGE_BYTES,
        descriptive_only=True,original_admission=original,previous_report_input=previous,previous_report_audit=audit_ref,
        repaired_source_tree_hash=prov['source_tree_hash'],repaired_source_manifest=manifest)
    amendment=put(admin/'amendment.json',change);records.append(canonical(change).decode())
    corrected=tmp/'corrected';root=corrected/'recovery-authorization';root.mkdir(parents=True)
    binding=put(admin/'amendment-execution-binding.json',dict(schema_version=1,amendment=amendment,allocation=allocation,
        run_id=config['run_id'],replication_id=0,corrected_root=str(corrected),source_tree_hash=prov['source_tree_hash']))
    record_refs=[put(root/f'actual-{i}.json',record) for i,record in enumerate(actual)]
    # Frozen inventory records physical history. Its roots never include corrected science.
    roots=[tmp/name for name in ('old','old-input','old-report','admin')]
    standalone=put(tmp/'standalone-old-config.json',old)
    inventory=[dict(origin_path=str(path),observed_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
        for path in _inventory_files(roots,[Path(standalone['path'])])]
    value=dict(schema_version=1,kind=KIND,original_admission=original,previous_report_input=previous,
        actual_decision_records=record_refs,allocation=allocation,amendment=amendment,run_id=config['run_id'],replication_id=0,
        previous_run_id=11,previous_replication_id=0,provenance=prov,provenance_evidence=file_reference(write_evidence(root,evidence)),
        corrected_root=str(corrected),stage_roots={name:str(corrected/name) for name in ('calibration','eta-controls','selection','development','frontier')},
        prior_storage_roots=list(map(str,roots)),standalone_storage_files=[standalone['path']],storage_inventory=inventory,
        prior_retained_artifact_bytes=sum(v['bytes'] for v in inventory),additional_runtime_ns=RUNTIME_NS,shared_storage_budget_bytes=STORAGE_BYTES,
        aggregate_original_ceiling_certified=False,claim_eligible=False,allocation_binding=binding)
    recovery=publish_receipt(root,KIND,value);read_execution_recovery(recovery)
    cold_protocol(config,allocation=allocation,admission=original,recovery=recovery,provenance=prov,evidence=evidence)
    second=stopped_input(config,tmp/'corrected-input')
    decision_refs=[put(admin/f'decision-{i+1}.json',json.loads(raw)) if i>=2 else snapshots[i]['immutable_snapshot'] for i,raw in enumerate(records)]
    return dict(config=config,recovery=recovery,old_config=old,original_admission=original,
        historical_inputs=[previous,second],decision_records=decision_refs,
        prior_storage_roots=[str(tmp/name) for name in ('old','old-input','old-report','admin','corrected','corrected-input','new')],
        mutable_documents=[document['path']],journals=[str(Path(c['artifact_root'])/'execution-phase.jsonl') for c in (old,config)])


def recovery_fixture(tmp):
    archive=historical_archive(tmp)
    return archive['config'],archive['recovery']
