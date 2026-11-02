"""Read-only source-seat preservation verifier, adapted from frozen final-verify.py.

Never constructs a report/audit, changes a config, captures input, allocates,
executes science, or rewrites source82 evidence. Renderer provenance is separate.
"""
import ast,hashlib,json,subprocess,time
from pathlib import Path
from rilo.provenance import canonical,digest
from rilo.trajectory_config import validate_trajectory_config
WORK=Path('.superpowers/sdd/2026-11-01-paired-training')
BASE='12c0e0fba54a5df2819bbae5d5a8e36d944b22f3'
SCIENCE='f63438eae583f3c07492cf5202f57297434a25ab'
load=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify(ref):
    assert sha(ref['path'])==ref['sha256'],ref['path']
    return Path(ref['path'])
def git_bytes(revision,path):return subprocess.check_output(['git','show',revision+':'+str(path)])
started=time.monotonic();root=Path('runs/trajectories/recovery-run-2');meta=root/'metadata'
b=load('runs/trajectories/execution-metadata/preservation-before.json')
for p,h in b['hashes'].items():assert sha(p)==h,p
assert sha('reports/execution-summary.md')==b['old_summary_sha256']
preserved=load('/tmp/trajectory-recovery-preservation.json')
for p,h in preserved.items():
    if p!='data/manifests/registry.json':assert sha(p)==h,p
old=load(meta/'registry-before.json')['payload'];new=load('data/manifests/registry.json')['payload']
assert new['runs'][:len(old['runs'])]==old['runs']
assert new['next_run_id']==old['next_run_id']+1 and len(new['runs'])==len(old['runs'])+1
assert new['runs'][-1]==dict(run_id=load(meta/'allocated-identity.json')['run_id'],next_replication_id=1)
auth=load(meta/'authorization-refs.json')['execution_recovery'];recovery=load(verify(auth))['payload']
change=load(verify(recovery['amendment']))
science_manifest_path=verify(change['repaired_source_manifest']);science=load(science_manifest_path)
assert science==load(meta/'repaired-source-manifest.json')
assert digest(science)==change['repaired_source_tree_hash']=='82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055'
for p,h in science.items():assert hashlib.sha256(git_bytes(SCIENCE,p)).hexdigest()==h,p
for item in recovery['storage_inventory']:assert sha(item['origin_path'])==item['observed_sha256'],item['origin_path']
from rilo.trajectory_recovery import _validate_live_storage
_validate_live_storage(recovery)
actual_configs=[];draft_configs=[]
for p in meta.glob('config-*.json'):validate_trajectory_config(load(p));actual_configs.append(str(p))
for p in Path('configs/trajectories').glob('*.json'):validate_trajectory_config(load(p),allow_draft=True);draft_configs.append(str(p))
validate_trajectory_config(load('configs/trajectories.json'),allow_draft=True);draft_configs.append('configs/trajectories.json')
new_files=[p for p in root.rglob('*') if p.is_file()]
assert all(not p.is_symlink() for p in new_files)
new_bytes=sum(p.stat().st_size for p in new_files);prior_bytes=sum(item['bytes'] for item in recovery['storage_inventory'])
assert new_bytes+prior_bytes<=8589934592
# These hashes preserve all actual capture bytes independently of reader code.
input_path=root/'report-input-001/report-input.json';snapshot_path=root/'unfinished/development.json'
assert sha(input_path)=='8f416ff52fc2f8e760c0e9e59922de8c0da43063bc4468bb0da06d6fb2b27e6c'
assert sha(snapshot_path)=='bf1d31d6814e4c949e93753e350e4d30183f310a84d9726b313453f3a80a0d5f'
index=load(input_path);snapshot=load(snapshot_path)['payload']
assert index['protected_protocol'] is None and index['qualification_snapshot'] is None
assert len(snapshot['terminal_rows'])==576 and snapshot['completed_suite_ids']==[6000000] and snapshot['observation_eligible'] is False
for ref in index['references']:verify(ref)
# Renderer identity is frozen before gates, with every current source/test file.
renderer=load(WORK/'task-8-renderer-source-manifest-round1.json')
paths=sorted(set(Path('.').glob('src/rilo/**/*.py'))|set(Path('.').glob('tests/**/*.py'))|{Path('bootstrap_smoke.py'),Path('pyproject.toml')})
assert renderer=={str(p):sha(p) for p in paths}
gates=load(WORK/'task-8-report-reader-round1-gates.json')
assert gates['source_hash']==digest(renderer)
assert len(gates['gates'])==3 and all(g['exit']==0 and g['source_unchanged'] for g in gates['gates'])
amendments=[json.loads(line) for line in Path('protocol/trajectory-reporting-amendments.jsonl').read_text().splitlines()]
allowed=set().union(*(set(a.get('allowed_source_files',[]))|set(a.get('allowed_test_files',[]))|set(a.get('additional_allowed_source_files',[])) for a in amendments))
changed=set(subprocess.check_output(['git','diff','--name-only',BASE,'--','src','tests','bootstrap_smoke.py','pyproject.toml'],text=True).splitlines())
assert changed<=allowed,changed-allowed
untracked=set(subprocess.check_output(['git','ls-files','--others','--exclude-standard','src','tests'],text=True).splitlines())
assert untracked<=allowed,untracked-allowed
baseline_paths=subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'--','src','tests','bootstrap_smoke.py','pyproject.toml'],text=True).splitlines()
for name in baseline_paths:
    if name not in allowed:assert Path(name).read_bytes()==git_bytes(BASE,name),name
# Explicit AST check: producers and unrelated algorithms in adapter files keep
# their exact old bodies. Only these existing definitions/classes may differ.
mutable={
 'artifacts.py':{'_read'},'reporting.py':{'_retained_report_closure'},
 'trajectory_artifacts.py':{'_load','load_task_case','load_terminal_state','load_curve_chunk','validate_curve_chain','validate_trajectory_evidence'},
 'trajectory_evidence.py':{'read_receipt','_admission_records','verify_admission_snapshot','_admission_closure','verify_producer_attempt','read_stage_receipt','finalization_references'},
 'trajectory_protocol.py':{'_verify_selection','_verify_provenance','validate_protocol'},
 'trajectory_recovery.py':{'_amendment','read_execution_recovery','validate_recovery_binding'},
 'trajectory_report_inputs.py':{'_absolute_reference','_evidence_value','validate_stages','EvidenceClosure','collect_closure','_validate_index','load_trajectory_report_inputs'},
 'trajectory_reporting.py':{'_resource_tables','assemble_trajectory_report','build_trajectory_report','audit_trajectory_report'},
 'trajectory_unfinished.py':{'_validate','read_unfinished_stage','read_operation_accounting'}}
unchanged_bodies=0
for name,exceptions in mutable.items():
    path='src/rilo/'+name
    before={n.name:ast.dump(n) for n in ast.parse(git_bytes(BASE,path)).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    after={n.name:ast.dump(n) for n in ast.parse(Path(path).read_bytes()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    for key,body in before.items():
        if key not in exceptions:assert after[key]==body,(path,key);unchanged_bodies+=1
# Old verifier and actual tracked metadata remain byte-identical to source BASE.
actual_changes=subprocess.check_output(['git','diff','--name-only',BASE,'--','runs','data','configs','reports','protocol'],text=True).splitlines()
assert not actual_changes,actual_changes
subprocess.run(['git','diff','--check'],check=True)
result=dict(passed=True,elapsed_seconds=time.monotonic()-started,historical_items=len(b['hashes']),old_summary_preserved=True,
 stopped_paths=len(preserved)-1,registry_append_only=True,fresh_runs=1,fresh_replications=0,
 archival_science_files=len(science),archival_science_hash=digest(science),archival_manifest_sha256=sha(science_manifest_path),
 renderer_source_hash=digest(renderer),renderer_source_files=len(renderer),allowlisted_source_delta=sorted(changed),
 nonallowlisted_source_unchanged=True,unchanged_producer_and_unrelated_bodies=unchanged_bodies,
 frozen_input_sha256=sha(input_path),frozen_snapshot_sha256=sha(snapshot_path),frozen_input_references=len(index['references']),
 frozen_rows=len(snapshot['terminal_rows']),completed_suite_ids=snapshot['completed_suite_ids'],observation_eligible=False,
 protected_protocol=None,qualification_snapshot=None,frozen_storage_inventory=len(recovery['storage_inventory']),
 actual_configs=sorted(actual_configs),draft_configs=sorted(draft_configs),all_configs_valid=True,
 prior_retained_bytes=prior_bytes,new_retained_bytes=new_bytes,shared_retained_bytes=prior_bytes+new_bytes,shared_limit_bytes=8589934592,
 actual_tracked_bytes_unchanged=True)
(WORK/'task-8-report-reader-round1-preservation.json').write_bytes(canonical(result))
print(json.dumps(result,indent=2))
