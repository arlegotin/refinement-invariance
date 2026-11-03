"""Prospective gates and fair training-only profile search."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rilo.artifacts import IntegrityError
from rilo.runner import GateError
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
            c=default_config(Path(tmp),'development', policy='legacy_capped');c.update(run_id=12,replication_id=0)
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
                with self.assertRaises((ValueError,GateError)):run_twins(task,request,store)
                profile=copy.deepcopy(c);profile['suite_ids']=[10000000];profile['resources']['profiling']['enabled']=True
                with self.assertRaises((ValueError,GateError)):collect_trajectory_profiles(profile)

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
        config=default_config(Path('/tmp/no-draw'),'confirmatory', policy='legacy_capped');config['statistics']['fixed_n']=8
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
            measured=sum(s['receipt']['finalized_elapsed_ns'] for s in snapshot['suites'])
            self.assertGreaterEqual(result['elapsed_ns'],measured+result['publication_reserve_ns'])
            self.assertLess(result['elapsed_ns'],suite_time+result['controller_elapsed_ns']+result['publication_reserve_ns'])

    def test_frozen_reservation_arithmetic_cannot_be_relabelled_feasible(self):
        from rilo.trajectory_protocol import _reservation,validate_reservation
        from rilo.trajectory_config import default_config
        config=default_config(Path('/tmp/no-draw'),'confirmatory', policy='legacy_capped');config['statistics']['fixed_n']=8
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

    def test_suite_reserve_dispatch_requires_exact_explicit_versions(self):
        from rilo.trajectory_evidence import suite_resource_measurements
        base=dict(admission={},finalization=dict(measured_storage_bytes=100),finalized_elapsed_ns=7,
            receipt_allowance=dict(bytes=65536,elapsed_ns=1),resource_gate=dict(memory_admission=dict(allowance_bytes=6000)))
        def measure(receipt):return suite_resource_measurements(dict(suites=[dict(suite_id=1,receipt=receipt)]),memory_budget=6000)
        self.assertEqual(measure(base)['measured_suite_elapsed_ns'],8)
        for version in (True,False,1.,2.,3,'2',None):
            with self.subTest(version=version),self.assertRaises(IntegrityError):measure(dict(base,schema_version=version))
        with self.assertRaises(IntegrityError):measure(dict(base,schema_version=2))
        with self.assertRaises(IntegrityError):measure(dict(base,schema_version=1,kind='trajectory_completed_admission_v2'))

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


class ProducerAttemptAndIndependentOracleTests(unittest.TestCase):
    def test_independent_quadratic_risk_and_signal_noncommuting_anisotropic(self):
        import numpy as np
        from rilo.trajectory_oracle import _quadratic_energy
        covariance=np.array([[4.,1.5],[1.5,2.]])
        target=np.array([[1.,2.],[-.5,1.]])
        residual=np.array([[2.,-1.],[3.,.5]])
        self.assertFalse(np.allclose(covariance@residual,residual@covariance))
        self.assertFalse(np.allclose(residual,residual.T))
        with patch('numpy.linalg.cholesky',side_effect=AssertionError('shared whitening')), \
             patch('rilo.trajectory_tasks.population_excess_risk',side_effect=AssertionError('producer risk')), \
             patch('rilo.trajectory_tasks.target_signal',side_effect=AssertionError('producer signal')):
            self.assertEqual(_quadratic_energy(residual,covariance),26.5)
            self.assertEqual(_quadratic_energy(target,covariance),9.75)
        self.assertNotEqual(float(np.trace(residual.T@covariance@residual))/2,26.5)

    def test_eta_interrupted_real_control_cannot_replay_as_exact(self):
        from rilo.trajectory_oracle import collect_eta_controls
        from rilo.trajectory_steps import finite_controls
        from rilo.runner import GateError
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp);output=Path(tmp)/'eta.json';done=[]
            def interrupt(*args,**kwargs):
                if done:raise RuntimeError('interruption after one real control')
                value=finite_controls(*args,**kwargs);done.append(value);return value
            with patch('rilo.trajectory_steps.finite_controls',side_effect=interrupt):
                with self.assertRaises(RuntimeError):collect_eta_controls(config,output)
            self.assertEqual(len(done),1)
            with patch('rilo.trajectory_steps.finite_controls',side_effect=AssertionError('replayed controls')), \
                 patch('rilo.provenance.discover',side_effect=AssertionError('rediscovery')):
                with self.assertRaisesRegex(GateError,'lower.bound|unknown'):
                    collect_eta_controls(config,output)
            self.assertFalse(output.exists())
            self.assertTrue((output.parent/'eta-attempt.json').exists())

    def test_oracle_interruption_blocks_replay_and_joint_qualification(self):
        from rilo.trajectory_protocol import _retain_oracle,load_trajectory_inference
        from rilo.trajectory_oracle import audit_trajectory_oracle
        from rilo.runner import GateError
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['stratum_ids']=[3]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol)
            completed=[]
            def interrupted(*args):
                completed.append(audit_trajectory_oracle(*args));raise RuntimeError('interrupted audit publication')
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=interrupted):
                with self.assertRaises(RuntimeError):_retain_oracle(config)
            self.assertTrue(completed[0]['passed'])
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=AssertionError('audit replay')):
                with self.assertRaisesRegex(GateError,'lower.bound|unknown'):_retain_oracle(config)
            result=load_trajectory_inference(protocol)
            self.assertFalse(result['replication']['claim_eligible'])
            self.assertIn('lower_bound',result['replication_snapshot']['parent_error'])
            historical=load_trajectory_inference(protocol,qualification_snapshot=result['replication_snapshot'])
            self.assertEqual(historical,result)

    def test_calibration_interrupt_has_pre_collection_boundary_and_no_retry(self):
        from rilo.trajectory_profiles import collect_trajectory_profiles
        from rilo.trajectory_config import default_config
        from rilo.runner import GateError
        with tempfile.TemporaryDirectory() as tmp:
            config=default_config(Path(tmp),'development', policy='legacy_capped')
            config.update(run_id=12,replication_id=0,suite_ids=[10000000])
            config['resources']['profiling']['enabled']=True
            for method in config['method_configs']:
                if 'rate' in method:method['rate']=.01
            with patch('rilo.trajectory_protocol.preflight_execution'), \
                 patch('rilo.trajectories.admit_execution',side_effect=RuntimeError('after start, before collection')):
                with self.assertRaises(RuntimeError):collect_trajectory_profiles(config)
            with patch('rilo.trajectory_protocol.preflight_execution'), \
                 patch('rilo.trajectories.admit_execution',side_effect=AssertionError('readmission/recollection')):
                with self.assertRaisesRegex(GateError,'lower.bound|unknown'):collect_trajectory_profiles(config)
            self.assertTrue((Path(config['artifact_root'])/'calibration-attempt.json').exists())

    def test_safe_calibration_wrapper_binds_attempt_and_reuses_finalized_cache(self):
        import numpy as np
        from rilo.trajectory_config import default_config
        from rilo.trajectory_evidence import collect_trajectory_calibration,read_stage_receipt,retain_trajectory_calibration
        from rilo.provenance import build_provenance
        from tests.test_trajectories import settings,case
        with tempfile.TemporaryDirectory() as tmp:
            data=case(settings(tmp));config=default_config(Path(tmp),'development', policy='legacy_capped')
            config.update(run_id=12,replication_id=0,suite_ids=[10000000])
            config['resources']['profiling']['enabled']=True
            for method in config['method_configs']:
                if 'rate' in method:method['rate']=.01
            prov,evidence=build_provenance(config)
            protocol=Path(config['protocol_path']);protocol.parent.mkdir(parents=True,exist_ok=True);protocol.write_text('{}')
            admission=dict(prior_scientific_elapsed_ns=0,prior_retained_artifact_bytes=0,prior_peak_rss_bytes=0)
            child=dict(pid=123,dimension=2,peak_rss_bytes=1000,baseline_rss_bytes=1000,
                       elapsed_ns=1,outer_elapsed_ns=2,collector='fixture',costs=None)
            with patch('rilo.trajectory_protocol.preflight_execution'), \
                 patch('rilo.trajectories.admit_execution',return_value=(config,prov,evidence,admission)), \
                 patch('rilo.trajectory_tasks.generate_regression_case',return_value=data), \
                 patch('rilo.trajectory_profiles._fresh_child',return_value=child), \
                 patch('rilo.trajectory_execution_scope._StageExecution.fresh'), \
                 patch('rilo.trajectory_protocol.validate_protocol'):
                reference=collect_trajectory_calibration(config)
            receipt,_=read_stage_receipt(reference)
            self.assertEqual(receipt['accounting_status'],'exact');self.assertTrue(receipt['resource_passed'])
            self.assertIn('attempt',receipt)
            with patch('rilo.trajectory_profiles.collect_trajectory_profiles',side_effect=AssertionError('recollection')), \
                 patch('rilo.trajectories.admit_execution',return_value=(config,prov,evidence,admission)):
                self.assertEqual(collect_trajectory_calibration(config),reference)
            unbracketed=copy.deepcopy(receipt);unbracketed.pop('attempt')
            with self.assertRaisesRegex((ValueError,IntegrityError),'attempt'):
                retain_trajectory_calibration(config,unbracketed)

    def test_oracle_checks_non_diagonal_risk_signal_and_reassociated_product(self):
        from types import SimpleNamespace
        import numpy as np
        from rilo.trajectory_oracle import audit_trajectory_oracle
        from rilo.circuits import Circuit
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp);root=Path(config['artifact_root'])
            T=np.array([[1.,2.],[-.5,1.]]);R=np.array([[2.,-1.],[3.,.5]])
            W=T+R;cov=np.array([[4.,1.5],[1.5,2.]])
            X=np.tile(np.eye(2),4);task=SimpleNamespace(T=T,covariance=cov,noise_std=.3,X=X,Y=T@X)
            A=np.array([[1.,.4],[.2,1.]])
            model=Circuit([A,np.linalg.solve(A,W)],np.array([.5,.5]))
            key=dict(run_id=11,replication_id=0,phase='trajectories',suite_id=21,
                     case_id='tr-s003-d0',method_id='gd_raw',mass_id=0)
            row=dict(key,task_ref={},curve_tail={},status='complete',kind='trajectory',horizon=1,
                     arms={a:dict(terminal_ref={}) for a in ('rewritten','unrewritten')})
            summary=dict(target_signal=9.75,arms={a:dict(complete=True,normalized_risk_auc=26.5/9.75,
                final_excess_risk=26.5,final_total_risk=26.59) for a in row['arms']})
            records=[dict(arm=a,excess_risk=26.5,total_risk=26.59,loss=3.5625,metrics_failure_reason=None) for a in row['arms']]
            snapshot=dict(missing_suite_ids=[],suites=[dict(rows=[row],summaries=[dict(key=key,summary=summary)])])
            with patch('rilo.artifacts._read',return_value={'provenance':{}}), \
                 patch('rilo.trajectory_oracle.finalized_suites',return_value=snapshot), \
                 patch('rilo.trajectory_oracle.load_task_case',return_value=SimpleNamespace(task=task)), \
                 patch('rilo.trajectory_oracle.load_terminal_state',return_value=(model,{})), \
                 patch('rilo.trajectory_oracle.validate_curve_chain',return_value={'chunks':[{}]}), \
                 patch('rilo.trajectory_oracle.load_curve_chunk',return_value=({'records':records},[W,W])), \
                 patch('numpy.linalg.cholesky',side_effect=AssertionError('producer whitening reused')), \
                 patch('rilo.trajectory_tasks.population_excess_risk',side_effect=AssertionError('producer helper')):
                self.assertTrue(audit_trajectory_oracle(root,config)['passed'])
                summary['target_signal']=10.
                with self.assertRaisesRegex(IntegrityError,'signal'):audit_trajectory_oracle(root,config)
                summary['target_signal']=9.75;records[0]['excess_risk']=27.
                with self.assertRaisesRegex(IntegrityError,'curve risk'):audit_trajectory_oracle(root,config)

    def test_public_oracle_collector_and_eta_cache_are_reusable_and_attempt_bound(self):
        from rilo.trajectory_protocol import collect_trajectory_oracle
        from rilo.trajectory_oracle import collect_eta_controls,load_eta_controls
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['stratum_ids']=[3]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol)
            oracle=collect_trajectory_oracle(config)
            self.assertTrue(oracle['passed']);self.assertEqual(oracle['accounting_status'],'exact')
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=AssertionError('re-audit')):
                self.assertEqual(collect_trajectory_oracle(config),oracle)
            development=fixture_config(Path(tmp)/'eta-source');output=Path(tmp)/'eta.json'
            eta=collect_eta_controls(development,output)
            with patch('rilo.trajectory_steps.finite_controls',side_effect=AssertionError('new control')):
                self.assertEqual(collect_eta_controls(development,output),eta)
            Path(eta['attempt']['path']).write_text('{}')
            with self.assertRaises(IntegrityError):load_eta_controls(output)

    def test_eta_output_extension_and_lower_bound_calibration_final_seal(self):
        from rilo.trajectory_oracle import collect_eta_controls,load_eta_controls
        from rilo.trajectory_evidence import (begin_producer_attempt,retain_trajectory_calibration,
            read_stage_receipt,resource_totals)
        from rilo.trajectory_config import default_config
        from rilo.provenance import digest
        with tempfile.TemporaryDirectory() as tmp:
            eta=collect_eta_controls(fixture_config(tmp),Path(tmp)/'controls.receipt')
            self.assertEqual(load_eta_controls(Path(tmp)/'controls.receipt'),eta)
            config=default_config(Path(tmp)/'calibration','development', policy='legacy_capped')
            config.update(run_id=12,replication_id=0,suite_ids=[10000000])
            config['resources']['profiling']['enabled']=True
            for method in config['method_configs']:
                if 'rate' in method:method['rate']=.01
            pointer=Path(config['artifact_root'])/'calibration.json'
            attempt=begin_producer_attempt(config,pointer,'trajectory_calibration_v1')
            path=Path(config['protocol_path']);path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{}')
            raw=dict(kind='trajectory_calibration_v1',claim_eligible=False,
                provenance={'configuration_hash':digest(config)},suite_id=10000000,profiles=[{}]*38,
                resource_gate=dict(accounting_complete=False,status='resource_blocked',peak_rss_bytes=0),
                admission=dict(prior_scientific_elapsed_ns=0,prior_retained_artifact_bytes=0,prior_peak_rss_bytes=0),
                elapsed_ns=42,attempt=attempt)
            ref=retain_trajectory_calibration(config,raw);value,_=read_stage_receipt(ref)
            self.assertEqual(value['accounting_status'],'lower_bound')
            self.assertEqual(value['finalization']['accounting_status'],'lower_bound')
            self.assertFalse(value['resource_passed'])
            self.assertFalse(resource_totals([ref])['accounting_complete'])

    def test_interrupted_child_oracle_keeps_numeric_outcome_in_historical_snapshot(self):
        from rilo.trajectory_protocol import collect_trajectory_oracle,replicate_trajectories,load_trajectory_inference
        from rilo.trajectory_oracle import audit_trajectory_oracle
        with tempfile.TemporaryDirectory() as tmp:
            config=fixture_config(tmp,'confirmatory');config['stratum_ids']=[3]
            protocol=freeze_trajectory_protocol(prepare_trajectory_protocol(config),Path(config['protocol_path']))
            run_trajectory_phase(config,protocol=protocol);collect_trajectory_oracle(config)
            def interrupted(root,child):
                audit_trajectory_oracle(root,child);raise RuntimeError('child audit interrupted')
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=interrupted):
                with self.assertRaises(RuntimeError):replicate_trajectories(protocol)
            result=load_trajectory_inference(protocol);snapshot=result['replication_snapshot']
            self.assertEqual(len(result['replication']['outcomes']),2)
            self.assertIsNotNone(snapshot['children'][0]['inference'])
            self.assertIsNone(snapshot['children'][0]['oracle'])
            self.assertIn('lower_bound',snapshot['children'][0]['error'])
            self.assertEqual(result['replication']['outcomes'][1]['replication_id'],1)
            self.assertFalse(result['replication']['outcomes'][1]['oracle_passed'])
            with patch('rilo.trajectory_oracle.audit_trajectory_oracle',side_effect=AssertionError('new oracle')), \
                 patch('rilo.provenance.discover',side_effect=AssertionError('discovery')):
                self.assertEqual(load_trajectory_inference(protocol,qualification_snapshot=snapshot),result)


class ResultsFirstDispatchOrderingTests(unittest.TestCase):
    def test_recovery_config2_rejects_before_recovery_reader_or_live_inventory(self):
        from rilo.trajectory_protocol import PROTOCOL_FIELDS,_hash_protocol
        from tests.test_execution_policy import results_first_fixture,fixture_provenance
        with tempfile.TemporaryDirectory() as tmp:
            config=results_first_fixture(tmp)
            protocol={key:None for key in PROTOCOL_FIELDS}
            protocol.update(schema_version=2,kind='trajectory_protocol_v2',state='authorized',purpose='study',
                claim_eligible=False,config=config,provenance=fixture_provenance(config)[0],
                prior_stages=[],finalization_evidence=[],execution_recovery=dict(path=str(Path(tmp)/'capped.json'),sha256='a'*64))
            protocol['seal_hash']=_hash_protocol(protocol)
            for live in (False,True):
                with self.subTest(live=live), \
                     patch('rilo.trajectory_recovery.read_execution_recovery',side_effect=AssertionError('legacy recovery reader')), \
                     patch('rilo.trajectory_recovery._validate_live_storage',side_effect=AssertionError('live storage validation')), \
                     patch('rilo.trajectory_recovery._inventory_files',side_effect=AssertionError('live inventory')), \
                     patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
                     patch('rilo.trajectory_tasks.trajectory_rng',side_effect=AssertionError('RNG')),self.assertRaises(ValueError):
                    validate_protocol(protocol,live=live)


class ResultsFirstInferenceReceiptTests(unittest.TestCase):
    def test_new_inference_receipt_reader_binds_samples_and_rejects_legacy_wrap(self):
        from rilo.trajectory_evidence import validate_inference_samples
        from rilo.trajectory_analysis import infer_endpoints
        from tests.test_execution_policy import results_first_fixture
        from rilo.provenance import digest
        from rilo.artifacts import IntegrityError
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();config=results_first_fixture(root)
            values={name:[-.031,-.029] for name in ('primary','final_risk','D')}
            inference,arrays=infer_endpoints(values,config,samples_root=Path(config['artifact_root'])/'samples',source_tree_hash='2'*64,protocol_hash='3'*64)
            payload=dict(schema_version=2,kind='trajectory_inference_v2',config=config,protocol_hash='3'*64,
                provenance=dict(configuration_hash=digest(config),source_tree_hash='2'*64),inference=inference,values=values)
            validate_inference_samples(payload,arrays)
            for name in ('configuration_hash','source_tree_hash'):
                bad=copy.deepcopy(payload);bad['provenance'][name]='9'*64
                with self.assertRaises(IntegrityError):validate_inference_samples(bad,arrays)
            bad=copy.deepcopy(payload);bad['inference']['schema_version']=1
            with self.assertRaises(IntegrityError):validate_inference_samples(bad,arrays)

    def test_owned_new_receipt_finalizes_and_reads_without_rng(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import retain_results_first_inference
        from rilo.trajectory_evidence import read_stage_receipt
        from rilo.configuration import read_json
        from rilo.trajectory_report_inputs import EvidenceClosure
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            values={name:[-.031,-.029] for name in ('primary','final_risk','D')}
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                result=retain_results_first_inference(protocol,values=values,details=[],execution=owner)
            ref=read_json(Path(config['artifact_root'])/'inference.json')
            self.assertEqual(ref['kind'],'trajectory_inference_v2')
            self.assertEqual(result['finalization']['schema_version'],2)
            with patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG')):
                self.assertEqual(read_stage_receipt(ref)[0],result)
                closure=EvidenceClosure();closure.walk(ref);closure.result()
                self.assertEqual(len(closure._bootstrap_roots),3)

    def test_new_receipt_summary_flags_must_match_numeric_payload(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import retain_results_first_inference
        from rilo.trajectory_evidence import read_receipt,_validate_inference_v2_payload
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            values={name:[.03,.031] for name in ('primary','final_risk','D')}
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                retain_results_first_inference(protocol,values=values,details=[],execution=owner)
            payload,arrays=read_receipt(read_json(Path(config['artifact_root'])/'inference.json'))
            for key,value in (('passed',False),('claim_status','positive_pending_replication'),('resource_passed',1)):
                bad=copy.deepcopy(payload);bad[key]=value
                with self.subTest(key=key),self.assertRaises((ValueError,IntegrityError)):_validate_inference_v2_payload(bad,arrays)

    def test_retained_writer_rejects_foreign_protocol_before_rng(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import retain_results_first_inference
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            values={name:[.03,.031] for name in ('primary','final_risk','D')}
            bad=copy.deepcopy(protocol);bad['seal_hash']='9'*64
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                with patch('rilo.analysis.child_rng',side_effect=AssertionError('RNG before protocol binding')):
                    with self.assertRaises(IntegrityError):retain_results_first_inference(bad,values=values,details=[],execution=owner)
            self.assertFalse((Path(config['artifact_root'])/'bootstrap-samples').exists())

    def test_typed_reader_rejects_rehashed_confidence_and_denominator_changes(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import retain_results_first_inference
        from rilo.trajectory_evidence import read_receipt,publish_receipt
        from rilo.analysis import paired_interval
        from rilo.configuration import read_json
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            values={name:[-.031,-.029] for name in ('primary','final_risk','D')}
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                retain_results_first_inference(protocol,values=values,details=[],execution=owner)
            root=Path(config['artifact_root']);payload,arrays=read_receipt(read_json(root/'inference.json'))
            for mutation in ('confidence','denominator','extra_values','missing_values','extra_endpoint','missing_endpoint'):
                bad=copy.deepcopy(payload)
                if mutation=='confidence':
                    for name in bad['values']:
                        bad['inference']['endpoints'][name]['student_t']=paired_interval(np.array(bad['values'][name]),.5)
                elif mutation=='denominator':
                    for name in bad['values']:
                        bad['values'][name]=[-.031,-.030,-.029]
                        bad['inference']['endpoints'][name]['student_t']=paired_interval(np.array(bad['values'][name]),.95)
                elif mutation=='extra_values':bad['values']['undeclared']=[-.031,-.029]
                elif mutation=='missing_values':del bad['values']['D']
                elif mutation=='extra_endpoint':bad['inference']['endpoints']['undeclared']=copy.deepcopy(bad['inference']['endpoints']['D'])
                else:del bad['inference']['endpoints']['D']
                ref=publish_receipt(root,'trajectory_inference_v2',bad,arrays)
                with self.subTest(mutation=mutation),patch('rilo.analysis.child_rng',side_effect=AssertionError('audit RNG')):
                    with self.assertRaises((ValueError,IntegrityError)):read_receipt(ref,'trajectory_inference_v2')

    def test_typed_reader_binds_missing_endpoint_vectors(self):
        from tests.test_results_first_execution import operational_fixture
        from rilo.trajectory_execution_scope import _open_stage_execution
        from rilo.trajectory_protocol import retain_results_first_inference
        from rilo.trajectory_evidence import read_receipt,publish_receipt
        from rilo.configuration import read_json
        with tempfile.TemporaryDirectory() as tmp,operational_fixture(tmp) as (config,protocol):
            values={'primary':[None,-.029],'final_risk':[-.031,-.029],'D':[-.031,-.029]}
            with _open_stage_execution(config,purpose='study',operation_kind='phase') as owner:
                retain_results_first_inference(protocol,values=values,details=[],execution=owner)
            root=Path(config['artifact_root']);payload,arrays=read_receipt(read_json(root/'inference.json'))
            for vector in ([None],[None,-.030,-.029],[-.031,-.029]):
                bad=copy.deepcopy(payload);bad['values']['primary']=vector
                ref=publish_receipt(root,'trajectory_inference_v2',bad,arrays)
                with self.subTest(vector=vector),self.assertRaises((ValueError,IntegrityError)):
                    read_receipt(ref,'trajectory_inference_v2')


class ProvisionV2AdmissionTests(unittest.TestCase):
    def test_live_protocol_rejects_source_matching_v1_before_inventory(self):
        from tests.test_execution_policy import results_first_fixture
        from tests.test_resource_provision import literal_v1
        from rilo import resource_provision as resources
        from rilo.trajectory_protocol import prepare_trajectory_protocol,validate_protocol,_reservation_v2,_hash_protocol
        from rilo.provenance import digest
        with tempfile.TemporaryDirectory() as tmp:
            config=results_first_fixture(Path(tmp).resolve());ref,value=literal_v1(config)
            self.assertEqual(value['source_tree_hash'],digest(resources.source_manifest()))
            original=resources._read_reference
            def read(reference):
                if reference==value['inventory']:raise AssertionError('v1 inventory opened by live protocol')
                return original(reference)
            with patch.object(resources,'_read_reference',side_effect=read),self.assertRaisesRegex(ValueError,'v2'):
                prepare_trajectory_protocol(config,resource_provision=ref)
            # Historical cold protocol reads retain the exact v1 provision
            # dispatch even though new preparation cannot adopt it.
            protocol=prepare_trajectory_protocol(config)
            protocol['resource_provision']=ref;protocol['seal_hash']=_hash_protocol(protocol)
            self.assertEqual(validate_protocol(protocol),protocol)
            with patch.object(resources,'_read_reference',side_effect=read),self.assertRaisesRegex(ValueError,'v2'):
                validate_protocol(protocol,live=True)

            pilot=dict(measured_suite_elapsed_ns=1000,measured_suite_bytes=10,memory_allowance_bytes=10**9)
            with patch.object(resources,'_read_reference',side_effect=read),patch('rilo.trajectory_protocol.verify_pilot_plan',return_value=pilot),self.assertRaisesRegex(ValueError,'v2'):
                _reservation_v2(protocol)
