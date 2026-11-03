"""Batch-only paired optimizer state machine. Yield evidence; never call an oracle.

The caller consumes events outside the learner core. No callback, task descriptor,
T, covariance, seed generator, population metric or stopping target enters here.
"""
import copy
from time import perf_counter_ns

import numpy as np

from .circuits import Circuit
from .trajectory_tasks import BatchView
from .trajectory_steps import field_step, dense_gd_step, training_point, rewrite_with_diagnostics
from .trajectory_native import initial_native_state, native_step
from .trajectory_artifacts import model_product

ARMS=('rewritten','unrewritten')
SUCCESS={'completed','converged','budget_exhausted'}
COST_FIELDS=('elapsed_ns','gradient_evaluations','combined_evaluations','objective_only_evaluations',
    'objective_evaluations','rejected_trials','recovery_elapsed_ns','replayed_gradient_evaluations')


def initial_pair(batch,method,numerics):
    if type(batch) is not BatchView: raise ValueError('engine accepts only BatchView')
    models={}; optimizers={}
    for arm in ARMS:
        I=np.eye(batch.X.shape[0]); mid=method['method_id']
        opt=dict(schema_version=1,accepted_updates=0,numerics=copy.deepcopy(numerics))
        if mid in ('dense_adam','dense_lbfgs'):
            model=initial_native_state(I,method,numerics);opt=None
        elif mid=='dense_gd': model=I
        else: model=Circuit([I,I],[.5,.5])
        models[arm]=model;optimizers[arm]=opt
    return dict(models=models,optimizers=optimizers,active_arm='rewritten',
        progress={a:dict(gradient_evaluations=0,curve_points=0,event_index=0,status='running',
            failure_reason=None,diagnostics=dict(events=[],timing_ns=dict(gradient=0,objective_trial=0,context=0,rewrite=0),
                                               accounting=dict(status='exact',reason=None))) for a in ARMS},
        costs={a:dict.fromkeys(COST_FIELDS,0) for a in ARMS})


def charge(state,arm,diagnostics,elapsed,*,replay=False):
    c=state['costs'][arm];p=state['progress'][arm]
    g=diagnostics['gradient_evaluations'];o=diagnostics['objective_evaluations']
    c['elapsed_ns']+=elapsed
    c['combined_evaluations']+=g;c['objective_evaluations']+=o
    c['objective_only_evaluations']+=o-g
    c['rejected_trials']+=diagnostics.get('rejected_trials',0)
    if replay:
        c['replayed_gradient_evaluations']+=g;c['recovery_elapsed_ns']+=elapsed
    else:
        c['gradient_evaluations']+=g;p['gradient_evaluations']+=g
    windows=p['diagnostics']['timing_ns']
    for name in ('gradient','objective_trial','context'):
        windows[name]+=diagnostics.get('timing_ns',{}).get(name,0)
    windows['context']+=max(0,elapsed-diagnostics.get('timing_ns',{}).get('total',elapsed))


def _curve(state,arm,budget,W,diagnostics):
    state['progress'][arm]['curve_points']=budget
    return dict(kind='curve',arm=arm,budget=budget,W=W.copy(),diagnostics=copy.deepcopy(diagnostics))


def advance_pair(batch,method,numerics,horizon,milestones,rewrites,state,*,recovered_points=None):
    """Yield work_start/work_end/curve/checkpoint events, mutating bounded state.

    rewrites is a precomputed tuple of (finite S, finite seed diagnostics), shared
    by both arms. recovered_points contains a rebuilt already-charged ordinary
    TrainingPoint only for a validated outstanding rewrite transaction.
    Checkpoint events occur at 32-gradient crossings, committed rewrites and
    terminal boundaries. The cost journal retains work between these boundaries.
    """
    if type(batch) is not BatchView: raise ValueError('engine accepts only BatchView')
    if type(horizon) is not int or not 1<=horizon<=128: raise ValueError('invalid horizon')
    if len(milestones)>3 or milestones!=sorted(set(milestones)) or any(type(k) is not int or not 0<k<horizon for k in milestones):
        raise ValueError('invalid rewrite schedule')
    if len(rewrites)!=len(milestones): raise ValueError('one fixed rewrite per event')
    recovered_points={} if recovered_points is None else recovered_points
    native=method['method_id'] in ('dense_adam','dense_lbfgs')
    Lx=float(np.linalg.eigvalsh(batch.X@batch.X.T/batch.X.shape[1])[-1])
    if not np.isfinite(Lx) or Lx<=0: raise ValueError('training covariance requires positive finite Lx')
    eta=method.get('rate',1.)/Lx
    for arm in ARMS:
        state['active_arm']=arm;p=state['progress'][arm]
        if p['status']!='running': continue
        while p['gradient_evaluations']<horizon or 'transaction' in p['diagnostics']:
            point=recovered_points.pop(arm,None)
            model=state['models'][arm];old_W=model_product(model)
            k=p['gradient_evaluations'];idx=p['event_index']
            if point is None and idx<len(milestones) and k>=milestones[idx]:
                # Factor intervention uses the next ordinary gradient exactly once.
                while idx<len(milestones) and k>=milestones[idx]:
                    S,seed=rewrites[idx]
                    event=dict(milestone=milestones[idx],boundary_budget=k,**copy.deepcopy(seed))
                    if arm=='rewritten' and type(model) is Circuit:
                        yield dict(kind='work_start',arm=arm,operation='rewrite')
                        start=perf_counter_ns()
                        try:
                            point=training_point(old_W,batch)
                        except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError) as error:
                            duration=perf_counter_ns()-start
                            d=dict(gradient_evaluations=1,objective_evaluations=1,
                                   timing_ns=dict(gradient=duration,objective_trial=0,context=0,total=duration))
                            charge(state,arm,d,duration)
                            p.update(status='numerical_unresolved',failure_reason=type(error).__name__+': '+str(error))
                            yield dict(kind='work_end',arm=arm)
                            yield _curve(state,arm,k+1,old_W,dict(training_failure=p['failure_reason']))
                            break
                        duration=perf_counter_ns()-start
                        charge(state,arm,dict(gradient_evaluations=1,objective_evaluations=1,
                            timing_ns=dict(gradient=duration,objective_trial=0,context=0,total=duration)),duration)
                        start=perf_counter_ns()
                        condition_A=float(np.linalg.cond(model.factors[-1]))
                        model,d=rewrite_with_diagnostics(model,point,method,S,.5,numerics)
                        duration=perf_counter_ns()-start
                        state['costs'][arm]['elapsed_ns']+=duration
                        p['diagnostics']['timing_ns']['rewrite']+=duration
                        event.update(d,condition_parent=condition_A,condition_C=float(np.linalg.cond(model.factors[-1])))
                        state['models'][arm]=model
                        p['event_index']+=1
                        p['diagnostics']['events'].append(event)
                        if d['status']!='rewritten':
                            p.update(status='rewrite_failure',failure_reason=d.get('message','rewrite failed'))
                            yield dict(kind='work_end',arm=arm)
                            yield _curve(state,arm,k+1,model_product(model),dict(rewrite=event))
                        else:
                            p['diagnostics']['transaction']=dict(phase='rewrite_committed_update_outstanding',
                                milestone=milestones[idx],charged_gradient_budget=k+1)
                            yield dict(kind='work_end',arm=arm)
                        yield dict(kind='checkpoint',reason='rewrite',arm=arm)
                        break
                    event.update(status='sham',parameter_state_unchanged=True)
                    p['diagnostics']['events'].append(event);p['event_index']+=1;idx+=1
                if p['status']!='running': break
            # k is the finalized budget before a possibly precharged ordinary point.
            before=p['curve_points']
            yield dict(kind='work_start',arm=arm,operation='update')
            start=perf_counter_ns()
            if native:
                result=native_step(old_W,batch,method,model,numerics,
                                   remaining_gradients=horizon-p['gradient_evaluations'])
                state['models'][arm]=result.state
            elif type(model) is Circuit:
                result=field_step(model,batch,method,eta,state['optimizers'][arm],numerics,point=point)
                state['models'][arm]=result.circuit;state['optimizers'][arm]=result.state
            else:
                result=dense_gd_step(old_W,batch,method,eta,state['optimizers'][arm],numerics)
                state['models'][arm]=result.W;state['optimizers'][arm]=result.state
            elapsed=perf_counter_ns()-start;d=result.diagnostics
            charge(state,arm,d,elapsed)
            p['diagnostics'].pop('transaction',None)
            p['diagnostics']['last_step']=copy.deepcopy(d)
            status=d['status']
            if status!='accepted':
                p['status']=status
                p['failure_reason']=None if status in SUCCESS else d.get('message',status)
            yield dict(kind='work_end',arm=arm)
            after=p['gradient_evaluations'];new_W=model_product(state['models'][arm])
            for budget in range(before+1,after+1):
                W=new_W if d['accepted'] and budget==after else old_W
                # A rejected update after a rewrite retains the post-rewrite product.
                if point is not None and not d['accepted']: W=model_product(model)
                yield _curve(state,arm,budget,W,dict(step=d))
            if status=='converged':
                for budget in range(after+1,horizon+1):
                    yield _curve(state,arm,budget,new_W,dict(held_after_convergence=True))
            if d['accepted'] and type(state['models'][arm]) is not Circuit:
                idx=p['event_index']
                while idx<len(milestones) and after>=milestones[idx]:
                    p['diagnostics']['events'].append(dict(milestone=milestones[idx],boundary_budget=after,
                        **copy.deepcopy(rewrites[idx][1]),status='sham',parameter_state_unchanged=True))
                    p['event_index']+=1;idx+=1
            if p['status']=='running' and after>=horizon: p['status']='completed'
            if p['status']!='running': break
            if before//32 != after//32:
                yield dict(kind='checkpoint',reason='interval',arm=arm)
            if after<=before: raise RuntimeError('optimizer made no clock progress')
        yield dict(kind='checkpoint',reason='terminal',arm=arm)
