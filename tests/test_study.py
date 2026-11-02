"""Prospective study settings and matched-case frontier without retuning."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from rilo import study
from rilo.artifacts import SuiteStore
from rilo.provenance import file_hash
from tests.test_confirmation import two_suite_protocol
from tests.test_runner import fake_profiles

class StudyTests(unittest.TestCase):
    def test_frontier_retains_matched_controls_and_reuses_without_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);protocol=two_suite_protocol(root)
            config=study.frontier_config(protocol['config'],protocol['selection'],root/'frontier',suite_ids=[5000000,5000001])
            with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._selection',side_effect=AssertionError('frontier retunes')):
                result=study.run_frontier(config,protocol['selection'])
            self.assertTrue(result['admission']['runtime_budget_satisfied'])
            self.assertEqual(result['completed_suites'],2)
            self.assertEqual(len(config['method_configs']),12)
            self.assertEqual(result['selection_binding'],protocol['selection'])
            before=file_hash(root/'frontier/frontier.json')
            with patch('rilo.runner.generate_case',side_effect=AssertionError('frontier redraws')):
                resumed=study.run_frontier(config,protocol['selection'])
            self.assertEqual(resumed,result);self.assertEqual(before,file_hash(root/'frontier/frontier.json'))

    def test_prospective_settings_keep_high_disjoint_suite_ranges_and_sd_units(self):
        settings=study.prospective_settings()
        self.assertEqual(settings['suite_starts']['development'],1000000)
        self.assertEqual(settings['suite_starts']['pilot'],2000000)
        self.assertGreaterEqual(settings['pilot']['initial_suites'],14)
        self.assertEqual(settings['sd_precision_units'],'95% bootstrap SD interval relative half-width; not relative standard error')
        self.assertGreater(settings['pilot']['relative_half_width'],.2)
        self.assertTrue(settings['frontier']['prospective']);self.assertFalse(settings['frontier']['pooled_with_confirmation'])


    def test_legacy_prospective_settings_keep_original_caps_explicitly(self):
        settings=study.prospective_settings(policy='legacy_capped')
        self.assertEqual(settings['schema_version'],1)
        self.assertEqual(settings['tuning'],dict(tau_tune=1e-6,max_q=32,max_evaluations=10000,max_wall_seconds=1800.))
        self.assertEqual(settings['bootstrap_budget']['batch_resamples'],1000)
        self.assertEqual(settings['bootstrap_budget']['max_batches'],40)
        self.assertNotIn('execution_policy',settings)


    def test_new_field_templates_load_only_as_unallocated_drafts(self):
        from rilo.configuration import load_config
        root=Path(__file__).resolve().parents[1]/'configs/results-first'
        for name in ('development','confirmatory'):
            path=root/f'{name}.json'
            with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')):
                config=load_config(path,allow_draft=True)
                self.assertEqual(config['schema_version'],2)
                self.assertIsNone(config['run_id']);self.assertIsNone(config['replication_id'])
                with self.assertRaises(ValueError):load_config(path)
