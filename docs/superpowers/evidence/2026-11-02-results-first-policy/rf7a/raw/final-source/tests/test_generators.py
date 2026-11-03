"""Frozen population contract: catch seed drift, filtering, and cross-method RNG coupling."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.generators import Case, child_rng, generate_case, main_strata, population_manifest


class GeneratorTests(unittest.TestCase):
    def test_seed_words_population_size_and_mass_slots(self):
        _, words = child_rng('confirmatory', run_id=0, replication_id=0, phase='confirmatory')
        self.assertEqual(words, [20261031, 3, 0, 0, 3, 0, 0, 0, 0, 0, 0])
        _, words = child_rng('timing_order', run_id=2, replication_id=3, phase='development',
                             suite_id=4, stratum_id=5, data_repetition_id=6,
                             repetition_id=7, mass_id=8, stream_id=9)
        self.assertEqual(words, [20261031, 5, 2, 3, 1, 4, 5, 6, 7, 9, 9])
        strata = main_strata()
        self.assertEqual(len(strata), 270)
        self.assertEqual([s['stratum_id'] for s in strata], list(range(270)))
        self.assertEqual([(strata[i]['n'], strata[i]['regime'],
                           strata[i]['prescribed_condition_pair'], strata[i]['gradient_family'])
                          for i in (0, 4, 5, 45, 90, 269)],
                         [(2, 'independent_factors', [1., 1.], 'dense'),
                          (2, 'independent_factors', [1., 1.], 'nilpotent_rank_one'),
                          (2, 'independent_factors', [1., 2.], 'dense'),
                          (2, 'independent_product_split', [1., 1.], 'dense'),
                          (8, 'independent_factors', [1., 1.], 'dense'),
                          (32, 'independent_product_split', [10., 10.], 'nilpotent_rank_one')])
        self.assertAlmostEqual(sum(s['weight'] for s in strata), 1.)
        strata[0]['prescribed_condition_pair'][0] = 99
        self.assertEqual(main_strata()[0]['prescribed_condition_pair'], [1., 1.])

    def test_seed_validation_alias_and_namespace_independence(self):
        params = dict(run_id=0, replication_id=0, phase='development')
        for name in ('run_id', 'replication_id', 'suite_id', 'stratum_id',
                     'data_repetition_id', 'repetition_id', 'mass_id', 'stream_id'):
            for invalid in (True, -1, 2**32, 1.5, np.int64(1)):
                with self.subTest(name=name, invalid=invalid), self.assertRaises(ValueError):
                    child_rng('development', **(params | {name: invalid}))
        with self.assertRaises(ValueError):
            child_rng('development', **(params | {'mass_id': 2**32-1}))
        a, wa = child_rng('stress', run_id=0, replication_id=0, phase='stress')
        b, wb = child_rng('robustness', run_id=0, replication_id=0, phase='robustness')
        self.assertEqual(wa, wb)
        assert_array_equal(a.normal(size=10), b.normal(size=10))
        draws = [child_rng(ns, **params)[0].normal() for ns in
                 ('development', 'pilot', 'confirmatory', 'robustness', 'timing_order', 'trajectories', 'bootstrap')]
        self.assertEqual(len(set(draws)), 7)
        for bad in ('unknown', '', None):
            with self.assertRaises(ValueError):
                child_rng(bad, **params)

    def test_case_families_conditions_retention_and_810_combinations(self):
        cases = [generate_case(s, run_id=0, replication_id=0, phase='development', suite_id=0)
                 for s in main_strata()]
        keys = {(c.case_id, mass) for c in cases for mass in range(3)}
        self.assertEqual(len(keys), 810)
        self.assertTrue(any(c.realized_conditions['C'] > 10 for c in cases
                            if c.regime == 'independent_product_split'))
        signs = set()
        for case in cases:
            assert_allclose(np.linalg.norm(case.G), 1., atol=3e-15, rtol=0)
            self.assertEqual(case.seed_material[9], 0)
            signs.add(int(np.linalg.slogdet(case.B)[0]))
            names = ('B', 'C') if case.regime == 'independent_factors' else ('W', 'B')
            for name, kappa in zip(names, case.prescribed_condition_pair):
                self.assertAlmostEqual(case.realized_conditions[name], kappa, places=11)
                singular = case.singular_values[name]
                self.assertTrue(.5-1e-14 <= np.sqrt(singular[0]*singular[-1]) <= 2.+1e-14)
            if case.gradient_family == 'nilpotent_rank_one':
                self.assertEqual(np.linalg.matrix_rank(case.G), 1)
                assert_allclose(case.G @ case.G, 0., atol=1e-15)
            elif case.gradient_family == 'symmetric':
                assert_array_equal(case.G, case.G.T)
            elif case.gradient_family == 'skew':
                assert_array_equal(case.G, -case.G.T)
            elif case.gradient_family == 'trace':
                assert_allclose(case.G, np.eye(case.n)/np.sqrt(case.n), atol=1e-15)
        self.assertEqual(signs, {-1, 1})

    def test_base_case_unchanged_by_method_and_timing_order_and_json(self):
        stratum = main_strata()[17]
        params = dict(run_id=7, replication_id=2, phase='development', suite_id=3, data_repetition_id=4)
        first = generate_case(stratum, **params)
        for method in ('right', 'gd', 'left'):
            for mass in (2, 0, 1):
                child_rng('timing_order', **params, stratum_id=17, mass_id=mass,
                          repetition_id=19)[0].permutation(3)
            case = generate_case(stratum, **params)
            for a, b in zip((case.B, case.C, case.G), (first.B, first.C, first.G)):
                assert_array_equal(a, b)
                self.assertFalse(a.flags.writeable)
        payload = first.to_json()
        restored = Case.from_json(json.loads(json.dumps(payload, allow_nan=False)))
        assert_array_equal(restored.B, first.B)
        self.assertEqual(restored.to_json(), payload)
        with self.assertRaises(ValueError):
            Case.from_json(payload | {'unknown': 1})
        changed = generate_case(stratum, **(params | {'suite_id': 4}))
        self.assertFalse(np.array_equal(first.B, changed.B))
        with self.assertRaises(ValueError):
            generate_case(stratum | {'n': 1}, **params)

    def test_hash_seed_independence(self):
        code = """import hashlib,json
from rilo.generators import generate_case,main_strata
c=generate_case(main_strata()[71],run_id=0,replication_id=0,phase='development',suite_id=4)
print(hashlib.sha256(json.dumps(c.to_json(),sort_keys=True,allow_nan=False).encode()).hexdigest())"""
        outputs = [subprocess.check_output([sys.executable, '-c', code],
                   env=os.environ | {'PYTHONHASHSEED': seed}, text=True) for seed in ('1', '99')]
        self.assertEqual(*outputs)

    def test_zero_gradient_redraw_is_counted(self):
        from unittest.mock import patch
        rng, words = child_rng('development', run_id=0, replication_id=0, phase='development')

        class ZeroGradientOnce:
            calls = 0

            def normal(self, *, size):
                self.calls += 1
                # Four orientation matrices precede the first dense gradient.
                return np.zeros(size) if self.calls == 5 else rng.normal(size=size)

            def uniform(self, *args):
                return rng.uniform(*args)

            def permutation(self, value):
                return rng.permutation(value)

        with patch('rilo.generators.child_rng', return_value=(ZeroGradientOnce(), words)):
            case = generate_case(main_strata()[0], run_id=0, replication_id=0,
                                 phase='development', suite_id=0)
        self.assertEqual(case.gradient_zero_norm_redraws, 1)
        self.assertAlmostEqual(np.linalg.norm(case.G), 1.)

    def test_qr_log_singular_value_draw_construction(self):
        # Independent literal-word reference catches orientation sign changes,
        # log-grid substitutions, skipped permutations, or extra kappa=1 draws.
        for sid, n, kappas in ((0, 2, (1., 1.)), (115, 8, (2., 10.))):
            rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(
                [20261031, 1, 0, 0, 1, 0, sid, 0, 0, 0, 0])))
            expected = []
            for kappa in kappas:
                orientations = []
                for _ in range(2):
                    q, r = np.linalg.qr(rng.normal(size=(n, n)))
                    orientations.append(q*np.where(np.diag(r) < 0, -1., 1.))
                if kappa == 1:
                    logs = np.zeros(n)
                else:
                    limit = np.log(kappa)/2
                    logs = rng.permutation(np.r_[[-limit, limit], rng.uniform(-limit, limit, n-2)])
                scale = np.exp(rng.uniform(np.log(.5), np.log(2.)))
                expected.append((orientations[0]*(scale*np.exp(logs))) @ orientations[1].T)
            case = generate_case(main_strata()[sid], run_id=0, replication_id=0,
                                 phase='development', suite_id=0)
            assert_allclose(case.B, expected[0], atol=2e-15, rtol=2e-15)
            assert_allclose(case.C, expected[1], atol=2e-15, rtol=2e-15)

    def test_case_codec_rejects_corrupt_metadata_and_seed(self):
        case = generate_case(main_strata()[0], run_id=0, replication_id=0,
                             phase='development', suite_id=0)
        payload = case.to_json()
        for change in ({'realized_conditions': {'B': -1., 'C': 1., 'W': 1.}},
                       {'singular_values': {'B': [1.], 'C': [1., 1.], 'W': [1., 1.]}},
                       {'seed_material': [20261031, 5, 0, 0, 1, 0, 0, 0, 0, 0, 0]},
                       {'gradient_family': 'skew'}, {'stratum_id': 270}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                Case.from_json(payload | change)

    def test_development_suite_has_810_rows_for_every_fixed_comparator(self):
        from rilo.metrics import aggregate_suite, measure
        from rilo.rules import MethodConfig, direction
        rows = []
        methods = [MethodConfig(f'{family}-{normalized}', family, None, normalized)
                   for family in ('gd', 'left', 'right', 'symmetric')
                   for normalized in (False, True)]
        for stratum in main_strata():
            case = generate_case(stratum, run_id=0, replication_id=0, phase='development', suite_id=0)
            initial = tuple(a.tobytes() for a in (case.B, case.C, case.G))
            for config in reversed(methods):
                p = direction(case.B @ case.C, case.G, config)
                left = direction(case.B, case.G @ case.C.T, config) @ case.C
                right = case.B @ direction(case.C, case.B.T @ case.G, config)
                for mass_id, mass in enumerate((.1, .5, .9)):
                    measurement = measure(case.G, p, mass*left+(1-mass)*right)
                    rows.append(dict(measurement.to_json(), run_id=0, replication_id=0,
                                     phase='development', suite_id=0, case_id=case.case_id,
                                     method_id=config.method_id, mass_id=mass_id,
                                     stratum_id=case.stratum_id, data_repetition_id=0))
            self.assertEqual(initial, tuple(a.tobytes() for a in (case.B, case.C, case.G)))
        expected = {(0, 0, 'development', 0, f's{s:03d}-d0', m.method_id, mass)
                    for s in range(270) for m in methods for mass in range(3)}
        result = aggregate_suite(rows, expected_keys=expected)
        self.assertEqual(result['planned_rows'], 6480)
        self.assertEqual(result['n_observations'], 1)
        for summary in result['methods'].values():
            self.assertEqual(summary['planned_rows'], 810)
            self.assertEqual(summary['planned_cases'], 270)
            self.assertAlmostEqual(summary['valid_weight'], 1.)
            self.assertEqual(summary['failure_rows'], 0)
        json.dumps(result, allow_nan=False)

    def test_maps_and_templates_match_population(self):
        manifest = population_manifest()
        self.assertEqual(manifest['strata'], list(main_strata()))
        self.assertEqual(manifest['mass_map'], {'0': .1, '1': .5, '2': .9})
        self.assertEqual(manifest['independent_unit'], 'suite_id')
        self.assertEqual(manifest, json.loads(Path('data/manifests/main_population.json').read_text()))
        for phase in ('development', 'stress'):
            config = json.loads(Path(f'configs/{phase}.json').read_text())
            self.assertEqual(config['schema_version'], 1)
            self.assertEqual(config['phase'], phase)
            self.assertEqual(config['population']['independent_unit'], 'suite_id')
            self.assertEqual(config['population']['name'], 'main_v1' if phase == 'development' else 'stress_v1')
