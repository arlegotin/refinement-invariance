"""Paired optimizer clocks, recovery and scientific admission behavior."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from rilo.artifacts import SuiteKey, SuiteStore
from rilo.provenance import build_provenance
from rilo.trajectory_tasks import BatchView, generate_regression_case
from rilo.trajectory_artifacts import load_terminal_state, model_product, load_curve_chunk, validate_curve_chain
from rilo.trajectories import run_twins, execute_trajectory_suite, run_training_pair, rewrite_provider
from tests.test_trajectory_config import fixture_config


def settings(root):
    c = fixture_config(root)
    c['stratum_ids'] = [0]
    return c


def case(c):
    return generate_regression_case(c, dict(run_id=11, replication_id=0, stage='development',
        suite_id=21, stratum_id=0, data_repetition_id=0))


def request(c, data, mid):
    return dict(schema_version=1, run_config=c,
        suite_key=SuiteKey(11, 0, 'trajectories', 21).to_json(),
        case_descriptor=data.descriptor, method_id=mid)


def curves(root, row):
    from rilo.artifacts import RowKey
    key = RowKey(**{k:row[k] for k in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')})
    answer = {'rewritten':[], 'unrewritten':[]}
    for ref in validate_curve_chain(root, row['curve_tail'], key)['chunks']:
        payload, products = load_curve_chunk(root, ref, key)
        for rec, W in zip(payload['records'], products):
            answer[rec['arm']].append((rec, W))
    return answer


class PairedEngineTests(unittest.TestCase):
    def test_no_rewrite_twins_identical_and_batch_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = settings(tmp); data = case(c)
            m = next(m for m in c['method_configs'] if m['method_id']=='gd_raw')
            result = run_training_pair(data.task.batch_view(), m, c['numerics'], 8, [], ())
            self.assertEqual(result['failed_arms'], 0)
            np.testing.assert_array_equal(result['products']['rewritten'],result['products']['unrewritten'])
            self.assertEqual(result['training_auc']['rewritten'],result['training_auc']['unrewritten'])
            with self.assertRaises(ValueError):
                run_training_pair(data.task, m, c['numerics'], 8, [], ())

    def test_convergence_holds_without_fabricated_gradients(self):
        with tempfile.TemporaryDirectory() as tmp:
            c = settings(tmp); X = np.tile(np.eye(2),4)
            m = next(m for m in c['method_configs'] if m['method_id']=='dense_gd')
            result = run_training_pair(BatchView(X,X),m,c['numerics'],8,[1,3,5],tuple((np.eye(2),{}) for _ in range(3)))
            for arm in ('rewritten','unrewritten'):
                self.assertEqual(result['progress'][arm]['status'],'converged')
                self.assertEqual(result['progress'][arm]['gradient_evaluations'],1)
                self.assertEqual(result['progress'][arm]['curve_points'],8)

    def test_full_logical_clock_events_at_four_sixteen_fortyeight(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);X=np.tile(np.eye(2),4)
            m=next(m for m in c['method_configs'] if m['method_id']=='right_raw');m['rate']=.001
            result=run_training_pair(BatchView(X,.7*X),m,c['numerics'],128,[4,16,48],
                tuple((np.diag([np.sqrt(k),1/np.sqrt(k)]),{}) for k in (2,10,2)))
            events=result['progress']['rewritten']['diagnostics']['events']
            self.assertEqual([e['milestone'] for e in events],[4,16,48])
            self.assertEqual([e['depth_after'] for e in events],[3,4,5])
            self.assertEqual(result['progress']['rewritten']['gradient_evaluations'],128)
            for e in events:
                self.assertEqual(e['total_mass_after'],1.)
                self.assertLessEqual(e['product_error']['scaled'],1e-8)

    def test_checkpoint_requests_are_bounded_to_interval_and_terminal_boundaries(self):
        from rilo.trajectory_engine import initial_pair,advance_pair
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);X=np.tile(np.eye(2),4);batch=BatchView(X,.7*X)
            m=next(m for m in c['method_configs'] if m['method_id']=='dense_gd');m['rate']=.001
            state=initial_pair(batch,m,c['numerics']);boundaries={a:[] for a in ('rewritten','unrewritten')}
            for event in advance_pair(batch,m,c['numerics'],128,[],(),state):
                if event['kind']=='checkpoint':
                    boundaries[event['arm']].append(state['progress'][event['arm']]['gradient_evaluations'])
            self.assertEqual(boundaries,dict(rewritten=[32,64,96,128],unrewritten=[32,64,96,128]))

    def test_native_budget_uses_previous_accepted_product(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); data=case(c)
            m=next(m for m in c['method_configs'] if m['method_id']=='dense_lbfgs')
            from rilo.trajectory_engine import initial_pair,advance_pair
            batch=data.task.batch_view();state=initial_pair(batch,m,c['numerics'])
            observed=list(advance_pair(batch,m,c['numerics'],8,[],(),state))
            first=next(v for v in observed if v['kind']=='curve' and v['arm']=='rewritten' and v['budget']==1)
            np.testing.assert_array_equal(first['W'],np.eye(2))
            self.assertLessEqual(state['progress']['rewritten']['gradient_evaluations'],8)

    def test_training_selection_does_not_consult_oracle(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); data=case(c); m=c['method_configs'][0]
            with patch('rilo.trajectories.population_excess_risk',side_effect=RuntimeError('oracle unavailable')):
                result=run_training_pair(data.task.batch_view(),m,c['numerics'],8,[],())
            self.assertEqual(result['failed_arms'],0)
            self.assertIsNotNone(result['score'])


class TrajectoryDriverTests(unittest.TestCase):
    def test_rewrites_preserve_mass_and_exact_planned_depth(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); data=case(c); prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                row=run_twins(data.task,request(c,data,'right_raw'),store)
                self.assertEqual(row['status'],'ok')
                for arm,depth in [('rewritten',5),('unrewritten',2)]:
                    from rilo.artifacts import RowKey
                    key=RowKey(11,0,'trajectories',21,'tr-s000-d0','right_raw',0)
                    model,_=load_terminal_state(store.root,row['arms'][arm]['terminal_ref'],key,arm,prov)
                    self.assertEqual(len(model.factors),depth)
                    self.assertEqual(sum(model.masses),1)
                    events=row['arms'][arm]['diagnostics']['events']
                    self.assertEqual([e['milestone'] for e in events],[1,3,5])
                    self.assertEqual(row['arms'][arm]['curve_points'],8)
                self.assertEqual(len(curves(store.root,row)['rewritten']),8)

    def test_rewrite_seed_shared_across_methods_and_current_factor_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); data=case(c)
            provider=rewrite_provider(c,data.descriptor)
            S,a=provider(1); T,b=provider(1)
            np.testing.assert_array_equal(S,T)
            self.assertEqual(a['seed_material'],b['seed_material'])
            self.assertEqual(a['seed_material'][-3:],[1,0,2])
            self.assertAlmostEqual(np.linalg.cond(S),10.)

    def test_tiny_suite_complete_direct_failures_retained_and_resume_no_redraw(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectories.least_squares',side_effect=np.linalg.LinAlgError('LAPACK failed')):
                    result=execute_trajectory_suite(c,21,store)
                rows=store.load_suite(SuiteKey(11,0,'trajectories',21))
                self.assertEqual(len(rows),18)
                direct=[r for r in rows if r['kind']=='direct']
                self.assertEqual(len(direct),2)
                for row in direct:
                    self.assertEqual(row['status'],'failure'); self.assertEqual(row['attempts'],1)
                    self.assertIsNone(row['solver_metadata']); self.assertIsNone(row['metrics'])
                    self.assertGreater(row['outer_elapsed_ns'],0)
                with patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('redraw')):
                    resumed=execute_trajectory_suite(c,21,store)
                self.assertEqual(result,resumed)
                self.assertEqual(store.recover()['completed_suites'],1)

    def test_completed_pair_and_direct_calls_do_not_repeat_scientific_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                for mid in ('gd_raw','least_squares_qr'):
                    first=run_twins(data.task,request(c,data,mid),store)
                    with patch('rilo.trajectories.least_squares',side_effect=AssertionError('repeated solve')), \
                         patch('rilo.trajectory_engine.field_step',side_effect=AssertionError('repeated update')):
                        again=run_twins(data.task,request(c,data,mid),store)
                    self.assertEqual(first,again)

    def test_direct_resume_after_solve_retains_original_call_and_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectories._metrics',side_effect=InterruptedError('after solve')):
                    with self.assertRaises(InterruptedError):run_twins(data.task,request(c,data,'least_squares_qr'),store)
                with patch('rilo.trajectories.least_squares',side_effect=AssertionError('repeated solve')):
                    row=run_twins(data.task,request(c,data,'least_squares_qr'),store)
                self.assertEqual(row['status'],'ok');self.assertEqual(row['attempts'],1)
                self.assertEqual(row['solver_metadata']['rank'],2)

    def test_direct_crash_before_work_publication_retains_physical_excess_in_suite(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                publish=driver.publish_terminal_state;solve=driver.least_squares;calls=[]
                def observed(*args,**kwargs):
                    calls.append(1);return solve(*args,**kwargs)
                def crash(*args,**kwargs):
                    result=publish(*args,**kwargs)
                    if args[2]=='direct':raise InterruptedError('terminal durable, work receipt absent')
                    return result
                with patch.object(driver,'least_squares',observed):
                    with patch.object(driver,'publish_terminal_state',crash),self.assertRaises(InterruptedError):
                        run_twins(data.task,request(c,data,'least_squares_qr'),store)
                    row=run_twins(data.task,request(c,data,'least_squares_qr'),store)
                self.assertEqual(len(calls),2);self.assertEqual(row['attempts'],1)
                from rilo.artifacts import RowKey
                physical=driver.load_direct_accounting(store.root,RowKey(11,0,'trajectories',21,'tr-s000-d0','least_squares_qr',0),prov)
                self.assertEqual(physical['known_completed_solver_attempts'],2)
                self.assertEqual(physical['replayed_completed_solver_attempts'],1)
                self.assertGreater(physical['known_solver_elapsed_ns'],row['outer_elapsed_ns'])
                receipt=execute_trajectory_suite(c,21,store)
                self.assertEqual(receipt['accounting_status'],'lower_bound')
                self.assertEqual(receipt['status'],'resource_blocked')

    def test_failed_direct_work_is_durable_before_terminal_row_publication(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._atomic_write
                def crash(path,*args,**kwargs):
                    if Path(path).name.startswith('terminal-row-'):raise InterruptedError('failed row not published')
                    return original(path,*args,**kwargs)
                with patch.object(driver,'least_squares',side_effect=np.linalg.LinAlgError('failed LAPACK')), \
                     patch.object(driver,'_atomic_write',crash),self.assertRaises(InterruptedError):
                    run_twins(data.task,request(c,data,'least_squares_qr'),store)
                with patch.object(driver,'least_squares',side_effect=AssertionError('failed call repeated')):
                    row=run_twins(data.task,request(c,data,'least_squares_qr'),store)
                self.assertEqual(row['status'],'failure');self.assertEqual(row['attempts'],1)
                self.assertIsNone(row['solver_metadata']);self.assertGreater(row['outer_elapsed_ns'],0)

    def test_failed_direct_attempt_interrupted_before_work_receipt_is_retained(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._atomic_write
                def crash(path,*args,**kwargs):
                    if Path(path).name.startswith('direct-work-'):raise InterruptedError('failed work receipt not published')
                    return original(path,*args,**kwargs)
                with patch.object(driver,'least_squares',side_effect=np.linalg.LinAlgError('failed LAPACK')):
                    with patch.object(driver,'_atomic_write',crash),self.assertRaises(InterruptedError):
                        run_twins(data.task,request(c,data,'least_squares_qr'),store)
                    row=run_twins(data.task,request(c,data,'least_squares_qr'),store)
                self.assertEqual(row['attempts'],1)
                receipt=execute_trajectory_suite(c,21,store)
                self.assertEqual(receipt['accounting_status'],'lower_bound')
                self.assertEqual(receipt['status'],'resource_blocked')

    def test_interrupted_direct_solver_retains_unknown_transaction(self):
        from rilo import trajectories as driver
        from rilo.artifacts import RowKey
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch.object(driver,'least_squares',side_effect=InterruptedError('solver interrupted')):
                    with self.assertRaises(InterruptedError):run_twins(data.task,request(c,data,'least_squares_qr'),store)
                row=run_twins(data.task,request(c,data,'least_squares_qr'),store)
                physical=driver.load_direct_accounting(store.root,RowKey(11,0,'trajectories',21,'tr-s000-d0','least_squares_qr',0),prov)
                self.assertEqual(row['attempts'],1);self.assertNotIn('arms',row)
                self.assertEqual(physical['status'],'lower_bound')
                self.assertEqual(physical['started_solver_transactions'],2)
                self.assertEqual(physical['known_completed_solver_attempts'],1)
                self.assertEqual(physical['unknown_solver_transactions'],1)

    def test_request_rejects_alias_unknown_fields_and_changed_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp); data=case(c); prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                for mutate in (lambda r:r.update(method_id='selected_blend'),lambda r:r.update(extra=1),
                    lambda r:r['run_config']['method_configs'][0].update(rate=.02)):
                    req=request(copy.deepcopy(c),data,'gd_raw'); mutate(req)
                    with self.assertRaises(ValueError): run_twins(data.task,req,store)


class RecoveryAndResourcesTests(unittest.TestCase):
    def test_post_rewrite_resume_exact_pre_point_from_pending_and_chain(self):
        from rilo import trajectories as driver
        from rilo.trajectory_artifacts import restore_twin_state
        from rilo.artifacts import RowKey
        def science(value):
            if isinstance(value,dict):
                return {k:science(v) for k,v in value.items() if k not in ('timing_ns','elapsed_ns')}
            if isinstance(value,list):return [science(v) for v in value]
            return value
        for location in ('pending','chain'):
            with self.subTest(location=location),tempfile.TemporaryDirectory() as tmp:
                c=settings(tmp);data=case(c);prov,_=build_provenance(c)
                with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                    real_save=driver._Evidence.save
                    crashed=[]
                    def crash(evidence,state):
                        marker=state['progress']['rewritten']['diagnostics'].get('transaction')
                        if marker and not crashed:
                            if location=='chain':evidence.flush()
                            real_save(evidence,state);crashed.append(evidence.path)
                            raise InterruptedError('after durable rewrite, before update')
                        return real_save(evidence,state)
                    with patch.object(driver._Evidence,'save',crash),self.assertRaises(InterruptedError):
                        run_twins(data.task,request(c,data,'right_raw'),store)
                    saved,arrays=restore_twin_state(crashed[0],prov,c)
                    self.assertEqual(saved['progress']['rewritten']['gradient_evaluations'],2)
                    self.assertEqual(saved['progress']['rewritten']['curve_points'],1)
                    self.assertEqual(saved['progress']['rewritten']['event_index'],1)
                    evidence=driver._Evidence(store,RowKey.from_json(saved['key']),saved['task_ref'],c)
                    state=evidence.restore();pre=evidence.pre_product('rewritten',1)
                    self.assertGreater(np.max(np.abs(model_product(state['models']['rewritten'])-pre)),0)
                    resumed=run_twins(data.task,request(c,data,'right_raw'),store)
                    resumed_curves=curves(store.root,resumed)
                    self.assertEqual(resumed['arms']['rewritten']['cost']['gradient_evaluations'],8)
                    self.assertEqual(resumed['arms']['rewritten']['cost']['replayed_gradient_evaluations'],1)
                    self.assertEqual(resumed['arms']['rewritten']['cost']['combined_evaluations'],9)
                    self.assertNotIn('transaction',resumed['arms']['rewritten']['diagnostics'])
                # Independent root/config has identical seed identity and training.
                c['artifact_root']=str(Path(tmp)/'reference');prov,_=build_provenance(c)
                with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as reference:
                    row=run_twins(data.task,request(c,data,'right_raw'),reference)
                    regular=curves(reference.root,row)
                for arm in ('rewritten','unrewritten'):
                    for (a,W),(b,V) in zip(resumed_curves[arm],regular[arm]):
                        np.testing.assert_array_equal(W,V)
                        self.assertEqual(science(a),science(b))

    def test_known_rollback_work_is_physical_excess_without_double_canonical_progress(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._Evidence.work_end
                def crash(evidence,state,arm):
                    original(evidence,state,arm)
                    if arm=='unrewritten' and state['progress'][arm]['gradient_evaluations']==3:
                        raise InterruptedError('completed work before checkpoint')
                with patch.object(driver._Evidence,'work_end',crash),self.assertRaises(InterruptedError):
                    run_twins(data.task,request(c,data,'gd_raw'),store)
                row=run_twins(data.task,request(c,data,'gd_raw'),store)
                cost=row['arms']['unrewritten']['cost']
                self.assertEqual(cost['gradient_evaluations'],8)
                self.assertEqual(cost['replayed_gradient_evaluations'],3)
                self.assertEqual(cost['combined_evaluations'],11)
                self.assertEqual(cost['elapsed_ns'],sum(row['arms']['unrewritten']['diagnostics']['timing_ns'].values()))
                self.assertEqual(len(curves(store.root,row)['unrewritten']),8)
                self.assertEqual(row['arms']['unrewritten']['diagnostics']['accounting']['status'],'exact')

    def test_unknown_work_is_sticky_across_two_interruptions_before_checkpoint(self):
        from rilo import trajectories as driver
        from rilo.trajectory_profiles import resource_receipt
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,env=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                start=driver._Evidence.work_start;end=driver._Evidence.work_end
                def first(evidence,state,arm,operation):
                    start(evidence,state,arm,operation)
                    if arm=='unrewritten':raise InterruptedError('first unknown call')
                with patch.object(driver._Evidence,'work_start',first),self.assertRaises(InterruptedError):
                    run_twins(data.task,request(c,data,'gd_raw'),store)
                def second(evidence,state,arm):
                    end(evidence,state,arm)
                    if arm=='unrewritten':
                        self.assertEqual(state['progress'][arm]['diagnostics']['accounting']['status'],'lower_bound')
                        raise InterruptedError('replay ended, checkpoint not yet saved')
                with patch.object(driver._Evidence,'work_end',second),self.assertRaises(InterruptedError):
                    run_twins(data.task,request(c,data,'gd_raw'),store)
                row=run_twins(data.task,request(c,data,'gd_raw'),store)
                exact=row['arms']['unrewritten']['diagnostics']['accounting']['status']=='exact'
                self.assertFalse(exact)
                gate=resource_receipt(c,store.root,env['discovery'],elapsed_ns=1,accounting_complete=exact)
                self.assertEqual(gate['status'],'resource_blocked')

    def test_interrupted_native_work_is_lower_bound_and_cannot_certify_ceiling(self):
        from rilo import trajectory_engine as engine
        from rilo.trajectory_profiles import resource_receipt
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,evidence=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch.object(engine,'native_step',side_effect=InterruptedError('killed in search')):
                    with self.assertRaises(InterruptedError):run_twins(data.task,request(c,data,'dense_lbfgs'),store)
                row=run_twins(data.task,request(c,data,'dense_lbfgs'),store)
                self.assertEqual(row['arms']['rewritten']['diagnostics']['accounting']['status'],'lower_bound')
                receipt=resource_receipt(c,store.root,evidence['discovery'],elapsed_ns=1,accounting_complete=False)
                self.assertEqual(receipt['status'],'resource_blocked')

    def test_production_and_profiling_admission_fail_before_any_draw(self):
        from rilo.trajectory_config import default_config
        from rilo.trajectories import admit_execution
        from rilo.trajectory_profiles import collect_trajectory_profiles
        with tempfile.TemporaryDirectory() as tmp:
            c=default_config(Path(tmp),'development', policy='legacy_capped');c.update(run_id=12,replication_id=0)
            for m in c['method_configs']:
                if 'rate' in m:m['rate']=.01
            before=list(Path(tmp).rglob('*'))
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                 patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')), \
                 patch('rilo.runner._registry_admits',side_effect=AssertionError('registry')):
                with self.assertRaisesRegex(ValueError,'legacy production is historical only'):
                    admit_execution(c,suite_id=6000000)
                c['resources']['profiling']['enabled']=True;c['suite_ids']=[10000000]
                for purpose in ('study','selection','freeze','report'):
                    with self.assertRaisesRegex(ValueError,'legacy production is historical only'):
                        admit_execution(c,purpose=purpose,suite_id=10000000)
                with self.assertRaises(ValueError):collect_trajectory_profiles(settings(tmp))
            self.assertEqual(list(Path(tmp).rglob('*')),before)

    def test_native_sham_at_acceptance_crossing_final_milestone(self):
        from rilo.trajectory_engine import initial_pair,advance_pair
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);X=np.tile(np.eye(2),4);batch=BatchView(X,.7*X)
            m=next(m for m in c['method_configs'] if m['method_id']=='dense_lbfgs')
            state=initial_pair(batch,m,c['numerics'])
            list(advance_pair(batch,m,c['numerics'],2,[1],((np.eye(2),{}),),state))
            for arm in ('rewritten','unrewritten'):
                self.assertEqual(state['progress'][arm]['event_index'],1)
                self.assertEqual(state['progress'][arm]['diagnostics']['events'][0]['boundary_budget'],2)

    def test_fresh_rss_children_on_fixed_fixture_never_draw_reserved_ids(self):
        from rilo.trajectory_profiles import _fresh_child
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);X=np.tile(np.eye(2),4)
            req=dict(X=X.tolist(),Y=(.7*X).tolist(),method=None,numerics=c['numerics'],
                horizon=8,milestones=[1,3,5],rewrites=[np.diag([2.,.5]).tolist()]*3)
            baseline=_fresh_child(req,30)
            req['method']=next(m for m in c['method_configs'] if m['method_id']=='dense_adam')
            measured=_fresh_child(req,30)
            self.assertNotEqual(baseline['pid'],measured['pid'])
            self.assertGreater(measured['peak_rss_bytes'],0)
            self.assertEqual(measured['costs']['rewritten']['gradient_evaluations'],8)

    def test_saved_metrics_and_cost_windows_support_independent_summary(self):
        from rilo.trajectories import summarize_pair
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                row=run_twins(data.task,request(c,data,'dense_gd'),store)
                summary=summarize_pair(store.root,row)
                self.assertTrue(summary['complete'])
                self.assertEqual(summary['rewrite_risk_penalty'],0.)
                self.assertEqual([p['frobenius'] for p in summary['twin_separation']],[0.]*8)
                self.assertIsNotNone(summary['geometry'])
                for arm,points in curves(store.root,row).items():
                    self.assertGreater(points[-1][0]['elapsed_ns'],0)
                    self.assertEqual(row['arms'][arm]['cost']['elapsed_ns'],sum(row['arms'][arm]['diagnostics']['timing_ns'][k]
                        for k in ('gradient','objective_trial','context','rewrite')))

    def test_evaluator_failure_does_not_change_training_state_or_escape_failed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectories.population_excess_risk',side_effect=FloatingPointError('oracle overflow')):
                    row=run_twins(data.task,request(c,data,'dense_gd'),store)
                self.assertEqual(row['status'],'failure')
                self.assertEqual(row['arms']['rewritten']['gradient_evaluations'],8)
                self.assertIsNone(curves(store.root,row)['rewritten'][0][0]['excess_risk'])

    def test_oracle_failure_on_early_convergence_keeps_only_observed_budgets(self):
        from rilo.trajectory_tasks import RegressionTask
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);X=np.tile(np.eye(2),4)
            task=RegressionTask(X,data.task.T@X,data.task.T,data.task.covariance,0.)
            prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectories.population_excess_risk',side_effect=FloatingPointError('oracle overflow')):
                    row=run_twins(task,request(c,data,'dense_lbfgs'),store)
                for arm in ('rewritten','unrewritten'):
                    self.assertEqual(row['arms'][arm]['status'],'numerical_unresolved')
                    self.assertEqual(row['arms'][arm]['curve_points'],row['arms'][arm]['gradient_evaluations'])
                    self.assertLess(row['arms'][arm]['gradient_evaluations'],8)

    def test_calibration_child_failure_retains_planned_profiles_and_cost(self):
        import subprocess
        from rilo.trajectory_profiles import collect_trajectory_profiles,_worker
        from rilo.trajectory_execution_scope import TrajectoryResourceStop,_operation_accounting
        from tests.test_results_first_execution import operational_fixture
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp,calibration=True) as (c,protocol):
            count=[]
            def child(req,timeout):
                count.append(1)
                self.assertIsNone(timeout)
                if len(count)==2:raise subprocess.CalledProcessError(1,['fixture-child'],stderr='fixture failure')
                result=_worker(req);result['outer_elapsed_ns']=result['elapsed_ns']
                return result
            with patch('rilo.trajectory_profiles._fresh_child',side_effect=child):
                with self.assertRaisesRegex(TrajectoryResourceStop,'cost remains lower bound'):
                    collect_trajectory_profiles(c)
            self.assertEqual(len(count),2)
            root=Path(c['artifact_root'])
            self.assertFalse((root/'calibration.json').exists())
            self.assertTrue((root/'calibration-attempt.json').exists())
            accounting=_operation_accounting(root)
            self.assertFalse(accounting['accounting_complete'])
            # No successful owner end exists: retain unknown work, never invent
            # an exact partial duration from the first child observation.
            self.assertEqual(accounting['known_elapsed_ns'],0)

    def test_published_receipt_without_successful_finalization_is_never_admitted(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._atomic_write
                def crash(path,*args,**kwargs):
                    result=original(path,*args,**kwargs)
                    if Path(path).name.startswith('completed-admission-'):
                        raise InterruptedError('receipt durable; final checks never executed')
                    return result
                with patch.object(driver,'_atomic_write',crash),self.assertRaises(InterruptedError):
                    execute_trajectory_suite(c,21,store)
                with self.assertRaisesRegex(ValueError,'finalization'):
                    execute_trajectory_suite(c,21,store)

    def test_interrupted_finalization_before_receipt_keeps_accounting_incomplete(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                with patch('rilo.trajectory_profiles.resource_receipt',side_effect=InterruptedError('during final gate')):
                    with self.assertRaises(InterruptedError):execute_trajectory_suite(c,21,store)
                receipt=execute_trajectory_suite(c,21,store)
                self.assertEqual(receipt['accounting_status'],'lower_bound')
                self.assertEqual(receipt['status'],'resource_blocked')

    def test_historical_admission_requires_hash_bound_finalization_without_live_source(self):
        from rilo.trajectories import load_completed_admission
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c);root=Path(c['artifact_root'])
            suite=SuiteKey(11,0,'trajectories',21)
            with SuiteStore(root,prov,row_schema='trajectory_v1') as store:
                receipt=execute_trajectory_suite(c,21,store)
            with patch('rilo.trajectories.build_provenance',side_effect=AssertionError('live source read')):
                self.assertEqual(load_completed_admission(root,suite,prov),receipt)
                self.assertNotIn('summary_refs',receipt)
                self.assertIn('summary_index_ref',receipt)
                seal=next(root.glob('completed-finalization-*.json'))
                seal.rename(root/'held-finalization.json')
                with self.assertRaisesRegex(ValueError,'finalization'):
                    load_completed_admission(root,suite,prov)

    def test_final_seal_write_is_the_durable_nonrecursive_boundary(self):
        from rilo import trajectories as driver
        for durable in (False,True):
            with self.subTest(durable=durable),tempfile.TemporaryDirectory() as tmp:
                c=settings(tmp);prov,_=build_provenance(c)
                with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                    original=driver._atomic_write
                    def crash(path,*args,**kwargs):
                        if Path(path).name.startswith('completed-finalization-'):
                            if durable:original(path,*args,**kwargs)
                            raise InterruptedError('at final seal boundary')
                        return original(path,*args,**kwargs)
                    with patch.object(driver,'_atomic_write',crash),self.assertRaises(InterruptedError):
                        execute_trajectory_suite(c,21,store)
                    if durable:
                        receipt=execute_trajectory_suite(c,21,store)
                        self.assertEqual(receipt['accounting_status'],'exact')
                    else:
                        with self.assertRaisesRegex(ValueError,'finalization'):
                            execute_trajectory_suite(c,21,store)

    def test_full_576_summary_index_is_bounded_and_detects_transitive_tampering(self):
        import hashlib
        from rilo.artifacts import RowKey,_atomic_write,_envelope
        from rilo.provenance import digest
        from rilo.trajectory_config import ALL_METHOD_IDS
        from rilo.trajectories import _publish_summary_index,load_summary_index
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);c=settings(tmp);prov,_=build_provenance(c)
            suite=SuiteKey(11,0,'trajectories',21);refs=[];expected=set()
            for sid in range(32):
                for mid in ALL_METHOD_IDS:
                    key=RowKey(11,0,'trajectories',21,f'tr-s{sid:03d}-d0',mid,0);expected.add(key)
                    path=root/('summary-'+digest(key.to_json())+'.json')
                    raw=_envelope('trajectory_evaluator_summary',dict(key=key.to_json(),provenance=prov,
                        summary=dict(synthetic_fixture=True)))
                    _atomic_write(path,raw,immutable=True)
                    refs.append(dict(path=path.name,sha256=hashlib.sha256(raw).hexdigest()))
            ref=_publish_summary_index(root,suite,prov,refs)
            self.assertEqual(len(load_summary_index(root,ref,suite,prov,expected)),576)
            self.assertGreater((root/ref['path']).stat().st_size,65536)
            self.assertLess(len(_envelope('fixture_compact_receipt',dict(summary_index_ref=ref))),65536)
            target=root/refs[-1]['path'];target.write_bytes(target.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'summary'):
                load_summary_index(root,ref,suite,prov,expected)

    def test_finalization_elapsed_is_charged_to_later_suite_admission(self):
        from rilo import trajectories as driver
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._atomic_write;clock=driver.perf_counter_ns;offset=[0]
                def publication(path,*args,**kwargs):
                    result=original(path,*args,**kwargs)
                    if Path(path).name.startswith('completed-admission-'):offset[0]+=2_000_000_000
                    return result
                with patch.object(driver,'_atomic_write',publication), \
                     patch.object(driver,'perf_counter_ns',side_effect=lambda:clock()+offset[0]), \
                     patch('rilo.trajectory_execution_scope.perf_counter_ns',side_effect=lambda:clock()+offset[0]):
                    first=execute_trajectory_suite(c,21,store)
                self.assertGreaterEqual(first['finalized_elapsed_ns'],first['elapsed_ns']+2_000_000_000)
                self.assertEqual(execute_trajectory_suite(c,21,store),first)
                second=execute_trajectory_suite(c,22,store)
                self.assertGreater(second['resource_gate']['elapsed_ns'],first['finalized_elapsed_ns']+1_000_000_000)

    def test_final_publication_peak_overrun_cannot_reuse_passed_admission(self):
        from rilo import trajectories as driver
        from rilo.trajectory_execution_scope import TrajectoryResourceStop
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);prov,_=build_provenance(c);peak=[0]
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                original=driver._atomic_write
                def published(path,*args,**kwargs):
                    value=original(path,*args,**kwargs)
                    if Path(path).name.startswith('completed-admission-'):peak[0]=10*2**30
                    return value
                with patch.object(driver,'_atomic_write',published),patch('rilo.runner._whole_peak',side_effect=lambda:peak[0]):
                    with self.assertRaises(TrajectoryResourceStop):execute_trajectory_suite(c,21,store)
                with self.assertRaisesRegex(ValueError,'finalization'):
                    execute_trajectory_suite(c,21,store)
                self.assertEqual(store.recover()['completed_suites'],1)

    def test_primary_failure_has_no_complete_auc(self):
        from rilo.trajectories import summarize_pair
        with tempfile.TemporaryDirectory() as tmp:
            c=settings(tmp);data=case(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                def zero_fields(circuit,snap,method):
                    return [np.zeros_like(A) for A in circuit.factors],{}
                with patch('rilo.trajectory_steps.field_directions',side_effect=zero_fields):
                    row=run_twins(data.task,request(c,data,'gd_raw'),store)
                self.assertEqual(row['status'],'failure')
                summary=summarize_pair(store.root,row)
                self.assertIsNone(summary['arms']['rewritten']['normalized_risk_auc'])
                self.assertFalse(summary['complete'])


if __name__=='__main__': unittest.main()
