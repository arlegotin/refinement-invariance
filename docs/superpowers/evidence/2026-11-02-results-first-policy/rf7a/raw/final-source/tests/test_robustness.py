"""Independent residual algebra, prescribed stresses and rewrite chains."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

from rilo import runner
from rilo.rules import MethodConfig, direction, refinement_residual
from tests.test_runner import tiny_config


def stress_config(root):
    config=tiny_config(root);config.pop('selection');config.update(phase='stress',suite_ids=[20])
    config['method_configs']=[MethodConfig('blend_'+str(normalized),'mixed',(.2,.7,.1),normalized).to_json() for normalized in (False,True)]
    config['stress']=dict(condition_cap=2.,composition_length=5,chain_length=3,scales=[.2,3.],masses=[.0001,.2,.8,.9999],near_nilpotent_epsilons=[0.,1e-8],prescribed_conditions=[100.,1000.])
    return config


class RobustnessTests(unittest.TestCase):
    def test_stress_adapter_label_preserves_main_maps_and_phase_boundaries(self):
        import copy
        import json
        from rilo.configuration import validate_config
        with tempfile.TemporaryDirectory() as tmp:
            fixture=stress_config(Path(tmp));config=json.loads(Path('configs/stress.json').read_text())
            config.update(run_id=fixture['run_id'],replication_id=fixture['replication_id'],suite_ids=[20],
                registry_path=fixture['registry_path'],artifact_root=fixture['artifact_root'],method_configs=fixture['method_configs'])
            config['population']['name']='stress_v1'
            self.assertEqual(validate_config(config)['population']['name'],'stress_v1')
            bad=copy.deepcopy(config);bad['population']['condition_map']['0']=100.
            with self.assertRaises(ValueError):validate_config(bad)
            bad=copy.deepcopy(config);bad.update(phase='confirmatory');bad.pop('stress')
            with self.assertRaises(ValueError):validate_config(bad)

    def test_oracle_matches_actual_raw_and_normalized_blends(self):
        from rilo.robustness import independent_residual
        B=np.array([[2.,.3],[.1,.8]]);C=np.array([[.7,.4],[-.2,1.3]]);G=np.array([[.5,-.2],[1.,.3]])
        for normalized in (False,True):
            method=MethodConfig('selected','mixed',(.2,.7,.1),normalized)
            expected=refinement_residual(lambda A,H:direction(A,H,method),B,C,G,.2)
            with patch('rilo.rules.direction',side_effect=AssertionError('not independent')),patch('rilo.rules.refinement_residual',side_effect=AssertionError('not independent')):
                actual=independent_residual(B,C,G,.2,method)
            np.testing.assert_allclose(actual,expected,rtol=1e-12,atol=1e-13)

    def test_prescribed_stress_coverage_and_adverse_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp));result=runner.run_robustness(config)
            self.assertTrue(result['passed'],result.get('failures'));self.assertFalse(result['protected_data_consumed'])
            self.assertEqual(set(result['checks']),{'transpose','orthogonal_rotations','independent_scales','unequal_endpoint_masses','near_nilpotents','reciprocal_factors','condition_cap_composition','split_merge_chains','adverse_symmetric'})
            self.assertTrue(result['checks']['adverse_symmetric']['nonzero_defect'])
            self.assertGreater(result['checks']['condition_cap_composition']['derived_condition'],config['stress']['condition_cap'])
            self.assertTrue(result['rows']);self.assertTrue(all('prescribed_conditions' in r and 'derived_conditions' in r for r in result['rows']))
            self.assertEqual({r['method_id'] for r in result['rows']},{m['method_id'] for m in config['method_configs']}|{'symmetric_oracle'})
            self.assertTrue(all(r['seed_material'][1]==4 for r in result['rows']))
            scale_rows=[r for r in result['rows'] if 'scale_B' in r['prescribed_conditions']]
            self.assertEqual({r['prescribed_conditions'].get('scale_G') for r in scale_rows},set(config['stress']['scales']))
            chains=[r for r in result['rows'] if r['stress_name']=='split_merge_chains']
            for row in chains:
                self.assertEqual(max(e['depth_after'] for e in row['rewrite_events']),config['stress']['chain_length']+1)
                self.assertTrue(all('velocity_measurement' in e and 'derived_factor_conditions' in e for e in row['rewrite_events']))
            with patch('rilo.robustness.child_rng',side_effect=AssertionError('redraw')):resumed=runner.run_robustness(config)
            self.assertEqual(resumed['rows'],result['rows'])

    def test_condition_cap_one_cannot_claim_full_gl_and_invalid_config_draws_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp));config['stress']['condition_cap']=1.
            with patch('rilo.robustness.child_rng',side_effect=AssertionError('draw')),self.assertRaises(ValueError):runner.run_robustness(config)

    def test_oracle_mismatch_is_recorded_and_blocks_replication_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp))
            with patch('rilo.robustness.independent_residual',return_value=np.zeros((2,2))):result=runner.run_robustness(config)
            self.assertFalse(result['passed']);self.assertGreater(len(result['failures']),0)

    def test_transpose_swaps_blend_weights_and_rotations_are_covariant(self):
        from rilo.robustness import independent_residual
        B=np.array([[2.,.3],[.1,.8]]);C=np.array([[.7,.4],[-.2,1.3]]);G=np.array([[.5,-.2],[1.,.3]])
        U=np.array([[0.,1.],[-1.,0.]]);V=np.array([[.6,.8],[-.8,.6]])
        for normalized in (False,True):
            method=MethodConfig('blend','mixed',(.2,.7,.1),normalized);dual=MethodConfig('dual','mixed',(.2,.1,.7),normalized)
            expected=independent_residual(B,C,G,.2,method)
            np.testing.assert_allclose(independent_residual(C.T,B.T,G.T,.8,dual),expected.T,rtol=1e-12,atol=1e-13)
            np.testing.assert_allclose(independent_residual(U@B@V.T,V@C@U.T,U@G@U.T,.2,method),U@expected@U.T,rtol=1e-12,atol=1e-13)

    def test_condition_failures_keep_every_planned_stress_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp))
            with patch('rilo.robustness.np.linalg.cond',side_effect=ValueError('condition solve failed')):result=runner.run_robustness(config)
            self.assertFalse(result['passed']);self.assertEqual(len(result['rows']),len(result['failures']))
            self.assertEqual(len(result['rows']),69)

    def test_generation_solve_failure_keeps_planned_stress_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp))
            with patch('rilo.robustness._orientation',side_effect=np.linalg.LinAlgError('QR failed')):result=runner.run_robustness(config)
            self.assertFalse(result['passed']);self.assertEqual(len(result['rows']),69)
            self.assertEqual(len(result['failures']),69)

    def test_stress_runtime_does_not_double_count_current_processing(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp));config['resources']['runtime_budget_seconds']=30.
            with patch('rilo.robustness.perf_counter_ns',side_effect=[0,20_000_000_000,21_000_000_000]):result=runner.run_robustness(config)
            self.assertTrue(result['passed'])

    def test_stress_operational_wrapper_dispatches_and_cold_reuses_v2(self):
        from rilo import robustness,resource_provision
        from rilo.execution_policy import results_first_policy,field_resources
        from tests.test_resource_provision import ResourceProvisionTests,field_provenance
        from itertools import chain,repeat
        with tempfile.TemporaryDirectory() as tmp:
            config=stress_config(Path(tmp).resolve());config.update(schema_version=2,execution_policy=results_first_policy(),resources=field_resources())
            ResourceProvisionTests().prepare(resource_provision,config,free_bytes=100000000)
            with patch('rilo.robustness.build_provenance',side_effect=field_provenance),patch('rilo.robustness.perf_counter_ns',side_effect=chain([0],repeat(30000*10**9))),patch('rilo.runner.perf_counter_ns',return_value=30000*10**9):
                result=robustness._run_robustness(config)
            self.assertEqual(result['schema_version'],2)
            self.assertNotIn('runtime_budget_satisfied',result['completed_admission'])
            self.assertEqual(result['resource_gate']['status'],'passed')
            with patch('rilo.robustness.build_provenance',side_effect=field_provenance),patch('rilo.resource_provision._peak_rss',return_value=10**30),patch('rilo.robustness._rows',side_effect=AssertionError('no redraw')):
                resumed=robustness._run_robustness(config)
            self.assertEqual(resumed,result)
