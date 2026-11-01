"""Prospective gates and fair training-only profile search."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rilo.artifacts import IntegrityError
from rilo.trajectory_tuning import search_profile, choose_trial, profiles
from rilo.trajectory_protocol import prepare_trajectory_protocol, validate_protocol, freeze_trajectory_protocol, run_trajectory_phase
from tests.test_trajectory_config import fixture_config


def trial(e,score,failed=0,work=10,rejected=0):
    return dict(exponent=e,rate=2.**e,score=score,failed_runs=failed,
                loss_plus_gradient_evaluations=work,rejected_trials=rejected,moments=[])


class TrajectoryTuningTests(unittest.TestCase):
    def test_grid_expansion_refinement_and_boundary_unresolved(self):
        tuning=fixture_config('/tmp/not-drawn')['tuning']
        seen=[]
        def evaluate(e):
            seen.append(e);return trial(e,(e+11.5)**2)
        result=search_profile(evaluate,tuning)
        self.assertEqual(seen[:7],[-8,-6,-4,-2,0,2,4])
        self.assertEqual(seen[7:10],[-10,-12,-14])
        self.assertEqual(result['selected']['exponent'],-11.5)
        self.assertLessEqual(len(seen),15)
        self.assertEqual(result['status'],'resolved')
        boundary=search_profile(lambda e:trial(e,-e),tuning)
        self.assertEqual(boundary['selected']['exponent'],8)
        self.assertEqual(boundary['status'],'unresolved_boundary')
        null=search_profile(lambda e:trial(e,None,2),tuning)
        self.assertEqual(null['status'],'all_incomplete')

    def test_full_denominator_null_order_and_tie_costs(self):
        self.assertEqual(choose_trial([trial(0,None,1),trial(2,5.)])['exponent'],2)
        candidates=[trial(0,1.,work=20),trial(2,1.+5e-7,work=10),trial(-2,1.+5e-7,work=10)]
        self.assertEqual(choose_trial(candidates)['exponent'],-2)
        config=fixture_config('/tmp/not-drawn')
        ps=profiles(config)
        self.assertEqual(len([p for p in ps if p['method_id']=='dense_adam']),4)
        self.assertNotIn('selected_blend',[p['method_id'] for p in ps])
        self.assertNotIn('dense_lbfgs',[p['method_id'] for p in ps])


class TrajectoryProtocolTests(unittest.TestCase):
    def test_unknown_config_or_protocol_rejects_before_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['unexpected']=True
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovered')):
                with self.assertRaises(ValueError):run_trajectory_phase(config)
                with self.assertRaises(ValueError):validate_protocol({'kind':'trajectory_protocol_v1','unexpected':True})

    def test_fixture_insufficient_bootstrap_budget_rejects_before_discovery_or_draws(self):
        for changes in ({'max_batches':2,'max_resamples':40},{'max_resamples':40}):
            with self.subTest(changes=changes),tempfile.TemporaryDirectory() as tmp:
                config=fixture_config(tmp,'confirmatory')
                config['statistics']['bootstrap'].update(changes)
                with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                     patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('draw')):
                    with self.assertRaisesRegex(ValueError,'bootstrap'):
                        prepare_trajectory_protocol(config)
                    with self.assertRaisesRegex(ValueError,'bootstrap'):
                        run_trajectory_phase(config)

    def test_fixture_protocol_is_sealed_nonclaimable_and_source_bound(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory')
            protocol=prepare_trajectory_protocol(config)
            sealed=freeze_trajectory_protocol(protocol,Path(config['protocol_path']))
            self.assertFalse(sealed['claim_eligible'])
            self.assertEqual(sealed['state'],'sealed')
            validate_protocol(sealed,sealed=True)
            tampered=copy.deepcopy(sealed);tampered['config']['method_configs'][0]['rate']*=2
            with self.assertRaises(IntegrityError):validate_protocol(tampered,sealed=True)
            with patch('rilo.trajectory_protocol.build_provenance',return_value=({'configuration_hash':'0'*64},{})):
                with self.assertRaises(IntegrityError):run_trajectory_phase(config,protocol=sealed)

class TrajectoryOracleTests(unittest.TestCase):
    def test_eta_collector_retains_literal_fixture_and_no_data_rng(self):
        from rilo.trajectory_oracle import collect_eta_controls, load_eta_controls
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp)
            with patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('draw')):
                receipt=collect_eta_controls(config,Path(tmp)/'eta.json')
            self.assertEqual(receipt['exponents'],list(range(-4,-15,-1)))
            self.assertEqual(receipt['fixture']['X'],[[1.,0.,1.,-1.],[0.,1.,1.,1.]])
            self.assertEqual(len(receipt['controls']),13*11*2)
            self.assertGreater(receipt['elapsed_ns'],0)
            with patch('rilo.trajectory_steps.finite_controls',side_effect=AssertionError('new controls')):
                self.assertEqual(load_eta_controls(Path(tmp)/'eta.json'),receipt)

class TrajectoryEndToEndTests(unittest.TestCase):
    def test_fixed_two_suites_historical_cache_oracle_and_replication_scope(self):
        from rilo.trajectory_protocol import analyze_trajectories,replicate_trajectories
        from rilo.trajectory_oracle import audit_trajectory_oracle
        from rilo.configuration import read_json
        from rilo.trajectory_evidence import read_receipt,finalized_suites
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['stratum_ids']=[0]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            result=run_trajectory_phase(config,protocol=protocol)
            self.assertEqual(result['inference']['planned_n'],2)
            self.assertEqual(len(result['values']['primary']),2)
            self.assertIn('cost_tradeoff',result)
            self.assertIn('actual_costs',result['details'][0]['cells'][0])
            self.assertEqual(len(finalized_suites(config,protocol['provenance'])['suites']),2)
            self.assertTrue(audit_trajectory_oracle(Path(config['artifact_root']),config)['passed'])
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                 patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')):
                self.assertEqual(analyze_trajectories(protocol),result)
            cached,arrays=read_receipt(read_json(Path(config['artifact_root'])/'inference.json'))
            self.assertTrue(all(not a.flags.writeable for a in arrays.values()))
            replica=replicate_trajectories(protocol)
            self.assertEqual(len(replica['outcomes']),2)
            self.assertFalse(replica['claim_eligible'])
            self.assertEqual(replica['outcomes'][1]['replication_id'],1)

    def test_cli_explicit_kind_unknown_fields_and_negative_exit(self):
        import contextlib,io,json
        from rilo.__main__ import main
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['stratum_ids']=[0]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            config_path=Path(tmp)/'config.json';config_path.write_text(json.dumps(config))
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                code=main(['run','--phase','trajectories','--config',str(config_path),'--protocol',config['protocol_path']])
            self.assertIn(code,(0,4))
            config['unexpected']=True;config_path.write_text(json.dumps(config))
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')):
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main(['run','--phase','trajectories','--config',str(config_path)]),2)

    def test_all_linked_failures_prevent_favorable_replica_selection(self):
        from rilo.trajectory_protocol import replication_consensus
        yes=dict(eligible=True,primary_positive=True,oracle_passed=True)
        no=dict(eligible=True,primary_positive=False,oracle_passed=True)
        missing=dict(eligible=False,primary_positive=False,oracle_passed=False)
        self.assertTrue(replication_consensus(yes,[yes])['positive'])
        self.assertFalse(replication_consensus(yes,[yes,no])['positive'])
        self.assertFalse(replication_consensus(yes,[yes,missing])['positive'])
        self.assertEqual(len(replication_consensus(yes,[yes,no])['outcomes']),3)

class ProductionPreflightTests(unittest.TestCase):
    def test_direct_suite_pair_and_calibration_fail_before_discovery_or_draw(self):
        import json
        from types import SimpleNamespace
        from rilo.trajectory_config import default_config
        from rilo.trajectories import execute_trajectory_suite,run_twins
        from rilo.trajectory_profiles import collect_trajectory_profiles
        from rilo.trajectory_tasks import RegressionTask
        from rilo.artifacts import SuiteKey
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp:
            c=default_config(Path(tmp),'development');c.update(run_id=12,replication_id=0)
            for m in c['method_configs']:
                if 'rate' in m:m['rate']=.01
            Path(c['protocol_path']).parent.mkdir(parents=True);Path(c['protocol_path']).write_text('{}')
            store=SimpleNamespace(root=Path(c['artifact_root']))
            task=RegressionTask(np.tile(np.eye(2),4),np.tile(np.eye(2),4),np.eye(2),np.eye(2),0.)
            request=dict(schema_version=1,run_config=c,suite_key=SuiteKey(12,0,'trajectories',6000000).to_json(),
                         case_descriptor={},method_id='gd_raw')
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                 patch('rilo.trajectories.generate_regression_case',side_effect=AssertionError('draw')):
                with self.assertRaises(ValueError):execute_trajectory_suite(c,6000000,store)
                with self.assertRaises(ValueError):run_twins(task,request,store)
                profile=copy.deepcopy(c);profile['suite_ids']=[10000000];profile['resources']['profiling']['enabled']=True
                with self.assertRaises(ValueError):collect_trajectory_profiles(profile)

class TrajectoryResourceAndSelectionTests(unittest.TestCase):
    def test_stage_plus_inference_costs_same_root_count_storage_once(self):
        from rilo.trajectory_evidence import publish_receipt,resource_totals,write_pointer
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'payload').write_bytes(b'x'*13)
            from rilo.trajectory_evidence import finalize_stage_receipt
            from rilo.configuration import read_json
            c=fixture_config(tmp,'pilot')
            base=dict(artifact_root=str(root),peak_rss_bytes=100,accounting_status='exact',evidence=[])
            first=finalize_stage_receipt(root,'trajectory_stage_v1',dict(base,elapsed_ns=17),root/'run-result.json',config=c)
            second=finalize_stage_receipt(root,'trajectory_inference_v1',dict(base,elapsed_ns=23),root/'inference.json',config=c)
            stage=read_json(root/'run-result.json');inference=read_json(root/'inference.json')
            totals=resource_totals([stage,inference])
            self.assertEqual(totals['prior_scientific_elapsed_ns'],first['elapsed_ns']+second['elapsed_ns'])
            self.assertEqual(totals['prior_retained_artifact_bytes'],sum(p.stat().st_size for p in root.rglob('*') if p.is_file()))
            with self.assertRaises(IntegrityError):resource_totals([stage,stage])

    def test_real_training_trial_retains_costs_and_never_consults_oracle(self):
        import numpy as np
        from time import perf_counter
        from rilo.trajectory_tuning import _evaluate_setting
        from rilo.trajectory_tasks import BatchView
        from rilo.provenance import build_provenance
        from rilo.trajectory_evidence import read_receipt
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp);prov,_=build_provenance(c)
            batch=BatchView(np.tile(np.eye(2),4),.7*np.tile(np.eye(2),4))
            cases=[({'fixture':i},batch,tuple((np.eye(2),{}) for _ in range(3))) for i in (0,1)]
            method=next(m for m in c['method_configs'] if m['method_id']=='right_raw')
            with patch('rilo.trajectory_tasks.population_excess_risk',side_effect=AssertionError('oracle')):
                trial=_evaluate_setting(c,cases,method,-4,Path(tmp),prov,perf_counter()+60)
            self.assertEqual(trial['planned_pairs'],2)
            self.assertEqual(trial['complete_pairs'],2)
            self.assertEqual(trial['failed_runs'],0)
            self.assertGreater(trial['loss_plus_gradient_evaluations'],32)
            saved,arrays=read_receipt(trial['receipt'])
            self.assertEqual(len(arrays),4)
            self.assertEqual(trial['score'],sum(r['score'] for r in saved['runs'])/2)
            self.assertEqual(trial['loss_plus_gradient_evaluations'],sum(r['loss_plus_gradient_evaluations'] for r in saved['runs']))
            censored=_evaluate_setting(c,cases,method,-4,Path(tmp),prov,perf_counter()-1)
            self.assertIsNone(censored['score']);self.assertEqual(censored['failed_runs'],4)

    def test_pilot_resource_failure_cannot_authorize_sd_expansion(self):
        from rilo.trajectory_protocol import _pilot_check
        from rilo.provenance import build_provenance
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');prov,_=build_provenance(c)
            snapshot=dict(suites=[dict(receipt={'status':'resource_blocked'},evidence=[])],missing_suite_ids=[],planned_suite_ids=[21,22])
            with patch('rilo.trajectory_protocol.finalized_suites',return_value=snapshot), \
                 patch('rilo.trajectory_protocol.suite_endpoints',return_value=({'primary':[-.01,.01]},[])):
                check=_pilot_check(c,prov,2)
            self.assertEqual(check['planning_status'],'resource_limited')
            self.assertFalse(check['expand_for_sd'])

    def test_replication_accounts_parent_execution_and_inference_before_new_draw(self):
        from rilo.trajectory_protocol import replicate_trajectories
        from rilo.trajectory_evidence import read_receipt
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            run_trajectory_phase(c,protocol=p)
            replicate_trajectories(p)
            child=read_json(Path(c['artifact_root'])/'replications'/'protocol-1.json')
            kinds=[r['kind'] for r in child['prior_stages']]
            self.assertIn('trajectory_stage_v1',kinds)
            self.assertIn('trajectory_inference_v1',kinds)
            self.assertIn('trajectory_oracle_v1',kinds)

    def test_analysis_rerun_after_run_result_returns_cached_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            first=run_trajectory_phase(c,protocol=p)
            again=run_trajectory_phase(c,protocol=p)
            self.assertEqual(again,first)

    def test_source_mismatched_selection_fails_before_discovery(self):
        from rilo.trajectory_protocol import _verify_stage_source
        with self.assertRaises(IntegrityError):
            _verify_stage_source({'provenance':{'source_tree_hash':'a'}},{'source_tree_hash':'b'})

    def test_saved_pilot_plan_rejects_fixture_promotion_or_rate_change(self):
        from rilo.trajectory_protocol import verify_pilot_plan
        from rilo.trajectory_evidence import read_receipt
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');c['stratum_ids']=[0]
            result=run_trajectory_phase(c)
            ref=read_json(Path(c['artifact_root'])/'run-result.json')
            target=fixture_config(tmp,'confirmatory');target['stratum_ids']=[0]
            target['method_configs'][0]['rate']*=2
            prov=result['provenance']
            with self.assertRaises(IntegrityError):verify_pilot_plan(ref,target,prov,require_feasible=False)

    def test_forecast_reserves_confirmation_replication_and_fixed_allowances(self):
        from rilo.trajectory_protocol import _reservation
        from rilo.trajectory_config import default_config
        config=default_config(Path('/tmp/no-draw'),'confirmatory');config['statistics']['fixed_n']=8
        protocol={'config':config,'prior_stages':[],'pilot':{},'provenance':{}}
        totals=dict(prior_scientific_elapsed_ns=100*10**9,prior_retained_artifact_bytes=100,
                    prior_peak_rss_bytes=1000,accounting_complete=True)
        pilot=dict(measured_suite_elapsed_ns=10*10**9,measured_suite_bytes=1000,memory_allowance_bytes=2000)
        with patch('rilo.trajectory_protocol.resource_totals',return_value=totals), \
             patch('rilo.trajectory_protocol.verify_pilot_plan',return_value=pilot):
            result=_reservation(protocol)
            self.assertEqual(result['reserved_seconds'],2860.)
            self.assertEqual(result['reserved_bytes'],100+24000+64*2**20)
            self.assertEqual(result['status'],'feasible')
            pilot['measured_suite_elapsed_ns']=1000*10**9
            self.assertEqual(_reservation(protocol)['status'],'resource_limited')
            totals['accounting_complete']=False
            self.assertEqual(_reservation(protocol)['status'],'resource_limited')

    def test_calibration_retention_rejects_ordinary_study_config(self):
        from rilo.trajectory_evidence import retain_trajectory_calibration
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):retain_trajectory_calibration(fixture_config(tmp),{})

    def test_cli_pilot_reads_retained_sd_plan_without_new_bootstrap(self):
        import json,io,contextlib
        from rilo.__main__ import main
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');c['stratum_ids']=[0]
            p=prepare_trajectory_protocol(c)
            Path(c['protocol_path']).parent.mkdir(parents=True);Path(c['protocol_path']).write_text(json.dumps(p))
            run_trajectory_phase(c,protocol=p)
            with patch('rilo.trajectory_analysis.child_rng',side_effect=AssertionError('new bootstrap')):
                with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()):
                    code=main(['analyze','--phase','pilot','--protocol',c['protocol_path']])
            self.assertIn(code,(0,4));self.assertEqual(json.loads(out.getvalue())['kind'],'trajectory_pilot_v1')

    def test_full_fixture_search_is_immutable_and_selected_store_is_separate(self):
        from rilo.trajectory_tuning import select_trajectory_rates,materialize_selected_config,materialize_starting_config
        from rilo.provenance import build_provenance,digest
        from rilo.artifacts import SuiteStore
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp);c['stratum_ids']=[0];c=materialize_starting_config(c)
            original=copy.deepcopy(c);prov,_=build_provenance(c)
            with SuiteStore(Path(c['artifact_root']),prov,row_schema='trajectory_v1') as store:
                result=select_trajectory_rates(c,store)
                with patch('rilo.trajectory_tasks.generate_regression_case',side_effect=AssertionError('new data')):
                    self.assertEqual(select_trajectory_rates(c,store),result)
                self.assertEqual(store.provenance['configuration_hash'],digest(original))
            self.assertEqual(c,original)
            self.assertEqual(len(result['profiles']),18)
            self.assertTrue(all(len(p['trials'])<=15 for p in result['profiles']))
            ref=read_json(Path(c['artifact_root'])/'selection.json')
            canonical=materialize_selected_config(c,ref,artifact_root=Path(tmp)/'chosen',protocol_path=Path(tmp)/'chosen-protocol.json')
            self.assertNotEqual(canonical['artifact_root'],c['artifact_root'])
            self.assertEqual(canonical['selection_binding']['selected_rates_hash'],result['selected_rates_hash'])
            prepare_trajectory_protocol(canonical)
            with self.assertRaises(ValueError):materialize_selected_config(c,ref,artifact_root=c['artifact_root'],protocol_path=c['protocol_path'])

    def test_admission_snapshot_preserves_order_and_mixed_historical_link_encodings(self):
        import json
        from rilo.trajectory_evidence import admission_snapshot,read_receipt,verify_admission_snapshot
        # Decision metadata only; no study datasets or allocation are opened.
        rows=[line for line in Path('protocol/decisions.jsonl').read_text().splitlines()
              if json.loads(line).get('decision_id') in ('TRAJ-001','TRAJ-002','TRAJ-003','TRAJ-004')]
        with tempfile.TemporaryDirectory() as tmp:
            ref=admission_snapshot(rows,Path(tmp))
            value,_=read_receipt(ref)
            self.assertEqual([d['decision_id'] for d in value['decisions']],['TRAJ-001','TRAJ-002','TRAJ-003','TRAJ-004'])
            self.assertEqual([d['prior_link_encoding'] for d in value['decisions']],[None,'raw','canonical','canonical'])
            self.assertTrue(verify_admission_snapshot(ref)['passed'])
            with self.assertRaises(ValueError):admission_snapshot(rows[::-1],Path(tmp)/'wrong')
            self.assertEqual(value['encoding_policy']['historical_prior_link_encodings'],
                             {'TRAJ-002':'raw','TRAJ-003':'canonical'})
            with self.assertRaises(ValueError):admission_snapshot(rows[:3],Path(tmp)/'missing-policy')
            changed=json.loads(rows[3]);changed['historical_prior_link_encodings']['TRAJ-002']='canonical'
            with self.assertRaises(ValueError):admission_snapshot(rows[:3]+[json.dumps(changed)],Path(tmp)/'guessing')
            from rilo.trajectory_evidence import publish_receipt
            value['decisions'][1]['prior_link_encoding']='canonical'
            tampered=publish_receipt(Path(tmp)/'tampered','trajectory_admission_v1',value)
            with self.assertRaises(IntegrityError):verify_admission_snapshot(tampered)


    def test_intervals_are_retained_before_final_admission_and_reader_limits_do_not_rewrite(self):
        from rilo.trajectory_protocol import analyze_trajectories
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            result=run_trajectory_phase(c,protocol=p);root=Path(c['artifact_root'])
            self.assertTrue((root/'inference-admission.json').exists())
            with patch('rilo.runner._whole_peak',return_value=10**30),patch('rilo.trajectory_protocol.perf_counter_ns',return_value=10**30):
                self.assertEqual(analyze_trajectories(p),result)
            (root/'inference-admission.json').unlink()
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('new bootstrap')):
                with self.assertRaises(IntegrityError):analyze_trajectories(p)

    def test_stage_receipt_includes_nonoverlapping_controller_time_and_seal_reserve(self):
        from rilo.trajectory_evidence import finalized_suites
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');c['stratum_ids']=[0]
            result=run_trajectory_phase(c)
            snapshot=finalized_suites(c,result['provenance'])
            suite_time=sum(s['receipt']['finalized_elapsed_ns']+s['receipt']['receipt_allowance']['elapsed_ns'] for s in snapshot['suites'])
            self.assertGreaterEqual(result['controller_elapsed_ns'],0)
            self.assertEqual(result['elapsed_ns'],suite_time+result['controller_elapsed_ns']+result['publication_reserve_ns'])

    def test_frozen_reservation_arithmetic_cannot_be_relabelled_feasible(self):
        from rilo.trajectory_protocol import _reservation,validate_reservation
        from rilo.trajectory_config import default_config
        config=default_config(Path('/tmp/no-draw'),'confirmatory');config['statistics']['fixed_n']=8
        protocol={'config':config,'prior_stages':[],'pilot':{},'provenance':{}}
        totals=dict(prior_scientific_elapsed_ns=100*10**9,prior_retained_artifact_bytes=100,
                    prior_peak_rss_bytes=1000,accounting_complete=True)
        pilot=dict(measured_suite_elapsed_ns=10*10**9,measured_suite_bytes=1000,memory_allowance_bytes=2000)
        with patch('rilo.trajectory_protocol.resource_totals',return_value=totals), \
             patch('rilo.trajectory_protocol.verify_pilot_plan',return_value=pilot):
            reservation=_reservation(protocol)
        validate_reservation(reservation,config,pilot)
        reservation['reserved_seconds']=1.
        with self.assertRaises(IntegrityError):validate_reservation(reservation,config,pilot)

class StageFinalizationTests(unittest.TestCase):
    def test_large_stage_publication_cost_is_carried_with_bounded_final_seal(self):
        from rilo.trajectory_evidence import finalize_stage_receipt,read_stage_receipt,resource_totals
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');root=Path(c['artifact_root'])
            value=dict(schema_version=1,config=c,artifact_root=str(root.resolve()),elapsed_ns=17,
                       peak_rss_bytes=1,accounting_status='exact',resource_passed=True,evidence=[],large='x'*100000)
            result=finalize_stage_receipt(root,'trajectory_pilot_v1',value,root/'run-result.json',config=c)
            ref=read_json(root/'run-result.json')
            self.assertEqual(read_stage_receipt(ref)[0],result)
            self.assertGreater(Path(ref['path']).stat().st_size,65536)
            self.assertLess((root/result['finalization_pointer']).stat().st_size,65536)
            self.assertGreater(result['finalization']['measured_finalization_ns'],0)
            self.assertEqual(result['elapsed_ns'],17+result['finalization']['measured_finalization_ns']+10**9)
            self.assertEqual(resource_totals([ref])['prior_scientific_elapsed_ns'],result['elapsed_ns'])

    def test_interruption_before_or_after_final_seal_has_explicit_cache_boundary(self):
        from rilo.trajectory_evidence import finalize_stage_receipt,read_stage_receipt
        from rilo.configuration import read_json
        import rilo.trajectory_evidence as evidence
        for after in (False,True):
            with self.subTest(after=after),tempfile.TemporaryDirectory() as tmp:
                c=fixture_config(tmp,'pilot');root=Path(c['artifact_root'])
                value=dict(schema_version=1,config=c,artifact_root=str(root.resolve()),elapsed_ns=17,
                           peak_rss_bytes=1,accounting_status='exact',resource_passed=True,evidence=[])
                original=evidence._atomic_write
                def crash(path,*args,**kwargs):
                    if Path(path).name=='run-result-admission.json':
                        if after:original(path,*args,**kwargs)
                        raise RuntimeError('interrupted final seal publication')
                    return original(path,*args,**kwargs)
                with patch('rilo.trajectory_evidence._atomic_write',side_effect=crash):
                    with self.assertRaises(RuntimeError):finalize_stage_receipt(root,'trajectory_pilot_v1',value,root/'run-result.json',config=c)
                ref=read_json(root/'run-result.json')
                if after:self.assertTrue(read_stage_receipt(ref)[0]['resource_passed'])
                else:
                    with self.assertRaises(IntegrityError):read_stage_receipt(ref)

    def test_protocol_binds_prior_finalization_files_independently_of_raw_receipt(self):
        from rilo.trajectory_evidence import finalize_stage_receipt
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'pilot');root=Path(c['artifact_root'])
            value=dict(schema_version=1,config=c,artifact_root=str(root.resolve()),elapsed_ns=17,
                       peak_rss_bytes=1,accounting_status='exact',resource_passed=True,evidence=[])
            finalize_stage_receipt(root,'trajectory_pilot_v1',value,root/'run-result.json',config=c)
            ref=read_json(root/'run-result.json')
            target=fixture_config(tmp,'confirmatory')
            protocol=prepare_trajectory_protocol(target,prior_stages=[ref])
            paths={Path(r['path']).name for r in protocol['finalization_evidence']}
            self.assertEqual(paths,{'run-result-admission.json','run-result-finalization.jsonl'})
            (root/'run-result-admission.json').write_bytes(b'changed')
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')):
                with self.assertRaises(IntegrityError):validate_protocol(protocol)

    def test_historical_parent_join_preserves_unfinished_children_without_bootstrap(self):
        import json
        from rilo.trajectory_protocol import load_trajectory_inference
        from rilo.trajectory_evidence import file_reference
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            run_trajectory_phase(c,protocol=p)
            root=Path(c['artifact_root']);links=root/'replications';links.mkdir()
            child=copy.deepcopy(c);child.update(replication_id=1,artifact_root=str(root.parent/'child'),protocol_path=str(links/'protocol-1.json'))
            from rilo.provenance import digest
            child['replication']=dict(is_replication=True,parent_run_id=11,parent_replication_id=0,parent_configuration_hash=digest(c))
            cp=prepare_trajectory_protocol(child,parent=file_reference(c['protocol_path']))
            freeze_trajectory_protocol(cp,Path(child['protocol_path']))
            (links/'link-1.json').write_text(json.dumps(dict(schema_version=1,replication_id=1,protocol=file_reference(child['protocol_path']))))
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('new bootstrap')), \
                 patch('rilo.provenance.discover',side_effect=AssertionError('discovery')):
                result=load_trajectory_inference(p)
            self.assertEqual(len(result['replication']['outcomes']),2)
            self.assertFalse(result['replication']['positive'])
            self.assertEqual(result['replication']['outcomes'][1]['status'],'unfinished_or_ineligible')
            frozen_links=result['replication_links']
            child2=copy.deepcopy(child);child2.update(replication_id=2,artifact_root=str(root.parent/'child2'),protocol_path=str(links/'protocol-2.json'))
            cp2=prepare_trajectory_protocol(child2,parent=file_reference(c['protocol_path']))
            freeze_trajectory_protocol(cp2,Path(child2['protocol_path']))
            (links/'link-2.json').write_text(json.dumps(dict(schema_version=1,replication_id=2,protocol=file_reference(child2['protocol_path']))))
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('new bootstrap')):
                self.assertEqual(load_trajectory_inference(p,linked_children=frozen_links),result)
                self.assertEqual(len(load_trajectory_inference(p)['replication']['outcomes']),3)
            frozen_qualification=result['replication_snapshot']
            run_trajectory_phase(child,protocol=json.loads(Path(child['protocol_path']).read_text()))
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('new bootstrap')):
                self.assertEqual(load_trajectory_inference(p,qualification_snapshot=frozen_qualification),result)
            self.assertIsNotNone(frozen_qualification['parent_inference'])
            Path(child['protocol_path']).write_bytes(b'changed protocol')
            with self.assertRaises(IntegrityError):load_trajectory_inference(p,qualification_snapshot=frozen_qualification)

    def test_completed_last_trial_overrun_cannot_be_resolved_tuning(self):
        from rilo.trajectory_tuning import search_profile
        clock=[0.]
        def evaluate(e):
            # Runtime expires exactly after the last indivisible trial.
            if e==-.5:clock[0]=181.
            return trial(e,(e+.5)**2)
        config=fixture_config('/tmp/no-draw')
        with patch('rilo.trajectory_tuning.perf_counter',side_effect=lambda:clock[0]):
            result=search_profile(evaluate,config['tuning'])
        self.assertNotEqual(result['status'],'resolved')

    def test_oracle_rejection_is_retained_for_later_joint_qualification(self):
        from rilo.trajectory_protocol import _retain_oracle,load_trajectory_inference
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=freeze_trajectory_protocol(prepare_trajectory_protocol(c),Path(c['protocol_path']))
            run_trajectory_phase(c,protocol=p)
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=IntegrityError('independent risk disagreement')):
                rejected=_retain_oracle(c)
            self.assertFalse(rejected['passed'])
            self.assertIn('independent risk disagreement',rejected['failure_reason'])
            result=load_trajectory_inference(p)
            self.assertFalse(result['replication']['outcomes'][0]['oracle_passed'])
            self.assertIn('independent risk disagreement',result['replication']['outcomes'][0]['oracle_failure_reason'])

    def test_suite_storage_forecast_uses_unequal_increments_excluding_external_prior(self):
        from rilo.trajectory_evidence import suite_resource_measurements
        def receipt(sid,storage,external,elapsed):
            return dict(suite_id=sid,receipt=dict(finalization={'measured_storage_bytes':storage},
                admission={'prior_retained_artifact_bytes':external},finalized_elapsed_ns=elapsed,
                receipt_allowance={'elapsed_ns':10,'bytes':64},resource_gate={'memory_admission':{'allowance_bytes':5000}}))
        # Local store sizes1000,1350,2250; new suite increments1000,350,900.
        snapshot={'suites':[receipt(21,1100,100,70),receipt(22,1550,200,90),receipt(23,2550,300,80)]}
        measured=suite_resource_measurements(snapshot,memory_budget=6000)
        self.assertEqual(measured['measured_suite_bytes'],1064)
        self.assertEqual(measured['measured_suite_elapsed_ns'],100)
        self.assertEqual(measured['memory_allowance_bytes'],5000)
        self.assertEqual([r['increment_bytes'] for r in measured['suite_storage_increments']],[1000,350,900])

    def test_cli_seals_authorized_protocol_in_place_and_never_replaces_a_seal(self):
        import json,io,contextlib
        from rilo.__main__ import main
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp:
            c=fixture_config(tmp,'confirmatory');c['stratum_ids']=[0]
            p=prepare_trajectory_protocol(c);path=Path(c['protocol_path']);path.parent.mkdir(parents=True)
            path.write_text(json.dumps(p))
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(['freeze','--protocol',str(path)]),0)
                self.assertEqual(main(['freeze','--protocol',str(path)]),0)
            self.assertEqual(read_json(path)['state'],'sealed')
            changed=copy.deepcopy(c);changed['method_configs'][0]['rate']*=2
            with self.assertRaises(IntegrityError):freeze_trajectory_protocol(prepare_trajectory_protocol(changed),path)
