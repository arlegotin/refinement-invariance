"""Development-only equal-data search over raw and scalar-normalized local rules.

Gram caches contain actual parent, split and residual component inner products.
All objectives are means over the same suite/stratum/mass cells. Search resolution
is operational, never a certificate of a continuum optimum.
"""
import math
from time import perf_counter

import numpy as np
from scipy.optimize import minimize

from .circuits import Array, JsonObject
from .configuration import fields, positive
from .generators import Case, MASS_FRACTIONS
from .provenance import digest as content_hash
from .rules import MethodConfig, direction, rule_metadata, FIXED_COMPONENT_WEIGHTS

FIXED_WEIGHTS = FIXED_COMPONENT_WEIGHTS
NUMERICAL_RESOLUTION = float(64*np.finfo(float).eps)


def fixed_methods():
    return [MethodConfig(f'{family}_{"normalized" if normalized else "raw"}',family,None,normalized)
            for family in FIXED_WEIGHTS for normalized in (False,True)]


def coefficients(method):
    return method.weights if method.family == 'mixed' else FIXED_WEIGHTS[method.family]


def equivalent_rules(first, second):
    """Compare mathematical coefficients, independent of nominal ID/family."""
    return first.normalized == second.normalized and coefficients(first) == coefficients(second)


def _tie_key(method):
    weights = coefficients(method)
    return (rule_metadata(method)['dense_products'], sum(w > 0 for w in weights),
            method.normalized, weights)


def _weights(weights):
    # Reuse the actual rule's feasibility policy; do not clip or renormalize.
    values = np.asarray(weights)
    if values.shape != (3,) or values.dtype.kind not in 'fiu':
        raise ValueError('weights must be three real simplex coordinates')
    return np.array(MethodConfig('feasibility','mixed',tuple(values),False).weights)


def component_grams(case: Case, t: float, normalized: bool) -> dict[str,Array]:
    if not isinstance(case, Case): raise ValueError('case must be a Case')
    if type(normalized) is not bool: raise ValueError('normalized must be bool')
    if isinstance(t,bool) or not isinstance(t,(int,float)) or not 0 < t < 1:
        raise ValueError('t must lie strictly between zero and one')
    P=[]; S=[]
    B,C,G=case.B,case.C,case.G
    for family in ('gd','left','right'):
        method=MethodConfig('component',family,None,normalized)
        P.append(direction(B@C,G,method))
        S.append(t*(direction(B,G@C.T,method)@C)+(1-t)*(B@direction(C,B.T@G,method)))
    parent=np.array(P).reshape(3,-1); split=np.array(S).reshape(3,-1)
    residual=parent-split
    with np.errstate(over='raise',invalid='raise'):
        result={name: value@value.T for name,value in
                (('parent',parent),('split',split),('residual',residual))}
    if any(not np.all(np.isfinite(g)) for g in result.values()):
        raise ValueError('nonfinite component Gram matrix')
    return result


def _quadratic_r(grams, weights):
    norms={}
    for name in ('parent','split','residual'):
        gram=grams[name]
        square=float(weights@gram@weights)
        # A negative dot due solely to rounding is bounded against its absolute sum.
        error=NUMERICAL_RESOLUTION*float(np.abs(weights)@np.abs(gram)@np.abs(weights))
        if not math.isfinite(square) or square < -error:
            raise ValueError('unresolved Gram quadratic norm')
        norms[name]=math.sqrt(max(0.,square))
    denominator=norms['parent']+norms['split']
    if denominator <= 0 or not math.isfinite(denominator):
        raise ValueError('undefined/stalled cached discrepancy')
    result=2*norms['residual']/denominator
    if not math.isfinite(result) or result > 2+NUMERICAL_RESOLUTION:
        raise ValueError('unresolved cached discrepancy')
    return result


def cached_r(grams: dict[str,Array], weights: Array) -> float:
    fields(grams, {'parent','split','residual'}, 'component grams')
    for gram in grams.values():
        if not isinstance(gram,np.ndarray) or gram.shape != (3,3) or not np.all(np.isfinite(gram)):
            raise ValueError('Gram matrices must be finite 3 by 3 arrays')
    return _quadratic_r(grams,_weights(weights))


def simplex_lattice(q: int) -> Array:
    positive(q,'q',integer=True)
    return np.array([(i/q,j/q,(q-i-j)/q) for i in range(q+1) for j in range(q-i+1)],dtype=float)


def _plateau_starts(lattice, values, q):
    """Lexicographically first representative per connected minimum plateau."""
    indices={tuple(np.rint(w*q).astype(int)): i for i,w in enumerate(lattice)}
    tolerance=NUMERICAL_RESOLUTION*max(1.,float(np.max(np.abs(values))))
    def neighbors(i):
        point=np.rint(lattice[i]*q).astype(int)
        for a in range(3):
            if point[a] == 0: continue
            for b in range(3):
                if a == b: continue
                other=point.copy();other[a]-=1;other[b]+=1
                yield indices[tuple(other)]
    seen=set(); starts=[]
    for i in range(len(lattice)):
        if i in seen: continue
        group={i}; pending=[i]; seen.add(i)
        while pending:
            current=pending.pop()
            for n in neighbors(current):
                # Compare to the plateau anchor to avoid chained tolerance drift.
                if n not in seen and abs(values[n]-values[i]) <= tolerance:
                    group.add(n);seen.add(n);pending.append(n)
        minimum=min(values[j] for j in group)
        if all(values[n] >= minimum-tolerance
               for j in group for n in neighbors(j) if n not in group):
            starts.append(min(lattice[j].tolist() for j in group))
    return sorted(starts)


class _BudgetEnd(Exception):
    pass


def select_local_rules(cases: list[Case], *, tau_tune: float, budget: JsonObject, boundary=None) -> JsonObject:
    positive(tau_tune,'tau_tune')
    if boundary is not None and not callable(boundary):raise ValueError('resource boundary must be callable')
    uncapped=isinstance(budget,dict) and 'completion_policy' in budget
    if uncapped:
        fields(budget,{'completion_policy'},'selection completion')
        if budget['completion_policy']!='two_consecutive_refinements_v1':raise ValueError('unknown selection completion')
    else:
        fields(budget,{'max_q','max_evaluations','max_wall_seconds'},'selection budget')
        positive(budget['max_q'],'max_q',integer=True)
        positive(budget['max_evaluations'],'max_evaluations',integer=True)
        positive(budget['max_wall_seconds'],'max_wall_seconds')
        if budget['max_q'] < 8 or budget['max_evaluations'] < 8:
            raise ValueError('budget must admit q=8 and eight fixed comparator scores')
    if not isinstance(cases,list) or not cases or any(not isinstance(c,Case) for c in cases):
        raise ValueError('nonempty development cases required')
    identities=[dict(case_id=c.case_id,seed_material=list(c.seed_material)) for c in cases]
    if any(c.seed_material[1] != 1 or c.seed_material[4] != 1 for c in cases):
        raise ValueError('selection accepts only development namespace cases')
    if len({(c.case_id,c.seed_material) for c in cases}) != len(cases):
        raise ValueError('duplicate full case/seed identity')
    if len({c.seed_material[2:4] for c in cases}) != 1:
        raise ValueError('selection cases must share a run and replication')
    suites={}
    for case in cases:
        suite=case.seed_material[2:6]
        suites.setdefault(suite,set()).add((case.stratum_id,case.data_repetition_id))
    if any(strata != next(iter(suites.values())) for strata in suites.values()):
        raise ValueError('selection requires the same strata in every suite')
    repetitions={}
    for stratum,repetition in next(iter(suites.values())):
        repetitions.setdefault(stratum,set()).add(repetition)
    if any(r != next(iter(repetitions.values())) for r in repetitions.values()):
        raise ValueError('equal stratum weighting requires the same data repetitions')
    started=perf_counter(); evaluations=0; records=[]; outcomes=[]; history=[]
    # Never key by case_id alone: it repeats across suite indices.
    if boundary is not None:boundary()
    caches={normalized:[component_grams(case,t,normalized) for case in cases for t in MASS_FRACTIONS]
            for normalized in (False,True)}
    def score(weights,normalized,*,mandatory=False):
        nonlocal evaluations
        if not mandatory and not uncapped:
            if evaluations >= budget['max_evaluations']: raise _BudgetEnd('max_evaluations')
            if perf_counter()-started >= budget['max_wall_seconds']: raise _BudgetEnd('max_wall_seconds')
        if boundary is not None and evaluations%256==0:boundary()
        evaluations+=1
        value=math.fsum(_quadratic_r(g,np.asarray(weights,dtype=float)) for g in caches[normalized])/len(caches[normalized])
        if not math.isfinite(value): raise ValueError('nonfinite selection objective')
        return value
    def retain(weights,normalized,value,origin):
        method=MethodConfig(f'candidate_{"normalized" if normalized else "raw"}','mixed',tuple(weights),normalized)
        records.append(dict(method=method,score=value,origin=origin))
    fixed_scores=[]
    # Mandatory comparator evaluation is indivisible, including on a time-limited search.
    for method in fixed_methods():
        value=score(coefficients(method),method.normalized,mandatory=True)
        fixed_scores.append(dict(method=method.to_json(),weights=list(coefficients(method)),score=value,
                                 tie_break=list(_tie_key(method)[:3])+[list(coefficients(method))]))
        retain(coefficients(method),method.normalized,value,'fixed')
    fixed_min=min(r['score'] for r in fixed_scores)
    comparator_record=min((r for r in fixed_scores if r['score'] <= fixed_min+tau_tune),
                          key=lambda r:_tie_key(MethodConfig.from_json(r['method'])))
    comparator=MethodConfig.from_json(comparator_record['method'])
    previous={False:[],True:[]}; best_points={False:[],True:[]}
    previous_best=None; small=0; status='max_q'; q=8
    while uncapped or q <= budget['max_q']:
        if boundary is not None:boundary(additional_memory_bytes=((q+1)*(q+2)//2)*3*8)
        before=min(r['score'] for r in records)
        step=dict(q=q,completed=False,minimum_before=before,evaluations_before=evaluations,families=[])
        history.append(step)
        try:
            for normalized in (False,True):
                prior_best=min((r for r in records if r['method'].normalized == normalized),key=lambda r:r['score'])
                lattice=simplex_lattice(q); values=[]
                for weights in lattice:
                    value=score(weights,normalized);values.append(value)
                    retain(weights,normalized,value,'lattice')
                plateau=_plateau_starts(lattice,np.array(values),q)
                sources={}
                def add(weights,source):
                    sources.setdefault(tuple(weights),[]).append(source)
                for weights in FIXED_WEIGHTS.values(): add(weights,'fixed')
                for weights in previous[normalized]: add(weights,'previous_optimum')
                if prior_best['method'].weights not in best_points[normalized]:
                    best_points[normalized].append(prior_best['method'].weights)
                for weights in best_points[normalized]: add(weights,'previous_best')
                for weights in plateau: add(weights,'lattice_local_minimum')
                family=dict(normalized=normalized,plateau_representatives=plateau,lattice_count=len(lattice),starts=len(sources))
                if uncapped:family['lattice_scores']=list(values)
                step['families'].append(family)
                new_optima=[]
                for weights,specified_by in sources.items():
                    if boundary is not None:boundary()
                    outcome=dict(q=q,normalized=normalized,start_weights=list(weights),start_sources=specified_by,
                                 success=False,status=None,message=None,final_weights=None,feasible=False,
                                 objective=None,boundary_optimum=False,nit=None,nfev=None,
                                 best_feasible_weights=None,best_feasible_objective=None)
                    if uncapped:outcome.update(evaluations_before=evaluations,evaluations_after=None,objective_evaluations=[])
                    outcomes.append(outcome)
                    def objective(w):
                        if uncapped:
                            observation=dict(weights=[float(x) if math.isfinite(float(x)) else None for x in w],
                                status='numerical_unresolved',score=None,feasible=False)
                            outcome['objective_evaluations'].append(observation)
                        value=score(w,normalized)
                        if uncapped:observation.update(status='finite',score=value)
                        try: feasible=_weights(w)
                        except ValueError: return value
                        if uncapped:observation['feasible']=True
                        retain(feasible,normalized,value,'solver_evaluation')
                        if outcome['best_feasible_objective'] is None or value < outcome['best_feasible_objective']:
                            outcome.update(best_feasible_weights=feasible.tolist(),best_feasible_objective=value)
                        return value
                    try:
                        result=minimize(objective,np.array(weights),method='SLSQP',bounds=[(0.,1.)]*3,
                                        constraints=[{'type':'eq','fun':lambda w: float(np.sum(w)-1.)}],
                                        options={'ftol':NUMERICAL_RESOLUTION,'maxiter':200})
                    except _BudgetEnd as error:
                        outcome.update(status='budget_exhausted',message=str(error));raise
                    except (ValueError,FloatingPointError,np.linalg.LinAlgError,OverflowError) as error:
                        outcome.update(status='solver_exception',message=str(error))
                        if uncapped:outcome['evaluations_after']=evaluations
                        continue
                    raw=np.asarray(result.x)
                    outcome.update(success=bool(result.success),status=int(result.status),message=str(result.message),
                                   final_weights=[float(w) if math.isfinite(float(w)) else None for w in raw],
                                   nit=int(result.nit),nfev=int(result.nfev))
                    try: feasible=_weights(raw)
                    except ValueError:
                        if uncapped:outcome['evaluations_after']=evaluations
                        continue
                    outcome['feasible']=True
                    value=score(feasible,normalized)
                    outcome.update(objective=value,boundary_optimum=bool(np.any(feasible==0.)))
                    if uncapped:outcome['evaluations_after']=evaluations
                    retain(feasible,normalized,value,'solver_final')
                    if result.success and not any(np.allclose(feasible,w,rtol=0.,atol=NUMERICAL_RESOLUTION) for w in new_optima):
                        new_optima.append(feasible.tolist())
                for optimum in new_optima:
                    if not any(np.allclose(optimum,w,rtol=0.,atol=NUMERICAL_RESOLUTION) for w in previous[normalized]):
                        previous[normalized].append(optimum)
            after=min(r['score'] for r in records)
            improvement=None if previous_best is None else previous_best-after
            step.update(completed=True,minimum_after=after,improvement=improvement,evaluations_after=evaluations)
            if improvement is not None: small=small+1 if improvement < tau_tune else 0
            previous_best=after
            if small >= 2: status='two_consecutive_refinements';break
        except _BudgetEnd as error:
            status=str(error);step.update(minimum_after=min(r['score'] for r in records),evaluations_after=evaluations);break
        q*=2
    minimum=min(r['score'] for r in records)
    winner=min((r for r in records if r['score'] <= minimum+tau_tune),key=lambda r:_tie_key(r['method']))
    candidate=winner['method']; distinct=not equivalent_rules(candidate,comparator)
    return dict(schema_version=1,candidate=candidate.to_json(),comparator=comparator.to_json(),
                candidate_score=winner['score'],comparator_score=comparator_record['score'],minimum_observed=minimum,
                fixed_scores=fixed_scores,solver_outcomes=outcomes,q_history=history,stopping_status=status,
                result_kind='best_found',certified=False,tuning_error_unresolved=True,distinct_candidate=distinct,
                no_comparison_reason=None if distinct else 'candidate equals fixed comparator by coefficients and normalization',
                tau_tune=tau_tune,budget=dict(budget),evaluations=evaluations,elapsed_seconds=perf_counter()-started,
                mandatory_fixed_evaluations=8,mandatory_fixed_budget_policy=('all eight fixed scores and every refinement are indivisible; no elapsed/count ceiling' if uncapped else 'all eight fixed scores are indivisible; time is checked before optional search'),
                tie_policy='within tau_tune of minimum: dense products, support size, raw first, lexicographic weights',
                candidate_tie_break=list(_tie_key(candidate)[:3])+[list(coefficients(candidate))],
                comparator_tie_break=comparator_record['tie_break'],objective='equal suite/stratum/mass mean r',
                mass_fractions=list(MASS_FRACTIONS),case_identities=identities,
                cases_hash=content_hash([c.to_json() for c in cases]),
                fixed_methods_hash=content_hash([m.to_json() for m in fixed_methods()]),
                numerical_resolution=NUMERICAL_RESOLUTION)



def _selection_observation(weights, normalized, score):
    positive(score,'retained selection score',zero=True)
    method=MethodConfig(f'candidate_{"normalized" if normalized else "raw"}','mixed',tuple(_weights(weights)),normalized)
    return dict(method=method,score=score)


def _read_solver_observations(outcome, *, q, normalized, weights, sources, evaluations):
    names={'q','normalized','start_weights','start_sources','success','status','message','final_weights','feasible',
        'objective','boundary_optimum','nit','nfev','best_feasible_weights','best_feasible_objective',
        'evaluations_before','evaluations_after','objective_evaluations'}
    fields(outcome,names,'complete local search')
    if (type(outcome['q']) is not int or outcome['q']!=q or outcome['normalized'] is not normalized or
        content_hash(outcome['start_weights'])!=content_hash(list(weights)) or outcome['start_sources']!=sources):
        raise ValueError('required unique local start/order/sources changed')
    for name in ('success','feasible','boundary_optimum'):
        if type(outcome[name]) is not bool:raise ValueError('local search outcome flag type')
    if not isinstance(outcome['message'],str):raise ValueError('local search diagnostic required')
    for name in ('evaluations_before','evaluations_after'):positive(outcome[name],name,integer=True)
    if outcome['evaluations_before']!=evaluations:raise ValueError('local evaluation sequence gap')
    trace=outcome['objective_evaluations']
    if not isinstance(trace,list):raise ValueError('local objective observations required')
    retained=[];unresolved=False
    for index,observation in enumerate(trace):
        fields(observation,{'weights','status','score','feasible'},'objective evaluation')
        raw=observation['weights']
        if not isinstance(raw,list) or len(raw)!=3 or any(x is not None and (type(x) not in (int,float) or not math.isfinite(x)) for x in raw):
            raise ValueError('objective evaluation coordinates')
        if type(observation['feasible']) is not bool:raise ValueError('objective feasibility type')
        if observation['status']=='numerical_unresolved':
            if index!=len(trace)-1 or observation['score'] is not None or observation['feasible'] is not False:raise ValueError('unresolved objective observation')
            unresolved=True;continue
        if observation['status']!='finite':raise ValueError('unknown objective status')
        positive(observation['score'],'objective score',zero=True)
        try:feasible=_weights(raw)
        except ValueError:feasible=None
        if observation['feasible']!=(feasible is not None):raise ValueError('objective feasibility mismatch')
        if feasible is not None:retained.append(_selection_observation(feasible,normalized,observation['score']))
    best=min(retained,key=lambda r:r['score']) if retained else None
    if outcome['best_feasible_objective'] is not None:positive(outcome['best_feasible_objective'],'best feasible score',zero=True)
    if (outcome['best_feasible_objective']!=(best['score'] if best else None) or
        content_hash(outcome['best_feasible_weights'])!=content_hash(list(best['method'].weights) if best else None)):
        raise ValueError('solver best observation omitted/changed')
    if outcome['status']=='solver_exception':
        if (outcome['success'] or outcome['feasible'] or outcome['boundary_optimum'] or
            any(outcome[k] is not None for k in ('final_weights','objective','nit','nfev'))):raise ValueError('solver exception outcome inconsistent')
        optimum=None
    else:
        if type(outcome['status']) is not int or unresolved:raise ValueError('local solve status inconsistent')
        positive(outcome['nit'],'solver iterations',integer=True,zero=True)
        positive(outcome['nfev'],'solver function calls',integer=True,zero=True)
        if outcome['nit']>200 or outcome['nfev']!=len(trace):raise ValueError('solver evaluation/iteration accounting inconsistent')
        raw=outcome['final_weights']
        if not isinstance(raw,list) or len(raw)!=3 or any(x is not None and (type(x) not in (int,float) or not math.isfinite(x)) for x in raw):raise ValueError('solver final coordinates')
        try:feasible=_weights(raw)
        except ValueError:feasible=None
        if outcome['feasible']!=(feasible is not None):raise ValueError('solver final feasibility mismatch')
        if feasible is None:
            if outcome['objective'] is not None or outcome['boundary_optimum']:raise ValueError('infeasible solver final has a score')
        else:
            retained.append(_selection_observation(feasible,normalized,outcome['objective']))
            if outcome['boundary_optimum']!=bool(np.any(feasible==0.)):raise ValueError('solver boundary outcome inconsistent')
        optimum=feasible.tolist() if outcome['success'] and feasible is not None else None
    after=evaluations+len(trace)+int(outcome['feasible'])
    if outcome['evaluations_after']!=after:raise ValueError('retained solver evaluations do not reconcile')
    return retained,optimum,after


def validate_results_first_selection(result, tau_tune):
    """Reconstruct complete fixed/lattice/start denominators from saved observations.

    No objectives or RNG are rerun. Solver failures stay visible; finite start
    attempts and retained observations establish completion, not global optimality.
    """
    if result.get('budget')!={'completion_policy':'two_consecutive_refinements_v1'} or result.get('tau_tune')!=tau_tune:
        raise ValueError('results-first selection requires its uncapped completion policy')
    if result.get('stopping_status')!='two_consecutive_refinements' or result.get('result_kind')!='best_found' or result.get('certified') is not False or result.get('tuning_error_unresolved') is not True:
        raise ValueError('selection completion/interpretation changed')
    for name in ('minimum_observed','candidate_score','comparator_score'):positive(result.get(name),name,zero=True)
    fixed=result.get('fixed_scores');methods=fixed_methods();records=[]
    if not isinstance(fixed,list) or len(fixed)!=len(methods):raise ValueError('missing fixed comparator denominator')
    for saved,method in zip(fixed,methods):
        fields(saved,{'method','weights','score','tie_break'},'fixed comparator observation')
        expected_tie=list(_tie_key(method)[:3])+[list(coefficients(method))]
        if (content_hash(saved['method'])!=content_hash(method.to_json()) or
            content_hash(saved['weights'])!=content_hash(list(coefficients(method))) or
            content_hash(saved['tie_break'])!=content_hash(expected_tie)):raise ValueError('fixed comparator identity/order/tie metadata')
        records.append(_selection_observation(saved['weights'],method.normalized,saved['score']))
    if type(result.get('mandatory_fixed_evaluations')) is not int or result['mandatory_fixed_evaluations']!=8 or result.get('fixed_methods_hash')!=content_hash([m.to_json() for m in methods]):raise ValueError('fixed comparator accounting/identity')
    fixed_min=min(saved['score'] for saved in fixed)
    comparator=min((saved for saved in fixed if saved['score']<=fixed_min+tau_tune),key=lambda saved:_tie_key(MethodConfig.from_json(saved['method'])))
    if content_hash(result.get('comparator'))!=content_hash(comparator['method']) or result.get('comparator_score')!=comparator['score']:raise ValueError('fixed comparator selection mismatch')
    history=result.get('q_history');outcomes=result.get('solver_outcomes')
    if not isinstance(history,list) or len(history)<3 or not isinstance(outcomes,list):raise ValueError('incomplete refinement history')
    previous_best=None;previous={False:[],True:[]};best_points={False:[],True:[]}
    evaluations=8;cursor=0;small=0
    for index,step in enumerate(history):
        fields(step,{'q','completed','minimum_before','evaluations_before','families','minimum_after','improvement','evaluations_after'},'refinement')
        q=step['q']
        if type(q) is not int or q!=8*2**index or step['completed'] is not True:raise ValueError('refinement grammar incomplete')
        for name in ('minimum_before','minimum_after'):positive(step[name],name,zero=True)
        for name in ('evaluations_before','evaluations_after'):positive(step[name],name,integer=True)
        if step['evaluations_before']!=evaluations or step['minimum_before']!=min(r['score'] for r in records):raise ValueError('refinement initial accounting mismatch')
        families=step['families']
        if not isinstance(families,list) or len(families)!=2:raise ValueError('refinement family coverage')
        for family,normalized in zip(families,(False,True)):
            fields(family,{'normalized','plateau_representatives','lattice_count','starts','lattice_scores'},'refinement family')
            count=(q+1)*(q+2)//2
            if family['normalized'] is not normalized or type(family['lattice_count']) is not int or family['lattice_count']!=count:raise ValueError('incomplete refinement lattice')
            scores=family['lattice_scores']
            if not isinstance(scores,list) or len(scores)!=count:raise ValueError('missing mandatory lattice evaluations')
            for value in scores:positive(value,'lattice score',zero=True)
            prior_best=min((r for r in records if r['method'].normalized is normalized),key=lambda r:r['score'])
            lattice=simplex_lattice(q);plateau=_plateau_starts(lattice,np.array(scores),q)
            if content_hash(family['plateau_representatives'])!=content_hash(plateau):raise ValueError('lattice local minimum coverage changed')
            records.extend(_selection_observation(w,normalized,value) for w,value in zip(lattice,scores));evaluations+=count
            sources={}
            def add(weights,source):sources.setdefault(tuple(weights),[]).append(source)
            for weights in FIXED_WEIGHTS.values():add(weights,'fixed')
            for weights in previous[normalized]:add(weights,'previous_optimum')
            if prior_best['method'].weights not in best_points[normalized]:best_points[normalized].append(prior_best['method'].weights)
            for weights in best_points[normalized]:add(weights,'previous_best')
            for weights in plateau:add(weights,'lattice_local_minimum')
            if type(family['starts']) is not int or family['starts']!=len(sources):raise ValueError('required unique local-start denominator')
            new_optima=[]
            for weights,specified_by in sources.items():
                if cursor>=len(outcomes):raise ValueError('missing mandatory local search')
                retained,optimum,evaluations=_read_solver_observations(outcomes[cursor],q=q,normalized=normalized,weights=weights,sources=specified_by,evaluations=evaluations)
                cursor+=1;records.extend(retained)
                if optimum is not None and not any(np.allclose(optimum,w,rtol=0.,atol=NUMERICAL_RESOLUTION) for w in new_optima):new_optima.append(optimum)
            for optimum in new_optima:
                if not any(np.allclose(optimum,w,rtol=0.,atol=NUMERICAL_RESOLUTION) for w in previous[normalized]):previous[normalized].append(optimum)
        after=min(r['score'] for r in records)
        if step['minimum_after']!=after or step['evaluations_after']!=evaluations:raise ValueError('refinement observation/evaluation accounting mismatch')
        if previous_best is not None:
            positive(step['improvement'],'refinement improvement',zero=True)
            if step['improvement']!=previous_best-after:raise ValueError('refinement improvement mismatch')
            small=small+1 if step['improvement']<tau_tune else 0
        elif step['improvement'] is not None:raise ValueError('initial refinement cannot claim prior improvement')
        if small>=2 and index!=len(history)-1:raise ValueError('search continued past completion')
        previous_best=after
    if cursor!=len(outcomes) or small<2 or result.get('minimum_observed')!=after or result.get('evaluations')!=evaluations:raise ValueError('selection resolution/denominator not established')
    winner=min((r for r in records if r['score']<=after+tau_tune),key=lambda r:_tie_key(r['method']))
    if content_hash(result.get('candidate'))!=content_hash(winner['method'].to_json()) or result.get('candidate_score')!=winner['score']:raise ValueError('best-found candidate inconsistent with retained observations')
    return result
