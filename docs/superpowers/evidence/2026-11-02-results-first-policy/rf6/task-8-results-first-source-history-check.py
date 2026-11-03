"""Controller read-only scoped preservation/source check after an RF source task."""
import hashlib,json,subprocess,sys,time
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
started=time.monotonic()
revision=sys.argv[1]
manifest_path=Path(sys.argv[2])
manifest_record=load(manifest_path)
if "source_manifest" in manifest_record:
 assert manifest_record["commit"]==revision
 source=manifest_record["source_manifest"]
 count_keys=set(manifest_record)&{"source_file_count","file_count"}
 assert len(count_keys)==1
 expected_count=manifest_record[next(iter(count_keys))]
 assert type(expected_count) is int and len(source)==expected_count
 assert hashlib.sha256(canonical(source)).hexdigest()==manifest_record["source_tree_hash"]
else:source=manifest_record
paths=sorted(set(Path('.').glob('src/rilo/**/*.py'))|set(Path('.').glob('tests/**/*.py'))|{Path('bootstrap_smoke.py'),Path('pyproject.toml')})
assert source=={str(p):sha(p) for p in paths},'current complete source set/hash differs'
for name,h in source.items():
 raw=subprocess.check_output(['git','show',revision+':'+name])
 assert hashlib.sha256(raw).hexdigest()==h,name
baseline=load('runs/trajectories/execution-metadata/preservation-before.json')
arch=Path('docs/superpowers/evidence/2026-11-02-results-first-policy/originals/docs/blueprint.md')
repo=Path('.').resolve()
for name,h in baseline['hashes'].items():
 target=arch if Path(name).resolve()==repo/'docs/blueprint.md' else Path(name)
 assert sha(target)==h,name
assert sha('docs/blueprint.md')=='96b0d50dce722439f3c35181e66566bc2f01cb3a0383540a5ed23164e0f5f103'
assert sha('reports/execution-summary.md')==baseline['old_summary_sha256']
assert sha('runs/trajectories/recovery-run-2/report-input-001/report-input.json')=='8f416ff52fc2f8e760c0e9e59922de8c0da43063bc4468bb0da06d6fb2b27e6c'
assert sha('runs/trajectories/recovery-run-2/unfinished/development.json')=='bf1d31d6814e4c949e93753e350e4d30183f310a84d9726b313453f3a80a0d5f'
old=load('runs/trajectories/recovery-run-2/metadata/registry-before.json')['payload']
new=load('data/manifests/registry.json')['payload']
assert new['runs'][:len(old['runs'])]==old['runs']
assert new['next_run_id']==old['next_run_id']+1 and len(new['runs'])==len(old['runs'])+1
allocated=load('runs/trajectories/recovery-run-2/metadata/allocated-identity.json')
assert new['runs'][-1]==dict(run_id=allocated['run_id'],next_replication_id=1)
math_names=['trajectory_engine.py','trajectory_steps.py','trajectory_native.py','trajectory_state.py']
math_paths=['src/rilo/'+n for n in math_names]+['data/manifests/seed_maps.json','data/manifests/trajectory_seed_maps.json']
for name in math_paths:
 assert Path(name).read_bytes()==subprocess.check_output(['git','show','70e29b8c2430c3610d732e9c1eeab670bbdc4623:'+name]),name
# R79 changes only _draw admission. All other task/seed/generator bytes must match.
task_path='src/rilo/trajectory_tasks.py'
task_before=subprocess.check_output(['git','show','70e29b8c2430c3610d732e9c1eeab670bbdc4623:'+task_path])
task_after=Path(task_path).read_bytes()
task_preservation={'path':task_path,'whole_file_unchanged':task_after==task_before}
if task_after!=task_before:
 start=b'def _draw(config, seed_spec) -> RegressionCase:\n'
 body=b"    stratum = trajectory_population_manifest()['strata'][seed_spec['stratum_id']]\n"
 assert task_before.count(start)==task_after.count(start)==1
 before_head,before_draw=task_before.split(start)
 after_head,after_draw=task_after.split(start)
 assert before_draw.count(body)==after_draw.count(body)==1
 before_prefix,before_body=before_draw.split(body)
 after_prefix,after_body=after_draw.split(body)
 assert before_head==after_head, 'task module changed outside approved admission prefix'
 assert before_body==after_body, 'task generator body changed'
 approved=Path(__file__).with_name('task-8-results-first-6-approved-draw-prefix.txt')
 assert after_prefix==approved.read_bytes(), 'task admission differs from controller-reviewed exact prefix'
 task_preservation.update(module_outside_draw_prefix_unchanged=True,generator_body_unchanged=True,
  approved_admission_prefix=str(approved),approved_admission_prefix_sha256=hashlib.sha256(after_prefix).hexdigest(),
  original_admission_prefix_sha256=hashlib.sha256(before_prefix).hexdigest(),ruling=79)
subprocess.run(['git','diff','--check'],check=True)
print(json.dumps(dict(kind='results_first_scoped_source_history_check_v1',passed=True,source_commit=revision,
 source_manifest=str(manifest_path),source_files=len(source),source_hash=hashlib.sha256(canonical(source)).hexdigest(),
 old_preservation_count=len(baseline['hashes']),preservation_mode='84live+originalblueprintarchive',
 current_blueprint_revision_preserved=True,old_summary=True,frozen_input=True,frozen_snapshot=True,
 registry_only_old_run2_append=True,unchanged_math_and_seed_paths=math_paths,task_generator_preservation=task_preservation,
 full_old_inventory_recheck=False,full_inventory_gate='RF7 integrated freeze and RF8 actual publication',
 elapsed_seconds=time.monotonic()-started),indent=2))
