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
    if inference.get('schema_version')==2:return _audit_results_first_resamples(inference,arrays,values)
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

def audit_bootstrap_samples(ref,*,memory_bytes,batch_resamples=None,min_batches=4,target=None):
    """Independent rank-count oracle: bounded scans of saved draws, no RNG.

    Integer bisection in the float64 ordered key space finds exact order
    statistics. It shares the evidence codec, never the producer sort/merge or
    online MC accumulator. Four ranks and two endpoint moments are retained.
    """
    from .bootstrap_samples import read_bootstrap_samples
    samples=read_bootstrap_samples(ref,memory_bytes=memory_bytes)
    count=samples.count;batches=samples.batches
    scale=[0.,0.]
    for values in samples.iter_batches():
        if batch_resamples is not None and len(values)!=batch_resamples:raise IntegrityError('retained batch size differs from config')
        endpoints=np.quantile(values,[.025,.975])
        for k in (0,1):scale[k]=max(scale[k],abs(float(endpoints[k])))
    means=[];mc=[]
    for k in (0,1):
        s=scale[k] or 1.
        mean=math.fsum(float(np.quantile(a,[.025,.975])[k])/s for a in samples.iter_batches())/batches
        variance=math.fsum((float(np.quantile(a,[.025,.975])[k])/s-mean)**2 for a in samples.iter_batches())
        means.append(mean)
        mc.append(math.sqrt(variance/(batches-1)/batches)*s if batches>1 else None)
    def rank_value(rank):
        low=0;high=2**64-1
        while low<high:
            middle=(low+high)//2;less=0;largest_below=None;smallest_above=None
            for block in samples.iter_batches():
                bits=block.view(np.uint64)
                keys=np.where(bits>>np.uint64(63),~bits,bits^np.uint64(1<<63))
                mask=keys<=np.uint64(middle);less+=int(np.count_nonzero(mask))
                below=keys[mask];above=keys[~mask]
                if len(below):
                    value=int(below.max());largest_below=value if largest_below is None else max(largest_below,value)
                if len(above):
                    value=int(above.min());smallest_above=value if smallest_above is None else min(smallest_above,value)
                del bits,keys,mask,below,above
            # Snap to observed neighbors: exact ranks, fewer scans over ties.
            if less>rank:high=largest_below
            else:low=smallest_above
        bits=(low^(1<<63)) if low&(1<<63) else (~low)&(2**64-1)
        return np.array([bits],dtype=np.uint64).view(np.float64)[0].item()
    quantiles=[]
    for p in (.025,.975):
        position=(count-1)*p;lo=math.floor(position);hi=math.ceil(position);weight=position-lo
        a=rank_value(lo);b=rank_value(hi) if hi!=lo else a
        quantiles.append(b-(b-a)*(1-weight) if weight>=.5 else a+(b-a)*weight)
    _close(quantiles,samples._percentiles,'sealed bootstrap percentiles')
    # Verify earliest completion with independent scaled raw endpoint sums.
    # Two scalar running sums and square sums per endpoint; stable centering
    # around the full retained mean avoids cancellation at a large offset.
    sums=[0.,0.];squares=[0.,0.];first_resolved=None
    if target is not None:
        for index,block in enumerate(samples.iter_batches(),1):
            endpoints=np.quantile(block,[.025,.975])
            for k in (0,1):
                centered=float(endpoints[k])/(scale[k] or 1.)-means[k]
                sums[k]+=centered;squares[k]+=centered*centered
            if index>=min_batches:
                errors=[math.sqrt(max(0.,squares[k]-sums[k]*sums[k]/index)/(index-1)/index)*(scale[k] or 1.) for k in (0,1)]
                if all(x<target for x in errors) and first_resolved is None:first_resolved=index
        if first_resolved!=batches:raise IntegrityError('bootstrap continuation differs from precision-only completion')
    return dict(passed=True,resampling_repeated=False,resamples=count,batches=batches,
                percentiles=quantiles,endpoint_mc_se=mc)



def _validate_results_first_endpoint_inputs(inference,values,*,planned_n,confidence):
    """Bind saved interval inputs to authority, including failed endpoints.

    The typed reader supplies configuration values; the standalone schema2
    audit supplies its own fixed .95 contract and declared planned denominator.
    This preflight allocates no coerced vectors and reads no sample files.
    """
    from .configuration import fields
    names={'primary','final_risk','D'}
    fields(inference['endpoints'],names,'inference endpoints')
    if type(planned_n) is not int or planned_n<2:raise IntegrityError('invalid fixed inference denominator')
    if values is not None:fields(values,names,'inference values')
    for name,entry in inference['endpoints'].items():
        fields(entry,{'student_t','bootstrap','status'},'inference endpoint')
        missing=entry['bootstrap'] is None;interval=entry['student_t']
        if missing:
            if interval is not None:raise IntegrityError('missing endpoint has an invented Student-t interval')
        elif (not isinstance(interval,dict) or type(interval.get('n')) is not int or
                interval['n']!=planned_n or type(interval.get('confidence')) not in (float,int) or
                interval['confidence']!=confidence):
            raise IntegrityError('Student-t confidence/denominator differs from scientific settings')
        if values is None:continue
        vector=values[name]
        if (not isinstance(vector,(list,tuple,np.ndarray)) or
                isinstance(vector,np.ndarray) and vector.ndim!=1 or len(vector)!=planned_n or
                any(isinstance(v,(list,tuple,dict,np.ndarray)) for v in vector)):
            raise IntegrityError('saved endpoint vector differs from fixed N denominator')
        # Same missing/failed-row definition as the numeric producer. Even an
        # unresolved endpoint retains every planned position in its vector.
        observed_missing=any(v is None or not isinstance(v,(float,int)) or not math.isfinite(v) for v in vector)
        if missing!=observed_missing:raise IntegrityError('missing endpoint status differs from saved values')


def _audit_results_first_resamples(inference,arrays,values):
    from .configuration import fields,positive
    from .analysis import paired_interval
    fields(inference,{'schema_version','planned_n','complete','endpoints','effective_bootstrap_budget',
        'primary_positive','material','precision_satisfied','guardrails_resolved','claim_status',
        'final_risk_regression','reduced_rewrite_penalty_support','elapsed_ns'},'results-first inference')
    if arrays:raise IntegrityError('new inference cannot embed legacy arrays')
    if type(inference['schema_version']) is not int or inference['schema_version']!=2:raise IntegrityError('inference version')
    fields(inference['endpoints'],{'primary','final_risk','D'},'inference endpoints')
    budget=inference['effective_bootstrap_budget']
    fields(budget,{'completion_policy','batch_resamples','min_batches','max_memory_bytes'},'new bootstrap budget')
    if budget['completion_policy']!='endpoint_mc_precision_v1' or budget['min_batches']<4:raise IntegrityError('new bootstrap completion policy')
    for k in ('batch_resamples','min_batches','max_memory_bytes'):positive(budget[k],k,integer=True)
    for key in ('planned_n','elapsed_ns'):
        if type(inference[key]) is not int or inference[key]<0:raise IntegrityError('inference integer field changed')
    if inference['planned_n']<2:raise IntegrityError('invalid inference denominator')
    _validate_results_first_endpoint_inputs(inference,values,planned_n=inference['planned_n'],confidence=.95)
    for key in ('complete','primary_positive','material','precision_satisfied','guardrails_resolved','final_risk_regression','reduced_rewrite_penalty_support'):
        if type(inference[key]) is not bool:raise IntegrityError('inference boolean field changed')
    for name,entry in inference['endpoints'].items():
        fields(entry,{'student_t','bootstrap','status'},'inference endpoint')
        boot=entry['bootstrap']
        if boot is None:
            if entry!=dict(student_t=None,bootstrap=None,status='missing_or_failed_primary_rows'):raise IntegrityError('invalid missing endpoint')
            continue
        fields(boot,{'schema_version','lower','upper','confidence','interval_type','n','degenerate','resampling_unit',
            'resamples','batches','samples','endpoint_mc_se','endpoint_mc_target','mc_precision_satisfied','mc_estimator',
            'status','resource_reason','rng_spec','repetition_range'},'new bootstrap interval')
        if (type(boot['schema_version']) is not int or boot['schema_version']!=2 or boot['confidence']!=.95 or
                boot['interval_type']!='percentile_bootstrap' or boot['resampling_unit']!='whole_paired_suite' or
                boot['mc_estimator']!='independent_batch_endpoint_sample_sd_over_sqrt_batches_approximation' or
                boot['status']!='resolved' or entry['status']!='resolved' or boot['resource_reason'] is not None or
                boot['mc_precision_satisfied'] is not True or type(boot['degenerate']) is not bool):raise IntegrityError('new bootstrap interval semantics changed')
        for key in ('n','resamples','batches'):
            if type(boot[key]) is not int or boot[key]<1:raise IntegrityError('bootstrap integer field changed')
        positive(boot['endpoint_mc_target'],'endpoint target')
        if type(boot['endpoint_mc_se']) is not list or len(boot['endpoint_mc_se'])!=2:raise IntegrityError('invalid endpoint MC moments')
        for x in boot['endpoint_mc_se']:positive(x,'endpoint MC SE',zero=True)
        for key in ('lower','upper'):
            if type(boot[key]) not in (int,float) or not math.isfinite(boot[key]):raise IntegrityError('invalid bootstrap percentile')
        if boot['lower']>boot['upper']:raise IntegrityError('reversed bootstrap interval')
        from .bootstrap_samples import read_bootstrap_samples
        saved=read_bootstrap_samples(boot['samples'],memory_bytes=budget['max_memory_bytes'])
        if saved.identity['endpoint']!=name or saved.identity['rng_spec']!=boot['rng_spec']:raise IntegrityError('sample endpoint/RNG binding changed')
        audit=audit_bootstrap_samples(boot['samples'],memory_bytes=budget['max_memory_bytes'],
            batch_resamples=budget['batch_resamples'],min_batches=budget['min_batches'],target=boot['endpoint_mc_target'])
        if (boot['resamples']!=audit['resamples'] or boot['batches']!=audit['batches'] or
                boot['repetition_range']!=[0,audit['resamples']-1] or boot['n']!=inference['planned_n']):raise IntegrityError('bootstrap retained counts changed')
        _close(audit['percentiles'],[boot['lower'],boot['upper']],'bootstrap pooled quantiles')
        _close(audit['endpoint_mc_se'],boot['endpoint_mc_se'],'bootstrap MCSE')
        if not all(x<boot['endpoint_mc_target'] for x in audit['endpoint_mc_se']):raise IntegrityError('bootstrap MC completion changed')
        if values is not None:
            expected=paired_interval(np.asarray(values[name],dtype=np.float64),.95)
            if expected!=entry['student_t'] or expected['degenerate']!=boot['degenerate']:raise IntegrityError('saved Student-t/degeneracy changed')
    endpoints=inference['endpoints'];primary=endpoints['primary'];t=primary['student_t'];boot=primary['bootstrap']
    complete=all(entry['bootstrap'] is not None for entry in endpoints.values())
    resolved=complete and boot['mc_precision_satisfied']
    degenerate=complete and t['degenerate']
    precision=bool(resolved and not degenerate and t['half_width']<=boot['endpoint_mc_target']*10)
    positive_claim=bool(precision and t['upper']<0 and boot['upper']<0)
    material=bool(positive_claim and t['upper']<-.01 and boot['upper']<-.01)
    status=('missing_or_failed_primary_rows' if not complete else 'degenerate_unresolved' if degenerate
        else 'mc_precision_unresolved' if not resolved else 'precision_unresolved' if not precision
        else 'positive_pending_replication' if positive_claim else 'nonpositive')
    final=endpoints['final_risk'];d=endpoints['D']
    expected=dict(complete=complete,primary_positive=positive_claim,material=material,precision_satisfied=precision,
        guardrails_resolved=bool(complete and all(e['bootstrap']['mc_precision_satisfied'] and not e['student_t']['degenerate'] for name,e in endpoints.items() if name!='primary')),
        claim_status=status,final_risk_regression=bool(final['student_t'] and final['student_t']['mean']>0),
        reduced_rewrite_penalty_support=bool(positive_claim and not d['student_t']['degenerate'] and d['bootstrap']['mc_precision_satisfied'] and d['student_t']['upper']<0 and d['bootstrap']['upper']<0))
    if any(inference[k]!=v for k,v in expected.items()):raise IntegrityError('inference claim differs from retained endpoints')
    return dict(passed=True,resampling_repeated=False)
