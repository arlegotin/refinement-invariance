"""Strict prospective settings reject drift before a task can be drawn."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from rilo.trajectory_config import default_config, validate_trajectory_config, load_trajectory_config


def fixture_config(root, stage='development'):
    config = default_config(Path(root), stage, policy='legacy_capped')
    config.update(run_id=11, replication_id=0, suite_ids=[21, 22],
                  execution_scope='fixture', stratum_ids=[0, 3, 16, 31])
    config['population']['name'] = 'trajectory_fixture_v1'
    config['population']['fixture_id'] = 'paired_fixture_v1'
    config['horizon']['gradient_evaluations'] = 8
    config['horizon']['native_gradient_hard_cap'] = 8
    config['rewrites']['milestones'] = [1, 3, 5]
    config['statistics']['pilot']['initial_suites'] = 2
    config['statistics']['pilot']['max_suites'] = 2
    config['statistics']['fixed_n'] = 2
    config['statistics']['pilot']['bootstrap_resamples'] = 20
    config['statistics']['bootstrap'].update(resamples_per_batch=20, min_batches=2,
                                            max_batches=3, max_resamples=60)
    for method in config['method_configs']:
        if 'rate' in method:
            method['rate'] = .01
    if stage != 'development':
        config['selection_binding'] = dict(receipt_path=str(Path(root)/'selection.json'),
                                           receipt_sha256='a'*64, selected_rates_hash='b'*64)
    return config


class TrajectoryConfigTests(unittest.TestCase):
    def test_full_templates_are_prospective_and_stage_bound(self):
        for stage, count in [('development', 18), ('pilot', 2), ('confirmatory', 2), ('frontier', 18)]:
            config = default_config(Path('/tmp/task1-fixture'), stage)
            self.assertEqual(len(config['method_configs']), count)
            self.assertEqual(config['horizon']['gradient_evaluations'], 128)
            self.assertEqual(config['rewrites']['milestones'], [4, 16, 48])
            self.assertEqual(config['stratum_ids'], list(range(32)))
            self.assertEqual(validate_trajectory_config(config, allow_draft=True), config)
            with self.assertRaises(ValueError):
                validate_trajectory_config(config)
            with self.assertRaises(ValueError):
                validate_trajectory_config(config, expected_stage='invalid', allow_draft=True)

    def test_fixture_roundtrip_and_owned_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = fixture_config(tmp)
            actual = validate_trajectory_config(config)
            actual['rewrites']['milestones'][0] = 2
            self.assertEqual(config['rewrites']['milestones'], [1, 3, 5])
            path = Path(tmp)/'config.json'
            path.write_text(json.dumps(config))
            self.assertEqual(load_trajectory_config(path), config)
            path.write_text('{"kind": "trajectory_config_v1", "kind": "other"}')
            with self.assertRaises(ValueError): load_trajectory_config(path)

    def test_invalid_settings_reject_without_drawing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = fixture_config(tmp)
            mutations = [lambda c: c.update(unknown=1), lambda c: c.update(run_id=True),
                         lambda c: c.update(suite_ids=[True]), lambda c: c.update(stratum_ids=[True]),
                         lambda c: c.update(execution_scope='production'),
                         lambda c: c['seed_maps']['stage_map'].update(frontier=6),
                         lambda c: c['numerics']['armijo'].update(max_trials=20),
                         lambda c: c['numerics'].update(extra=1),
                         lambda c: c['method_configs'][0].update(rate=float('nan')),
                         lambda c: c['method_configs'][0].update(rate=None),
                         lambda c: c['statistics']['bootstrap'].update(min_batches=0),
                         lambda c: c['method_configs'].pop(),
                         lambda c: c['initial'].update(masses=[.4, .6]),
                         lambda c: c['population'].update(fixture_id=None)]
            for mutate in mutations:
                config = copy.deepcopy(base); mutate(config)
                with self.subTest(config=config), self.assertRaises(ValueError):
                    validate_trajectory_config(config)

    def test_runtime_production_and_protected_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = default_config(Path(tmp), 'development')
            config.update(run_id=12, replication_id=0)
            for m in config['method_configs']:
                if 'rate' in m: m['rate'] = .1
            self.assertEqual(validate_trajectory_config(config), config)
            config['suite_ids'] = [21, 22]
            with self.assertRaises(ValueError): validate_trajectory_config(config)
            protected = fixture_config(tmp, 'confirmatory')
            validate_trajectory_config(protected)
            protected['selection_binding']['receipt_sha256'] = None
            with self.assertRaises(ValueError): validate_trajectory_config(protected)

    def test_trajectory_provenance_closes_new_generators_and_keeps_legacy_path_set(self):
        from rilo.provenance import build_provenance, file_hash
        with tempfile.TemporaryDirectory() as tmp:
            _, legacy = build_provenance({'kind':'legacy-fixture'})
            _, trajectory = build_provenance(fixture_config(tmp))
        old_paths = {'src/rilo/generators.py','data/manifests/main_population.json',
                     'data/manifests/seed_maps.json'}
        self.assertEqual(set(legacy['generator_manifest']),old_paths)
        self.assertEqual(set(trajectory['generator_manifest']),old_paths | {
            'src/rilo/trajectory_tasks.py','src/rilo/trajectory_config.py',
            'data/manifests/trajectory_population.json','data/manifests/trajectory_seed_maps.json'})
        for name, digest in trajectory['generator_manifest'].items():
            self.assertEqual(digest,file_hash(name))

    def test_profiling_is_explicit_reserved_and_not_a_canonical_study_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            config=default_config(Path(tmp),'development')
            config.update(run_id=12,replication_id=0)
            for m in config['method_configs']:
                if 'rate' in m: m['rate']=.1
            self.assertEqual(config['resources']['profiling'],
                             {'enabled':False,'stage':'development','suite_ids':[10000000]})
            profile=copy.deepcopy(config)
            profile['resources']['profiling']['enabled']=True
            profile['suite_ids']=[10000000]
            self.assertEqual(validate_trajectory_config(profile),profile)
            wrong=copy.deepcopy(profile); wrong['resources']['profiling']['enabled']=False
            with self.assertRaises(ValueError): validate_trajectory_config(wrong)
            wrong=copy.deepcopy(profile); wrong['suite_ids']=[6000000,6000001]
            with self.assertRaises(ValueError): validate_trajectory_config(wrong)
            wrong=fixture_config(tmp); wrong['resources']['profiling']['enabled']=True
            with self.assertRaises(ValueError): validate_trajectory_config(wrong)
            wrong=default_config(Path(tmp),'pilot')
            wrong['resources']['profiling']['enabled']=True
            with self.assertRaises(ValueError): validate_trajectory_config(wrong,allow_draft=True)
            wrong=copy.deepcopy(profile); wrong['resources']['profiling']['enabled']=1
            with self.assertRaises(ValueError): validate_trajectory_config(wrong)


class LegacyConstructorCompatibilityTests(unittest.TestCase):
    def test_literal_historical_defaults_keep_their_exact_configuration_hashes(self):
        from rilo.provenance import digest
        expected={
            'development':'d354c150098086328afaaf5560d073890a664838ad6520f8e52db82e4d9bd35d',
            'pilot':'62145aeefbe69491620980ce0d35404d1d88ac423f7862bfc0eb0d9db1040a36',
            'confirmatory':'5809245971bbbbefbbe5818e454bec08212632be856adb9733802009fadda880',
            'frontier':'d8f519107853b77a61b7c8f86904d6f314977447505aa7d5933bb941cb663943'}
        for stage,want in expected.items():
            config=default_config(Path('/tmp/legacy-roundtrip'),stage,policy='legacy_capped')
            self.assertEqual(digest(config),want)
            self.assertEqual(validate_trajectory_config(config,allow_draft=True),config)

    def test_new_prospective_templates_load_as_drafts_without_allocation(self):
        from unittest.mock import patch
        root=Path(__file__).resolve().parents[1]
        with patch('rilo.provenance.discover',side_effect=AssertionError('discovery')), \
             patch('rilo.generators.child_rng',side_effect=AssertionError('RNG')):
            paths=sorted((root/'configs/trajectories/results-first').glob('*.json'))
            self.assertEqual({p.stem for p in paths},{'development','pilot','confirmatory','frontier','calibration'})
            for path in paths:
                config=load_trajectory_config(path,allow_draft=True)
                self.assertEqual(config['schema_version'],2)
                self.assertIsNone(config['run_id']);self.assertIsNone(config['replication_id'])
