import sys,json,time,subprocess,signal,datetime
from pathlib import Path
root=Path(sys.argv[1]).resolve();stage=sys.argv[2];meta=root/'metadata';load=lambda p:json.loads(Path(p).read_text())
assert stage in ('development','frontier')
base=26927503293+9972974125+105798237542+107417941333
selection=load(meta/'supervisor-selection-result.json');assert not selection['targeted_stop']
prefix=base+selection['stage_elapsed_upper_ns']
if stage=='frontier':
 d=load(meta/'supervisor-development-result.json');assert d['exit_code']==0 and not d['targeted_stop'];prefix+=d['whole_stage_elapsed_ns']
started=time.perf_counter_ns();limit=7200000000000;reserve=30*10**9
forecast=None
if stage=='frontier':
 from rilo.trajectory_evidence import finalized_suites,suite_resource_measurements
 from rilo.trajectory_protocol import validate_protocol
 c=load(meta/'config-development.json');p=validate_protocol(load(meta/'protocol-development.json'))
 snapshot=finalized_suites(c,p['provenance']);assert not snapshot['missing_suite_ids']
 m=suite_resource_measurements(snapshot,memory_budget=c['resources']['memory_budget_bytes'])
 previous_prep=load(meta/'closure-before-development.json')['preparation_and_closure_elapsed_ns']
 forecast=int(1.5*4*m['measured_suite_elapsed_ns']+1.5*previous_prep)
 if prefix+time.perf_counter_ns()-started+forecast+reserve>=limit:
  v=dict(stage=stage,status='not_run_resource_forecast',prior_corrected_budget_ns=prefix,forecast_ns=forecast,whole_stage_elapsed_ns=time.perf_counter_ns()-started,aggregate_limit_ns=limit,targeted_stop=False,exit_code=4)
  (meta/f'supervisor-{stage}-result.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(v),flush=True);raise SystemExit(4)
assert prefix+time.perf_counter_ns()-started+reserve<limit
command=[str(Path('.venv/bin/python').absolute()),str(meta/'stage.py'),str(root),stage]
log=meta/f'{stage}.log';assert not log.exists()
with log.open('w') as stream:
 child=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT)
 start=dict(schema_version=1,kind='operator_budget_supervision_v1',stage=stage,pid=child.pid,exact_command=command,started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),prior_corrected_budget_ns=prefix,aggregate_limit_ns=limit,shutdown_reserve_ns=reserve,forecast_ns=forecast,initial_suite_forecast='unknown; public transaction gates and aggregate watchdog active' if stage=='development' else 'four times maximum measured development suite duration plus metadata preparation, each with1.5 safety')
 (meta/f'supervisor-{stage}.json').write_text(json.dumps(start,indent=2)+'\n');print('START',json.dumps(start),flush=True)
 stop=False
 while child.poll() is None:
  if prefix+time.perf_counter_ns()-started>=limit-reserve:
   child.send_signal(signal.SIGINT);stop=True;print('TARGETED SIGINT aggregate budget boundary',child.pid,flush=True);break
  time.sleep(.5)
 code=child.wait()
value=dict(start,whole_stage_elapsed_ns=time.perf_counter_ns()-started,exit_code=code,targeted_stop=stop,accounting_note='Genuine outer monotonic duration includes preparation/closure/producer; do not add overlapping internal clocks. Interrupted scientific owner tails remain unknown.')
(meta/f'supervisor-{stage}-result.json').write_text(json.dumps(value,indent=2)+'\n');print('END',json.dumps(value),flush=True)
raise SystemExit(0 if code==0 else 4)
