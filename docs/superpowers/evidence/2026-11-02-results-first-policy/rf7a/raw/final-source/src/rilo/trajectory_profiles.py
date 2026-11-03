"""Fresh sequential RSS probes and explicit nonrecursive resource receipts."""
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns

import numpy as np


def resource_receipt(config,root,discovery,*,elapsed_ns,accounting_complete,prior_storage_bytes=0,prior_peak_rss_bytes=0,resource_provision=None):
    from .runner import _memory_admission, _storage_bytes, _whole_peak
    if config['schema_version']==2:
        return _resource_receipt_v2(config,root,resource_provision,elapsed_ns,accounting_complete,prior_peak_rss_bytes)
    memory=_memory_admission(config,discovery);peak=max(_whole_peak(),prior_peak_rss_bytes)
    storage=_storage_bytes(Path(root))+prior_storage_bytes
    memory_ok=peak<=memory['allowance_bytes']
    storage_ok=storage+65536<=config['resources']['storage_budget_bytes']
    runtime_ok=elapsed_ns+1000000000<=config['resources']['runtime_budget_seconds']*1e9
    reasons=[]
    if not memory_ok:reasons.append('measured peak exceeds memory allowance')
    if not storage_ok:reasons.append('retained artifacts exceed storage allowance')
    if not runtime_ok:reasons.append('cumulative execution exceeds runtime allowance')
    if not accounting_complete:reasons.append('incomplete physical accounting cannot certify resource ceilings')
    return dict(schema_version=1,status='resource_blocked' if reasons else 'passed',reasons=reasons,
        memory_admission=memory,peak_rss_bytes=peak,storage_bytes=storage,elapsed_ns=elapsed_ns,
        memory_satisfied=memory_ok,storage_satisfied=storage_ok,runtime_satisfied=runtime_ok,
        accounting_complete=accounting_complete,final_receipt_reserved_bytes=65536,
        final_receipt_reserved_ns=1000000000)


TERMINAL_EXCLUSION='terminal_seal_preparation_and_write'


def check_terminal_capacity(provision,observation,root):
    """Keep the existing 64KiB terminal bound on its actual filesystem."""
    from .trajectory_execution_scope import TrajectoryResourceStop
    device=Path(root).stat().st_dev
    fs=next(f for f in provision['filesystems'] if f['device']==device)
    current=next(f for f in observation['filesystems'] if f['device']==device)
    if (current['occupied_bytes']+65536>fs['envelope_bytes'] or
            current['free_bytes']<max(65536,current['remaining_planned_bytes'])+fs['free_bytes']-fs['permitted_growth_bytes']):
        raise TrajectoryResourceStop('terminal storage headroom exhausted')


def _resource_receipt_v2(config,root,ref,elapsed,complete,prior_peak):
    from .resource_provision import _require_resource_provision_v2,observe_resources
    from .runner import _whole_peak
    if ref is None:raise ValueError('results-first resource receipt requires provision')
    provision=_require_resource_provision_v2(ref,config=config,live=True)
    observed=observe_resources(provision)
    peak=max(_whole_peak(),observed['whole_run_peak_rss_bytes'],prior_peak)
    memory_ok=peak<=provision['memory']['allowance_bytes']
    storage_ok=observed['storage_satisfied']
    from .trajectory_execution_scope import TrajectoryResourceStop
    try:check_terminal_capacity(provision,observed,root)
    except TrajectoryResourceStop:storage_ok=False
    reasons=[]
    if not memory_ok:reasons.append('measured peak exceeds memory allowance')
    if not storage_ok:reasons.append('retained artifacts exceed storage allowance')
    if not complete:reasons.append('incomplete physical accounting cannot certify resource ceilings')
    return dict(schema_version=2,kind='trajectory_resource_receipt_v2',execution_policy=config['execution_policy'],
        resource_provision=ref,status='resource_blocked' if reasons else 'passed',reasons=reasons,
        memory_admission=provision['memory'],peak_rss_bytes=peak,storage_bytes=sum(f['occupied_bytes'] for f in observed['filesystems']),
        filesystems=observed['filesystems'],elapsed_ns=elapsed,memory_satisfied=memory_ok,storage_satisfied=storage_ok,
        accounting_complete=complete,final_receipt_reserved_bytes=65536,terminal_exclusion=TERMINAL_EXCLUSION)


def validate_resource_receipt(value,config,*,source_tree_hash=None):
    return _validate_resource_receipt(value,config,source_tree_hash=source_tree_hash)


def _validate_resource_receipt(value,config,*,source_tree_hash=None,report_read=None):
    """Independent cold derivation of every results-first safety outcome."""
    from .configuration import fields
    from .resource_provision import _read_resource_provision,_integer
    from .artifacts import IntegrityError
    from .trajectory_config import validate_trajectory_config
    config=validate_trajectory_config(config)
    if config['schema_version']!=2:raise IntegrityError('new resource receipt cannot wrap capped config')
    fields(value,{'schema_version','kind','execution_policy','resource_provision','status','reasons','memory_admission',
        'peak_rss_bytes','storage_bytes','filesystems','elapsed_ns','memory_satisfied','storage_satisfied','accounting_complete',
        'final_receipt_reserved_bytes','terminal_exclusion'},'trajectory resource receipt v2')
    if (type(value['schema_version']) is not int or value['schema_version']!=2 or value['kind']!='trajectory_resource_receipt_v2' or
        value['execution_policy']!=config['execution_policy'] or value['terminal_exclusion']!=TERMINAL_EXCLUSION or
        type(value['final_receipt_reserved_bytes']) is not int or value['final_receipt_reserved_bytes']!=65536):raise IntegrityError('resource receipt version/policy/boundary changed')
    provision=_read_resource_provision(value['resource_provision'],config=config,report_read=report_read)
    if source_tree_hash is not None and provision['source_tree_hash']!=source_tree_hash:raise IntegrityError('resource/source mismatch')
    if value['memory_admission']!=provision['memory']:raise IntegrityError('memory allowance changed')
    for key in ('peak_rss_bytes','storage_bytes','elapsed_ns'):_integer(value[key],key)
    for key in ('memory_satisfied','storage_satisfied','accounting_complete'):
        if type(value[key]) is not bool:raise IntegrityError('nonboolean resource status')
    if not isinstance(value['filesystems'],list):raise IntegrityError('filesystem observations required')
    devices=[];storage_ok=True;occupied=0
    for observed in value['filesystems']:
        fields(observed,{'device','occupied_bytes','free_bytes','remaining_planned_bytes','storage_satisfied'},'observed filesystem')
        for key in ('device','occupied_bytes','free_bytes','remaining_planned_bytes'):_integer(observed[key],key)
        devices.append(observed['device']);occupied+=observed['occupied_bytes']
        fs=next((f for f in provision['filesystems'] if f['device']==observed['device']),None)
        if fs is None:raise IntegrityError('undeclared observed filesystem')
        remaining=max(0,fs['planned_growth_bytes']-max(0,observed['occupied_bytes']-fs['occupied_bytes']))
        satisfied=(observed['occupied_bytes']<=fs['envelope_bytes'] and
            observed['free_bytes']>=remaining+fs['free_bytes']-fs['permitted_growth_bytes'])
        if observed['remaining_planned_bytes']!=remaining or type(observed['storage_satisfied']) is not bool or observed['storage_satisfied']!=satisfied:
            raise IntegrityError('filesystem outcome arithmetic changed')
        storage_ok=storage_ok and satisfied
    if sorted(devices)!=sorted(f['device'] for f in provision['filesystems']):raise IntegrityError('filesystem coverage changed')
    # Terminal publication lives on the artifact root's provisioned device.
    from .trajectory_execution_scope import TrajectoryResourceStop
    try:check_terminal_capacity(provision,{'filesystems':value['filesystems']},config['artifact_root'])
    except TrajectoryResourceStop:storage_ok=False
    memory_ok=value['peak_rss_bytes']<=provision['memory']['allowance_bytes'];reasons=[]
    if not memory_ok:reasons.append('measured peak exceeds memory allowance')
    if not storage_ok:reasons.append('retained artifacts exceed storage allowance')
    if not value['accounting_complete']:reasons.append('incomplete physical accounting cannot certify resource ceilings')
    if (value['storage_bytes']!=occupied or value['memory_satisfied']!=memory_ok or value['storage_satisfied']!=storage_ok or
        value['reasons']!=reasons or value['status']!=('resource_blocked' if reasons else 'passed')):
        raise IntegrityError('resource outcome differs from observations')
    return value


def _worker(request):
    # Every baseline/method child has exactly the same import/setup policy.
    from . import trajectories
    from .trajectory_tasks import BatchView
    from .trajectory_engine import initial_pair, advance_pair
    batch=BatchView(np.array(request['X'],dtype=np.float64),np.array(request['Y'],dtype=np.float64))
    rewrites=tuple((np.array(s,dtype=np.float64),{}) for s in request['rewrites'])
    multiplier=1 if sys.platform=='darwin' else 1024
    baseline=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    began=perf_counter_ns();costs=None
    def boundary():
        limits=request.get('resource_slice')
        if limits is not None and (('runtime_ns' in limits and perf_counter_ns()-began>=limits['runtime_ns']) or
                resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*multiplier>limits['memory_bytes']):
            from .trajectory_execution_scope import TrajectoryResourceStop
            raise TrajectoryResourceStop('calibration child resource slice exhausted')
    boundary()
    if request['method'] is not None:
        method=request['method']
        if method['family']=='direct':
            from .trajectory_native import least_squares
            try: costs=least_squares(batch,method['driver']).metadata
            except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError) as error:
                costs=dict(status='failure',reason=type(error).__name__+': '+str(error))
        else:
            state=initial_pair(batch,method,request['numerics'])
            for event in advance_pair(batch,method,request['numerics'],request['horizon'],
                                  request['milestones'],rewrites,state):
                if event['kind'] in ('work_start','work_end'):boundary()
            costs=state['costs']
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(pid=os.getpid(),dimension=batch.X.shape[0],peak_rss_bytes=int(peak*multiplier),
        baseline_rss_bytes=int(baseline*multiplier),elapsed_ns=perf_counter_ns()-began,
        collector='resource.getrusage(RUSAGE_SELF).ru_maxrss',costs=costs)


def _fresh_child(request,timeout):
    start=perf_counter_ns()
    result=subprocess.run([sys.executable,'-m','rilo.trajectory_profiles'],input=json.dumps(request,allow_nan=False),
                          text=True,capture_output=True,check=True,timeout=timeout)
    value=json.loads(result.stdout);value['outer_elapsed_ns']=perf_counter_ns()-start
    return value


def collect_trajectory_profiles(config):
    """Dedicated calibration only; never a statistical suite observation."""
    from .trajectory_config import validate_trajectory_config
    config=validate_trajectory_config(config)
    from .trajectory_evidence import _legacy_cached_stage
    cached=_legacy_cached_stage(config,Path(config['artifact_root'])/'calibration.json','trajectory_calibration_v1')
    if cached is not None:return cached[1]
    from .trajectory_execution_scope import _open_stage_execution
    with _open_stage_execution(config,purpose="calibration",operation_kind="calibration") as execution:
        return _collect_trajectory_profiles_in_execution(config,execution)


def _collect_trajectory_profiles_in_execution(config,execution):
    from .trajectories import rewrite_provider
    from .trajectory_tasks import generate_regression_case
    from .trajectory_config import validate_trajectory_config
    from .trajectory_evidence import begin_producer_attempt
    from .trajectory_protocol import preflight_execution
    config=validate_trajectory_config(config)
    if not config['resources']['profiling']['enabled']:raise ValueError('dedicated calibration only')
    pointer=Path(config['artifact_root'])/'calibration.json'
    if pointer.exists():
        from .configuration import read_json
        from .trajectory_evidence import read_stage_receipt
        saved,_=read_stage_receipt(read_json(pointer),'trajectory_calibration_v1')
        if saved['provenance']!=execution.provenance:raise ValueError('cached calibration provenance changed')
        return saved
    started=execution.started;attempt=execution.attempt
    config=execution.config;prov=execution.provenance;evidence=execution.evidence;admission=execution.admission
    records=[];complete=True
    calibration_suite=config['suite_ids'][0] if config['execution_scope']=='fixture' else 10000000
    if not {0,16}<=set(config['stratum_ids']):raise ValueError('calibration requires declared profiling strata 0 and 16')
    for sid in (0,16):
        execution.fresh(config);execution.check_boundary("data")
        data=generate_regression_case(config,dict(run_id=config['run_id'],replication_id=config['replication_id'],
            stage='development',suite_id=calibration_suite,stratum_id=sid,data_repetition_id=0))
        provider=rewrite_provider(config,data.descriptor)
        request=dict(X=data.task.X.tolist(),Y=data.task.Y.tolist(),method=None,numerics=config['numerics'],
            horizon=config['horizon']['gradient_evaluations'],milestones=config['rewrites']['milestones'],
            rewrites=[provider(i)[0].tolist() for i in range(3)])
        for method in (None,*config['method_configs']):
            request['method']=method
            execution.check_boundary('child_start')
            remaining=None if execution.results_first else execution.remaining_ns/1e9
            request['resource_slice']=dict(memory_bytes=execution.memory)
            if not execution.results_first:request['resource_slice']['runtime_ns']=execution.remaining_ns
            child_start=perf_counter_ns()
            try:
                if remaining is not None and remaining<=0:raise subprocess.TimeoutExpired('trajectory calibration',0)
                measured=_fresh_child(request,remaining)
            except (subprocess.SubprocessError,OSError,ValueError) as error:
                complete=False
                measured=dict(status='failure',failure_reason=type(error).__name__+': '+str(error),
                    pid=None,dimension=data.task.X.shape[0],peak_rss_bytes=None,baseline_rss_bytes=None,
                    elapsed_ns=None,outer_elapsed_ns=perf_counter_ns()-child_start,collector=None,costs=None)
            if measured.get('peak_rss_bytes') is not None:execution.observe_peak(measured['peak_rss_bytes'])
            execution.check_boundary('child_end')
            if not complete:
                from .trajectory_execution_scope import TrajectoryResourceStop
                raise TrajectoryResourceStop('calibration child did not complete; cost remains lower bound')
            records.append(dict(method_id=None if method is None else method['method_id'],**measured))
    execution.publication()
    gate=resource_receipt(config,config['artifact_root'],evidence['discovery'],
        elapsed_ns=admission.get('prior_scientific_elapsed_ns',0)+perf_counter_ns()-started,accounting_complete=complete,
        resource_provision=admission.get('resource_provision'),
        prior_storage_bytes=admission.get('prior_retained_artifact_bytes',0),
        prior_peak_rss_bytes=max([admission.get('prior_peak_rss_bytes',0)]+[r['peak_rss_bytes'] for r in records if r['peak_rss_bytes'] is not None]))
    return dict(schema_version=1,kind='trajectory_calibration_v1',resource_gate=gate,claim_eligible=False,
        provenance=prov,admission=admission,execution_scope='calibration',suite_id=calibration_suite,
        coverage=dict(dimensions=[2,8],stratum_ids=[0,16],
            policy='fresh sequential children; identical imports and batch/rewrite construction',
            limitation='representative RSS measurements, not an OS hard ceiling or population-wide bound'),
        profiles=records,attempt=attempt,elapsed_ns=perf_counter_ns()-started)


if __name__=='__main__':
    print(json.dumps(_worker(json.load(sys.stdin)),allow_nan=False))
