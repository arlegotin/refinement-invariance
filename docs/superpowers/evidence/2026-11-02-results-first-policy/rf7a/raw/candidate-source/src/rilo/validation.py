"""Deterministic theorem, gradient, recovery and baseline gate diagnostics.

These commands use explicit fixtures only and never touch a population RNG or
allocate production IDs. Expected invalid controls are successful detections.
"""
from pathlib import Path
import tempfile
from unittest.mock import patch

import numpy as np

from . import context
from .artifacts import SuiteStore, SuiteKey, RowKey
from .circuits import Circuit, snapshot, represented_velocity, split_gate
from .configuration import method_config, CONTEXT_METHODS
from .integrators import trace_exponential, anchor_step, collapse_step, cayley
from .metrics import measure
from .rules import (MethodConfig, direction, refinement_residual, symmetric_residual,
                    trace_K, companion_from_power_traces, rule_metadata)


class Checks:
    def __init__(self,config):
        self.config=config; self.records={}

    def add(self,name,operation):
        try:
            evidence=operation()
            self.records[name]={'passed':True,'evidence':evidence,'reason':None}
        except (ValueError,AssertionError,FloatingPointError,np.linalg.LinAlgError) as error:
            self.records[name]={'passed':False,'evidence':None,'reason':f'{type(error).__name__}: {error}'}

    def equal(self,actual,expected):
        actual=np.asarray(actual);expected=np.asarray(expected)
        absolute=float(np.linalg.norm(actual-expected)); scale=max(1.,float(np.linalg.norm(actual)),float(np.linalg.norm(expected)))
        np.testing.assert_allclose(actual,expected,rtol=self.config['numerics']['fixture_rtol'],atol=self.config['numerics']['fixture_atol'])
        return {'absolute_residual':absolute,'scaled_residual':absolute/scale}

    def detected(self,condition,details):
        if not condition: raise AssertionError(f'expected invalid-control outcome not detected: {details}')
        return details

    def result(self,command):
        return {'schema_version':1,'command':command,'passed':all(r['passed'] for r in self.records.values()),
                'protected_data_consumed':False,'execution_scope':'deterministic_fixtures','checks':self.records}


def _rule(family,normalized=False):
    return lambda A,G: direction(A,G,MethodConfig(family,family,None,normalized))


def _fixture():
    B=np.array([[1.2,.2],[-.1,.9]]);C=np.array([[.8,-.15],[.3,1.1]]);G=np.array([[.3,-.4],[.2,.1]])
    return B,C,G


def verify_theory(config):
    checks=Checks(config); I=np.eye(2); N=np.array([[0.,1.],[0.,0.]])
    B=np.diag([1.,2.]);C=np.diag([2.,1.])
    checks.add('adverse_symmetric_defect',lambda:checks.equal(refinement_residual(_rule('symmetric'),B,C,N,.5),1.5*N))
    checks.add('adverse_gd_zero',lambda:checks.equal(refinement_residual(_rule('gd'),B,C,N,.5),0*N))
    checks.add('adverse_normalized_zero',lambda:checks.equal(refinement_residual(_rule('symmetric',True),B,C,N,.5),0*N))
    checks.add('nilpotent_trace_stall',lambda:checks.detected(measure(N,_rule('trace')(I,N),_rule('trace')(I,N)).status=='stall',{'expected_status':'stall','nonzero_gradient':True}))
    J=np.array([[0.,1.],[-1.,0.]])
    checks.add('bad_control_ascent',lambda:checks.detected(measure(J,_rule('bad')(I,J),_rule('bad')(I,J)).status=='ascent',{'expected_status':'ascent','pairing':float(np.sum(J*_rule('bad')(I,J)))}))
    checks.add('zero_control_stall',lambda:checks.detected(measure(N,_rule('zero')(I,N),_rule('zero')(I,N)).status=='stall',{'expected_status':'stall','relative_residual':None}))
    for family,coefficient in (('gd',.5),('left',.5),('right',.5),('symmetric',.25)):
        for kappa in (1.,2.,10.,100.):
            A=np.diag([1.,1/kappa])
            value=max(float(np.linalg.norm(refinement_residual(_rule(family),A,I,N,.5))),float(np.linalg.norm(refinement_residual(_rule(family),I,A,N,.5))))
            checks.add(f'sharp_shear_{family}_{kappa:g}',lambda value=value,coefficient=coefficient,kappa=kappa:checks.equal(value,coefficient*(1-kappa**-2)))
    B,C,G=_fixture()
    checks.add('independent_symmetric_formula',lambda:checks.equal(refinement_residual(_rule('symmetric'),B,C,G,.3),symmetric_residual(B,C,G,.3)))
    for family in ('trace','central','bad','zero'):
        for mass in (.1,.5,.9):
            checks.add(f'compatible_{family}_{mass}',lambda family=family,mass=mass:checks.equal(refinement_residual(_rule(family),B,C,G,mass),np.zeros_like(G)))
    H=np.array([[2.,1.],[0.,2.]]);K,p=trace_K(H)
    checks.add('trace_pairing_sum_squares',lambda:checks.equal(np.sum(H*K),p@p))
    checks.add('negative_second_power_companion',lambda:checks.equal(companion_from_power_traces(np.array([0.,-2.])),[[0.,1.],[-1.,0.]]))
    checks.add('scalar_n1_control',lambda:checks.equal(_rule('trace')(np.array([[-2.]]),np.array([[3.]])),[[12.]]))
    return checks.result('verify-theory')


def validate_harness(config):
    checks=Checks(config);B,C,G=_fixture(); circuit=Circuit([B,C],[.3,.7]);snap=snapshot(circuit,G)
    E=np.array([[.2,-.1],[.4,.3]]);target=B@C-G
    ladder=[]
    for h in (1e-2,1e-3,1e-4,1e-5,1e-6):
        actual=(.5*np.sum(((B+h*E)@C-target)**2)-.5*np.sum(((B-h*E)@C-target)**2))/(2*h)
        ladder.append({'step':h,'analytic':float(np.sum(snap.local_grads[0]*E)),'centered':float(actual),'absolute_error':float(abs(actual-np.sum(snap.local_grads[0]*E)))})
    checks.add('centered_gradient_step_ladder',lambda:checks.detected(all(r['absolute_error']<1e-8 for r in ladder),ladder))
    F=list(snap.local_grads);V=represented_velocity(circuit,snap,F);h=1e-5
    finite=((B-h*.3*F[0])@(C-h*.7*F[1])-(B+h*.3*F[0])@(C+h*.7*F[1]))/(2*h)
    checks.add('mass_sign_simultaneous_velocity',lambda:checks.equal(finite,V))
    checks.add('snapshot_readonly',lambda:checks.detected(all(not a.flags.writeable for a in (snap.W,snap.global_grad,*snap.prefix,*snap.suffix,*snap.local_grads)),{'immutable_arrays':True}))
    checks.add('undefined_zero_rule_metric',lambda:checks.detected(measure(G,0*G,0*G).residual_relative is None,{'status':'stall','residual_relative':None}))
    checks.add('one_sided_stall_metric',lambda:checks.equal(measure(G,0*G,G).residual_relative,2.))
    def recovery():
        # Real atomic suite publication followed by an injected manifest failure.
        provenance=dict(schema_version=1,**{k:'a'*64 for k in ('source_tree_hash','configuration_hash','generator_hash','dependencies_hash','environment_hash')})
        key=SuiteKey(0,0,'development',0); rowkey=RowKey(0,0,'development',0,'fixture','gd',0)
        row={**rowkey.to_json(),**measure(G,G,G).to_json(),'stratum_id':0,'data_repetition_id':0}
        with tempfile.TemporaryDirectory() as tmp:
            with SuiteStore(Path(tmp),provenance) as store:
                with patch.object(store,'_write_manifest',side_effect=InterruptedError('injected publication window')):
                    try: store.commit_suite(key,[row],{rowkey})
                    except InterruptedError: pass
            with SuiteStore(Path(tmp),provenance) as store:
                recovered=store.recover(); actual=store.load_suite(key)
                if recovered['completed_suites']!=1 or actual!=[row]: raise AssertionError('exactly-once recovery failed')
                return {'completed_suites':1,'rows':len(actual),'injection':'suite published before manifest'}
    checks.add('injected_publication_recovery',recovery)
    return checks.result('validate-harness')


def baseline_checks(config):
    checks=Checks(config);B,C,G=_fixture();parent=Circuit([B@C],[1.]);ps=snapshot(parent,G);split=Circuit([B,C],[.3,.7]);ss=snapshot(split,G)
    for family in ('gd','left','right','symmetric'):
        for normalized in (False,True):
            rule=_rule(family,normalized)
            checks.add(f'identity_{family}_{normalized}',lambda rule=rule:checks.equal(rule(np.eye(2),G),G))
            checks.add(f'positive_pairing_{family}_{normalized}',lambda rule=rule:checks.detected(float(np.sum(G*rule(B@C,G)))>0,{'pairing':float(np.sum(G*rule(B@C,G)))}))
    for method in CONTEXT_METHODS:
        def control(method=method):
            P,pdiag=context.directions(parent,ps,method);S,sdiag=context.directions(split,ss,method)
            timed=context.update_directions(split,ss,method)
            for actual,expected in zip(timed,S): checks.equal(actual,expected)
            target=G if method=='dense_flow' else ps.W@ps.W.T@G
            checks.equal(-represented_velocity(parent,ps,P),target)
            evidence=checks.equal(-represented_velocity(split,ss,S),target)
            return {**evidence,'update_information_access':sdiag['update_information_access'],
                    'diagnostic_information_access':sdiag['diagnostic_information_access'],'solve_residuals':sdiag['solve_residuals']}
        checks.add(method,control)
    # All configured local families are admitted and invalid controls stay explicit.
    for method in config['method_configs']:
        local=method_config(method)
        if local is not None:
            checks.add('configured_'+method['method_id'],lambda local=local: {'metadata':rule_metadata(local),'measurement':measure(G,direction(ps.W,G,local),direction(ps.W,G,local)).to_json()})
    eta=.03
    checks.add('anchor_global_step',lambda:checks.equal(snapshot(anchor_step(split,ss,eta,0),G).W,ss.W-eta*G))
    checks.add('collapse_global_step',lambda:checks.equal(snapshot(collapse_step(split,ss,eta),G).W,ss.W-eta*G))
    checks.add('trace_exponential_refinement',lambda:checks.equal(snapshot(trace_exponential(split,ss,eta),G).W,snapshot(trace_exponential(parent,ps,eta),G).W))
    X=np.diag([.7,-.3]);defect=float(np.linalg.norm(cayley(X)-cayley(.3*X)@cayley(.7*X)))
    checks.add('cayley_semigroup_failure',lambda:checks.detected(defect>1e-5,{'expected_failure':'semigroup law','absolute_defect':defect}))
    return checks.result('baseline-checks')
