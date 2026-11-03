"""Fair fixed-grammar rate search using only the paired training-loss objective."""
import copy
import math
from time import perf_counter


def profiles(config):
    result=[]
    for method in config['method_configs']:
        if 'rate' not in method:continue
        if method['method_id']=='dense_adam':
            for b1 in config['tuning']['adam_beta1']:
                for b2 in config['tuning']['adam_beta2']:
                    result.append(dict(method,beta1=b1,beta2=b2))
        else:result.append(copy.deepcopy(method))
    return result


def choose_trial(trials, tolerance=1e-6):
    """Full finite objectives dominate incomplete ones; nulls never become zero.

    Ties are measured against the finite minimum (not a nontransitive comparator).
    """
    finite=[r for r in trials if r['score'] is not None]
    if finite:
        best=min(r['score'] for r in finite)
        candidates=[r for r in finite if r['score']<=best+tolerance]
    else:candidates=list(trials)
    if not candidates:raise ValueError('no completed trial settings')
    return min(candidates,key=lambda r:(r['failed_runs'],r['loss_plus_gradient_evaluations'],
        r['rejected_trials'],r['rate'],tuple(r['moments'])))


def search_profile(evaluate, tuning):
    """Fixed grid, meaningful-boundary expansion, two neighbor-midpoint rounds.

    evaluate(exponent) returns the retained full-denominator training receipt.
    Limits stop between indivisible paired trials; actual overruns remain visible.
    """
    began=perf_counter();trials=[];visited=set();stop=None
    new=tuning.get("completion_policy")=="complete_prespecified_grammar_v1"
    def run(e):
        nonlocal stop
        if e in visited:return True
        if not new and len(trials)>=tuning['max_settings_per_profile']:stop='settings_budget';return False
        if not new and perf_counter()-began>=tuning['max_seconds_per_profile']:stop='runtime_budget';return False
        row=evaluate(e)
        if row['exponent']!=e or row['rate']!=2.**e:raise ValueError('trial rate identity changed')
        if row['score'] is not None and not math.isfinite(row['score']):raise ValueError('nonfinite training score')
        trials.append(row);visited.add(e);return True
    initial_complete=all(run(e) for e in tuning['initial_exponents'])
    bounds=tuning['exponent_bounds'];tol=tuning['tie_tolerance']
    def meaningful_boundary():
        best=choose_trial(trials,tol)
        if best['score'] is None:return False
        edge=best['exponent'] in (min(visited),max(visited))
        others=[r['score'] for r in trials if r is not best and r['score'] is not None]
        return edge and (not others or min(others)-best['score']>tol)
    while trials and initial_complete and meaningful_boundary():
        best=choose_trial(trials,tol);e=best['exponent']
        outward=e+(-tuning['expansion_step'] if e==min(visited) else tuning['expansion_step'])
        if not bounds[0]<=outward<=bounds[1] or not run(outward):break
    if trials and choose_trial(trials,tol)['score'] is not None and initial_complete:
        for _ in range(tuning['refinement_rounds']):
            e=choose_trial(trials,tol)['exponent'];ordered=sorted(visited);i=ordered.index(e)
            neighbors=([ordered[i-1]] if i else [])+([ordered[i+1]] if i+1<len(ordered) else [])
            for neighbor in neighbors:
                if not run((e+neighbor)/2):break
            if stop:break
    if not new and perf_counter()-began>=tuning['max_seconds_per_profile']:stop='runtime_budget'
    selected=choose_trial(trials,tol) if trials else None
    status=('all_incomplete' if selected is None or selected['score'] is None else
            'unresolved_boundary' if meaningful_boundary() else 'resource_unresolved' if stop else 'resolved')
    result=dict(selected=selected,trials=trials,status=status,stop_reason=stop,
                elapsed_seconds=perf_counter()-began)
    if new:
        finite=selected is not None and selected['score'] is not None
        result.update(status='resolved' if finite else 'all_incomplete',grammar_complete=True,
            finite_trial_available=finite,boundary_diagnostic=('lower_domain_edge' if selected['exponent']==bounds[0] else
                'upper_domain_edge' if selected['exponent']==bounds[1] else 'none') if finite else 'none')
    return result


def _evaluate_setting(config,cases,method,exponent,root,provenance,deadline,execution=None):
    """One planned setting; pass BatchView only into the shared optimizer engine."""
    from time import perf_counter_ns
    from .trajectories import run_training_pair,_run_training_pair_in_execution
    from .trajectory_evidence import publish_receipt
    start=perf_counter_ns();method=dict(method,rate=2.**exponent);runs=[];products={}
    for index,(identity,batch,rewrites) in enumerate(cases):
        if deadline is not None and perf_counter()>=deadline:
            runs.append(dict(identity=identity,status='not_executed_budget',score=None,failed_arms=2,
                             loss_plus_gradient_evaluations=0,rejected_trials=0));continue
        args=(batch,method,config['numerics'],config['horizon']['gradient_evaluations'],config['rewrites']['milestones'],rewrites)
        result=(run_training_pair(*args) if execution is None else
                _run_training_pair_in_execution(*args,execution=execution))
        for arm,W in result.pop('products').items():products[f'case{index}_{arm}']=W
        runs.append(dict(identity=identity,**result))
    complete=all(r['score'] is not None for r in runs)
    row=dict(exponent=exponent,rate=2.**exponent,
        score=sum(r['score'] for r in runs)/len(cases) if complete else None,
        failed_runs=sum(r['failed_arms'] for r in runs),
        loss_plus_gradient_evaluations=sum(r['loss_plus_gradient_evaluations'] for r in runs),
        rejected_trials=sum(r['rejected_trials'] for r in runs),
        moments=[method['beta1'],method['beta2']] if method['method_id']=='dense_adam' else [],
        elapsed_ns=perf_counter_ns()-start,planned_pairs=len(cases),complete_pairs=sum(r['score'] is not None for r in runs))
    if execution is not None:execution.check_boundary('trial_publication')
    ref=publish_receipt(root,'trajectory_trial_v1',dict(schema_version=1,configuration_hash=provenance['configuration_hash'],
        method=method,objective='training_loss_auc',claim_eligible=False,runs=runs,summary=row),products)
    return dict(row,receipt=ref)


def select_trajectory_rates(config,store):
    """Immutable development search store; never mutate its configuration per rate."""
    from .trajectory_config import validate_trajectory_config
    config=validate_trajectory_config(config)
    from pathlib import Path
    from .trajectory_evidence import _legacy_cached_stage
    from .trajectory_execution_scope import _cheap_store_identity
    _cheap_store_identity(config,store)
    cached=_legacy_cached_stage(config,Path(config['artifact_root'])/'selection.json','trajectory_selection_v1')
    if cached is not None:return cached[1]
    from .trajectory_execution_scope import _open_stage_execution
    with _open_stage_execution(config,purpose="selection",operation_kind="selection",store=store) as execution:
        return _select_trajectory_rates_in_execution(config,store,execution)


def _select_trajectory_rates_in_execution(config,store,execution):
    from pathlib import Path
    from time import perf_counter_ns
    from .artifacts import IntegrityError, _atomic_write
    from .provenance import digest,canonical
    from .trajectory_config import validate_trajectory_config
    from .trajectory_tasks import generate_regression_case
    from .trajectories import admit_execution,rewrite_provider
    from .trajectory_evidence import publish_receipt,read_receipt,write_pointer,read_stage_receipt,finalize_stage_receipt
    from .configuration import read_json
    from .runner import _whole_peak,GateError
    config=validate_trajectory_config(config,expected_stage='development')
    if config['selection_binding']['receipt_path'] is not None:
        raise ValueError('selected development is not a search configuration')
    execution.fresh(config,store)
    config=execution.config;prov=execution.provenance;evidence=execution.evidence;admission=execution.admission
    kind='trajectory_selection_v2' if config['schema_version']==2 else 'trajectory_selection_v1'
    pointer=store.root/'selection.json'
    if pointer.exists():
        saved,_=read_stage_receipt(read_json(pointer),kind)
        if saved['provenance']!=prov:raise IntegrityError('selection provenance changed')
        return saved
    start_marker=store.root/'selection-start.json'
    if start_marker.exists():
        raise GateError('interrupted search has unknown physical work; retain it and start a fresh linked search')
    began=execution.started;_atomic_write(start_marker,canonical(dict(configuration_hash=digest(config))),immutable=True)
    cases=[]
    for sid in config['suite_ids']:
        for stratum in config['stratum_ids']:
            execution.check_boundary('data')
            identity=dict(run_id=config['run_id'],replication_id=config['replication_id'],stage='development',
                          suite_id=sid,stratum_id=stratum,data_repetition_id=0)
            case=generate_regression_case(config,identity);provider=rewrite_provider(config,case.descriptor)
            cases.append((identity,case.task.batch_view(),tuple(provider(i) for i in range(3))))
    results=[];selected=copy.deepcopy(config['method_configs'])
    for profile in profiles(config):
        execution.fresh(config,store);execution.check_boundary('profile')
        deadline=None if execution.results_first else min(perf_counter()+config['tuning']['max_seconds_per_profile'],
                     perf_counter()+execution.remaining_ns/1e9)
        result=search_profile(lambda e:_evaluate_setting(config,cases,profile,e,store.root,prov,deadline,execution),config['tuning'])
        results.append(dict(profile={k:v for k,v in profile.items() if k!='rate'},**result))
    statuses={};limits=[]
    for method in selected:
        if 'rate' not in method:continue
        matches=[p for p in results if p['profile']['method_id']==method['method_id']]
        trials=[p['selected'] for p in matches if p['selected'] is not None]
        chosen=choose_trial(trials,config['tuning']['tie_tolerance']) if trials else None
        winning=next((p for p in matches if p['selected'] is chosen),None)
        if chosen:
            method['rate']=chosen['rate']
            if chosen['moments']:method.update(beta1=chosen['moments'][0],beta2=chosen['moments'][1])
        status='all_incomplete' if winning is None else winning['status']
        # An unexplored competing moment profile prevents an optimized label.
        if any(p['status']!='resolved' for p in matches) and status=='resolved':status='profile_unresolved'
        statuses[method['method_id']]=status
        if status!='resolved':limits.append(dict(method_id=method['method_id'],status=status,
            role='primary' if method['method_id'] in ('right_raw','gd_raw') else 'descriptive_control'))
    elapsed=perf_counter_ns()-began
    primary=all(statuses[m]=='resolved' for m in ('right_raw','gd_raw'))
    receipt=dict(schema_version=2 if execution.results_first else 1,kind=kind,provenance=prov,search_config=config,
        objective='training_loss_auc',incomplete_ordering='complete_finite_before_null;prespecified_tie_order',
        profiles=results,selected_methods=selected,selected_rates_hash=digest(selected),
        primary_eligible=primary,statuses=statuses,limitations=limits,claim_eligible=False,
        artifact_root=str(store.root.resolve()),elapsed_ns=elapsed,peak_rss_bytes=_whole_peak(),
        accounting_status='exact',evidence=[],admission=admission)
    if execution.results_first:
        receipt.update(grammar_complete=all(p['grammar_complete'] for p in results),
            finite_primary_trial_available=all(any(p['finite_trial_available'] for p in results if p['profile']['method_id']==m) for m in ('right_raw','gd_raw')),
            boundary_diagnostic=[dict(profile_index=i,diagnostic=p['boundary_diagnostic']) for i,p in enumerate(results) if p['boundary_diagnostic']!='none'],
            comparison_scope='prespecified_finite_search_policy')
    from .trajectory_profiles import resource_receipt
    receipt['resource_gate']=resource_receipt(config,store.root,evidence['discovery'],
        elapsed_ns=elapsed+admission.get('prior_scientific_elapsed_ns',0),accounting_complete=True,
        prior_storage_bytes=admission.get('prior_retained_artifact_bytes',0),
        prior_peak_rss_bytes=admission.get('prior_peak_rss_bytes',0),
        **({'resource_provision':execution.admission['resource_provision']} if execution.results_first else {}))
    receipt['primary_eligible']=primary and receipt['resource_gate']['status']=='passed'
    if execution.results_first:receipt['resource_passed']=receipt['resource_gate']['status']=='passed'
    prior={k:admission.get(k,0) for k in ('prior_scientific_elapsed_ns','prior_retained_artifact_bytes','prior_peak_rss_bytes')}
    prior['accounting_complete']=True
    return finalize_stage_receipt(store.root,kind,receipt,pointer,config=config,prior=prior,execution=execution)


def materialize_selected_config(config,selection_ref,*,artifact_root,protocol_path):
    """New canonical config/store from a selection receipt; old search stays sealed."""
    from pathlib import Path
    from .trajectory_evidence import read_stage_receipt
    from .trajectory_config import validate_trajectory_config
    from .provenance import digest
    selected,_=read_stage_receipt(selection_ref,'trajectory_selection_v2' if config['schema_version']==2 else 'trajectory_selection_v1')
    result=copy.deepcopy(config);source=selected['search_config']
    if result['execution_scope']!=source['execution_scope'] or result['population']!=source['population']:
        raise ValueError('selection population/scope differs; fixtures cannot promote')
    if Path(artifact_root).resolve()==Path(source['artifact_root']).resolve():
        raise ValueError('canonical selected development requires a separate store')
    by_id={m['method_id']:m for m in selected['selected_methods']}
    result['method_configs']=[copy.deepcopy(by_id[m['method_id']]) for m in result['method_configs']]
    result['selection_binding']=dict(receipt_path=selection_ref['path'],receipt_sha256=selection_ref['sha256'],
                                     selected_rates_hash=digest(selected['selected_methods']))
    result.update(artifact_root=str(artifact_root),protocol_path=str(protocol_path))
    return validate_trajectory_config(result)


def materialize_starting_config(config):
    """Allocate starting-grid rates explicitly; IDs remain the caller's allocation."""
    from .trajectory_config import validate_trajectory_config
    result=validate_trajectory_config(config,expected_stage='development',allow_draft=True)
    if result['selection_binding']['receipt_path'] is not None:raise ValueError('starting search cannot be selected')
    for method in result['method_configs']:
        if 'rate' in method:method['rate']=2.**result['tuning']['initial_exponents'][0]
    return validate_trajectory_config(result,allow_draft=result['run_id'] is None or result['replication_id'] is None)
