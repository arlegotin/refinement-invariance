"""Prospective study settings, retained deterministic plots and untuned frontier.

No allocation or production execution happens at import. The controller fills
runtime configurations only after the source commit and independent review.
"""
import copy
import math
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from . import runner
from .artifacts import SuiteStore, IntegrityError, load_checkpoint, save_checkpoint
from .analysis import selection_binding
from .configuration import validate_config
from .provenance import build_provenance, write_evidence, canonical, digest, file_hash
from .rules import MethodConfig, direction, refinement_residual, trace_K
from .tuning import fixed_methods
from .execution_policy import results_first_policy, field_resources, field_bootstrap_budget, require_execution_supported


def _legacy_prospective_settings():
    return dict(schema_version=1,master_seed=20261031,
        suite_starts=dict(development=1000000,pilot=2000000,confirmatory=3000000,stress=4000000,frontier=5000000),
        development_suites=2,h=.01,
        pilot=dict(initial_suites=14,max_suites=56,relative_half_width=.4,confidence=.95,sd_resamples=2000,stream_id=1),
        sd_precision_units='95% bootstrap SD interval relative half-width; not relative standard error',
        sd_precision_justification='At N≈14 normal-theory relative SD SE≈1/sqrt(2*(N-1))≈0.196, so 95% relative half-width≈0.384. Target 0.4 is a pilot uncertainty/compute choice; bootstrap upper SD still plans confirmation. Expand 14→28→56 solely on SD precision. No outcome-dependent relaxation.',
        resources=dict(memory_budget_bytes=4*1024**3,storage_budget_bytes=8*1024**3,runtime_budget_seconds=14400.,
            admission_policy='measured_representative_peak_with_conservative_allowance_v1'),
        tuning=dict(tau_tune=1e-6,max_q=32,max_evaluations=10000,max_wall_seconds=1800.),
        frontier=dict(prospective=True,suites=2,methods='selected candidate, eight fixed locals, three exact contextual controls',
                      pooled_with_confirmation=False,retuning=False,purpose='matched-case discrepancy/descent/runtime information-access tradeoff'),
        bootstrap_budget=dict(batch_resamples=1000,min_batches=4,max_batches=40,max_resamples=40000,max_wall_seconds=120.,max_memory_bytes=64*1024**2),
        production_permission_context='consistent authorized unsandboxed native CPU discovery/execution; no sandbox hardware-identity mixing',
        early_preview='excluded: isolated N=1 suite900001 is neither selection nor protected data')


def prospective_settings(*, policy='results_first'):
    if policy not in ('results_first','legacy_capped'):raise ValueError('unknown execution policy constructor')
    settings=_legacy_prospective_settings()
    if policy=='legacy_capped':return settings
    settings.update(schema_version=2,execution_policy=results_first_policy(),resources=field_resources(),
                    tuning=dict(tau_tune=1e-6,completion_policy='two_consecutive_refinements_v1'),
                    bootstrap_budget=field_bootstrap_budget())
    return settings


def _deterministic_tables():
    shear=[];cycles=[];N=np.array([[0.,1.],[0.,0.]])
    for family,coefficient in (('gd',.5),('left',.5),('right',.5),('symmetric',.25)):
        method=MethodConfig(family,family,None,False)
        rule=lambda A,G:direction(A,G,method)
        for kappa in (1.,1.25,1.5,2.,3.,5.,10.,30.,100.):
            A=np.diag([1.,1/kappa]);I=np.eye(2)
            measured=max(float(np.linalg.norm(refinement_residual(rule,A,I,N,.5))),float(np.linalg.norm(refinement_residual(rule,I,A,N,.5))))
            shear.append(dict(rule=family,kappa=kappa,exact=coefficient*(1-kappa**-2),measured=measured,scope='deterministic two-identity-insertion witness; unit gain'))
    for n in (2,3,5,10):
        P=np.roll(np.eye(n),1,axis=1)
        for epsilon in (1.,.3,.1,.03,.01,1e-4,1e-8,1e-16,1e-32):
            H=epsilon*P;K,_=trace_K(H);value=float(np.sum(H*K))
            analytic=2*math.log10(n)+2*n*math.log10(epsilon)
            cycles.append(dict(n=n,epsilon=epsilon,analytic_log10=analytic,measured=value,
                measured_log10=math.log10(value) if value>0 else None,underflow=value==0,
                dense_log10=math.log10(n)+2*math.log10(epsilon),analytic_slope=2*n,
                scope='deterministic epsilon times cyclic permutation; q_star=n^2 epsilon^(2n)'))
    return dict(shear=shear,cycles=cycles)


def record_diagnostics(config,output):
    config=validate_config(config);output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    provenance,evidence=build_provenance(config)
    # Separate directory prevents accidental mixing of run provenance identities.
    root=output.parent/(output.stem+'-evidence');root.mkdir(exist_ok=True)
    path=Path(write_evidence(root,evidence))
    value=dict(schema_version=1,config_hash=digest(config),provenance=provenance,
        evidence=dict(path=str(path.resolve()),sha256=file_hash(path)),
        gates=[operation(config) for operation in (runner.verify_theory,runner.validate_harness,runner.baseline_checks)],
        tables=_deterministic_tables())
    output.write_bytes(canonical(value));return value


def frontier_config(base,selection,root,*,suite_ids):
    selected=selection_binding(selection,base['method_configs'])
    methods=[selected['candidate']]+[m.to_json() for m in fixed_methods()]
    methods+= [dict(schema_version=1,method_id=m,family='context',weights=None,normalized=False)
               for m in ('dense_flow','one_metric_factor','one_metric_gram')]
    config=copy.deepcopy(base)
    config.pop('pilot',None);config.pop('stress',None)
    settings=prospective_settings(policy='legacy_capped' if base['schema_version']==1 else 'results_first')
    config.update(phase='development',execution_scope='exploratory',artifact_root=str(Path(root).resolve()),suite_ids=list(suite_ids),
        method_configs=list({m['method_id']:m for m in methods}.values()),
        selection=dict(settings['tuning'],resolution_justification='Unused frontier schema field: selection is frozen from development; no frontier search is permitted.'))
    return validate_config(config)


def retained_frontier(config,store):
    state,arrays=load_checkpoint(store.root/'frontier.json',store.provenance)
    if arrays or set(state)!={'schema_version','provenance','frontier'}:raise IntegrityError('invalid frontier checkpoint')
    value=state['frontier'];selection_binding(value['selection_binding'],config['method_configs'])
    manifest=store.recover()
    if value['config_hash']!=digest(config) or value['suite_manifest_hash']!=digest(manifest) or value['completed_suites']!=len(config['suite_ids']) or manifest['completed_suites']!=len(config['suite_ids']):raise IntegrityError('frontier config/suites changed')
    if value.get('schema_version')==2:
        if set(value)!={'schema_version','config_hash','selection_binding','suite_manifest_hash','completed_suites','admission','scope'}:raise IntegrityError('frontier v2 schema')
        try:runner._read_field_operation_admission(config,store,'frontier',value['admission'])
        except (ValueError,KeyError,TypeError) as error:raise IntegrityError(f'invalid frontier admission: {error}') from error
        calibration=load_checkpoint(store.root/'calibration.json',store.provenance)[0]['calibration']
        if value['admission']['accounted_experiment_ns']<runner._retained_case_time(config,store)+calibration['elapsed_ns']:raise IntegrityError('frontier elapsed omits retained work')
        return value
    if config['schema_version']!=1:raise IntegrityError('new frontier cannot wrap legacy admission')
    admission=value['admission'];gate=admission['resource_gate'];resources=config['resources']
    calibration=load_checkpoint(store.root/'calibration.json',store.provenance)[0]['calibration']
    minimum=runner._retained_case_time(config,store)+calibration['elapsed_ns']
    elapsed=admission['accounted_experiment_ns']
    if type(elapsed) is not int or elapsed<minimum or admission['runtime_budget_satisfied']!=runner._runtime_satisfied(elapsed,resources['runtime_budget_seconds']):raise IntegrityError('frontier cost/runtime changed')
    if gate['memory_allowance_bytes']>resources['memory_budget_bytes'] or gate['memory_budget_satisfied']!=(gate['whole_run_peak_rss_bytes']<=gate['memory_allowance_bytes']):raise IntegrityError('frontier memory outcome changed')
    if gate['storage_budget_bytes']!=resources['storage_budget_bytes'] or gate['storage_budget_satisfied']!=(gate['storage_used_bytes']<=resources['storage_budget_bytes']):raise IntegrityError('frontier storage outcome changed')
    passed=all((gate['memory_budget_satisfied'],gate['storage_budget_satisfied'],admission['runtime_budget_satisfied']))
    if (gate['status']=='passed')!=passed:raise IntegrityError('frontier admission status changed')
    return value


def run_frontier(config,selection):
    config=validate_config(config,expected_phase='development');require_execution_supported(config);selection_binding(selection,config['method_configs'])
    return _run_frontier(config,selection)


def _run_frontier(config,selection):
    config=validate_config(config,expected_phase='development');runner._registry_admits(config);selection_binding(selection,config['method_configs'])
    if config['execution_scope']!='exploratory':raise ValueError('frontier must remain exploratory')
    started=perf_counter_ns();provenance,evidence=build_provenance(config)
    if not evidence['discovery']['capabilities']['passed']:raise runner.GateError('CPU capability failure')
    root=Path(config['artifact_root'])
    with SuiteStore(root,provenance) as store:
        if (root/'frontier.json').exists():
            value=retained_frontier(config,store)
            if value['selection_binding']!=selection:raise IntegrityError('frontier selected rule changed')
            return value
        write_evidence(root,evidence)
        historical=runner._retained_case_time(config,store)
        if (root/'calibration.json').exists():historical+=load_checkpoint(root/'calibration.json',provenance)[0]['calibration']['elapsed_ns']
        calibration=runner._calibration(config,store,evidence['discovery'])
        for suite in config['suite_ids']:runner._execute_suite(config,suite,store,evidence['discovery'],(started,historical))
        manifest=store.recover()
        if config['schema_version']==2:
            gate,_,accounted,within=runner._complete_admission_results_first(config,store,calibration,evidence['discovery'],None,None,started,historical,stage='frontier')
            admission=runner._field_operation_admission(config,store,'frontier',gate,accounted)
        else:
            gate,_,accounted,within=runner._complete_admission(config,store,calibration,evidence['discovery'],None,runner._resource_failure(store),started,historical)
            admission=dict(resource_gate=gate,runtime_budget_satisfied=within,accounted_experiment_ns=accounted,
                boundary='complete frontier suites, setup, diagnostics, calibration and publication; excludes frontier receipt bookkeeping')
        value=dict(schema_version=config['schema_version'],config_hash=digest(config),selection_binding=selection,
            suite_manifest_hash=digest(manifest),completed_suites=manifest['completed_suites'],
            admission=admission,
            scope='prospectively declared exploratory matched-case frontier; no retuning, protected pooling or optimizer-value claim')
        if config['schema_version']==2:runner._admit_terminal_field_receipt(config,store,value,gate)
        save_checkpoint(root/'frontier.json',dict(schema_version=1,provenance=provenance,frontier=value),{})
        return retained_frontier(config,store)
