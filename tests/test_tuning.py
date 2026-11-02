"""Development selection: direct algebra, deterministic search and provenance."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose

from rilo.generators import generate_case, main_strata
from rilo.rules import MethodConfig, direction
from rilo.tuning import (component_grams, cached_r, simplex_lattice, select_local_rules,
                         _plateau_starts, _tie_key, equivalent_rules)


def cases(suite=0, phase='development'):
    return [generate_case(main_strata()[i], run_id=0, replication_id=0,
                          phase=phase, suite_id=suite) for i in (0, 44)]


BUDGET = dict(max_q=32, max_evaluations=10000, max_wall_seconds=20.)


class TuningTests(unittest.TestCase):
    def test_simplex_lattice(self):
        self.assertEqual(simplex_lattice(8).shape, (45,3))
        assert_allclose(simplex_lattice(8).sum(axis=1), 1.)
        for bad in (True, 0, -2, 1.5):
            with self.assertRaises(ValueError): simplex_lattice(bad)

    def test_cached_objective_matches_direct_raw_and_normalized(self):
        case = cases()[1]
        for normalized in (False, True):
            grams = component_grams(case, .1, normalized)
            self.assertEqual(set(grams), {'parent', 'split', 'residual'})
            for weights in ([1.,0.,0.], [0.,.5,.5], [.2,.3,.5]):
                method = MethodConfig('test', 'mixed', weights, normalized)
                P = direction(case.B@case.C, case.G, method)
                S = .1*direction(case.B, case.G@case.C.T, method)@case.C
                S += .9*case.B@direction(case.C, case.B.T@case.G, method)
                direct = 2*np.linalg.norm(P-S)/(np.linalg.norm(P)+np.linalg.norm(S))
                self.assertAlmostEqual(cached_r(grams, np.array(weights)), direct, places=12)
            for bad in ([-.1,.6,.5], [.2,.2,.2], [np.nan,0,1]):
                with self.assertRaises(ValueError): cached_r(grams, np.array(bad))

    def test_boundary_optimum_all_fixed_scores_and_equivalence(self):
        with patch('rilo.tuning._quadratic_r', side_effect=lambda g,w: float(w[0]+w[1])):
            result = select_local_rules(cases(), tau_tune=1e-8, budget=BUDGET)
        self.assertEqual(len(result['fixed_scores']), 8)
        self.assertEqual(result['candidate']['weights'], [0.,0.,1.])
        self.assertFalse(result['distinct_candidate'])
        self.assertEqual(result['comparator']['family'], 'right')
        self.assertTrue(any(s['boundary_optimum'] for s in result['solver_outcomes']))
        self.assertEqual([r['q'] for r in result['q_history']], [8,16,32])
        self.assertEqual(result['stopping_status'], 'two_consecutive_refinements')
        self.assertFalse(result['certified'])
        self.assertTrue(equivalent_rules(MethodConfig('m','mixed',(0.,.5,.5),False),
                                         MethodConfig('s','symmetric',None,False)))

    def test_plateau_connected_representatives(self):
        lattice = simplex_lattice(8)
        values = np.ones(len(lattice))
        self.assertEqual(_plateau_starts(lattice, values, 8), [[0.,0.,1.]])
        values = np.array([0. if w[0] in (0.,1.) else 1. for w in lattice])
        self.assertEqual(_plateau_starts(lattice, values, 8), [[0.,0.,1.],[1.,0.,0.]])

    def test_solver_failure_and_infeasible_final_are_recorded_without_repair(self):
        def failed(fun, x0, **kwargs):
            return SimpleNamespace(x=np.array([-.1,.1,1.]), success=False, status=9,
                                   message='iteration limit', nit=1, nfev=0)
        with patch('rilo.tuning.minimize', side_effect=failed):
            result = select_local_rules(cases(), tau_tune=1e-6, budget={**BUDGET,'max_q':8})
        self.assertTrue(result['solver_outcomes'])
        self.assertTrue(all(not s['success'] and not s['feasible'] and s['objective'] is None
                            for s in result['solver_outcomes']))
        self.assertEqual(result['solver_outcomes'][0]['final_weights'], [-.1,.1,1.])
        self.assertEqual(result['stopping_status'], 'max_q')
        self.assertFalse(result['certified'])

    def test_evaluation_budget_exhaustion_and_tie_order(self):
        with patch('rilo.tuning._quadratic_r', return_value=1.):
            result = select_local_rules(cases(), tau_tune=1e-6,
                                        budget={**BUDGET,'max_evaluations':8})
        self.assertEqual(result['evaluations'], 8)
        self.assertEqual(result['stopping_status'], 'max_evaluations')
        self.assertFalse(result['distinct_candidate'])
        self.assertEqual(result['candidate']['weights'], [1.,0.,0.])
        self.assertFalse(result['candidate']['normalized'])
        methods = [MethodConfig('a','mixed',w,n) for w,n in
                   [((0.,.5,.5),False), ((0.,0.,1.),True), ((0.,0.,1.),False), ((0.,1.,0.),False)]]
        self.assertEqual(sorted(methods,key=_tie_key), [methods[2],methods[3],methods[1],methods[0]])

    def test_full_seed_identity_and_development_only(self):
        with patch('rilo.tuning._quadratic_r', return_value=1.):
            one = select_local_rules(cases(), tau_tune=1e-6, budget={**BUDGET,'max_evaluations':8})
            two = select_local_rules(cases()+cases(1), tau_tune=1e-6, budget={**BUDGET,'max_evaluations':8})
        self.assertEqual(len(two['case_identities']), 4)
        self.assertNotEqual(one['cases_hash'], two['cases_hash'])
        for invalid in (cases(phase='pilot'), cases()+cases(), []):
            with self.assertRaises(ValueError): select_local_rules(invalid,tau_tune=1e-6,budget=BUDGET)
        json.dumps(two, allow_nan=False)

    def test_selection_config_required_and_pilot_namespace_template(self):
        from rilo.configuration import validate_config
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root/'configs/development.json').read_text())
        self.assertIn('selection', config)
        validate_config(config)
        for key in config['selection']:
            invalid = copy.deepcopy(config); invalid['selection'][key] = None
            with self.subTest(key=key), self.assertRaises(ValueError): validate_config(invalid)
        pilot = json.loads((root/'configs/pilot.json').read_text())
        self.assertEqual(pilot['phase'], 'pilot')
        self.assertEqual(pilot['population'], config['population'])
        self.assertEqual(pilot['method_configs'], config['method_configs'])
        self.assertTrue(set(config['suite_ids']).isdisjoint(pilot['suite_ids']))

    def test_runner_publishes_selection_checkpoint_with_exact_binding(self):
        from rilo import runner
        from rilo.artifacts import load_checkpoint
        from tests.test_runner import tiny_config, fake_profiles
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp))
            with patch('rilo.runner.collect_profiles', side_effect=fake_profiles):
                result = runner.run_phase(config)
            self.assertIn('selection', result)
            state, arrays = load_checkpoint(Path(config['artifact_root'])/'selection.json',result['provenance'])
            self.assertFalse(arrays)
            selection = state['selection']
            self.assertEqual(selection['configured_methods'], config['method_configs'])
            self.assertEqual(len(selection['fixed_scores']), 8)
            self.assertEqual(selection['case_identities'][0]['seed_material'][1], 1)
            self.assertTrue(Path(result['selection_artifact']).is_file())
            with patch('rilo.runner.select_local_rules', side_effect=AssertionError('must reuse selection')):
                resumed = runner.run_phase(config)
            self.assertEqual(resumed['selection'], result['selection'])

    def test_tau_window_is_anchored_at_global_minimum(self):
        # The cheaper raw GD is 1.8 tau from the minimum. A rolling pairwise
        # tie comparison could wrongly reach it through the right vertex.
        def objective(grams,w):
            if np.array_equal(w,[1.,0.,0.]): return 1.18
            if np.array_equal(w,[0.,1.,0.]): return 1.
            if np.array_equal(w,[0.,0.,1.]): return 1.09
            return 1.5
        with patch('rilo.tuning._quadratic_r',side_effect=objective):
            result=select_local_rules(cases(),tau_tune=.1,budget={**BUDGET,'max_evaluations':8})
        self.assertEqual(result['candidate']['weights'],[0.,0.,1.])
        self.assertEqual(result['comparator']['family'],'right')
        self.assertLessEqual(result['candidate_score'],result['minimum_observed']+.1)

    def test_time_exhaustion_and_feasible_unsuccessful_solver(self):
        with patch('rilo.tuning.perf_counter',side_effect=[0.,2.,2.]):
            result=select_local_rules(cases(),tau_tune=1e-6,budget={**BUDGET,'max_wall_seconds':1.})
        self.assertEqual(result['stopping_status'],'max_wall_seconds')
        self.assertEqual(len(result['fixed_scores']),8)
        def failed(fun,x0,**kwargs):
            return SimpleNamespace(x=np.array(x0),success=False,status=9,message='iteration limit',nit=1,nfev=0)
        with patch('rilo.tuning.minimize',side_effect=failed):
            result=select_local_rules(cases(),tau_tune=1e-6,budget={**BUDGET,'max_q':8})
        self.assertTrue(all(s['feasible'] and s['objective'] is not None and not s['success']
                            for s in result['solver_outcomes']))
        self.assertFalse(result['certified'])

    def test_previous_best_points_are_starts_even_when_current_lattice_is_better(self):
        # A failed solver's feasible final can be best found without being a
        # successful numerical optimum; it must still seed the next refinement.
        calls=0
        previous=[.3,.2,.5]
        def optimizer(fun,x0,**kwargs):
            nonlocal calls
            calls+=1
            x=previous if calls==1 else x0
            return SimpleNamespace(x=np.array(x),success=False,status=9,message='limited',nit=1,nfev=0)
        def objective(g,w):
            if np.allclose(w,previous,rtol=0,atol=1e-14): return .5
            if np.array_equal(w,[.3125,.1875,.5]): return .4
            return 1.
        with patch('rilo.tuning.minimize',side_effect=optimizer),patch('rilo.tuning._quadratic_r',side_effect=objective):
            result=select_local_rules(cases(),tau_tune=1e-6,budget={**BUDGET,'max_q':16})
        starts=[s for s in result['solver_outcomes'] if s['q']==16 and not s['normalized']]
        self.assertTrue(any(s['start_weights']==previous for s in starts))

    def test_solver_exception_is_recorded_and_other_starts_continue(self):
        def broken(fun,x0,**kwargs): raise ValueError('solver arithmetic failed')
        with patch('rilo.tuning.minimize',side_effect=broken):
            result=select_local_rules(cases(),tau_tune=1e-6,budget={**BUDGET,'max_q':8})
        self.assertTrue(result['solver_outcomes'])
        self.assertTrue(all(s['status']=='solver_exception' and 'solver arithmetic failed' in s['message']
                            for s in result['solver_outcomes']))

    def test_reject_unbalanced_case_repetitions_and_mixed_run_identities(self):
        from dataclasses import replace
        for invalid in (cases()+[replace(cases()[0],data_repetition_id=1,case_id='s000-d1',
                                        seed_material=(*cases()[0].seed_material[:7],1,0,0,0))],
                        cases()+[replace(c,seed_material=(*c.seed_material[:2],1,*c.seed_material[3:])) for c in cases(1)]):
            with self.assertRaises(ValueError): select_local_rules(invalid,tau_tune=1e-6,budget=BUDGET)

    def test_all_previous_distinct_optima_remain_starts(self):
        previous=[.3,.2,.5]; moved=[.35,.15,.5]; first=True
        def optimizer(fun,x0,**kwargs):
            nonlocal first
            if first:
                x=previous;first=False
            elif np.array_equal(x0,previous): x=moved
            else: x=x0
            return SimpleNamespace(x=np.array(x),success=True,status=0,message='ok',nit=1,nfev=0)
        with patch('rilo.tuning.minimize',side_effect=optimizer),patch('rilo.tuning._quadratic_r',return_value=1.):
            result=select_local_rules(cases(),tau_tune=1e-6,budget=BUDGET)
        self.assertTrue(any(s['q']==32 and not s['normalized'] and s['start_weights']==previous
                            for s in result['solver_outcomes']))

    def test_method_metadata_records_mathematical_components_and_tie_cost(self):
        from rilo.rules import rule_metadata
        for family,weights in [('gd',[1.,0.,0.]),('left',[0.,1.,0.]),
                               ('right',[0.,0.,1.]),('symmetric',[0.,.5,.5])]:
            record=rule_metadata(MethodConfig('nominal',family,None,True))
            self.assertEqual(record['component_weights'],weights)
            self.assertEqual(record['support_size'],sum(w>0 for w in weights))
            self.assertEqual(record['selection_family'],'scalar_normalized')
            self.assertTrue(record['fixed_comparator_eligible'])
        self.assertIsNone(rule_metadata(MethodConfig('trace','trace',None,False))['component_weights'])

    def test_budget_exhaustion_keeps_best_feasible_solver_evaluation(self):
        target=[.2,.3,.5]
        def optimizer(fun,x0,**kwargs):
            fun(np.array(target));fun(np.array(target))
            self.fail('second objective should exhaust budget')
        def objective(g,w): return 0. if np.array_equal(w,target) else 1.
        with patch('rilo.tuning.minimize',side_effect=optimizer),patch('rilo.tuning._quadratic_r',side_effect=objective):
            result=select_local_rules(cases(),tau_tune=1e-6,budget={**BUDGET,'max_evaluations':54})
        self.assertEqual(result['candidate']['weights'],target)
        self.assertEqual(result['minimum_observed'],0.)
        self.assertEqual(result['stopping_status'],'max_evaluations')
        self.assertEqual(result['solver_outcomes'][0]['best_feasible_weights'],target)

    def test_selection_cost_binding_and_incomplete_publication_fail_closed(self):
        from rilo import runner
        from rilo.artifacts import IntegrityError,load_checkpoint,save_checkpoint
        from tests.test_runner import tiny_config,fake_profiles
        for corruption in ('missing','elapsed_bool','wrong_binding','admission_outcome'):
            with self.subTest(corruption=corruption),tempfile.TemporaryDirectory() as tmp:
                config=tiny_config(Path(tmp))
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles):result=runner.run_phase(config)
                path=Path(config['artifact_root'])/'selection-cost.json'
                if corruption=='missing':path.unlink()
                else:
                    state,arrays=load_checkpoint(path,result['provenance'])
                    if corruption=='elapsed_bool':state['selection_cost']['elapsed_ns']=True
                    if corruption=='wrong_binding':state['selection_cost']['selection_artifact_hash']='0'*64
                    if corruption=='admission_outcome':state['selection_cost']['memory_budget_satisfied']=not state['selection_cost']['memory_budget_satisfied']
                    save_checkpoint(path,state,arrays)
                with patch('rilo.runner.generate_case',side_effect=AssertionError('no redraw')),self.assertRaises(IntegrityError):
                    runner.run_phase(config)

    def test_field_refinements_beyond_q32_reach_tau_resolution(self):
        # A narrow deterministic lattice minimum improves at q16 and q32;
        # failed local solves cannot shortcut either complete later refinement.
        target=np.array([3/32,5/32,24/32])
        def failed(fun,x0,**kwargs):
            self.assertEqual(kwargs['options']['maxiter'],200)
            return SimpleNamespace(x=x0,success=False,status=9,message='iteration limit',nit=1,nfev=0)
        with patch('rilo.tuning._quadratic_r',side_effect=lambda g,w:float(np.sum((w-target)**2))),patch('rilo.tuning.minimize',side_effect=failed),patch('rilo.tuning.perf_counter',side_effect=[0.,20000.]):
            result=select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'})
        self.assertEqual([step['q'] for step in result['q_history']],[8,16,32,64,128])
        self.assertTrue(all(step['completed'] for step in result['q_history']))
        minima=[step['minimum_after'] for step in result['q_history']]
        self.assertEqual(minima,sorted(minima,reverse=True))
        self.assertGreater(result['evaluations'],10000)
        self.assertEqual(result['stopping_status'],'two_consecutive_refinements')
        self.assertEqual(result['elapsed_seconds'],20000.)
        from rilo.tuning import validate_results_first_selection
        validate_results_first_selection(result,1e-6)
        invalid=copy.deepcopy(result);invalid['q_history'][-1]['improvement']=False
        with self.assertRaises(ValueError):validate_results_first_selection(invalid,1e-6)
        self.assertTrue(all(not o['success'] for o in result['solver_outcomes']))
        self.assertFalse(result['certified'])

    def test_results_first_checks_resources_before_refinement_allocation(self):
        class Shortage(RuntimeError):pass
        def boundary(*,additional_memory_bytes=0):
            if additional_memory_bytes:raise Shortage('measured capacity cannot fit next lattice')
        with self.assertRaises(Shortage),patch('rilo.tuning.simplex_lattice',side_effect=AssertionError('allocated before resource admission')):
            select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'},boundary=boundary)

    def test_results_first_reader_rejects_eleven_evaluation_metadata_only_search(self):
        from rilo.tuning import validate_results_first_selection
        history=[];outcomes=[]
        for index,q in enumerate((8,16,32)):
            history.append(dict(q=q,completed=True,minimum_before=1.,minimum_after=1.,improvement=None if index==0 else 0.,
                evaluations_before=8+index,evaluations_after=9+index,
                families=[dict(normalized=normalized,plateau_representatives=[],lattice_count=(q+1)*(q+2)//2,starts=1) for normalized in (False,True)]))
            outcomes.extend(dict(q=q,normalized=normalized,status=0) for normalized in (False,True))
        forged=dict(budget={'completion_policy':'two_consecutive_refinements_v1'},tau_tune=1e-6,
            stopping_status='two_consecutive_refinements',result_kind='best_found',certified=False,tuning_error_unresolved=True,
            q_history=history,solver_outcomes=outcomes,fixed_scores=[{} for _ in range(8)],minimum_observed=1.,evaluations=11)
        with self.assertRaises(ValueError):validate_results_first_selection(forged,1e-6)

    def test_results_first_reader_reconstructs_fixed_lattice_and_unique_start_coverage(self):
        from rilo.tuning import validate_results_first_selection
        def failed(fun,x0,**kwargs):
            return SimpleNamespace(x=np.array(x0),success=False,status=9,message='iteration limit',nit=1,nfev=0)
        with patch('rilo.tuning._quadratic_r',return_value=1.),patch('rilo.tuning.minimize',side_effect=failed):
            result=select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'})
        validate_results_first_selection(result,1e-6)
        self.assertEqual(result['evaluations'],1550)  # 1,526 fixed/lattice + 24 feasible final scores.
        for mutation in ('fixed_identity','missing_fixed_start','duplicate_start','start_sources','plateau','lattice_scores','evaluation_span'):
            value=copy.deepcopy(result)
            if mutation=='fixed_identity':value['fixed_scores'][1]=copy.deepcopy(value['fixed_scores'][0])
            elif mutation=='missing_fixed_start':
                value['solver_outcomes'].pop();value['q_history'][-1]['families'][-1]['starts']-=1
                value['q_history'][-1]['evaluations_after']-=1;value['evaluations']-=1
            elif mutation=='duplicate_start':value['solver_outcomes'][-1]['start_weights']=value['solver_outcomes'][-2]['start_weights']
            elif mutation=='start_sources':value['solver_outcomes'][0]['start_sources']=[]
            elif mutation=='lattice_scores':value['q_history'][0]['families'][0]['lattice_scores'].pop()
            elif mutation=='evaluation_span':value['solver_outcomes'][0]['evaluations_after']+=1
            else:value['q_history'][0]['families'][0]['plateau_representatives']=[]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_results_first_selection(value,1e-6)

    def test_results_first_retained_solver_calls_establish_history_starts_and_failures(self):
        from rilo.tuning import validate_results_first_selection
        target=np.array([.3,.2,.5])
        def optimizer(fun,x0,**kwargs):
            fun(x0);fun(target)
            return SimpleNamespace(x=target,success=True,status=0,message='ok',nit=1,nfev=2)
        def objective(g,w):return 1. if np.array_equal(w,target) else 2.
        with patch('rilo.tuning._quadratic_r',side_effect=objective),patch('rilo.tuning.minimize',side_effect=optimizer):
            result=select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'})
        validate_results_first_selection(result,1e-6)
        self.assertEqual(result['evaluations'],1610)  # 1,526 + (8+10+10) starts * 3 scores.
        retained=[o for o in result['solver_outcomes'] if o['q']==32 and o['start_weights']==target.tolist()]
        self.assertEqual(len(retained),2)
        self.assertTrue(all('previous_optimum' in o['start_sources'] and 'previous_best' in o['start_sources'] for o in retained))
        for mutation in ('missing_history_start','missing_objective_call','best_observation'):
            bad=copy.deepcopy(result)
            if mutation=='missing_history_start':
                removed=bad['solver_outcomes'].pop();self.assertEqual(removed['start_weights'],target.tolist())
                bad['q_history'][-1]['families'][-1]['starts']-=1
                bad['q_history'][-1]['evaluations_after']-=3;bad['evaluations']-=3
            elif mutation=='missing_objective_call':bad['solver_outcomes'][0]['objective_evaluations'].pop()
            else:bad['solver_outcomes'][0]['best_feasible_objective']=2.
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_results_first_selection(bad,1e-6)
        def unresolved(g,w):
            if np.array_equal(w,target):raise ValueError('fixture numerical failure')
            return 1.
        with patch('rilo.tuning._quadratic_r',side_effect=unresolved),patch('rilo.tuning.minimize',side_effect=optimizer):
            failed=select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'})
        validate_results_first_selection(failed,1e-6)
        self.assertEqual(failed['evaluations'],1574)  # 1,526 + 24 starts * 2 attempted calls.
        self.assertTrue(all(o['status']=='solver_exception' and o['objective_evaluations'][-1]['status']=='numerical_unresolved' for o in failed['solver_outcomes']))

    def test_results_first_retained_score_and_method_fields_reject_boolean_aliases(self):
        from rilo.tuning import validate_results_first_selection
        def optimizer(fun,x0,**kwargs):
            fun(x0)
            return SimpleNamespace(x=x0,success=True,status=0,message='ok',nit=1,nfev=1)
        with patch('rilo.tuning._quadratic_r',return_value=0.),patch('rilo.tuning.minimize',side_effect=optimizer):
            result=select_local_rules(cases()[:1],tau_tune=1e-6,budget={'completion_policy':'two_consecutive_refinements_v1'})
        validate_results_first_selection(result,1e-6)
        for mutation in ('minimum','candidate_score','best_score','best_weights','candidate_method','comparator_method'):
            bad=copy.deepcopy(result)
            if mutation=='minimum':bad['minimum_observed']=False
            elif mutation=='candidate_score':bad['candidate_score']=False
            elif mutation=='best_score':bad['solver_outcomes'][0]['best_feasible_objective']=False
            elif mutation=='best_weights':bad['solver_outcomes'][0]['best_feasible_weights']=[True,False,False]
            elif mutation=='candidate_method':bad['candidate']['normalized']=0
            else:bad['comparator']['normalized']=0
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):validate_results_first_selection(bad,1e-6)
