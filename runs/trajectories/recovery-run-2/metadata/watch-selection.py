import json,subprocess,time,os,signal,datetime
from pathlib import Path
meta=Path(__file__).resolve().parent;pid=56103
prefix=26927503293+9972974125+105798237542+107417941333
began=time.perf_counter_ns();p=subprocess.run(['ps','-p',str(pid),'-o','etime=','-o','command='],text=True,capture_output=True,check=True)
timeword,command=p.stdout.strip().split(None,1)
assert command.endswith('metadata/stage.py runs/trajectories/recovery-run-2 selection')
parts=timeword.replace('-',':').split(':');secs=sum(int(x)*m for x,m in zip(reversed(parts),(1,60,3600,86400)))
upper=(secs+2)*10**9
start=dict(schema_version=1,kind='operator_budget_supervision_v1',stage='selection',pid=pid,exact_command=command,attached_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),prior_corrected_budget_ns=prefix,initial_process_elapsed_upper_ns=upper,initial_elapsed_policy='ps elapsed rounded to seconds plus two-second conservative margin; not an exact scientific receipt',aggregate_limit_ns=7200000000000,shutdown_reserve_ns=30*10**9)
path=meta/'supervisor-selection.json';assert not path.exists();path.write_text(json.dumps(start,indent=2)+'\n');print('WATCHDOG INSTALLED',json.dumps(start),flush=True)
stop=False
while True:
 q=subprocess.run(['ps','-p',str(pid),'-o','command='],text=True,capture_output=True)
 if q.returncode!=0 or not q.stdout.strip():break
 assert q.stdout.strip()==command,'PID identity changed; no signal sent'
 if prefix+upper+time.perf_counter_ns()-began>=7200000000000-30*10**9:
  os.kill(pid,signal.SIGINT);stop=True;print('TARGETED SIGINT aggregate budget boundary',flush=True);break
 time.sleep(1)
result=dict(start,watchdog_elapsed_ns=time.perf_counter_ns()-began,stage_elapsed_upper_ns=upper+time.perf_counter_ns()-began,targeted_stop=stop,accounting_note='Supervisor bound includes stage preparation/closure and producer; do not add those overlapping stage costs again.')
(meta/'supervisor-selection-result.json').write_text(json.dumps(result,indent=2)+'\n');print('WATCHDOG END',json.dumps(result),flush=True)
