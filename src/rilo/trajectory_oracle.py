"""Independent historical risk/product checks and explicit deterministic controls.

Audit paths never discover, draw, optimize or bootstrap. The eta collector is a
separate explicit scientific producer called only after source stability.
"""
from pathlib import Path
from time import perf_counter_ns
import math
import numpy as np
from .artifacts import IntegrityError,RowKey
from .trajectory_evidence import (finalized_suites,publish_receipt,read_receipt,write_pointer,
                                  file_reference,verify_file,read_stage_receipt,finalize_stage_receipt,begin_producer_attempt)
from .trajectory_artifacts import load_task_case,load_terminal_state,validate_curve_chain,load_curve_chunk
from .configuration import read_json
from .provenance import digest


def _close(actual,expected,label):
    if not np.allclose(actual,expected,rtol=2e-10,atol=2e-12):
        raise IntegrityError('independent trajectory oracle mismatch: '+label)


def _independent_product(model):
    from .circuits import Circuit
    if isinstance(model,Circuit):
        product=np.eye(model.factors[0].shape[0])
        for factor in reversed(model.factors):product=factor@product
        return product
    return model if isinstance(model,np.ndarray) else model.W


def _quadratic_energy(matrix,covariance):
    # Direct row quadratic forms: no producer Cholesky/whitening operation.
    # Sum independent scalar contractions before the loss normalization.
    return math.fsum(float(row @ covariance @ row) for row in matrix)/2


def audit_trajectory_oracle(store,config):
    """Check every retained model/risk using direct covariance contractions and reassociation."""
    from .trajectory_config import validate_trajectory_config
    from .artifacts import _read
    began=perf_counter_ns()
    validate_trajectory_config(config)
    from .artifacts import SuiteStore
    root=Path(store.root if isinstance(store,SuiteStore) else store)
    if root.resolve()!=Path(config['artifact_root']).resolve():raise ValueError('oracle root/config mismatch')
    prov=_read(root/'manifest.json','manifest')['provenance'];snapshot=finalized_suites(config,prov)
    points=0;models=0;failed=[]
    for suite in snapshot['suites']:
        summaries={(s['key']['case_id'],s['key']['method_id']):s['summary'] for s in suite['summaries']}
        for row in suite['rows']:
            key=RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
            task=load_task_case(root,row['task_ref'],key,prov).task
            signal=_quadratic_energy(task.T,task.covariance)
            noise=math.fsum(task.noise_std*task.noise_std for _ in range(task.T.shape[0]))/2
            def risks(W):
                excess=_quadratic_energy(W-task.T,task.covariance)
                train=W@task.X-task.Y
                return excess,excess+noise,float(np.sum(train*train)/(2*task.X.shape[1]))
            if row['status']=='failure':failed.append(key.to_json())
            if row['kind']=='direct':
                if row['terminal_ref'] is not None:
                    model,_=load_terminal_state(root,row['terminal_ref'],key,'direct',prov);W=_independent_product(model)
                    er,tr,loss=risks(W);models+=1
                    _close([er,tr,loss],[row['metrics']['excess_risk'],row['metrics']['total_risk'],row['metrics']['loss']],'direct risks/loss')
                continue
            summary=summaries[(row['case_id'],row['method_id'])];_close(signal,summary['target_signal'],'signal')
            by_arm={a:[] for a in ('rewritten','unrewritten')};last={}
            for ref in validate_curve_chain(root,row['curve_tail'],key)['chunks']:
                payload,products=load_curve_chunk(root,ref,key)
                for record,W in zip(payload['records'],products):
                    er,tr,loss=risks(W);points+=1;arm=record['arm'];last[arm]=W
                    if record['metrics_failure_reason'] is None:
                        _close([er,tr,loss],[record['excess_risk'],record['total_risk'],record['loss']],'curve risk/loss')
                    by_arm[arm].append(er)
            for arm,value in row['arms'].items():
                model,_=load_terminal_state(root,value['terminal_ref'],key,arm,prov);W=_independent_product(model);models+=1
                if arm in last:_close(W,last[arm],'terminal product versus last curve')
                if summary['arms'][arm]['complete']:
                    _close(sum(by_arm[arm])/row['horizon']/signal,summary['arms'][arm]['normalized_risk_auc'],'normalized AUC')
                    er,tr,_=risks(W);_close([er,tr],[summary['arms'][arm]['final_excess_risk'],summary['arms'][arm]['final_total_risk']],'final risk')
    return dict(schema_version=1,kind='trajectory_oracle_v1',configuration_hash=digest(config),
        passed=not snapshot['missing_suite_ids'],checked_points=points,checked_models=models,
        retained_failed_rows=failed,missing_suite_ids=snapshot['missing_suite_ids'],
        algebra='direct row covariance quadratic forms with scalar summation; right-associated factor products',
        elapsed_ns=perf_counter_ns()-began)


def audit_resamples(inference,arrays,values=None):
    """Reconstruct saved percentiles/batch MCSE/Student-t without a random draw."""
    from .analysis import paired_interval
    if set(arrays)!=set(inference['endpoints']):raise IntegrityError('resampling endpoint set changed')
    budget=inference['effective_bootstrap_budget']
    for name,entry in inference['endpoints'].items():
        samples=arrays[name];boot=entry['bootstrap']
        if samples.dtype!=np.float64 or samples.ndim!=1 or not np.isfinite(samples).all():raise IntegrityError('invalid retained means')
        if boot is None:
            if len(samples):raise IntegrityError('failed endpoint has invented resamples')
            continue
        if len(samples)!=boot['resamples']:raise IntegrityError('resample count mismatch')
        if len(samples):_close(np.quantile(samples,[.025,.975]),[boot['lower'],boot['upper']],'bootstrap percentiles')
        size=budget['batch_resamples'];count=boot['batches']
        batch=[np.quantile(samples[i*size:(i+1)*size],[.025,.975]).tolist() for i in range(count)]
        _close(batch,boot['batch_endpoints'],'bootstrap batch endpoints')
        if count>=budget['min_batches']:
            mc=np.std(np.asarray(batch),axis=0,ddof=1)/math.sqrt(count)
            _close(mc,boot['endpoint_mc_se'],'bootstrap MCSE')
            if bool(np.all(mc<boot['endpoint_mc_target']))!=boot['mc_precision_satisfied']:
                raise IntegrityError('bootstrap precision decision differs from retained draws')
        if values is not None:
            if paired_interval(np.array(values[name]),entry['student_t']['confidence'])!=entry['student_t']:
                raise IntegrityError('saved Student-t interval changed')
    return dict(passed=True,resampling_repeated=False)


def audit_pilot_samples(check,samples,config):
    from .analysis import choose_suite_count,_moments
    if len(samples)!=check['resamples']:raise IntegrityError('pilot retained SD count differs')
    if len(samples):_close(np.quantile(samples,[.025,.975]),check['sd_interval'],'pilot SD quantiles')
    _,sd,degenerate=_moments(np.array(check['values']['primary'],dtype=np.float64))
    _close(sd,check['sd'],'pilot SD')
    complete=len(samples)==config['statistics']['pilot']['bootstrap_resamples']
    relative=(check['sd_interval'][1]-check['sd_interval'][0])/(2*sd) if complete and sd>0 else None
    precision=bool(complete and not degenerate and relative<=config['statistics']['pilot']['relative_sd_half_width'])
    if precision!=check['sd_precision_satisfied']:raise IntegrityError('pilot precision decision changed')
    if complete:_close(max(sd,float(np.quantile(samples,.975))),check['sd_upper'],'pilot upper SD')
    if precision:
        n=choose_suite_count(check['sd_upper'],config['statistics']['h'],minimum=2 if config['execution_scope']=='fixture' else 8)
        if n!=check['required_n']:raise IntegrityError('pilot planned N changed')
    return dict(passed=True,resampling_repeated=False)


ETA_FIXTURE=dict(schema_version=1,name='well_conditioned_eta_v1',
    X=[[1.,0.,1.,-1.],[0.,1.,1.,1.]],Y=[[.7,-.2,.5,-.9],[.1,1.1,1.2,1.]],
    factors=[[[1.,0.],[0.,1.]],[[1.,0.],[0.,1.]]],masses=[.5,.5],
    split_matrix=[[1.2,.1],[0.,1/1.2]],split_parent='rightmost')


def collect_eta_controls(config,output):
    """Explicit producer of fixed-fixture controls; never called by report/audit."""
    from .trajectory_execution_scope import _open_stage_execution
    # V1 permits the historical standalone output root. V2 binds the root.
    from .configuration import read_json
    if Path(config["protocol_path"]).is_file() and read_json(Path(config["protocol_path"])).get("kind")=="trajectory_protocol_v2":
        if Path(output).resolve()!=Path(config["artifact_root"]).resolve()/"eta-controls.json":
            raise IntegrityError("recovery eta output must use its authorized root")
    with _open_stage_execution(config,purpose="selection",operation_kind="eta_controls") as execution:
        return _collect_eta_in_execution(config,output,execution)


def _collect_eta_in_execution(config,output,execution):
    from .trajectory_config import validate_trajectory_config
    from .trajectory_tasks import BatchView
    from .trajectory_steps import training_point,finite_controls
    from .circuits import Circuit
    from .provenance import build_provenance,write_evidence
    from .runner import _whole_peak
    validate_trajectory_config(config,expected_stage='development')
    if config['resources']['profiling']['enabled']:raise ValueError('eta controls are separate from profiling')
    output=Path(output)
    if output.exists():
        receipt=load_eta_controls(output)
        if receipt['provenance']['configuration_hash']!=digest(config):raise IntegrityError('eta configuration changed')
        return receipt
    started=execution.started
    attempt=execution.attempt or begin_producer_attempt(config,output,'trajectory_eta_controls_v1')
    prov,evidence=execution.provenance,execution.evidence
    execution.check_boundary('control_preparation')
    source=file_reference(write_evidence(output.parent,evidence));fixture=ETA_FIXTURE
    batch=BatchView(np.array(fixture['X']),np.array(fixture['Y']))
    circuit=Circuit([np.array(a) for a in fixture['factors']],np.array(fixture['masses']))
    S=np.array(fixture['split_matrix']);rewritten=Circuit([circuit.factors[0],S,np.linalg.solve(S,circuit.factors[-1])],np.array([.5,.25,.25]))
    point=training_point(np.eye(2),batch);controls=[]
    methods=[m for m in config['method_configs'] if m['family'] not in ('dense','native_adam','native_lbfgs','direct')]
    for method in methods:
        for e in config['numerics']['eta_controls']['exponents']:
            for arm,model in (('unrewritten',circuit),('rewritten',rewritten)):
                execution.check_boundary('control')
                control=finite_controls(model,point,method,2.**e,config['numerics'])
                controls.append(dict(method_id=method['method_id'],arm=arm,exponent=e,control=control))
    receipt=dict(schema_version=1,kind='trajectory_eta_controls_v1',fixture=fixture,fixture_hash=digest(fixture),
        provenance=prov,source_evidence=source,numerics=config['numerics'],methods=methods,
        exponents=config['numerics']['eta_controls']['exponents'],controls=controls,
        gradient_evaluations=1,additional_control_gradient_evaluations=0,
        policy='fixed ordinary gradient; context rebuilt for each substep; not a learning trajectory',
        claim_eligible=False,elapsed_ns=perf_counter_ns()-started,artifact_root=str(output.parent.resolve()),
        peak_rss_bytes=_whole_peak(),
        accounting_status='exact',attempt=attempt,evidence=[source])
    return finalize_stage_receipt(output.parent,'trajectory_eta_controls_v1',receipt,output,config=config,execution=execution)


def load_eta_controls(path):
    receipt,_=read_stage_receipt(read_json(path),'trajectory_eta_controls_v1')
    if receipt['fixture_hash']!=digest(receipt['fixture']):raise IntegrityError('eta fixture changed')
    verify_file(receipt['source_evidence'])
    return receipt
