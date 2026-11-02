"""End-to-end exploratory measurement, strict validation and recovery contracts."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from rilo import runner
from rilo.artifacts import SuiteStore, SuiteKey, IntegrityError, allocate_ids
from rilo.rules import MethodConfig

ROOT = Path(__file__).resolve().parents[1]


def tiny_config(root):
    config = json.loads((ROOT/'configs/smoke.json').read_text())
    config['artifact_root'] = str(root/'run')
    config['registry_path'] = str(root/'registry.json')
    config['run_id'], config['replication_id'] = allocate_ids(Path(config['registry_path']), new_run=True)
    return config


def fake_profiles(config):
    return {'schema_version': 1, 'policy': 'representative_dimension_ladder_v1',
            'coverage': {'dimensions': config['timing']['rss_dimensions'], 'condition': 10.,
                         'scope': 'representative fixtures; not a population-wide peak bound'},
            'profiles': {m['method_id']: [{'dimension': n, 'peak_rss_bytes': 1000,
                                         'baseline_rss_bytes': 900} for n in config['timing']['rss_dimensions']]
                         for m in config['method_configs']}, 'elapsed_ns': 0}


class RunnerTests(unittest.TestCase):
    def test_tiny_suite_retains_all_controls_and_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp))
            with patch('rilo.runner.collect_profiles', side_effect=fake_profiles):
                result = runner.run_phase(config)
            with SuiteStore(Path(config['artifact_root']), result['provenance']) as store:
                rows = store.load_suite(SuiteKey(0, 0, 'development', 0))
            self.assertEqual(len(rows), len(config['method_configs'])*3*2)
            self.assertEqual(result['completed_suites'], 1)
            self.assertEqual({r['method_id'] for r in rows}, {m['method_id'] for m in config['method_configs']})
            self.assertTrue(all(r['status'] == 'stall' for r in rows if r['method_id'] == 'zero'))
            for row in rows:
                self.assertEqual(len(row['timing']['repetitions']), config['timing']['repeats'])
                self.assertIn('backward_scaled_residual', row)
                self.assertIn('update_information_access', row['method_metadata'])
                self.assertIn('diagnostic_information_access', row['method_metadata'])
                self.assertIn('local_update_norms', row)
                self.assertEqual(len(row['seed_material']), 11)
            json.dumps(result, allow_nan=False)

    def test_deterministic_validation_commands_detect_expected_failures(self):
        config = json.loads((ROOT/'configs/smoke.json').read_text())
        for fn in (runner.verify_theory, runner.validate_harness, runner.baseline_checks):
            result = fn(config)
            self.assertTrue(result['passed'], result)
            self.assertFalse(result['protected_data_consumed'])
        theory = runner.verify_theory(config)
        self.assertTrue(theory['checks']['nilpotent_trace_stall']['passed'])
        self.assertTrue(theory['checks']['bad_control_ascent']['passed'])
        self.assertTrue(theory['checks']['adverse_symmetric_defect']['passed'])

    def test_configuration_is_strict_at_every_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp))
            variants = []
            for path, value in [(('bogus',), 1), (('numerics','bogus'), 1), (('timing','repeats'), None),
                                (('resources','memory_budget_bytes'), float('nan')), (('run_id',), True),
                                (('phase',), 'confirmatory'), (('population','mass_map','0'), .2),
                                (('population','stratum_ids'), [0, 0])]:
                obj = copy.deepcopy(config); target = obj
                for key in path[:-1]: target = target[key]
                target[path[-1]] = value; variants.append(obj)
            for obj in variants:
                path = Path(tmp)/'config.json'; path.write_text(json.dumps(obj))
                with self.subTest(obj=obj), self.assertRaises(ValueError):
                    runner.load_config(path, expected_phase='development')
            path.write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaises(ValueError): runner.load_config(path)

    def test_unallocated_ids_cannot_draw(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp)); config['run_id'] = 2
            with patch('rilo.runner.generate_case') as generate, self.assertRaises(ValueError):
                runner.run_phase(config)
            generate.assert_not_called()

    def test_strict_local_adapter_has_no_snapshot_argument(self):
        import inspect
        self.assertEqual(list(inspect.signature(runner.local_directions).parameters), ['factors','local_grads','config'])
        config = MethodConfig('gd','gd',None,False)
        factor = np.eye(2); grad = np.ones((2,2)); factor.setflags(write=False); grad.setflags(write=False)
        result = runner.local_directions((factor,), (grad,), config)
        np.testing.assert_array_equal(result[0], grad)

    def test_resume_after_case_reuses_rows_and_rebuilds_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp))
            original = runner.save_checkpoint
            calls = 0
            def stop(path, payload, arrays):
                nonlocal calls
                original(path, payload, arrays)
                if 'suite_key' not in payload: return
                calls += 1
                if calls == 1: raise InterruptedError('after case')
            with patch('rilo.runner.collect_profiles', side_effect=fake_profiles), patch('rilo.runner.save_checkpoint', side_effect=stop):
                with self.assertRaises(InterruptedError): runner.run_phase(config)
            with patch('rilo.runner.collect_profiles', side_effect=AssertionError('must reuse calibration')), patch('rilo.runner.generate_case', wraps=runner.generate_case) as generate:
                result = runner.run_phase(config)
                self.assertEqual(generate.call_count, 1)
            with SuiteStore(Path(config['artifact_root']), result['provenance']) as store:
                old_rows = store.load_suite(SuiteKey(0,0,'development',0))
            with patch('rilo.runner.generate_case', side_effect=AssertionError('completed suite reused')):
                again = runner.run_phase(config)
            self.assertEqual(result['summaries'], again['summaries'])
            with SuiteStore(Path(config['artifact_root']), result['provenance']) as store:
                self.assertEqual(old_rows, store.load_suite(SuiteKey(0,0,'development',0)))

    def test_checkpoint_product_corruption_is_not_trusted(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp)); original = runner.save_checkpoint
            def wrong_product(path,payload,arrays):
                if 'suite_key' not in payload: return original(path,payload,arrays)
                arrays = dict(arrays); arrays['W'] = arrays['W']+np.eye(arrays['W'].shape[0])
                original(path,payload,arrays); raise InterruptedError('after case')
            with patch('rilo.runner.collect_profiles', side_effect=fake_profiles), patch('rilo.runner.save_checkpoint', side_effect=wrong_product):
                with self.assertRaises(InterruptedError): runner.run_phase(config)
            with self.assertRaises(IntegrityError): runner.run_phase(config)

    def test_resume_rejects_changed_stable_environment_but_accepts_volatile_observations(self):
        from rilo.provenance import stable_environment
        from rilo.environment import discover
        with tempfile.TemporaryDirectory() as tmp:
            record = discover(Path(tmp)/'environment.json'); changed = copy.deepcopy(record)
            changed['collected_at'] = 'later'; changed['storage']['free_bytes'] = 1
            changed['hardware']['available_memory_bytes']['value'] = 1
            self.assertEqual(stable_environment(record), stable_environment(changed))
            changed['threads']['OMP_NUM_THREADS'] = '7'
            self.assertNotEqual(stable_environment(record), stable_environment(changed))

    def test_actual_provenance_hashes_cover_bytes_and_source_manifest(self):
        from rilo.provenance import build_provenance, digest
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp)); provenance, evidence = build_provenance(config)
            self.assertEqual(provenance['configuration_hash'], digest(config))
            self.assertEqual(provenance['source_tree_hash'], digest(evidence['source_manifest']))
            self.assertIn('src/rilo/runner.py', evidence['source_manifest'])
            self.assertEqual(len(provenance), 6)
            for field in provenance.keys()-{'schema_version'}: self.assertEqual(len(provenance[field]),64)

    def test_sequential_fresh_rss_profiles_keep_baseline_units_and_coverage(self):
        from rilo.profiling import collect_profiles
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp)); config['method_configs'] = config['method_configs'][:1]
            config['timing']['rss_dimensions'] = [2]
            profiles = collect_profiles(config)
            records = profiles['profiles'][config['method_configs'][0]['method_id']]
            self.assertEqual(len(records),1)
            record = records[0]
            self.assertNotEqual(record['pid'],record['common_baseline_pid'])
            self.assertGreaterEqual(record['peak_rss_bytes'],record['baseline_rss_bytes'])
            self.assertIn(record['original_units'], ('bytes','KiB'))
            self.assertIn('representative',profiles['coverage']['scope'])

    def test_memory_admission_keeps_terminal_rows_and_returns_unresolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = tiny_config(Path(tmp)); config['resources']['memory_budget_bytes'] = 1
            with patch('rilo.runner.collect_profiles', side_effect=fake_profiles): result = runner.run_phase(config)
            self.assertFalse(result['passed']); self.assertEqual(result['completed_suites'],1)
            self.assertTrue(all(m['failure_rate']==1 for m in result['summaries'][0]['methods'].values()))

    def test_corrupt_suite_and_calibration_fail_closed(self):
        for target in ('suite','calibration'):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                config=tiny_config(Path(tmp))
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles): runner.run_phase(config)
                root=Path(config['artifact_root'])
                path=next((root/'suites').glob('*.json')) if target=='suite' else root/'calibration.json'
                path.write_text('{}')
                with self.assertRaises(IntegrityError): runner.run_phase(config)

    def test_published_suite_resume_is_byte_identical_and_draws_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp)); original=SuiteStore.commit_suite
            def publish_then_interrupt(store,*args,**kwargs):
                original(store,*args,**kwargs); raise InterruptedError('published suite')
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch.object(SuiteStore,'commit_suite',publish_then_interrupt):
                with self.assertRaises(InterruptedError): runner.run_phase(config)
            path=next((Path(config['artifact_root'])/'suites').glob('*.json')); before=path.read_bytes()
            with patch('rilo.runner.generate_case',side_effect=AssertionError('must reuse final')):
                result=runner.run_phase(config)
            self.assertEqual(result['completed_suites'],1); self.assertEqual(path.read_bytes(),before)

    def test_public_suite_rejects_fake_source_provenance(self):
        from rilo.provenance import build_provenance
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp)); provenance,_=build_provenance(config);provenance['source_tree_hash']='0'*64
            with SuiteStore(Path(config['artifact_root']),provenance) as store,patch('rilo.runner.generate_case') as generate:
                with self.assertRaises(IntegrityError): runner.run_suite(config,0,store)
            generate.assert_not_called()

    def test_suite_records_representative_and_whole_experiment_memory_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles): result=runner.run_phase(config)
            self.assertGreater(result['whole_run_peak_rss_bytes'],0)
            from rilo.artifacts import load_checkpoint
            calibration,_=load_checkpoint(Path(config['artifact_root'])/'calibration.json',result['provenance'])
            admission=calibration['calibration']['memory_admission']
            self.assertLessEqual(admission['allowance_bytes'],config['resources']['memory_budget_bytes'])
            self.assertIn('physical_memory_bytes',admission)

    def test_insufficient_storage_budget_exits_before_generation(self):
        from rilo.runner import GateError
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['storage_budget_bytes']=1
            with patch('rilo.runner.generate_case') as generate,self.assertRaises(GateError): runner.run_phase(config)
            generate.assert_not_called()

    def test_invalid_nested_boolean_map_does_not_alias_seed_integer(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['population']['namespace_map']['development']=True
            path=Path(tmp)/'config.json';path.write_text(json.dumps(config))
            with self.assertRaises(ValueError): runner.load_config(path)

    def test_context_update_path_matches_diagnostic_routes_and_stays_immutable(self):
        from rilo import context
        from rilo.circuits import Circuit,snapshot
        B=np.array([[1.2,.2],[-.1,.9]]);C=np.array([[.8,-.15],[.3,1.1]])
        circuit=Circuit([B,C],[.3,.7]);snap=snapshot(circuit,np.ones((2,2)))
        for method in ('dense_flow','one_metric_factor','one_metric_gram'):
            expected,diagnostics=context.directions(circuit,snap,method)
            actual=context.update_directions(circuit,snap,method)
            for a,b in zip(actual,expected): np.testing.assert_allclose(a,b,rtol=1e-11,atol=1e-13)
            self.assertIn('global_gradient',diagnostics['diagnostic_information_access'])
            np.testing.assert_array_equal(circuit.factors[0],B)

    def test_case_resume_matches_uninterrupted_canonical_output_with_controlled_clock(self):
        from rilo.provenance import build_provenance
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));provenance,_=build_provenance(config)
            whole=Path(tmp)/'whole';partial=Path(tmp)/'partial';original=runner.save_checkpoint
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.perf_counter_ns',return_value=100):
                with SuiteStore(whole,provenance) as store: runner.run_suite(config,0,store)
                def stop(path,payload,arrays):
                    original(path,payload,arrays)
                    if 'suite_key' in payload: raise InterruptedError('after case')
                with SuiteStore(partial,provenance) as store,patch('rilo.runner.save_checkpoint',side_effect=stop):
                    with self.assertRaises(InterruptedError): runner.run_suite(config,0,store)
                with SuiteStore(partial,provenance) as store: runner.run_suite(config,0,store)
            self.assertEqual(next((whole/'suites').glob('*.json')).read_bytes(),next((partial/'suites').glob('*.json')).read_bytes())

    def test_numerical_failure_is_retained_without_dropping_other_methods(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));original=runner._update
            def fail_context(circuit,snap,method,local):
                if method['method_id']=='dense_flow': raise np.linalg.LinAlgError('injected solve failure')
                return original(circuit,snap,method,local)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._update',side_effect=fail_context):
                result=runner.run_phase(config)
            methods=result['summaries'][0]['methods']
            self.assertFalse(result['passed']);self.assertEqual(methods['dense_flow']['failure_rows'],6)
            self.assertEqual(methods['dense_flow']['failure_code_counts'],{'NUMERICAL_UNRESOLVED':6})
            self.assertEqual(methods['gd_raw']['failure_rows'],0)

    def test_representative_calibration_has_bounded_total_runtime(self):
        from rilo.profiling import collect_profiles
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp)); config['resources']['runtime_budget_seconds']=.1
            baseline={'dimension':2,'pid':1,'peak_rss_bytes':1000}
            response=subprocess.CompletedProcess([],0,json.dumps(baseline),'')
            with patch('rilo.profiling.subprocess.run',return_value=response),patch('rilo.profiling.perf_counter_ns',side_effect=[0,0,1000000000,1000000000]):
                with self.assertRaises(subprocess.TimeoutExpired): collect_profiles(config)

    def test_corrupt_provenance_evidence_is_an_integrity_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp))
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles): runner.run_phase(config)
            next((Path(config['artifact_root'])/'provenance').glob('*.json')).write_text('{}')
            with self.assertRaises(IntegrityError): runner.run_phase(config)

    def test_corrupt_registry_schema_is_an_integrity_failure(self):
        from rilo.artifacts import _envelope
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));path=Path(config['registry_path'])
            payload=json.loads(path.read_text())['payload'];payload['runs'][0]['next_replication_id']=0
            path.write_bytes(_envelope('registry',payload))
            with self.assertRaises(IntegrityError): runner.run_phase(config)

    def test_global_runtime_admission_includes_discovery_and_all_suites(self):
        from itertools import count
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['suite_ids']=[0,1];config['resources']['runtime_budget_seconds']=.001
            ticks=count(0,1000)
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.perf_counter_ns',side_effect=lambda:next(ticks)):
                result=runner.run_phase(config)
            self.assertTrue(all(m['failure_rows']==6 for m in result['summaries'][1]['methods'].values()))
            self.assertIn('retained_calibration_ns',result)

    def test_final_observed_memory_overrun_blocks_success_without_erasing_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['memory_budget_bytes']=10000
            peak=[1];commit=SuiteStore.commit_suite
            def publish(store,*args,**kwargs):
                result=commit(store,*args,**kwargs);peak[0]=20000
                return result
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._whole_peak',side_effect=lambda:peak[0]),patch.object(SuiteStore,'commit_suite',publish):
                result=runner.run_phase(config)
            self.assertFalse(result['passed'])
            self.assertEqual(result['completed_suites'],1)
            self.assertFalse(result['memory_budget_satisfied'])
            self.assertEqual(result['whole_run_peak_rss_bytes'],20000)
            self.assertEqual(result['resource_gate']['status'],'resource_blocked')
            self.assertEqual(result['resource_gate']['failure_code'],'RESOURCE_BLOCKED')
            self.assertIn('memory',result['resource_gate']['failure_reason'])
            with SuiteStore(Path(config['artifact_root']),result['provenance']) as store:
                rows=store.load_suite(SuiteKey(0,0,'development',0))
            self.assertEqual(len(rows),90)
            self.assertTrue(all(row['status']!='resource_blocked' for row in rows))

    def test_completed_publication_storage_overrun_is_retained_and_blocks_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['storage_budget_bytes']=800000
            root=Path(config['artifact_root']);original=SuiteStore.commit_suite;observed={}
            def commit(store,*args,**kwargs):
                observed['before']=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
                path=original(store,*args,**kwargs)
                observed['after']=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
                observed['suite_path']=path;observed['suite_bytes']=path.read_bytes()
                return path
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch.object(SuiteStore,'commit_suite',commit):
                result=runner.run_phase(config)
            self.assertLessEqual(observed['before'],800000);self.assertGreater(observed['after'],800000)
            self.assertFalse(result['passed'])
            self.assertFalse(result['storage_budget_satisfied'])
            self.assertEqual(result['storage_used_bytes'],runner._storage_bytes(root))
            self.assertGreaterEqual(result['storage_used_bytes'],observed['after'])
            self.assertEqual(result['resource_gate']['failure_code'],'RESOURCE_BLOCKED')
            self.assertIn('storage',result['resource_gate']['failure_reason'])
            self.assertEqual(observed['suite_path'].read_bytes(),observed['suite_bytes'])
            with SuiteStore(root,result['provenance']) as store:
                self.assertEqual(store.recover()['completed_suites'],1)
                self.assertEqual(len(store.load_suite(SuiteKey(0,0,'development',0))),90)

    def test_singleton_stratum_weight_requires_numeric_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['population'].update(stratum_ids=[0],stratum_weights=[True])
            path=Path(tmp)/'config.json';path.write_text(json.dumps(config))
            with self.assertRaises(ValueError):runner.load_config(path)

    def test_direct_suite_final_storage_gate_preserves_published_rows(self):
        from rilo.provenance import build_provenance
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['storage_budget_bytes']=800000
            provenance,_=build_provenance(config)
            with SuiteStore(Path(config['artifact_root']),provenance) as store,patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                with self.assertRaises(runner.GateError):runner.run_suite(config,0,store)
                self.assertEqual(store.recover()['completed_suites'],1)
                self.assertEqual(len(store.load_suite(SuiteKey(0,0,'development',0))),90)

    def test_resume_restores_full_selection_stage_cost_without_double_counting(self):
        from rilo.artifacts import load_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['runtime_budget_seconds']=80.
            clock=[0];generate=runner.generate_case;select=runner.select_local_rules;save=runner.save_checkpoint
            def prepare(*args,**kwargs):
                clock[0]+=10_000_000_000
                return generate(*args,**kwargs)
            def tune(*args,**kwargs):
                result=select(*args,**kwargs);clock[0]+=30_000_000_000
                result['elapsed_seconds']=0.
                return result
            def publish(path,payload,arrays):
                save(path,payload,arrays)
                if Path(path).name=='selection.json':clock[0]+=40_000_000_000
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.generate_case',side_effect=prepare),patch('rilo.runner.select_local_rules',side_effect=tune),patch('rilo.runner.save_checkpoint',side_effect=publish),patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]):
                fresh=runner.run_phase(config)
            self.assertFalse(fresh['runtime_budget_satisfied'])
            selection_path=Path(config['artifact_root'])/'selection.json';before=selection_path.read_bytes()
            cost_path=Path(config['artifact_root'])/'selection-cost.json';cost_before=cost_path.read_bytes()
            clock[0]=0
            with patch('rilo.runner.generate_case',side_effect=AssertionError('must reuse')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('must reuse')),patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]):
                resumed=runner.run_phase(config)
            self.assertFalse(resumed['runtime_budget_satisfied'])
            self.assertEqual(fresh['accounted_experiment_ns'],90_000_000_000)
            self.assertEqual(resumed['accounted_experiment_ns'],90_000_000_000)
            self.assertEqual(resumed['retained_selection_stage_ns'],90_000_000_000)
            state,arrays=load_checkpoint(Path(config['artifact_root'])/'selection-cost.json',fresh['provenance'])
            self.assertEqual(state['selection_cost']['elapsed_ns'],90_000_000_000)
            self.assertIn('selection.json',state['selection_cost']['boundary'])
            self.assertFalse(arrays)
            self.assertEqual(selection_path.read_bytes(),before)
            self.assertEqual(cost_path.read_bytes(),cost_before)

    def test_selection_peak_survives_resume_in_fresh_process(self):
        import subprocess
        import sys
        from rilo.artifacts import load_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['memory_budget_bytes']=10000
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._whole_peak',return_value=20000):
                fresh=runner.run_phase(config)
            self.assertFalse(fresh['memory_budget_satisfied'])
            path=Path(tmp)/'config.json';path.write_text(json.dumps(config))
            code="""import json,sys
from unittest.mock import patch
from rilo.runner import run_phase
config=json.load(open(sys.argv[1]))
with patch('rilo.runner._whole_peak',return_value=1),patch('rilo.runner.generate_case',side_effect=AssertionError('no redraw')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('no reselection')):
 result=run_phase(config)
print(json.dumps({k:result.get(k) for k in ('passed','memory_budget_satisfied','whole_run_peak_rss_bytes','selection_stage_resources')}))
"""
            child=subprocess.run([sys.executable,'-c',code,str(path)],capture_output=True,text=True,check=True)
            resumed=json.loads(child.stdout)
            self.assertFalse(resumed['memory_budget_satisfied'])
            self.assertEqual(resumed['whole_run_peak_rss_bytes'],20000)
            self.assertFalse(resumed['passed'])
            self.assertEqual(resumed['selection_stage_resources']['whole_run_peak_rss_bytes'],20000)
            state,_=load_checkpoint(Path(config['artifact_root'])/'selection-cost.json',fresh['provenance'])
            self.assertFalse(state['selection_cost']['memory_budget_satisfied'])
            self.assertEqual(state['selection_cost']['memory_admission']['allowance_bytes'],10000)

    def test_completed_admission_failure_survives_cost_evidence_publication_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));config['resources']['runtime_budget_seconds']=1.
            clock=[0];save=runner.save_checkpoint
            def publish(path,payload,arrays):
                save(path,payload,arrays)
                if Path(path).name=='selection-cost.json':clock[0]=2_000_000_000
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.save_checkpoint',side_effect=publish),patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]):
                fresh=runner.run_phase(config)
            self.assertFalse(fresh['runtime_budget_satisfied'])
            failure_path=Path(config['artifact_root'])/'resource-failure.json';before=failure_path.read_bytes()
            clock[0]=0
            with patch('rilo.runner.perf_counter_ns',side_effect=lambda:clock[0]):resumed=runner.run_phase(config)
            self.assertFalse(resumed['runtime_budget_satisfied'])
            self.assertFalse(resumed['passed'])
            self.assertEqual(resumed['resource_gate']['failure_code'],'RESOURCE_BLOCKED')
            self.assertEqual(failure_path.read_bytes(),before)

    def test_completed_admission_is_published_only_after_final_gate_and_reused_immutably(self):
        from rilo.provenance import file_hash
        with tempfile.TemporaryDirectory() as tmp:
            config=tiny_config(Path(tmp));root=Path(config['artifact_root'])
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._complete_admission',side_effect=InterruptedError('before final admission')):
                with self.assertRaises(InterruptedError):runner.run_phase(config)
            self.assertTrue((root/'selection.json').is_file());self.assertTrue((root/'selection-cost.json').is_file())
            self.assertFalse((root/'selection-admission.json').exists())
            with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('retune')):
                resumed=runner.run_phase(config)
            receipt=root/'selection-admission.json';before=receipt.read_bytes()
            self.assertEqual(resumed['completed_admission_hash'],file_hash(receipt))
            self.assertEqual(resumed['completed_admission']['resource_gate']['status'],'passed')
            self.assertGreaterEqual(resumed['completed_admission']['accounted_experiment_ns'],resumed['retained_selection_stage_ns'])
            with patch('rilo.runner.generate_case',side_effect=AssertionError('redraw')),patch('rilo.runner.select_local_rules',side_effect=AssertionError('retune')):
                again=runner.run_phase(config)
            self.assertEqual(receipt.read_bytes(),before)
            self.assertEqual(again['completed_admission'],resumed['completed_admission'])


class ResultsFirstFieldOperationsTests(unittest.TestCase):
    def test_profiles_and_hardware_probes_do_not_timeout(self):
        from rilo.environment import _probe
        from rilo.profiling import collect_profiles
        from tests.test_resource_provision import new_config
        from types import SimpleNamespace
        def child(*args,**kwargs):
            self.assertIsNone(kwargs['timeout'])
            request=json.loads(kwargs['input'])
            return SimpleNamespace(stdout=json.dumps(dict(dimension=request['dimension'],pid=123,peak_rss_bytes=1000)))
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve())
            with patch('rilo.profiling.subprocess.run',side_effect=child),patch('rilo.profiling.perf_counter_ns',side_effect=[0,20000*10**9]):
                result=collect_profiles(config)
            self.assertEqual(result['elapsed_ns'],20000*10**9)
            def probe(*args,**kwargs):
                self.assertIsNone(kwargs['timeout']);return SimpleNamespace(stdout='1000')
            with patch('rilo.environment.subprocess.run',side_effect=probe):
                result=_probe(['fixture'],int,execution_policy=config['execution_policy'])
            self.assertEqual(result['value'],1000)

    def test_slow_field_rows_and_completed_admission_use_measured_provision(self):
        from tests.test_resource_provision import ResourceProvisionTests,new_config,discovery
        from rilo import resource_provision
        from rilo.provenance import digest
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root'])
            ResourceProvisionTests().prepare(resource_provision,config,free_bytes=100000000)
            provision=resource_provision.active_resource_provision(config)
            prov=dict(schema_version=1,configuration_hash=digest(config),source_tree_hash=resource_provision.validate_resource_provision(provision,config=config)['source_tree_hash'],generator_hash='1'*64,dependencies_hash='2'*64,environment_hash='3'*64)
            with SuiteStore(root,prov) as store,patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                calibration=runner._calibration(config,store,discovery())
                selection,cache,cost=runner._selection(config,store,discovery())
                with patch('rilo.runner.perf_counter_ns',return_value=30000*10**9):
                    summary=runner._execute_suite(config,config['suite_ids'][0],store,discovery(),(0,0),cache)
                    gate,_,elapsed,within=runner._complete_admission(config,store,calibration,discovery(),cost,None,0,0)
                self.assertEqual(gate['schema_version'],2)
                self.assertTrue(gate['memory_satisfied']);self.assertTrue(gate['storage_satisfied'])
                self.assertEqual(elapsed,30000*10**9);self.assertIsNone(within)
                self.assertFalse(any(m['status_counts'].get('resource_blocked',0) for m in summary['methods'].values()))
                from types import SimpleNamespace
                with patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1)),self.assertRaises(runner.GateError):
                    runner._publish_completed_admission(config,store,'selection',root/'selection.json',gate,elapsed,within,calibration['elapsed_ns'])
                admission=runner._publish_completed_admission(config,store,'selection',root/'selection.json',gate,elapsed,within,calibration['elapsed_ns'])
                self.assertNotIn('runtime_budget_satisfied',admission)
                self.assertEqual(admission['execution_policy'],config['execution_policy'])
                with patch('rilo.runner._whole_peak',return_value=10**30),patch('rilo.runner.perf_counter_ns',return_value=10**30):
                    reused=runner._complete_admission(config,store,calibration,discovery(),cost,None,0,0)
                self.assertEqual(reused[0],gate);self.assertEqual(reused[2],elapsed)
                with patch('rilo.runner._whole_peak',return_value=10**30):
                    blocked=runner._final_resources(config,root,calibration,discovery(),cost)
                self.assertFalse(blocked['memory_satisfied']);self.assertEqual(blocked['status'],'resource_blocked')

    def test_new_admission_reader_rejects_capped_selection_and_journal_tampering(self):
        from tests.test_resource_provision import ResourceProvisionTests,new_config,discovery
        from rilo import resource_provision
        from rilo.provenance import digest,file_hash
        from rilo.artifacts import save_checkpoint,load_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root'])
            ResourceProvisionTests().prepare(resource_provision,config,free_bytes=100000000)
            ref=resource_provision.active_resource_provision(config)
            prov=dict(schema_version=1,configuration_hash=digest(config),source_tree_hash=resource_provision.validate_resource_provision(ref,config=config)['source_tree_hash'],generator_hash='1'*64,dependencies_hash='2'*64,environment_hash='3'*64)
            with SuiteStore(root,prov) as store,patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                calibration=runner._calibration(config,store,discovery());_,cache,cost=runner._selection(config,store,discovery())
                runner._execute_suite(config,config['suite_ids'][0],store,discovery(),case_cache=cache)
                with patch('rilo.runner.perf_counter_ns',return_value=30000*10**9):
                    gate,_,elapsed,within=runner._complete_admission(config,store,calibration,discovery(),cost,None,0,0)
                with self.assertRaisesRegex(IntegrityError,'unknown'):
                    runner._complete_admission(config,store,calibration,discovery(),cost,None,0,0)
                admission=runner._publish_completed_admission(config,store,'selection',root/'selection.json',gate,elapsed,within,calibration['elapsed_ns'])
                for mutation in ('elapsed','resource_outcome','policy_alias','capped_selection'):
                    with self.subTest(mutation=mutation):
                        value=copy.deepcopy(admission)
                        if mutation=='capped_selection':
                            state,arrays=load_checkpoint(root/'selection.json',prov)
                            state['selection']['budget']=dict(max_q=32,max_evaluations=10000,max_wall_seconds=1800.)
                            save_checkpoint(root/'selection.json',state,arrays)
                            value['artifact_hash']=file_hash(root/'selection.json')
                            cost['selection_artifact_hash']=value['artifact_hash']
                            save_checkpoint(root/'selection-cost.json',dict(schema_version=1,provenance=prov,selection_cost=cost),{})
                            value['cost_hash']=file_hash(root/'selection-cost.json')
                        elif mutation=='policy_alias':value['execution_policy']['wall_clock_termination']=0
                        elif mutation=='elapsed':value['accounted_experiment_ns']+=1
                        else:value['resource_gate']['storage_satisfied']=False
                        with self.assertRaises(ValueError):runner._read_completed_admission_results_first(store,'selection',root/'selection.json',value)

    def test_development_operational_wrapper_dispatches_and_cold_reuses_v2(self):
        from tests.test_resource_provision import new_config,ResourceProvisionTests,field_provenance
        from rilo import resource_provision
        from itertools import chain,repeat
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());ResourceProvisionTests().prepare(resource_provision,config,free_bytes=100000000)
            with patch('rilo.runner.build_provenance',side_effect=field_provenance),patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner.perf_counter_ns',side_effect=chain([0],repeat(30000*10**9))):
                result=runner._run_development(config)
            self.assertEqual(result['schema_version'],2);self.assertTrue(result['passed'])
            self.assertEqual(result['accounted_experiment_ns'],30000*10**9)
            self.assertTrue(result['memory_satisfied']);self.assertTrue(result['storage_satisfied'])
            self.assertNotIn('runtime_budget_satisfied',result)
            with patch('rilo.runner.build_provenance',side_effect=field_provenance),patch('rilo.resource_provision._peak_rss',return_value=10**30),patch('rilo.runner.generate_case',side_effect=AssertionError('no redraw')):
                resumed=runner._run_development(config)
            self.assertEqual(resumed['completed_admission'],result['completed_admission'])


    def test_saved_v2_admission_preserves_cold_workspace_shortage_category(self):
        from tests.test_resource_provision import new_config,ResourceProvisionTests,field_provenance
        from rilo import resource_provision,resource_inventory
        from rilo.artifacts import load_checkpoint,save_checkpoint
        from types import SimpleNamespace
        from itertools import chain,repeat
        with tempfile.TemporaryDirectory() as tmp:
            config=new_config(Path(tmp).resolve());root=Path(config['artifact_root'])
            ResourceProvisionTests().prepare(resource_provision,config,free_bytes=100000000)
            with patch('rilo.runner.build_provenance',side_effect=field_provenance),patch('rilo.runner.collect_profiles',side_effect=fake_profiles):
                result=runner._run_development(config)
            path=root/'selection-admission.json';retained=path.read_bytes();expected=result['completed_admission']
            provenance=field_provenance(config)[0]
            with SuiteStore(root,provenance) as store:
                self.assertEqual(runner._completed_admission(store,'selection',root/'selection.json'),expected)
                baseline=resource_inventory._peak_rss()
                shortages={'free':patch('rilo.resource_provision.shutil.disk_usage',return_value=SimpleNamespace(free=1)),
                    'rss':patch('rilo.resource_inventory._peak_rss',side_effect=chain([baseline,baseline],repeat(baseline+256*1024**2)))}
                for name,shortage in shortages.items():
                    with self.subTest(shortage=name),shortage:
                        with self.assertRaises(resource_inventory.InventoryResourceError):
                            runner._completed_admission(store,'selection',root/'selection.json')
                    self.assertEqual(path.read_bytes(),retained)
                    self.assertEqual(runner._completed_admission(store,'selection',root/'selection.json'),expected)
                for corruption in ('hash','shape'):
                    state,arrays=load_checkpoint(path,provenance)
                    if corruption=='hash':state['completed_admission']['artifact_hash']='0'*64
                    else:state['completed_admission']['unknown']=True
                    save_checkpoint(path,state,arrays)
                    with self.subTest(corruption=corruption),self.assertRaises(IntegrityError):
                        runner._completed_admission(store,'selection',root/'selection.json')
                    path.write_bytes(retained)
                self.assertEqual(runner._completed_admission(store,'selection',root/'selection.json'),expected)
                self.assertEqual(path.read_bytes(),retained)
