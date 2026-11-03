"""Suite-only trajectory inference with retained resamples and SD-only planning.

These numeric kernels do not open stores, discover sources or select methods.
The historical controller supplies the complete, ordered planned denominator.
"""
import math
from time import perf_counter_ns
import numpy as np
from .analysis import paired_interval, choose_suite_count, bootstrap_interval, validate_bootstrap_budget, _moments, _differences
from .generators import child_rng
from .execution_policy import require_execution_supported, policy_for_config
from pathlib import Path
from .provenance import digest

ENDPOINT_STREAMS={'primary':10,'final_risk':11,'D':12,'pilotSD':13}


def bootstrap_spec(config, endpoint, *, suite_id=0):
    """Use the actual stage word, never legacy phase='trajectories' (word6)."""
    return dict(run_id=config['run_id'],replication_id=config['replication_id'],
                phase='stress' if config['stage']=='frontier' else config['stage'],
                suite_id=suite_id,stratum_id=0,data_repetition_id=0,
                stream_id=ENDPOINT_STREAMS[endpoint])


def bootstrap_budget(config):
    b=config['statistics']['bootstrap']
    if not policy_for_config(config).wall_clock_termination:
        from .trajectory_config import validate_trajectory_config
        validate_trajectory_config(config)
        return dict(completion_policy='endpoint_mc_precision_v1',batch_resamples=b['resamples_per_batch'],
                    min_batches=b['min_batches'],max_memory_bytes=b['memory_bytes'])
    require_execution_supported(config)
    # Tiny fixtures explicitly permit 2..3: use the existing kernel's minimum3.
    budget=dict(batch_resamples=b['resamples_per_batch'],min_batches=max(3,b['min_batches']),
                max_batches=b['max_batches'],max_resamples=b['max_resamples'],
                max_wall_seconds=b['max_seconds'],max_memory_bytes=b['memory_bytes'])
    validate_bootstrap_budget(budget)
    if budget['min_batches']*budget['batch_resamples']>budget['max_resamples']:
        raise ValueError('bootstrap resample ceiling cannot supply the minimum independent batches')
    return budget


def pilot_sd(differences, config):
    """One prefix check, stream13 only. Returns JSON and read-only SD samples.

    n enters the suite slot to distinguish the initial/expanded checks; each
    check starts repetition0. No sign, mean, coverage simulation or stream14.
    """
    from .execution_policy import require_trajectory_producer
    require_trajectory_producer(config)
    if config['schema_version']==2:return _pilot_sd_v2(differences,config)
    a=_differences(differences);settings=config['statistics']['pilot'];n=len(a)
    if config['stage']!='pilot' or n not in (settings['initial_suites'],settings['max_suites']):
        raise ValueError('pilot requires an exact initial or maximum prefix')
    _,sd,degenerate=_moments(a);scale=max(float(np.max(np.abs(a))),1e-300)
    spec=bootstrap_spec(config,'pilotSD',suite_id=n);samples=[];began=perf_counter_ns()
    budget=bootstrap_budget(config);reason=None
    for repetition in range(settings['bootstrap_resamples']):
        if (perf_counter_ns()-began)/1e9>=budget['max_wall_seconds']:
            reason='runtime_budget';break
        if 32*n+32*(len(samples)+1)>budget['max_memory_bytes']:
            reason='memory_budget';break
        rng,_=child_rng('bootstrap',**spec,repetition_id=repetition)
        samples.append(float(np.std((a/scale)[rng.integers(0,n,size=n)],ddof=1))*scale)
    draws=np.array(samples,dtype=np.float64);draws.setflags(write=False)
    bounds=np.quantile(draws,[.025,.975]).tolist() if len(draws) else [None,None]
    complete=len(draws)==settings['bootstrap_resamples']
    relative=(bounds[1]-bounds[0])/(2*sd) if complete and sd>0 else None
    precision=bool(complete and not degenerate and relative<=settings['relative_sd_half_width'])
    upper=max(sd,bounds[1]) if complete else None
    minimum=2 if config['execution_scope']=='fixture' else 8
    required=None
    if precision:
        try:required=choose_suite_count(upper,config['statistics']['h'],minimum=minimum)
        except ValueError:reason='required_n_outside_seed_capacity'
    cap=2 if config['execution_scope']=='fixture' else 32
    planning=('feasible' if required is not None and required<=cap else 'sample_size_infeasible') if precision else 'sd_precision_unresolved'
    return dict(schema_version=1,used_suites=n,sd=sd,sd_interval=bounds,sd_upper=upper,
        degenerate=degenerate,relative_half_width=relative,sd_precision_satisfied=precision,
        expand_for_sd=not precision and complete and n<settings['max_suites'],
        required_n=required,planning_status=planning,resource_reason=reason,
        rng_spec=spec,repetition_range=[0,len(draws)-1] if len(draws) else None,
        resamples=len(draws),elapsed_ns=perf_counter_ns()-began),draws


def _pilot_sd_v2(differences,config,*,boundary=None):
    """Complete one reachable SD work unit; physical failure yields no authority."""
    from .trajectory_config import validate_trajectory_config
    from .trajectory_planning import next_pilot_prefix
    validate_trajectory_config(config,expected_stage='pilot')
    a=_differences(differences);n=len(a);settings=config['statistics']['pilot']
    count=settings['initial_suites'];interval=tuple(settings['suite_range'])
    while count<n:
        following=next_pilot_prefix(count,precision_satisfied=False,suite_range=interval)
        if following is None:break
        count=following
    if n!=count:raise ValueError('pilot requires a reachable complete prefix')
    began=perf_counter_ns();spec=bootstrap_spec(config,'pilotSD',suite_id=n)
    _,sd,degenerate=_moments(a);scale=max(float(np.max(np.abs(a))),1e-300)
    total=settings['bootstrap_resamples'];reason=None
    samples=np.empty(0,dtype=np.float64)
    if 32*n+32*total>config['statistics']['bootstrap']['memory_bytes']:
        reason='memory_budget'
    else:
        from .trajectory_execution_scope import TrajectoryResourceStop
        samples=np.empty(total,dtype=np.float64)
        try:
            for repetition in range(total):
                if boundary is not None:boundary('pilot_sd_repetition')
                rng,_=child_rng('bootstrap',**spec,repetition_id=repetition)
                samples[repetition]=float(np.std((a/scale)[rng.integers(0,n,size=n)],ddof=1))*scale
        except TrajectoryResourceStop as error:
            reason=str(error);samples=np.empty(0,dtype=np.float64)
    if reason is not None:
        result=_failed_pilot_sd_v2(config,n,reason=reason,resource=True)
    else:
        bounds=np.quantile(samples,[.025,.975]).tolist()
        relative=(bounds[1]-bounds[0])/(2*sd) if sd>0 else None
        precise=bool(not degenerate and relative<=settings['relative_sd_half_width'])
        upper=max(sd,bounds[1]);required=None
        if precise:
            try:required=choose_suite_count(upper,config['statistics']['h'],minimum=2 if config['execution_scope']=='fixture' else 8)
            except ValueError:reason='required_n_outside_seed_capacity'
        following=next_pilot_prefix(n,precision_satisfied=precise,suite_range=interval)
        capacity=2 if config['execution_scope']=='fixture' else 1000000
        status=('resource_limited' if reason else 'confirmation_namespace_exhausted' if precise and required>capacity else
                'feasible' if precise else 'sd_precision_unresolved' if following is not None else 'pilot_namespace_exhausted')
        result=dict(schema_version=2,used_suites=n,prefix_complete=True,sd_samples_complete=True,sd=sd,
            sd_interval=bounds,sd_upper=upper,degenerate=degenerate,relative_half_width=relative,
            sd_precision_satisfied=precise,expand_for_sd=following is not None,required_n=required,
            planning_status=status,resource_reason=reason,rng_spec=spec,repetition_range=[0,total-1],resamples=total)
    samples.setflags(write=False);result['elapsed_ns']=perf_counter_ns()-began
    return result,samples


def _failed_pilot_sd_v2(config,n,*,reason=None,resource=False):
    return dict(schema_version=2,used_suites=n,prefix_complete=False,sd_samples_complete=False,
        sd=None,sd_interval=[None,None],sd_upper=None,degenerate=None,relative_half_width=None,
        sd_precision_satisfied=False,expand_for_sd=False,required_n=None,
        planning_status='resource_limited' if resource else 'missing_or_failed_primary_rows',resource_reason=reason,
        rng_spec=bootstrap_spec(config,'pilotSD',suite_id=n),repetition_range=None,resamples=0,elapsed_ns=0)


def infer_endpoints(values,config,*,samples_root=None,source_tree_hash=None,protocol_hash=None,boundary=None):
    """Compute all three prespecified intervals; never select a favorable subset."""
    from .execution_policy import require_trajectory_producer
    require_trajectory_producer(config)
    if set(values)!={'primary','final_risk','D'}:
        raise ValueError('requires primary, final risk and D planned suite vectors')
    n=config['statistics']['fixed_n']
    if n is None or any(len(v)!=n for v in values.values()):
        raise ValueError('inference requires the exact fixed N denominator')
    results_first=not policy_for_config(config).wall_clock_termination
    if results_first and (samples_root is None or source_tree_hash is None or protocol_hash is None):
        raise ValueError('results-first inference requires owned sample root/source/protocol identity')
    if results_first:
        budget=bootstrap_budget(config)
        if 40*n+48*budget['batch_resamples']+32768>budget['max_memory_bytes']:
            raise MemoryError('inference input/index/sort scratch exceeds working allowance')
    began=perf_counter_ns();endpoints={};arrays={};complete=True
    for name,vector in values.items():
        missing=any(v is None or not isinstance(v,(float,int)) or not math.isfinite(v) for v in vector)
        if missing:
            complete=False;endpoints[name]=dict(student_t=None,bootstrap=None,status='missing_or_failed_primary_rows')
            if not results_first:arrays[name]=np.empty(0,dtype=np.float64)
            continue
        t=paired_interval(np.array(vector,dtype=np.float64),config['statistics']['confidence'])
        if results_first:
            from .bootstrap_samples import BootstrapSamples
            from .analysis import bootstrap_interval_results_first
            budget=bootstrap_budget(config)
            samples=BootstrapSamples(Path(samples_root)/name,identity=dict(configuration_hash=digest(config),
                source_tree_hash=source_tree_hash,protocol_hash=protocol_hash,endpoint=name,rng_spec=bootstrap_spec(config,name)),
                memory_bytes=budget['max_memory_bytes'])
            boot=bootstrap_interval_results_first(np.array(vector,dtype=np.float64),rng_spec=bootstrap_spec(config,name),
                h=config['statistics']['h'],samples=samples,batch_resamples=budget['batch_resamples'],
                min_batches=budget['min_batches'],boundary=boundary)
        else:
            retained=[]
            boot=bootstrap_interval(np.array(vector,dtype=np.float64),rng_spec=bootstrap_spec(config,name),
                                    h=config['statistics']['h'],budget=bootstrap_budget(config),samples_sink=retained.append)
            arrays[name]=retained[0]
        endpoints[name]=dict(student_t=t,bootstrap=boot,status=boot['status'])
    primary=endpoints['primary'];t=primary['student_t'];b=primary['bootstrap']
    resolved=complete and b['mc_precision_satisfied']
    guardrails_resolved=complete and all(e['bootstrap']['mc_precision_satisfied'] and not e['student_t']['degenerate'] for name,e in endpoints.items() if name!='primary')
    degenerate=complete and t['degenerate']
    precision=bool(resolved and not degenerate and t['half_width']<=config['statistics']['h'])
    positive=bool(precision and t['upper']<0 and b['upper']<0)
    material=bool(positive and t['upper']<-config['statistics']['materiality'] and b['upper']<-config['statistics']['materiality'])
    status=('missing_or_failed_primary_rows' if not complete else 'degenerate_unresolved' if degenerate
            else 'mc_precision_unresolved' if not resolved else 'precision_unresolved' if not precision
            else 'positive_pending_replication' if positive else 'nonpositive')
    final=endpoints['final_risk'];d=endpoints['D']
    return dict(schema_version=2 if results_first else 1,planned_n=n,complete=complete,endpoints=endpoints,
        effective_bootstrap_budget=bootstrap_budget(config),primary_positive=positive,material=material,
        precision_satisfied=precision,guardrails_resolved=guardrails_resolved,claim_status=status,
        final_risk_regression=bool(final['student_t'] and final['student_t']['mean']>0),
        reduced_rewrite_penalty_support=bool(positive and not d['student_t']['degenerate'] and d['bootstrap']['mc_precision_satisfied'] and d['student_t']['upper']<0 and d['bootstrap']['upper']<0),
        elapsed_ns=perf_counter_ns()-began),arrays
