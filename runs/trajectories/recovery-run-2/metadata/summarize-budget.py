import json,sys
from pathlib import Path
from rilo.trajectory_evidence import file_reference,read_stage_receipt
root=Path(sys.argv[1]).resolve();meta=root/'metadata';load=lambda p:json.loads(Path(p).read_text())
base=0;parts=[]
for stage,pointer in [('calibration','calibration.json'),('eta-controls','eta-controls.json')]:
 receipt,_=read_stage_receipt(load(root/stage/pointer));closure=load(meta/f'closure-before-{stage}.json')
 for category,elapsed,ref in [('producer_owner',receipt['elapsed_ns'],load(root/stage/pointer)),('mandatory_preparation_and_closure',closure['preparation_and_closure_elapsed_ns'],file_reference(meta/f'closure-before-{stage}.json'))]:
  base+=elapsed;parts.append(dict(stage=stage,category=category,elapsed_ns=elapsed,scope='exact recorded interval',reference=ref))
for stage in ('selection','development','frontier'):
 p=meta/f'supervisor-{stage}-result.json'
 if not p.exists():continue
 v=load(p);elapsed=v['stage_elapsed_upper_ns'] if stage=='selection' else v['whole_stage_elapsed_ns'];base+=elapsed
 parts.append(dict(stage=stage,category='whole_stage_supervision_including_preparation',elapsed_ns=elapsed,scope='conservative upper bound: initial rounded process duration plus two seconds, then monotonic observation' if stage=='selection' else 'genuine outer monotonic duration; includes forecast check even when not admitted',reference=file_reference(p),targeted_stop=v['targeted_stop']))
value=dict(schema_version=1,kind='operator_recovery_budget_summary_v1',components=parts,corrected_stage_budget_upper_ns=base,additional_limit_ns=7200000000000,within_additional_limit=base<=7200000000000,shutdown_reserve_ns=30000000000,not_a_scientific_receipt=True,accounting_note='Disjoint operator intervals count mandatory preparation and closure. Do not add internal overlapping producer or preparation clocks again. This does not resolve old Run1 unknown elapsed or certify its original aggregate ceiling.',excluded_separate_categories=['old snapshot and historical publication','current report/input/audit/regeneration','final verification and documentation'])
assert value['within_additional_limit'];p=meta/'operator-budget-summary.json';assert not p.exists();p.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n');print(json.dumps(value,indent=2))
