import json,hashlib,subprocess
from pathlib import Path
from rilo.provenance import digest
from rilo.trajectory_config import validate_trajectory_config
load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
root=Path('runs/trajectories/recovery-run-2');meta=root/'metadata'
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
source=load(meta/'repaired-source-manifest.json')
for p,h in source.items():assert sha(p)==h,p
assert digest(source)=='82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055'
auth=load(meta/'authorization-refs.json')['execution_recovery'];recovery=load(auth['path'])['payload']
for item in recovery['storage_inventory']:assert sha(item['origin_path'])==item['observed_sha256'],item['origin_path']
from rilo.trajectory_recovery import _validate_live_storage
_validate_live_storage(recovery)
for p in meta.glob('config-*.json'):validate_trajectory_config(load(p))
for p in Path('configs/trajectories').glob('*.json'):validate_trajectory_config(load(p),allow_draft=True)
validate_trajectory_config(load('configs/trajectories.json'),allow_draft=True)
new_files=[p for p in root.rglob('*') if p.is_file()]
assert all(not p.is_symlink() for p in new_files)
new_bytes=sum(p.stat().st_size for p in new_files)
prior_bytes=sum(item['bytes'] for item in recovery['storage_inventory'])
assert new_bytes+prior_bytes<=8589934592
subprocess.run(['git','diff','--check'],check=True)
print(json.dumps(dict(passed=True,historical_items=85,old_summary_preserved=True,stopped_paths=len(preserved)-1,registry_append_only=True,fresh_runs=1,fresh_replications=0,source_files=len(source),source_hash=digest(source),frozen_storage_inventory=len(recovery['storage_inventory']),all_configs_valid=True,prior_retained_bytes=prior_bytes,new_retained_bytes=new_bytes,shared_retained_bytes=prior_bytes+new_bytes,shared_limit_bytes=8589934592),indent=2))
