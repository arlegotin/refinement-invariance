import json,hashlib,sys,time
from pathlib import Path
from rilo.trajectory_evidence import file_reference,read_stage_receipt
from rilo.trajectory_unfinished import snapshot_unfinished_stage
from rilo.trajectory_report_inputs import REPORT_STAGES,build_trajectory_report_input
from rilo.trajectory_reporting import build_trajectory_report,audit_trajectory_report
from rilo.artifacts import SuiteKey
from rilo.provenance import digest
root=Path(sys.argv[1]).resolve();meta=root/'metadata';load=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
reason='Forbidden by the prospective descriptive-only recovery amendment; no pilot, protected inference, oracle or replication is admitted regardless of search resolution or descriptive effects.'
stages={s:dict(status='not_run',reason=reason,receipts=[],protocols=[],attempts=[]) for s in REPORT_STAGES}
for stage,child,pointer in [('calibration','calibration','calibration.json'),('eta_controls','eta-controls','eta-controls.json'),('selection','selection','selection.json'),('development','development','run-result.json'),('frontier','frontier','run-result.json')]:
 protocol=meta/f'protocol-{child}.json';ptr=root/child/pointer
 if ptr.exists():
  raw=load(ptr);v,_=read_stage_receipt(raw)
  stages[stage]=dict(status='completed',reason=None,receipts=[raw],protocols=[file_reference(protocol)],attempts=[])
 elif protocol.exists():
  entry=dict(status='incomplete',reason=load(meta/'decision-after-development.json')['reason'] if stage=='development' else 'Authorized corrected stage did not finalize; retain genuine attempt/owner journals and all partial evidence without retry.',receipts=[],protocols=[file_reference(protocol)],attempts=[])
  producer=root/child/(Path(pointer).stem+'-attempt.json')
  if producer.exists():entry['attempts'].append(file_reference(producer))
  c=load(protocol)['config'];marker=root/child/'stage-start.json'
  if marker.exists() and stage in ('development','frontier'):
   journals=[]
   for sid in c['suite_ids']:
    p=root/child/('suite-cost-'+digest(SuiteKey(c['run_id'],c['replication_id'],'trajectories',sid).to_json())+'.jsonl')
    if p.exists():journals.append(file_reference(p))
   rows=[file_reference(p) for p in sorted((root/child).glob('terminal-row-*.json'))]
   unfinished=snapshot_unfinished_stage(root/'unfinished'/f'{child}.json',protocol=file_reference(protocol),reason=entry['reason'],stage_start=file_reference(marker),suite_journals=journals,terminal_rows=rows)
   entry['attempts'].append(unfinished)
  stages[stage]=entry
 else:
  stages[stage]['reason']=load(meta/'decision-after-development.json')['frontier_reason'] if stage=='frontier' else 'Not run: preceding corrected execution/resource gate did not admit this fixed stage; no alternate allocation or retry is permitted.'
  supervisor=meta/f'supervisor-{child}-result.json'
  if supervisor.exists():stages[stage]['reason']+=' Retained operator result: '+load(supervisor).get('status','not_started')+'.'
input_root=root/'report-input-001';out=root/'publication';regen=root/'regeneration'
controls=stages['eta_controls']['receipts']
ref=build_trajectory_report_input(input_root/'report-input.json',stages=stages,controls=controls,controls_reason=None if controls else 'Corrected eta producer did not finalize; no synthetic or old-source controls substituted.')
print('INPUT',json.dumps(ref),flush=True)
built=build_trajectory_report([input_root],out);print('BUILD',len(built['references']),'refs',flush=True)
audit=audit_trajectory_report(out/'findings.md');(out/'audit-result.json').write_text(json.dumps(audit,indent=2,sort_keys=True)+'\n');print('AUDIT',json.dumps(audit),flush=True);assert audit['passed'] is True
build_trajectory_report([input_root],regen)
files=['tables/scalars.json','findings.md','execution-summary.md']+[f'figures/{n}.png' for n in ('risk_budget','twin_eta','stratum_effects','time_risk_cost')]
for f in files:assert (out/f).read_bytes()==(regen/f).read_bytes(),f
v=dict(passed=True,report_input=ref,files={f:sha(out/f) for f in files},regeneration_root=str(regen))
(out/'regeneration-check.json').write_text(json.dumps(v,indent=2,sort_keys=True)+'\n');print('REGEN',json.dumps(v),flush=True)
