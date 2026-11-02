import json,sys,time,copy
from pathlib import Path
from rilo.trajectory_protocol import prepare_trajectory_protocol,authorize_trajectory_protocol,run_trajectory_phase
from rilo.trajectory_tuning import materialize_starting_config,materialize_selected_config
from rilo.trajectory_evidence import collect_trajectory_calibration,read_stage_receipt,file_reference,resource_totals
from rilo.trajectory_oracle import collect_eta_controls
from rilo.trajectory_report_inputs import EvidenceClosure
from rilo.provenance import digest
root=Path(sys.argv[1]).resolve();stage=sys.argv[2];meta=root/'metadata';load=lambda p:json.loads(Path(p).read_text())
def save(p,v):
 p=Path(p);assert not p.exists(),str(p);p.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n')
identity=load(meta/'allocated-identity.json');refs=load(meta/'authorization-refs.json')
order=['calibration','eta-controls','selection','development','frontier'];pointers={'calibration':'calibration.json','eta-controls':'eta-controls.json','selection':'selection.json','development':'run-result.json','frontier':'run-result.json'}
prior=[load(root/s/pointers[s]) for s in order[:order.index(stage)]]
for r in prior:
 v,_=read_stage_receipt(r);assert v['resource_passed'] and v['accounting_status']=='exact','Prior resource/accounting gate closed'
assert not (root/stage/pointers[stage]).exists(),'Producer already finalized; do not repeat'
if stage=='calibration':c=load(meta/'config-calibration.json')
else:
 c=load('configs/trajectories/frontier.json' if stage=='frontier' else 'configs/trajectories/development.json')
 c.update(run_id=identity['run_id'],replication_id=identity['replication_id'],artifact_root=str(root/stage),protocol_path=str(meta/f'protocol-{stage}.json'))
 if stage in ('eta-controls','selection'):c=materialize_starting_config(c)
 else:c=materialize_selected_config(c,prior[2],artifact_root=str(root/stage),protocol_path=str(meta/f'protocol-{stage}.json'))
 save(meta/f'config-{stage}.json',c)
purpose='calibration' if stage=='calibration' else 'selection' if stage in ('eta-controls','selection') else 'study'
began=time.perf_counter_ns();p=prepare_trajectory_protocol(c,purpose=purpose,prior_stages=prior,**refs);authorize_trajectory_protocol(p,Path(c['protocol_path']))
closure=EvidenceClosure();closure.walk(file_reference(c['protocol_path']));closed=closure.result()
check=dict(stage=stage,reference_count=len(closed),digest=digest(closed),canonical_roots=sorted(closure.roots),preparation_and_closure_elapsed_ns=time.perf_counter_ns()-began,metadata_contract='canonical absolute external references; schema-owned artifact namespaces',known_generic_reader_limitation='parked Important shared-wrapper inherited-root ordering finding')
save(meta/f'closure-before-{stage}.json',check);print('PRE-DRAW CLOSURE',json.dumps(check),flush=True)
if stage=='calibration':r=collect_trajectory_calibration(c);v,_=read_stage_receipt(r)
elif stage=='eta-controls':v=collect_eta_controls(c,root/stage/pointers[stage])
else:v=run_trajectory_phase(c,protocol=p)
raw=load(root/stage/pointers[stage]);joined,_=read_stage_receipt(raw)
summary={k:joined.get(k) for k in ('kind','status','passed','resource_passed','accounting_status','elapsed_ns','primary_eligible','planned_suite_ids','missing_suite_ids','statuses')};summary.update(reference=raw,stage=stage)
save(meta/f'result-{stage}.json',summary);print('FINAL',json.dumps(summary),flush=True)
print('CUMULATIVE',json.dumps(resource_totals(prior+[raw])),flush=True)
raise SystemExit(0 if joined['resource_passed'] else 4)
