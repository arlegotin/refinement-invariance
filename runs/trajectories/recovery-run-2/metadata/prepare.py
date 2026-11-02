import json,hashlib,copy,shutil
from pathlib import Path
from rilo.artifacts import allocate_ids
from rilo.provenance import digest,build_provenance
from rilo.environment import discover
from rilo.trajectory_evidence import allocation_snapshot,file_reference
from rilo.trajectory_config import validate_trajectory_config
from rilo.trajectory_recovery import prepare_execution_recovery,read_execution_recovery
load=lambda p:json.loads(Path(p).read_text())
def save(p,v):
 p=Path(p);assert not p.exists(),str(p);p.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
oldout=Path('reports/trajectories/run-1-interrupted');audit=load(oldout/'audit-result.json');assert audit['passed'] is True
assert load(oldout/'regeneration-check.json')['passed'] is True
assert load(oldout/'visual-inspection.json')['passed'] is True
assert not list(Path('runs/trajectories').glob('recovery-run-*')),'Fresh allocation already attempted: never allocate again'
registry=load('data/manifests/registry.json')
run,rep=allocate_ids(Path('data/manifests/registry.json'),new_run=True)
root=Path(f'runs/trajectories/recovery-run-{run}').resolve();meta=root/'metadata';meta.mkdir(parents=True)
save(meta/'allocated-identity.json',dict(run_id=run,replication_id=rep,corrected_root=str(root)))
print('ALLOCATED',run,rep,str(root),flush=True)
save(meta/'registry-before.json',registry)
c=load('configs/trajectories/calibration.json');c.update(run_id=run,replication_id=rep,artifact_root=str(root/'calibration'),protocol_path=str(meta/'protocol-calibration.json'));validate_trajectory_config(c)
save(meta/'config-calibration.json',c)
allocation=allocation_snapshot(c,meta)
original=load('runs/trajectories/execution-metadata/authorization-refs.json')['admission']
discovery=discover(meta/'native-discovery.json');assert discovery['capabilities']['passed']
prov,evidence=build_provenance(c)
assert prov['source_tree_hash']=='82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055'
save(meta/'repaired-source-manifest.json',evidence['source_manifest']);save(meta/'stable-provenance-evidence.json',dict(provenance=prov,evidence=evidence))
raws=Path('protocol/trajectory-execution-decisions.jsonl').read_text().splitlines();records={json.loads(r)['decision_id']:r for r in raws};actual=[records['TRAJ-005'],records['TRAJ-006']]
oldinput=file_reference('runs/trajectories/run-1-report-input/report-input.json')
amendment=dict(schema_version=1,kind='trajectory_execution_recovery_amendment_v1',decision_id='TRAJ-007',prior_decision_id='TRAJ-006',prior_record_sha256=digest(json.loads(actual[-1])),prior_link_encoding='canonical',previous_attempt_executed=True,corrected_execution_started=False,corrected_attempts=1,additional_runtime_ns=7200000000000,shared_storage_budget_bytes=8589934592,descriptive_only=True,original_admission=original,previous_report_input=oldinput,previous_report_audit=file_reference(oldout/'audit-result.json'),repaired_source_tree_hash=prov['source_tree_hash'],repaired_source_manifest=file_reference(meta/'repaired-source-manifest.json'))
save(meta/'TRAJ-007.json',amendment)
idx=load(oldinput['path'])
dirs={Path(p).resolve() for p in idx['canonical_roots']}
dirs.update(Path(p).resolve() for p in ['runs/trajectories/execution-metadata','runs/trajectories/admission','runs/trajectories/run-1-unfinished','runs/trajectories/run-1-report-input',str(oldout),load(oldout/'regeneration-check.json')['regeneration_root']])
files={Path(p).resolve() for p in ['runs/trajectories/planning-preservation.json','protocol/trajectory-execution-decisions.jsonl','configs/trajectories.json','protocol/trajectories.json']}
files.update(p.resolve() for p in Path('configs/trajectories').glob('*.json'))
files={p for p in files if not any(p.is_relative_to(d) for d in dirs)}
for p in ('/tmp/trajectory-recovery-old-report.py','/tmp/trajectory-recovery-old-report-final-source.log','/tmp/trajectory-recovery-old-pre-freeze-closure.json','/tmp/trajectory-recovery-old-report.log','/tmp/trajectory-recovery-closure-diagnose.log'):
 shutil.copyfile(p,meta/Path(p).name)
ref=prepare_execution_recovery(c,original_admission=original,previous_report_input=oldinput,actual_decision_records=actual,allocation=allocation,prior_storage_roots=sorted(dirs|files),amendment=file_reference(meta/'TRAJ-007.json'))
save(meta/'authorization-refs.json',dict(allocation=allocation,admission=original,execution_recovery=ref))
v=read_execution_recovery(ref)
print(json.dumps({'recovery':ref,'prior_retained_artifact_bytes':v['prior_retained_artifact_bytes'],'inventory_entries':len(v['storage_inventory']),'prior_storage_roots':v['prior_storage_roots'],'additional_runtime_ns':v['additional_runtime_ns']}),flush=True)
