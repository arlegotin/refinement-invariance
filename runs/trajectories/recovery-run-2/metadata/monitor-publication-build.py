import json,subprocess,time,datetime,os,signal
from pathlib import Path
meta=Path('runs/trajectories/recovery-run-2/metadata').resolve();root=meta.parent;pid=76312
input_path=root/'report-input-001/report-input.json';operation=root/'publication/report-operation.json'
expected='/opt/homebrew/Cellar/python@3.12/3.12.9/Frameworks/Python.framework/Versions/3.12/Resources/Python.app/Contents/MacOS/Python runs/trajectories/recovery-run-2/metadata/publish-report.py runs/trajectories/recovery-run-2'
def identity():
 r=subprocess.run(['ps','-ww','-p',str(pid),'-o','command='],capture_output=True,text=True)
 if r.returncode!=0:return None
 launch=subprocess.run(['ps','-p',str(pid),'-o','lstart='],capture_output=True,text=True)
 return dict(command=r.stdout.strip(),launch=launch.stdout.strip()) if launch.returncode==0 else None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
initial=identity();assert initial is not None and initial['command']==expected,initial
assert input_path.is_file() and not operation.exists();started=time.monotonic_ns();threshold=605000000000
record=dict(schema_version=1,kind='operator_metadata_phase_monitor_v1',pid=pid,identity=initial,phase='initial build_trajectory_report',started_utc=now(),observed_threshold_ns=threshold,api_allowance_ns=600000000000,detection_grace_ns=5000000000,phase_guards=['frozen input exists','publication/report-operation.json remains absent','exact PID command and launch time unchanged'],scope='genuine monotonic observation lower bound only; not an API operation receipt or scientific receipt')
(meta/'publication-build-monitor.json').write_text(json.dumps(record,indent=2)+'\n');print('START',json.dumps(record),flush=True)
status=None;signaled=False
while True:
 current=identity()
 if current is None:status='process_exited_naturally';break
 if current!=initial:status='identity_changed_no_signal';break
 if operation.exists():status='build_operation_receipt_published_no_signal';break
 elapsed=time.monotonic_ns()-started
 if elapsed>=threshold:
  if identity()!=initial:status='identity_changed_at_boundary_no_signal';break
  if operation.exists():status='build_operation_receipt_published_at_boundary_no_signal';break
  assert input_path.is_file();os.kill(pid,signal.SIGINT);signaled=True;status='same_build_observed_over_600s_targeted_sigint';break
 time.sleep(1)
result=dict(record,status=status,finished_utc=now(),observed_elapsed_lower_bound_ns=time.monotonic_ns()-started,signal_sent=signaled,report_operation_exists=operation.exists(),note='No receipt is manufactured. A published build receipt ends this monitor before any later audit/regeneration deadline can be targeted.')
(meta/'publication-build-monitor-result.json').write_text(json.dumps(result,indent=2)+'\n');print('END',json.dumps(result),flush=True)
