"""Paired training orchestration; evaluator evidence never crosses learner APIs."""
import copy
import importlib
import hashlib
import json
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from .artifacts import (SuiteKey, RowKey, IntegrityError, _atomic_write, _envelope,
                        _read, _canonical)
from .provenance import build_provenance, digest
from .trajectory_config import validate_trajectory_config
from .trajectory_tasks import (BatchView, RegressionTask, RegressionCase, SEED_FIELDS,
    generate_regression_case, trajectory_rng, _so, _spectrum, regression_loss,
    population_excess_risk, population_risk, target_signal)
from .trajectory_artifacts import (publish_task_case, load_task_case, publish_terminal_state,
    publish_curve_chunk, load_curve_chunk, validate_curve_chain, save_twin_state,
    restore_twin_state, pack_model_state, restore_model_state, model_product, load_terminal_state,
    validate_trajectory_rows, validate_trajectory_evidence)
from .trajectory_native import least_squares
from .trajectory_engine import ARMS, SUCCESS, initial_pair, advance_pair, charge


def admit_execution(config, store=None, *, purpose='study', suite_id=None):
    """Task6 owns production protocol validation; absence always fails closed.

    trajectory_protocol.admit_execution(config, provenance, purpose=..., suite_id=...)
    must return a finite JSON receipt with admitted=True, bound configuration_hash,
    purpose and suite_id. It must validate selection/seals/registry/stage resources.
    Fixture admission does not create a claim-eligible production receipt.
    """
    config = validate_trajectory_config(config)
    profiling = config['resources']['profiling']['enabled']
    if profiling != (purpose == 'calibration'):
        raise ValueError('profiling is admitted only through dedicated calibration')
    if purpose not in ('study','selection','calibration'):
        raise ValueError('unknown trajectory execution purpose')
    if suite_id is not None and suite_id not in config['suite_ids']:
        raise ValueError('suite is outside configured membership')
    if purpose == 'selection' and config['stage'] != 'development':
        raise ValueError('rate selection is development only')
    provenance, evidence = build_provenance(config)
    if store is not None and (store.row_schema != 'trajectory_v1' or store.provenance != provenance
            or store.root.resolve() != Path(config['artifact_root']).resolve()):
        raise IntegrityError('store source/configuration/environment/root binding changed')
    receipt = dict(schema_version=1, admitted=True, claim_eligible=False,
        configuration_hash=provenance['configuration_hash'], purpose=purpose, suite_id=suite_id)
    if config['execution_scope'] == 'production':
        from .runner import _registry_admits
        _registry_admits(config)
        try:
            verifier = importlib.import_module('.trajectory_protocol', __package__).admit_execution
        except (ImportError, AttributeError) as error:
            raise ValueError('trajectory production protocol verifier is unavailable') from error
        receipt = verifier(config, provenance, purpose=purpose, suite_id=suite_id)
        _canonical(receipt)
        if (receipt.get('admitted') is not True or receipt.get('configuration_hash') != digest(config)
                or receipt.get('purpose') != purpose or receipt.get('suite_id') != suite_id):
            raise ValueError('protocol verifier did not admit this exact execution')
        for field in ('prior_scientific_elapsed_ns','prior_retained_artifact_bytes','prior_peak_rss_bytes'):
            if type(receipt.get(field)) is not int or receipt[field]<0:
                raise ValueError('protocol verifier must supply nonnegative prior resource accounting')
        if purpose=='calibration' and receipt.get('claim_eligible') is not False:
            raise ValueError('calibration admission must be explicitly nonclaimable')
    return config, provenance, evidence, receipt


def rewrite_provider(config, descriptor):
    """Stateless task/event stream; S is independent of method, twin and retries."""
    seed = {k: descriptor[k] for k in SEED_FIELDS}
    n = descriptor['stratum']['n']
    def draw(index):
        rng, words = trajectory_rng(seed, stream='rewrite', repetition_id=index)
        before = copy.deepcopy(rng.bit_generator.state)
        redraws = dict(gaussian=0, qr=0)
        S = (_so(rng,n,redraws)*_spectrum(n,config['rewrites']['conditions'][index]))@_so(rng,n,redraws).T
        return S, dict(seed_material=words, rng_state_before=before,
            rng_state_after=copy.deepcopy(rng.bit_generator.state), redraw_counts=redraws,
            condition_S=float(np.linalg.cond(S)), S=S.tolist())
    return draw


def run_training_pair(batch, method, numerics, horizon, milestones, rewrites):
    """Task6 training-only API: one paired engine, no evaluator or canonical rows.

    Inputs are BatchView, fixed method/numerics, explicit clock/rewrite schedule.
    rewrites is a tuple of precomputed (S, seed diagnostics); no callbacks enter.
    The lower-level advance_pair iterator yields accepted W outside adapters.
    This numerical API performs no
    draws/admission: the selection controller must admit its immutable trial config.
    Scores use both training-loss AUCs normalized by the prespecified batch scale.
    """
    if type(batch) is not BatchView:
        raise ValueError('training core requires only BatchView')
    state = initial_pair(batch, method, numerics)
    sums = dict.fromkeys(ARMS,0.)
    training_failed = dict.fromkeys(ARMS,False)
    evaluation_ns = 0; evaluation_calls=0
    def emit(arm,budget,W,d):
        nonlocal evaluation_ns,evaluation_calls
        evaluation_calls+=1
        start=perf_counter_ns()
        try:
            loss=regression_loss(W,batch.X,batch.Y)
            sums[arm]+=loss
        except (ValueError,FloatingPointError,OverflowError):
            training_failed[arm]=True
        finally:
            evaluation_ns+=perf_counter_ns()-start
    rewrites=tuple(rewrites)
    for event in advance_pair(batch,method,numerics,horizon,milestones,rewrites,state):
        if event["kind"]=="curve":
            emit(event["arm"],event["budget"],event["W"],event["diagnostics"])
    scale=max(regression_loss(np.eye(batch.X.shape[0]),batch.X,batch.Y),
              .01*float(np.sum(batch.Y*batch.Y))/(2*batch.X.shape[1]),1e-12)
    failed=sum(state['progress'][a]['status'] not in SUCCESS or training_failed[a] for a in ARMS)
    auc={a: sums[a]/horizon/scale if not training_failed[a] and state['progress'][a]['status'] in SUCCESS else None for a in ARMS}
    return dict(schema_version=1,claim_eligible=False,training_auc=auc,
        score=None if failed else sum(auc.values())/2,failed_arms=failed,
        progress=state['progress'],costs=state['costs'],evaluation_elapsed_ns=evaluation_ns,
        evaluation_objective_evaluations=evaluation_calls+1,
        products={a:model_product(state['models'][a]) for a in ARMS},
        loss_plus_gradient_evaluations=evaluation_calls+1+sum(c['objective_evaluations']+c['combined_evaluations'] for c in state['costs'].values()),
        rejected_trials=sum(c['rejected_trials'] for c in state['costs'].values()))


def _request(task, request, store):
    if type(request) is not dict or set(request) != {'schema_version','run_config','suite_key','case_descriptor','method_id'} or type(request['schema_version']) is not int or request['schema_version']!=1:
        raise ValueError('requires exact TwinRequest schema')
    if type(task) is not RegressionTask: raise ValueError('requires evaluator RegressionTask')
    suite=SuiteKey.from_json(request['suite_key'])
    config,prov,_,_=admit_execution(request['run_config'],store,suite_id=suite.suite_id)
    if suite != SuiteKey(config['run_id'],config['replication_id'],'trajectories',suite.suite_id):
        raise ValueError('suite identity differs from configuration')
    methods={m['method_id']:m for m in config['method_configs']}
    if request['method_id'] not in methods: raise ValueError('method is not planned; aliases are not rows')
    data=RegressionCase(task,request['case_descriptor'])
    d=data.descriptor
    if any(d[k]!=config[k] for k in ('run_id','replication_id','stage')) or d['suite_id']!=suite.suite_id or d['stratum_id'] not in config['stratum_ids']:
        raise ValueError('descriptor is outside admitted task set')
    key=RowKey(suite.run_id,suite.replication_id,suite.phase,suite.suite_id,d['case_id'],request['method_id'],0)
    return config,prov,data,key,methods[key.method_id]


def _metrics(W,task):
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise'):
            return dict(loss=regression_loss(W,task.X,task.Y),
                total_risk=population_risk(W,task),excess_risk=population_excess_risk(W,task),
                metrics_failure_reason=None)
    except (ValueError,FloatingPointError,OverflowError,np.linalg.LinAlgError) as error:
        return dict(loss=None,total_risk=None,excess_risk=None,
                    metrics_failure_reason=type(error).__name__+': '+str(error))


def _base_row(key,prov,task_ref,horizon):
    return key.to_json()|dict(row_schema='trajectory_v1',provenance=prov,task_ref=task_ref,
                              horizon=horizon,status='ok',failure_reason=None)


def _direct(task,method,row,store,key):
    work_path=store.root/('direct-work-'+digest(key.to_json())+'.json')
    if work_path.exists():
        work=_read(work_path,'trajectory_direct_work')
        if work['key']!=key.to_json() or work['provenance']!=store.provenance or work['task_ref']!=row['task_ref']:
            raise IntegrityError('direct work identity changed')
        W,_=load_terminal_state(store.root,work['terminal_ref'],key,'direct',store.provenance)
        metadata=work['solver_metadata'];outer=work['outer_elapsed_ns'];terminal_ref=work['terminal_ref']
    else:
        began=perf_counter_ns()
        try:
            result=least_squares(task.batch_view(),method['driver'])
        except (np.linalg.LinAlgError,FloatingPointError,ValueError,OverflowError) as error:
            row.update(kind='direct',status='failure',failure_reason=type(error).__name__+': '+str(error),
                attempts=1,outer_elapsed_ns=perf_counter_ns()-began,gradient_evaluations=0,
                terminal_ref=None,metrics=None,solver_metadata=None)
            return row
        outer=perf_counter_ns()-began;W=result.W;metadata=result.metadata
        terminal_ref=publish_terminal_state(store.root,key,'direct',store.provenance,W)
        _atomic_write(work_path,_envelope('trajectory_direct_work',dict(key=key.to_json(),
            provenance=store.provenance,task_ref=row['task_ref'],terminal_ref=terminal_ref,
            outer_elapsed_ns=outer,solver_metadata=metadata)),immutable=True)
    metrics=_metrics(W,task)
    if metrics['metrics_failure_reason']:
        row.update(kind='direct',status='failure',failure_reason=metrics['metrics_failure_reason'],
            attempts=1,outer_elapsed_ns=outer,gradient_evaluations=0,
            terminal_ref=None,metrics=None,solver_metadata=None)
        return row
    metrics.pop('metrics_failure_reason');metrics['rank']=metadata['rank']
    row.update(kind='direct',attempts=1,outer_elapsed_ns=outer,gradient_evaluations=0,
        terminal_ref=terminal_ref,metrics=metrics,solver_metadata=metadata)
    return row


class _Evidence:
    """One bounded pending curve buffer and an authoritative live pointer."""
    def __init__(self,store,key,task_ref,config):
        self.store,self.key,self.task_ref,self.config=store,key,task_ref,config
        self.path=store.root/('twin-'+digest(key.to_json())+'.json')
        self.journal=self.path.with_suffix('.journal.jsonl')
        self.tail=None;self.sequence=0;self.records=[];self.products=[]
        self.io_ns=0;self.evaluator_ns=0;self.metric_failures={};self.counts=dict.fromkeys(ARMS,0)
        self.known_start=None

    def append_journal(self,value):
        import os
        start=perf_counter_ns()
        with self.journal.open('ab') as stream:
            stream.write(_canonical(value)+b'\n');stream.flush();os.fsync(stream.fileno())
        self.io_ns+=perf_counter_ns()-start

    def work_start(self,state,arm,operation):
        self.known_start=copy.deepcopy(state['costs'][arm])
        self.append_journal(dict(kind='start',arm=arm,operation=operation,cost=self.known_start))

    def work_end(self,state,arm):
        self.append_journal(dict(kind='end',arm=arm,cost=copy.deepcopy(state['costs'][arm]),
            timing_ns=copy.deepcopy(state['progress'][arm]['diagnostics']['timing_ns'])))
        self.known_start=None

    def flush(self):
        if not self.records:return
        start=perf_counter_ns()
        self.tail=publish_curve_chunk(self.store.root,self.key,self.sequence,self.tail,self.records,np.array(self.products))
        self.sequence+=1;self.records=[];self.products=[]
        self.io_ns+=perf_counter_ns()-start

    def emit(self,event,task,elapsed_ns):
        start=perf_counter_ns();W=event['W'];arm=event['arm']
        if event['diagnostics'].get('held_after_convergence') and arm in self.metric_failures:return
        metrics=_metrics(W,task)
        self.evaluator_ns+=perf_counter_ns()-start
        if metrics['metrics_failure_reason']:self.metric_failures[arm]=metrics['metrics_failure_reason']
        self.records.append(dict(arm=arm,budget=event['budget'],**metrics,gradient_norm=None,
                                 diagnostics=event['diagnostics']|dict(elapsed_scope='optimizer_including_recovery'),elapsed_ns=elapsed_ns))
        self.products.append(W.copy());self.counts[arm]+=1
        if len(self.records)==64:self.flush()

    def projected_progress(self,state):
        progress=copy.deepcopy(state['progress'])
        for arm,reason in self.metric_failures.items():
            p=progress[arm]
            if p['status'] in SUCCESS:
                p['diagnostics']['training_terminal_status']=p['status']
                p.update(status='numerical_unresolved',failure_reason='evaluator: '+reason,
                         curve_points=self.counts[arm])
        return progress

    def save(self,state):
        start=perf_counter_ns();meta={};arrays={}
        for arm in ARMS:
            meta[arm],arrays[arm]=pack_model_state(state['models'][arm],state['optimizers'][arm])
        n=model_product(state['models']['rewritten']).shape[0]
        arrays['pending_products']=np.array(self.products) if self.products else np.empty((0,n,n))
        payload=dict(schema_version=1,kind='twin_state_v1',row_schema='trajectory_v1',
            provenance=self.store.provenance,key=self.key.to_json(),task_ref=self.task_ref,models=meta,
            progress=self.projected_progress(state),costs=state['costs'],active_arm=state['active_arm'],rng_states={},
            curve_tail=self.tail,next_sequence=self.sequence,pending_records=self.records)
        save_twin_state(self.path,payload,arrays)
        self.io_ns+=perf_counter_ns()-start
        self.append_journal(dict(kind='checkpoint',costs=copy.deepcopy(state['costs'])))

    def pre_product(self,arm,budget):
        for record,W in zip(self.records,self.products):
            if record['arm']==arm and record['budget']==budget:return W.copy()
        tail=self.tail
        while tail is not None:
            payload,products=load_curve_chunk(self.store.root,tail,self.key)
            for record,W in zip(payload['records'],products):
                if record['arm']==arm and record['budget']==budget:return W.copy()
            tail=payload['previous_ref']
        raise IntegrityError('outstanding ordinary point has no exact pre-rewrite curve product')

    def restore(self):
        start=perf_counter_ns()
        saved,arrays=restore_twin_state(self.path,self.store.provenance,self.config)
        if saved['task_ref']!=self.task_ref: raise IntegrityError('checkpoint task identity changed')
        state=dict(models={},optimizers={},active_arm=saved['active_arm'],
                   progress=saved['progress'],costs=saved['costs'])
        for arm in ARMS:
            state['models'][arm],state['optimizers'][arm]=restore_model_state(saved['models'][arm],arrays[arm])
        self.tail=saved['curve_tail'];self.sequence=saved['next_sequence']
        self.counts={a:saved['progress'][a]['curve_points'] for a in ARMS}
        self.records=saved['pending_records'];self.products=list(arrays['pending_products'])
        for rec in self.records:
            if rec['metrics_failure_reason']: self.metric_failures[rec['arm']]=rec['metrics_failure_reason']
        for ref in validate_curve_chain(self.store.root,self.tail,self.key)['chunks']:
            payload,_=load_curve_chunk(self.store.root,ref,self.key)
            for rec in payload['records']:
                if rec['metrics_failure_reason']: self.metric_failures[rec['arm']]=rec['metrics_failure_reason']
        # Reconcile only work after the saved cost frontier; never adopt orphan curves.
        events=[]
        if self.journal.exists():
            try: events=[json.loads(line) for line in self.journal.read_text().splitlines()]
            except (ValueError,UnicodeError) as error: raise IntegrityError('invalid recovery cost journal') from error
        outstanding={};known={a:copy.deepcopy(state['costs'][a]) for a in ARMS}
        known_windows={a:copy.deepcopy(state['progress'][a]['diagnostics']['timing_ns']) for a in ARMS}
        for event in events:
            if event['kind']=='start':outstanding[event['arm']]=event
            elif event['kind']=='end':
                a=event['arm'];outstanding.pop(a,None)
                if event['cost']['combined_evaluations']>=known[a]['combined_evaluations']:
                    known[a]=event['cost'];known_windows[a]=event['timing_ns']
            elif event['kind']=='checkpoint':outstanding={}
            else:raise IntegrityError('unknown recovery journal event')
        for arm in ARMS:
            c=state['costs'][arm];extra=known[arm]
            physical=max(0,extra['combined_evaluations']-c['combined_evaluations'])
            objectives=max(0,extra['objective_only_evaluations']-c['objective_only_evaluations'])
            elapsed=max(0,extra['elapsed_ns']-c['elapsed_ns'])
            c['replayed_gradient_evaluations']+=physical;c['combined_evaluations']+=physical
            c['objective_only_evaluations']+=objectives;c['objective_evaluations']+=physical+objectives
            c['rejected_trials']+=max(0,extra['rejected_trials']-c['rejected_trials'])
            c['elapsed_ns']+=elapsed;c['recovery_elapsed_ns']+=elapsed
            windows=state['progress'][arm]['diagnostics']['timing_ns']
            for name in windows:windows[name]=max(windows[name],known_windows[arm][name])
            if arm in outstanding:
                state['progress'][arm]['diagnostics']['accounting']=dict(status='lower_bound',
                    reason='interrupted optimizer work has unknown physical cost; no ceiling certification')
        self.io_ns+=perf_counter_ns()-start
        return state

    def rebuild_points(self,state,batch):
        from .trajectory_steps import training_point
        from .circuits import Circuit
        points={}
        for arm in ARMS:
            p=state['progress'][arm];marker=p['diagnostics'].get('transaction')
            if marker is None:continue
            k=p['curve_points'];idx=p['event_index']
            if (arm!='rewritten' or state['active_arm']!=arm or type(state['models'][arm]) is not Circuit
                or p['status']!='running' or marker != dict(phase='rewrite_committed_update_outstanding',milestone=k,charged_gradient_budget=k+1)
                or p['gradient_evaluations']!=k+1 or idx<1 or self.config['rewrites']['milestones'][idx-1]!=k):
                raise IntegrityError('invalid outstanding rewrite transaction')
            W=self.pre_product(arm,k)
            current=model_product(state['models'][arm])
            error=float(np.linalg.norm(current-W))/max(1.,float(np.linalg.norm(W)),float(np.linalg.norm(current)))
            if error>self.config['numerics']['rewrite']['max_scaled_product_error']:
                raise IntegrityError('outstanding point is not product preserving')
            self.work_start(state,arm,'point_rebuild')
            start=perf_counter_ns();points[arm]=training_point(W,batch);duration=perf_counter_ns()-start
            charge(state,arm,dict(gradient_evaluations=1,objective_evaluations=1,
                timing_ns=dict(gradient=duration,objective_trial=0,context=0,total=duration)),duration,replay=True)
            self.work_end(state,arm);self.save(state)
        return points


def run_twins(task,config,store):
    """Execute exactly one strict TwinRequest and return its terminal row."""
    run,prov,data,key,method=_request(task,config,store)
    task_ref=publish_task_case(store.root,data,prov)
    row_path=_row_path(store,key)
    if row_path.exists():
        cached=_load_row(row_path,store,key)
        if cached['task_ref']!=task_ref:raise IntegrityError('completed task data changed')
        return cached
    horizon=run['horizon']['gradient_evaluations']
    row=_base_row(key,prov,task_ref,horizon)
    if method['family']=='direct':
        row=_direct(task,method,row,store,key)
        validate_trajectory_rows([row],{key},prov);validate_trajectory_evidence(store.root,[row],prov)
        _atomic_write(row_path,_envelope('trajectory_terminal_row',dict(provenance=prov,key=key.to_json(),row=row)),immutable=True)
        return row
    evidence=_Evidence(store,key,task_ref,run);batch=task.batch_view()
    if evidence.path.exists():state=evidence.restore()
    else:
        state=initial_pair(batch,method,run['numerics']);evidence.save(state)
    recovered=evidence.rebuild_points(state,batch)
    provider=rewrite_provider(run,data.descriptor)
    rewrites=tuple(provider(i) for i in range(len(run['rewrites']['milestones'])))
    for event in advance_pair(batch,method,run['numerics'],horizon,run['rewrites']['milestones'],
                              rewrites,state,recovered_points=recovered):
        kind=event['kind'];arm=event['arm']
        if kind=='curve':evidence.emit(event,task,state['costs'][arm]['elapsed_ns'])
        elif kind=='work_start':evidence.work_start(state,arm,event['operation'])
        elif kind=='work_end':evidence.work_end(state,arm)
        elif kind=='checkpoint':evidence.save(state)
    evidence.flush()
    state['progress']=evidence.projected_progress(state)
    arms={}
    for arm in ARMS:
        p=state['progress'][arm]
        # Oracle failures never feed back into the optimizer loop or training selection.
        if arm in evidence.metric_failures:
            p.update(status='numerical_unresolved',failure_reason='evaluator: '+evidence.metric_failures[arm])
        ref=publish_terminal_state(store.root,key,arm,prov,state['models'][arm],state['optimizers'][arm])
        p['diagnostics']['evidence_timing_ns']=dict(io=evidence.io_ns,evaluator=evidence.evaluator_ns,
            scope='shared_pair_total; repeated on arms for reference, count once')
        arms[arm]=dict(status=p['status'],failure_reason=p['failure_reason'],
            gradient_evaluations=p['gradient_evaluations'],curve_points=p['curve_points'],terminal_ref=ref,
            cost=state['costs'][arm],diagnostics=p['diagnostics'])
    evidence.save(state)
    failures=[a+': '+arms[a]['failure_reason'] for a in ARMS if arms[a]['status'] not in SUCCESS]
    row.update(kind='pair',curve_tail=evidence.tail,arms=arms,status='failure' if failures else 'ok',
               failure_reason='; '.join(failures) or None)
    validate_trajectory_rows([row],{key},prov)
    validate_trajectory_evidence(store.root,[row],prov)
    _atomic_write(row_path,_envelope('trajectory_terminal_row',dict(provenance=prov,key=key.to_json(),row=row)),immutable=True)
    return row


def _row_path(store,key):
    return store.root/('terminal-row-'+digest(key.to_json())+'.json')


def _load_row(path,store,key):
    payload=_read(path,'trajectory_terminal_row')
    if payload['provenance']!=store.provenance or payload['key']!=key.to_json():
        raise IntegrityError('terminal row identity changed')
    row=payload['row'];validate_trajectory_rows([row],{key},store.provenance)
    validate_trajectory_evidence(store.root,[row],store.provenance)
    return row


def execute_trajectory_suite(config,suite_id,store):
    """Stream cases/methods, then publish one complete immutable observation.

    Partial rows and task pointers retain completed work on recovery. Only the
    SuiteStore manifest counts observations. Physical cost journals never do.
    A resource receipt records whole orchestration, including failed solver calls,
    evaluator/data/I/O/import admission work; arm costs cover optimizer work only.
    """
    began=perf_counter_ns()
    config,prov,evidence,admission=admit_execution(config,store,suite_id=suite_id)
    suite=SuiteKey(config['run_id'],config['replication_id'],'trajectories',suite_id)
    receipt_path=store.root/('completed-admission-'+digest(suite.to_json())+'.json')
    if receipt_path.with_suffix('.overrun.json').exists():
        raise ValueError('completed receipt has an unresolved publication overrun')
    if receipt_path.exists():
        receipt=_read(receipt_path,'trajectory_completed_admission')
        if receipt['provenance']!=prov or receipt['suite_key']!=suite.to_json():
            raise IntegrityError('completed admission changed')
        store.load_suite(suite)
        return receipt
    prior_cost_path=store.root/('suite-cost-'+digest(suite.to_json())+'.jsonl')
    prior_elapsed=0;unknown=False
    if prior_cost_path.exists():
        entries=[json.loads(line) for line in prior_cost_path.read_text().splitlines()]
        prior_elapsed=sum(e.get('elapsed_ns',0) for e in entries if e['kind']=='end')
        unknown=sum(e['kind']=='start' for e in entries)!=sum(e['kind']=='end' for e in entries)
    def log(value):
        import os
        with prior_cost_path.open('ab') as stream:
            stream.write(_canonical(value)+b'\n');stream.flush();os.fsync(stream.fileno())
    log(dict(kind='start'))
    rows=[];expected=set();data_ns=0;evaluator_ns=0;summary_refs=[]
    for sid in config['stratum_ids']:
        seed=dict(run_id=config['run_id'],replication_id=config['replication_id'],stage=config['stage'],
                  suite_id=suite_id,stratum_id=sid,data_repetition_id=0)
        first=RowKey(suite.run_id,suite.replication_id,'trajectories',suite_id,f'tr-s{sid:03d}-d0',config['method_configs'][0]['method_id'],0)
        pointer=store.root/('task-pointer-'+digest(seed)+'.json')
        if pointer.exists():
            saved=_read(pointer,'trajectory_task_pointer')
            data=load_task_case(store.root,saved['task_ref'],first,prov)
        else:
            draw_start=perf_counter_ns();data=generate_regression_case(config,seed)
            data_ns+=perf_counter_ns()-draw_start
            ref=publish_task_case(store.root,data,prov)
            _atomic_write(pointer,_envelope('trajectory_task_pointer',dict(task_ref=ref)),immutable=True)
        # Timing order has its own namespace and cannot perturb data/rewrite streams.
        rng,_=trajectory_rng(seed,stream='timing_order')
        for index in rng.permutation(len(config['method_configs'])):
            method=config['method_configs'][int(index)]
            key=RowKey(suite.run_id,suite.replication_id,'trajectories',suite_id,data.descriptor['case_id'],method['method_id'],0)
            expected.add(key);path=_row_path(store,key)
            if path.exists():row=_load_row(path,store,key)
            else:
                row=run_twins(data.task,dict(schema_version=1,run_config=config,suite_key=suite.to_json(),
                    case_descriptor=data.descriptor,method_id=method['method_id']),store)
                _atomic_write(path,_envelope('trajectory_terminal_row',dict(provenance=prov,key=key.to_json(),row=row)),immutable=True)
            rows.append(row)
            summary_path=store.root/('summary-'+digest(key.to_json())+'.json')
            if not summary_path.exists():
                summary_start=perf_counter_ns();summary=summarize_pair(store.root,row)
                evaluator_ns+=perf_counter_ns()-summary_start
                _atomic_write(summary_path,_envelope('trajectory_evaluator_summary',dict(
                    key=key.to_json(),provenance=prov,summary=summary)),immutable=True)
            saved_summary=_read(summary_path,'trajectory_evaluator_summary')
            if saved_summary['key']!=key.to_json() or saved_summary['provenance']!=prov:
                raise IntegrityError('evaluator summary identity changed')
            summary_refs.append(dict(path=summary_path.name,sha256=hashlib.sha256(summary_path.read_bytes()).hexdigest()))
    rows.sort(key=lambda r:(r['case_id'],r['method_id']))
    store.commit_suite(suite,rows,expected)
    from .trajectory_profiles import resource_receipt
    lower_bound=unknown or any(a['diagnostics']['accounting']['status']!='exact'
        for row in rows if row['kind']=='pair' for a in row['arms'].values())
    elapsed=perf_counter_ns()-began
    log(dict(kind='end',elapsed_ns=elapsed))
    # Other stage work is supplied by the trusted production admission controller.
    prior_stages=admission.get('prior_scientific_elapsed_ns',0)
    prior_suites=0
    for path in store.root.glob('completed-admission-*.json'):
        if path==receipt_path or path.name.endswith('.overrun.json'):continue
        prior=_read(path,'trajectory_completed_admission')
        if prior['provenance']!=prov:raise IntegrityError('prior suite admission provenance changed')
        prior_suites+=prior['elapsed_ns']+prior['receipt_allowance']['elapsed_ns']
    final_start=perf_counter_ns()
    gate=resource_receipt(config,store.root,evidence['discovery'],
                          elapsed_ns=prior_stages+prior_suites+prior_elapsed+perf_counter_ns()-began,
                          accounting_complete=not lower_bound,
                          prior_storage_bytes=admission.get('prior_retained_artifact_bytes',0),
                          prior_peak_rss_bytes=admission.get('prior_peak_rss_bytes',0))
    total=prior_elapsed+perf_counter_ns()-began
    windows=dict(data=data_ns,gradient=0,objective_trial=0,rewrite=0,io=0,evaluator=evaluator_ns,report=0)
    for row in rows:
        if row['kind']=='pair':
            for arm in ARMS:
                for category in ('gradient','objective_trial','rewrite'):
                    windows[category]+=row['arms'][arm]['diagnostics']['timing_ns'][category]
            shared=row['arms']['rewritten']['diagnostics'].get('evidence_timing_ns',{})
            windows['io']+=shared.get('io',0);windows['evaluator']+=shared.get('evaluator',0)
        elif row['solver_metadata'] is not None:
            windows['objective_trial']+=row['solver_metadata']['timing_ns']['objective_trial']
    total=max(total,sum(windows.values()))
    windows['context']=total-sum(windows.values())
    receipt=dict(schema_version=1,provenance=prov,suite_key=suite.to_json(),
        claim_eligible=config['execution_scope']=='production' and gate['status']=='passed',
        status=gate['status'],planned_rows=len(expected),completed_rows=len(rows),
        failed_rows=sum(r['status']=='failure' for r in rows),resource_gate=gate,
        elapsed_ns=total,timing_ns=windows,
        timing_policy='disjoint observed data/optimizer/evidence/evaluator windows; context is all residual orchestration including validation and unseparated publication I/O',
        data_elapsed_ns=data_ns,
        evaluator_elapsed_ns=evaluator_ns,summary_refs=summary_refs,
        accounting_status='lower_bound' if lower_bound else 'exact',
        admission=admission,receipt_allowance=dict(bytes=65536,elapsed_ns=1000000000,
            policy='nonrecursive final receipt publication allowance included in resource gate'))
    raw=_envelope('trajectory_completed_admission',receipt)
    if len(raw)>65536:raise ValueError('completed receipt exceeds declared publication allowance')
    _atomic_write(receipt_path,raw,immutable=True)
    from .runner import _whole_peak, _storage_bytes
    if (perf_counter_ns()-final_start>1000000000
            or _whole_peak()>gate['memory_admission']['allowance_bytes']
            or _storage_bytes(store.root)+admission.get('prior_retained_artifact_bytes',0)>config['resources']['storage_budget_bytes']):
        _atomic_write(receipt_path.with_suffix('.overrun.json'),_envelope('trajectory_receipt_overrun',
            dict(status='resource_blocked',reason='final publication exceeded time, memory or storage allowance')),immutable=True)
        raise ValueError('final receipt publication exceeded its resource allowance')
    return receipt


def summarize_pair(root,row):
    """Evaluator-only retained-evidence summary; failures never acquire full AUCs.

    This function is separate from training selection. QR target construction is
    evaluator work, explicitly timed; it never changes training status or rates.
    """
    began=perf_counter_ns();root=Path(root)
    key=RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
    task=load_task_case(root,row['task_ref'],key,row['provenance']).task
    signal=target_signal(task);noise_floor=task.T.shape[0]*task.noise_std**2/2
    targets=None;geometry=None;target_failure=None;target_cost=None
    start=perf_counter_ns()
    try:
        solved=least_squares(task.batch_view(),'gelsy')
        L0=regression_loss(np.eye(task.T.shape[0]),task.X,task.Y);LLS=solved.metadata['loss']
        targets=dict(risk=[noise_floor+f*signal for f in (.01,.0001)],
                     training=[LLS+max(1e-12*max(1.,L0),f*max(0.,L0-LLS)) for f in (.01,.0001)])
        sign=float(np.linalg.slogdet(solved.W)[0])
        geometry=dict(least_squares_determinant_sign=sign,singular=sign==0,
            opposite_initial_component=sign<0,geometry_stress=task.noise_std>0 and sign<0,
            dense_domain='finite unrestricted',factor_domain='invertible factors; endpoint checks only')
        target_cost=solved.metadata
    except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError) as error:
        target_failure=type(error).__name__+': '+str(error)
    target_elapsed=perf_counter_ns()-start
    if row['kind']=='direct':
        return dict(schema_version=1,kind='direct',metrics=row['metrics'],geometry=geometry,
                    target_failure_reason=target_failure,evaluator_elapsed_ns=perf_counter_ns()-began)
    histories={a:[] for a in ARMS};products={a:{} for a in ARMS}
    for ref in validate_curve_chain(root,row['curve_tail'],key)['chunks']:
        payload,Ws=load_curve_chunk(root,ref,key)
        for record,W in zip(payload['records'],Ws):
            histories[record['arm']].append(record);products[record['arm']][record['budget']]=W
    arms={}
    for arm in ARMS:
        records=histories[arm];terminal=row['arms'][arm]
        complete=(terminal['status'] in SUCCESS and len(records)==row['horizon']
                  and all(r['metrics_failure_reason'] is None for r in records))
        last=records[-1] if records else None
        censor={}
        if targets is not None:
            for name,metric in (('risk','total_risk'),('training','loss')):
                censor[name]=[]
                for threshold in targets[name]:
                    hit=next((r for r in records if r[metric] is not None and r[metric]<=threshold),None)
                    censor[name].append(dict(threshold=threshold,attained=hit is not None,
                        gradient_budget=None if hit is None else hit['budget'],
                        elapsed_ns=None if hit is None else hit['elapsed_ns'],
                        right_censored=hit is None,last_observed_budget=records[-1]['budget'] if records else 0))
        arms[arm]=dict(complete=complete,
            normalized_risk_auc=sum(r['excess_risk'] for r in records)/row['horizon']/signal if complete else None,
            final_total_risk=None if last is None else last['total_risk'],
            final_excess_risk=None if last is None else last['excess_risk'],
            time_to_target=censor,status=terminal['status'])
    both=all(a['complete'] for a in arms.values())
    separation=[dict(budget=k,frobenius=float(np.linalg.norm(products['rewritten'][k]-products['unrewritten'][k])))
        for k in sorted(products['rewritten'].keys()&products['unrewritten'].keys())]
    return dict(schema_version=1,kind='pair',complete=both,target_signal=signal,noise_floor=noise_floor,
        arms=arms,rewrite_risk_penalty=(arms['rewritten']['normalized_risk_auc']-arms['unrewritten']['normalized_risk_auc']) if both else None,
        twin_separation=separation,geometry=geometry,target_failure_reason=target_failure,
        target_solver_metadata=target_cost,target_solver_outer_elapsed_ns=target_elapsed,
        evaluator_elapsed_ns=perf_counter_ns()-began)
