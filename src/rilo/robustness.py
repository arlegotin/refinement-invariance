"""Named stress instances outside the main population and independent blend algebra.

Stress rows are descriptive diagnostics, never additional independent main suites.
Prescribed factor conditions and derived product/composition conditions are distinct.
"""
import math
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from .circuits import Circuit, snapshot, represented_velocity, split_gate, merge_gates, _matrix
from .configuration import fields, positive, validate_config
from .generators import child_rng
from .metrics import measure, Measurement
from .rules import MethodConfig, FIXED_COMPONENT_WEIGHTS, direction, symmetric_residual
from .artifacts import SuiteStore, save_checkpoint, load_checkpoint, IntegrityError
from .provenance import build_provenance, write_evidence, digest, file_hash


def validate_stress(settings):
    fields(settings,{'condition_cap','composition_length','chain_length','scales','masses',
                     'near_nilpotent_epsilons','prescribed_conditions'},'stress design')
    positive(settings['condition_cap'],'condition cap')
    if settings['condition_cap']<=1:raise ValueError('full GL composition requires condition cap > 1; cap=1 is conformal only')
    for key in ('composition_length','chain_length'):positive(settings[key],key,integer=True)
    for key in ('scales','masses','near_nilpotent_epsilons','prescribed_conditions'):
        if not isinstance(settings[key],list) or not settings[key]:raise ValueError(f'{key} must be nonempty')
        for value in settings[key]:positive(value,key,zero=key=='near_nilpotent_epsilons')
        if len(set(settings[key]))!=len(settings[key]):raise ValueError(f'{key} must be unique')
    if any(t>=1 for t in settings['masses']):raise ValueError('stress masses must lie in (0,1)')
    if any(k<100 for k in settings['prescribed_conditions']):raise ValueError('stress prescribed conditions start at 100')


def independent_residual(B,C,G,t,method):
    """Expand Gram terms independently; never call a rule or residual kernel.

    With L=WWᵀG, R=GWᵀW, X=BBᵀGCᵀC and normalization d_A,
    expand all three simplex components before combining their coefficients.
    """
    B=_matrix(B,'B',invertible=True);C=_matrix(C,'C',B.shape,invertible=True);G=_matrix(G,'G',B.shape)
    if isinstance(t,bool) or not isinstance(t,(int,float)) or not 0<t<1:raise ValueError('mass must be in (0,1)')
    if not isinstance(method,MethodConfig):raise ValueError('method must be fixed MethodConfig')
    weights=method.weights if method.family=='mixed' else FIXED_COMPONENT_WEIGHTS.get(method.family)
    if weights is None:raise ValueError('independent oracle supports calibrated blends only')
    with np.errstate(over='raise',invalid='raise',divide='raise'):
        W=B@C;BB=B@B.T;CC=C.T@C
        L=(W@W.T)@G;R=G@(W.T@W);X=BB@G@CC
        dW,dB,dC=(float(np.einsum('ij,ij->',A,A))/len(A) for A in (W,B,C)) if method.normalized else (1.,1.,1.)
        w0,wL,wR=weights
        answer=(w0*(G/dW-t*(G@CC)/dB-(1-t)*(BB@G)/dC)
                +wL*(L/dW-t*X/dB-(1-t)*L/dC)
                +wR*(R/dW-t*R/dB-(1-t)*X/dC))
    if not np.isfinite(answer).all():raise ValueError('nonfinite independent residual')
    return answer


def _orientation(rng,n):
    return np.linalg.qr(rng.normal(size=(n,n)))[0]


def _conditioned(rng,n,k):
    return (_orientation(rng,n)*np.geomspace(1/math.sqrt(k),math.sqrt(k),n))@_orientation(rng,n).T


def _condition(A):
    value=float(np.linalg.cond(A))
    if not math.isfinite(value):raise ValueError('nonfinite derived condition')
    return value


def _instances(rng,n,settings):
    G=rng.normal(size=(n,n));I=np.eye(n);N=np.zeros((n,n));N[0,1]=1.
    B=_conditioned(rng,n,100.);C=_conditioned(rng,n,100.)
    yield 'transpose',C.T,B.T,G.T,.3,dict(B=100.,C=100.)
    U,V,Z=(_orientation(rng,n) for _ in range(3))
    yield 'orthogonal_rotations',U@B@V.T,V@C@Z.T,U@G@Z.T,.3,dict(B=100.,C=100.)
    for a in settings['scales']:
        for b in settings['scales']:
            for g in settings['scales']:
                yield 'independent_scales',a*B,b*C,g*G,.3,dict(B=100.,C=100.,scale_B=a,scale_C=b,scale_G=g)
    for k in settings['prescribed_conditions']:
        yield 'independent_scales',_conditioned(rng,n,k),_conditioned(rng,n,k),G,.3,dict(B=k,C=k)
    for t in settings['masses']:yield 'unequal_endpoint_masses',B,C,G,t,dict(B=100.,C=100.)
    for eps in settings['near_nilpotent_epsilons']:yield 'near_nilpotents',B,C,N+eps*I,.3,dict(B=100.,C=100.,epsilon=eps)
    for scale in settings['scales']:yield 'reciprocal_factors',scale*I,I/scale,G,.3,dict(B=1.,C=1.,reciprocal_scale=scale)
    capped=np.eye(n);capped[0,0]=settings['condition_cap'];composition=np.eye(n)
    for _ in range(settings['composition_length']):composition=composition@capped
    yield 'condition_cap_composition',composition,I,G,.3,dict(each_factor=settings['condition_cap'],compositions=settings['composition_length'])
    # Canonical adverse split on the leading 2x2 block: raw symmetric defect 1.5N.
    A=I.copy();A[1,1]=2.;D=I.copy();D[0,0]=2.
    yield 'adverse_symmetric',A,D,N,.5,dict(B=2.,C=2.)
    yield 'split_merge_chains',B,C,G,.3,dict(B=100.,C=100.)


def _instance_plan(settings):
    """Prospective case identities remain available even if a generator solve fails."""
    basic=dict(B=100.,C=100.)
    plan=[('transpose',.3,basic),('orthogonal_rotations',.3,basic)]
    plan += [('independent_scales',.3,dict(B=100.,C=100.,scale_B=a,scale_C=b,scale_G=g))
             for a in settings['scales'] for b in settings['scales'] for g in settings['scales']]
    plan += [('independent_scales',.3,dict(B=k,C=k)) for k in settings['prescribed_conditions']]
    plan += [('unequal_endpoint_masses',t,basic) for t in settings['masses']]
    plan += [('near_nilpotents',.3,dict(B=100.,C=100.,epsilon=e)) for e in settings['near_nilpotent_epsilons']]
    plan += [('reciprocal_factors',.3,dict(B=1.,C=1.,reciprocal_scale=s)) for s in settings['scales']]
    return plan + [('condition_cap_composition',.3,dict(each_factor=settings['condition_cap'],compositions=settings['composition_length'])),
                   ('adverse_symmetric',.5,dict(B=2.,C=2.)),('split_merge_chains',.3,basic)]


def _rows(config,settings,*,phase):
    rows=[];checks={};failures=[]
    methods=[MethodConfig.from_json(m) for m in config['method_configs']]
    if not any(m.family=='symmetric' and not m.normalized for m in methods):methods.append(MethodConfig('symmetric_oracle','symmetric',None,False))
    for suite in config['suite_ids']:
        for n in config['timing']['rss_dimensions']:
            dimension_id={2:0,8:1,32:2}[n]
            rng,seeds=child_rng('robustness',run_id=config['run_id'],replication_id=config['replication_id'],phase=phase,
                suite_id=suite,stratum_id=dimension_id)
            instances=iter(_instances(rng,n,settings));generation_failure=None
            for instance,(name,t,prescribed) in enumerate(_instance_plan(settings)):
                if generation_failure is None:
                    try:
                        actual_name,B,C,G,actual_t,actual_prescribed=next(instances)
                        if (actual_name,actual_t,actual_prescribed)!=(name,t,prescribed):raise IntegrityError('stress generator differs from prospective case map')
                    except (ValueError,FloatingPointError,np.linalg.LinAlgError) as error:
                        generation_failure=f'instance generation failed; remaining planned rows retained: {error}'
                for method in methods:
                    row=dict(schema_version=1,run_id=config['run_id'],replication_id=config['replication_id'],phase=phase,
                        suite_id=suite,case_id=f'stress-n{n}-{instance}',method_id=method.method_id,mass_id=instance,
                        stress_name=name,population='targeted_stress_v1',scope='descriptive_algebra_only',seed_material=seeds,
                        prescribed_conditions=prescribed,derived_conditions={},mass=t,dimension=n,
                        oracle_scaled_error=None,oracle_passed=False,rewrite_events=[])
                    try:
                        if generation_failure is not None:raise ValueError(generation_failure)
                        derived=dict(B=_condition(B),C=_condition(C),product=_condition(B@C))
                        row['derived_conditions']=derived
                        parent=Circuit([B@C],[1.]);split=Circuit([B,C],[t,1-t]);ps=snapshot(parent,G);ss=snapshot(split,G)
                        pd=[direction(parent.factors[0],ps.local_grads[0],method)]
                        sd=[direction(A,H,method) for A,H in zip(split.factors,ss.local_grads)]
                        parent_positive=-represented_velocity(parent,ps,pd);split_positive=-represented_velocity(split,ss,sd)
                        observed=parent_positive-split_positive;oracle=independent_residual(B,C,G,t,method)
                        error=float(np.linalg.norm(observed-oracle))/max(1.,float(np.linalg.norm(parent_positive)),float(np.linalg.norm(split_positive)))
                        bound=float(128*np.finfo(float).eps*n*max(derived.values()))
                        row.update(oracle_scaled_error=error,condition_aware_error_bound=bound)
                        row['oracle_passed']=bool(error<=max(config['numerics']['fixture_atol'],min(bound,1e-6)))
                        if method.family=='symmetric' and not method.normalized:
                            np.testing.assert_allclose(oracle,symmetric_residual(B,C,G,t),rtol=1e-10,atol=1e-8)
                        if name=='adverse_symmetric' and method.family=='symmetric' and not method.normalized:
                            row['adverse_nonzero_defect']=bool(np.linalg.norm(observed)>1.)
                            row['oracle_passed'] &= row['adverse_nonzero_defect']
                        if name=='split_merge_chains':
                            chain=parent;insertion=np.eye(n);insertion[0,0]=settings['condition_cap']
                            for step in range(2*settings['chain_length']):
                                if step<settings['chain_length']:
                                    first=np.linalg.solve(insertion.T,chain.factors[0].T).T
                                    chain,event=split_gate(chain,0,first,insertion,t,rtol=1e-11,atol=1e-13)
                                else:chain,event=merge_gates(chain,0)
                                old=snapshot(chain,G)
                                updates=[direction(A,H,method) for A,H in zip(chain.factors,old.local_grads)]
                                positive=-represented_velocity(chain,old,updates)
                                event.update(velocity_measurement=measure(G,parent_positive,positive).to_json(),
                                    prescribed_insertion_condition=settings['condition_cap'],
                                    derived_factor_conditions=[_condition(A) for A in chain.factors],
                                    derived_prefix_conditions=[_condition(A) for A in old.prefix],
                                    derived_suffix_conditions=[_condition(A) for A in old.suffix])
                                row['rewrite_events'].append(event)
                            np.testing.assert_allclose(snapshot(chain,G).W,ps.W,rtol=1e-11,atol=1e-13)
                            np.testing.assert_allclose(positive,parent_positive,rtol=1e-11,atol=1e-13)
                        measurement=measure(G,parent_positive,split_positive)
                        if not row['oracle_passed']:
                            measurement=Measurement('implementation_invalid',failure_code='IMPLEMENTATION_INVALID',failure_reason='independent residual mismatch or adverse defect missing')
                        elif bound>config['numerics']['condition_aware_error_policy']['maximum_bound']:
                            measurement=Measurement('numerical_unresolved',failure_code='NUMERICAL_UNRESOLVED',failure_reason='derived condition-aware bound exceeds admitted maximum')
                        row.update(measurement.to_json())
                    except (ValueError,FloatingPointError,np.linalg.LinAlgError,AssertionError) as error:
                        row.update(Measurement('numerical_unresolved',failure_code='NUMERICAL_UNRESOLVED',failure_reason=str(error)).to_json())
                    rows.append(row)
                    entry=checks.setdefault(name,dict(passed=True,rows=0));entry['rows']+=1
                    entry['passed'] &= row['status']=='ok' and bool(row['oracle_passed'])
                    if name=='condition_cap_composition':entry.update(derived_condition=row['derived_conditions'].get('B'),condition_cap=settings['condition_cap'],domain='real square invertible factors; both insertion orientations; unrestricted compositions; cap > 1')
                    if row.get('adverse_nonzero_defect'):entry['nonzero_defect']=True
                    if row['status']!='ok' or not row['oracle_passed']:failures.append(row)
    return dict(schema_version=1,passed=not failures,rows=rows,checks=checks,failures=failures,
        config_hash=digest(config),methods=config['method_configs'],scope='targeted_stress_v1; descriptive; no main population inference',
        seed_maps=dict(namespace='robustness',namespace_id=4,dimension_ids={'2':0,'8':1,'32':2},stream_id=0,
                       instance_map=[dict(instance_id=i,name=name,mass=t,prescribed_conditions=p)
                                     for i,(name,t,p) in enumerate(_instance_plan(settings))]),
        protected_data_consumed=False)


def replication_oracle(config):
    started=perf_counter_ns()
    settings=dict(condition_cap=2.,composition_length=3,chain_length=3,scales=[.5,2.],masses=[.0001,.2,.8,.9999],
                  near_nilpotent_epsilons=[0.,1e-8],prescribed_conditions=[100.])
    # Independent checks use one named stress suite, independently seeded by fresh replication ID.
    oracle_config=dict(config,suite_ids=config['suite_ids'][:1])
    result=_rows(oracle_config,settings,phase='confirmatory');result['config_hash']=digest(config)
    result['elapsed_ns']=perf_counter_ns()-started
    return result


def run_robustness(config):
    from . import runner as r
    config=validate_config(config,expected_phase='stress')
    from .execution_policy import require_execution_supported
    require_execution_supported(config)
    return _run_robustness(config)


def _run_robustness(config):
    from . import runner as r
    config=validate_config(config,expected_phase='stress');r._registry_admits(config)
    provenance,evidence=build_provenance(config)
    if not evidence['discovery']['capabilities']['passed']:raise r.GateError('required CPU float64 capability checks failed')
    root=Path(config['artifact_root']);started=perf_counter_ns()
    with SuiteStore(root,provenance) as store:
        write_evidence(root,evidence);path=root/'robustness.json';receipt=root/'robustness-admission.json'
        reused=path.exists()
        if reused:
            state,arrays=load_checkpoint(path,provenance)
            if arrays or set(state)!={'schema_version','provenance','robustness'} or state['robustness']['config_hash']!=digest(config):raise IntegrityError('invalid retained stress artifact')
            result=state['robustness']
        else:
            r._storage_admits(config,root)
            result=_rows(config,config['stress'],phase='stress')
            result['elapsed_ns']=perf_counter_ns()-started
            save_checkpoint(path,dict(schema_version=1,provenance=provenance,robustness=result),{})
        if receipt.exists():
            state,arrays=load_checkpoint(receipt,provenance);outcome=state['stress_admission']
            if arrays or outcome['artifact_hash']!=file_hash(path):raise IntegrityError('stress admission binding changed')
            if config['schema_version']==2:_read_stress_admission(config,store,outcome,result)
        else:
            allowance=r._memory_admission(config,evidence['discovery'])
            if config['schema_version']==2:
                gate,_,elapsed,_=r._complete_admission_results_first(config,store,dict(memory_admission=allowance),evidence['discovery'],None,None,started,result['elapsed_ns'] if reused else 0,stage='stress')
                outcome=dict(schema_version=2,artifact_hash=file_hash(path),operation_admission=r._field_operation_admission(config,store,'stress',gate,elapsed))
                _read_stress_admission(config,store,outcome,result)
                r._admit_terminal_field_receipt(config,store,outcome,gate)
                save_checkpoint(receipt,dict(schema_version=1,provenance=provenance,stress_admission=outcome),{})
            else:
                gate=r._final_resources(config,root,dict(memory_admission=allowance),evidence['discovery'])
                elapsed=(result['elapsed_ns'] if reused else 0)+perf_counter_ns()-started
                within=r._runtime_satisfied(elapsed,config['resources']['runtime_budget_seconds'])
                outcome=dict(artifact_hash=file_hash(path),resource_gate=gate,runtime_budget_satisfied=within,
                             accounted_experiment_ns=elapsed,boundary='after stress artifact publication; excludes admission receipt bookkeeping')
                save_checkpoint(receipt,dict(schema_version=1,provenance=provenance,stress_admission=outcome),{})
        if config['schema_version']==2:
            admission=outcome['operation_admission'];gate=admission['resource_gate']
            return dict(result,schema_version=2,passed=result['passed'] and gate['status']=='passed',
                completed_admission=admission,resource_gate=gate,**r._field_resource_result(config,gate,None),
                admission_sha256=file_hash(receipt),artifact=str(path),artifact_sha256=file_hash(path))
        return dict(result,passed=result['passed'] and outcome['resource_gate']['status']=='passed' and outcome['runtime_budget_satisfied'],
                    resource_gate=outcome['resource_gate'],admission_sha256=file_hash(receipt),artifact=str(path),artifact_sha256=file_hash(path))


def _read_stress_admission(config,store,outcome,result):
    from . import runner as r
    try:
        if set(outcome)!={'schema_version','artifact_hash','operation_admission'} or type(outcome['schema_version']) is not int or outcome['schema_version']!=2:raise ValueError('stress admission schema')
        if outcome['artifact_hash']!=file_hash(store.root/'robustness.json'):raise ValueError('stress artifact mismatch')
        admission=r._read_field_operation_admission(config,store,'stress',outcome['operation_admission'])
        if admission['accounted_experiment_ns']<result['elapsed_ns']:raise ValueError('stress retained work omitted')
        return outcome
    except (ValueError,KeyError,TypeError) as error:raise IntegrityError(f'invalid stress admission: {error}') from error
