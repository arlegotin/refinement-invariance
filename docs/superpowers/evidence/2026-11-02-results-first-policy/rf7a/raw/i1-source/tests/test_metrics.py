"""Independent hand-computed metrics and planned-denominator failure contracts."""
import json
import math
import unittest
import numpy as np
from rilo.metrics import Measurement, aggregate_suite, measure


class MetricTests(unittest.TestCase):
    def test_seed_words_population_size_and_stalls(self):
        G = np.array([[0., 1.], [0., 0.]])
        Z = np.zeros((2, 2))
        self.assertIsNone(measure(G, Z, Z).residual_relative)
        self.assertEqual(measure(G, Z, Z).status, 'stall')
        self.assertEqual(measure(G, G, Z).residual_relative, 2.)
        self.assertEqual(measure(G, G, G).residual_relative, 0.)
        self.assertEqual(measure(G, Z, G).residual_relative, 2.)

    def test_direction_diagnostics_and_angle(self):
        G = np.array([[1., 0.], [0., 0.]])
        split = np.array([[0., 2.], [0., 0.]])
        m = measure(G, 3*G, split)
        self.assertAlmostEqual(m.residual_absolute, math.sqrt(13))
        self.assertAlmostEqual(m.residual_gradient_scaled, math.sqrt(13))
        self.assertAlmostEqual(m.residual_relative, 2*math.sqrt(13)/5)
        self.assertEqual((m.parent_norm, m.split_norm), (3., 2.))
        self.assertEqual((m.parent_pairing, m.split_pairing), (3., 0.))
        self.assertEqual((m.parent_cosine, m.split_cosine), (1., 0.))
        self.assertEqual((m.parent_gain, m.split_gain), (3., 0.))
        self.assertEqual((m.parent_speed, m.split_speed), (3., 2.))
        self.assertAlmostEqual(m.angle, math.pi/2)
        self.assertEqual(m.dissipation_difference, 3.)
        self.assertEqual(m.status, 'ok')
        self.assertEqual(Measurement.from_json(m.to_json()), m)
        with self.assertRaises(ValueError):
            Measurement.from_json(m.to_json() | {'bogus': 0})

    def test_zero_ascent_nonfinite_and_cancellation(self):
        G = np.eye(2)
        zero = measure(0*G, G, G)
        self.assertEqual(zero.status, 'zero_gradient')
        self.assertIsNone(zero.parent_cosine)
        self.assertIsNone(zero.parent_gain)
        self.assertIsNone(zero.parent_speed)
        self.assertEqual(measure(G, G, -G).status, 'ascent')
        cancel = measure(G, G, -G+1e-14*G)
        self.assertAlmostEqual(cancel.residual_relative, 2.)
        for bad in (np.nan, np.inf, -np.inf):
            result = measure(G, G, np.full_like(G, bad))
            self.assertEqual(result.status, 'numerical_unresolved')
            self.assertEqual(result.failure_code, 'NUMERICAL_UNRESOLVED')
            self.assertIsNotNone(result.failure_reason)
            self.assertIsNone(result.residual_relative)
            self.assertEqual(result.parent_norm, math.sqrt(2))
            json.dumps(result.to_json(), allow_nan=False)
        tiny = measure(G, 1e-300*G, 2e-300*G)
        self.assertAlmostEqual(tiny.residual_relative, 2/3)
        for args in ((G, np.ones((3, 3)), G), (G.astype(complex), G, G)):
            with self.assertRaises(ValueError):
                measure(*args)

    @staticmethod
    def row(stratum, case, mass, value, status='ok', method='gd', suite=0):
        return dict(schema_version=1, run_id=0, replication_id=0, phase='development',
                    suite_id=suite, stratum_id=stratum, data_repetition_id=case,
                    case_id=f's{stratum}-d{case}', method_id=method, mass_id=mass,
                    gradient_norm=1., residual_relative=value, parent_pairing=1.,
                    split_pairing=1., status=status, failure_code=None, failure_reason=None)

    @staticmethod
    def keys(rows):
        return {tuple(r[k] for k in ('run_id', 'replication_id', 'phase', 'suite_id',
                                     'case_id', 'method_id', 'mass_id')) for r in rows}

    def test_case_mass_then_equal_stratum_mean_is_one_observation(self):
        rows = [self.row(0, 0, m, float(m)) for m in range(3)]
        rows += [self.row(1, c, m, 0.) for c in (0, 1) for m in range(3)]
        result = aggregate_suite(rows, expected_keys=self.keys(rows))
        self.assertEqual(result['independent_unit'], 'suite_id')
        self.assertEqual(result['n_observations'], 1)
        method = result['methods']['gd']
        self.assertEqual(method['residual_relative_mean'], .5)
        self.assertEqual(method['planned_rows'], 9)
        self.assertEqual(method['planned_cases'], 3)
        self.assertEqual(method['strata_count'], 2)
        self.assertEqual(method['diagnostics']['parent_pairing']['mean'], 1.)
        json.dumps(result, allow_nan=False)

    def test_failures_retained_without_success_subset_primary(self):
        rows = [self.row(0, 0, m, .2) for m in range(3)]
        rows[1].update(status='stall', residual_relative=None)
        for failure_status, failure_code in (('stall', None), ('numerical_unresolved', 'NUMERICAL_UNRESOLVED'),
                                              ('ascent', None), ('resource_blocked', 'RESOURCE_BLOCKED')):
            rows[1].update(status=failure_status, failure_code=failure_code)
            result = aggregate_suite(rows, expected_keys=self.keys(rows))['methods']['gd']
            self.assertIsNone(result['residual_relative_mean'])
            self.assertFalse(result['unqualified_comparison_eligible'])
            self.assertEqual(result['planned_rows'], 3)
            self.assertEqual(result['failure_rows'], 1)
            self.assertAlmostEqual(result['failure_rate'], 1/3)
            self.assertAlmostEqual(result['conditional_residual_relative_mean'], .2)
            self.assertAlmostEqual(result['valid_weight'], 2/3)
        zero = [self.row(0, 0, 0, 0., 'zero_gradient')]
        zero[0]['gradient_norm'] = 0.
        result = aggregate_suite(zero, expected_keys=self.keys(zero))['methods']['gd']
        self.assertIsNone(result['residual_relative_mean'])
        self.assertEqual(result['positive_gradient_rows'], 0)

    def test_jointly_valid_conditional_subset_is_shared_across_methods(self):
        rows = [self.row(0, 0, m, v, method=method)
                for method in ('gd', 'left') for m, v in enumerate((0., 1., 2.))]
        rows[4].update(status='stall', residual_relative=None)
        result = aggregate_suite(rows, expected_keys=self.keys(rows))
        self.assertFalse(result['unqualified_comparison_eligible'])
        self.assertEqual(result['jointly_valid_rows_per_method'], 2)
        for method in ('gd', 'left'):
            summary = result['methods'][method]
            self.assertEqual(summary['conditional_residual_relative_mean'], 1.)
            self.assertAlmostEqual(summary['valid_weight'], 2/3)

    def test_duplicate_case_metadata_and_codec_semantics_rejected(self):
        rows = [self.row(0, 0, 0, .1), self.row(0, 0, 1, .2)]
        rows[1]['case_id'] = 'different-id-same-data'
        with self.assertRaises(ValueError):
            aggregate_suite(rows, expected_keys=self.keys(rows))
        payload = measure(np.eye(2), np.eye(2), np.eye(2)).to_json()
        for change in ({'parent_norm': -1.}, {'status': 'ok', 'residual_relative': None},
                       {'status': 'numerical_unresolved', 'failure_code': None},
                       {'angle': 4.}, {'parent_cosine': 1.1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                Measurement.from_json(payload | change)

    def test_relative_residual_survives_overflowing_norm_sum(self):
        G = np.diag([1., 0.])
        result = measure(G, 1e308*G, 1.1e308*G)
        self.assertEqual(result.status, 'ok')
        self.assertAlmostEqual(result.residual_relative, 2/21, places=14)
        json.dumps(result.to_json(), allow_nan=False)

    def test_gains_survive_overflowing_squared_gradient_norm(self):
        G = np.diag([1e200, 0.])
        parent = np.diag([1e-100, 0.])
        result = measure(G, parent, 2*parent)
        self.assertEqual(result.status, 'ok')
        self.assertAlmostEqual(result.parent_gain/1e-300, 1., places=14)
        self.assertAlmostEqual(result.split_gain/1e-300, 2., places=14)
        json.dumps(result.to_json(), allow_nan=False)

    def test_gains_survive_underflowing_squared_gradient_norm(self):
        G = np.diag([1e-200, 0.])
        parent = np.diag([1e100, 0.])
        result = measure(G, parent, 2*parent)
        self.assertEqual(result.status, 'ok')
        self.assertAlmostEqual(result.parent_gain/1e300, 1., places=14)
        self.assertAlmostEqual(result.split_gain/1e300, 2., places=14)
        json.dumps(result.to_json(), allow_nan=False)

    def test_unrepresentable_quotients_are_explicit_failures(self):
        for gscale, pscale in ((1e200, 1e-200), (1e-200, 1e200)):
            with self.subTest(gscale=gscale, pscale=pscale):
                result = measure(np.diag([gscale, 0.]), np.diag([pscale, 0.]),
                                 np.diag([2*pscale, 0.]))
                self.assertEqual(result.status, 'numerical_unresolved')
                self.assertEqual(result.failure_code, 'NUMERICAL_UNRESOLVED')
                self.assertIsNone(result.parent_gain)
                self.assertIsNone(result.parent_speed)
                self.assertIsNone(result.residual_gradient_scaled)
                self.assertAlmostEqual(result.residual_relative, 2/3)
                json.dumps(result.to_json(), allow_nan=False)

    def test_underflowed_pairing_is_unresolved_not_zero_descent(self):
        G = np.diag([1., 1e-300])
        P = np.diag([0., 1e-300])
        result = measure(G, P, 2*P)
        self.assertEqual(result.status, 'numerical_unresolved')
        self.assertEqual(result.failure_code, 'NUMERICAL_UNRESOLVED')
        self.assertIsNone(result.parent_pairing)
        self.assertAlmostEqual(result.residual_relative, 2/3)
        json.dumps(result.to_json(), allow_nan=False)

    def test_unrepresentable_norm_does_not_produce_a_spurious_angle(self):
        huge = np.full((2, 2), 1e308)
        m = measure(np.eye(2), huge, huge)
        self.assertEqual(m.status, 'numerical_unresolved')
        self.assertIsNone(m.parent_norm)
        self.assertIsNone(m.angle)
        json.dumps(m.to_json(), allow_nan=False)

    def test_extreme_finite_metrics_never_emit_nonfinite_json_or_false_stall(self):
        for scale in (1e-300, 1e300):
            G = scale*np.eye(2)
            with np.errstate(all='raise'):
                m = measure(G, G, 2*G)
            self.assertNotIn(m.status, ('stall', 'partial_stall'))
            if m.status == 'ok':
                self.assertAlmostEqual(m.residual_relative, 2/3)
            else:
                self.assertEqual(m.status, 'numerical_unresolved')
            json.dumps(m.to_json(), allow_nan=False)

    def test_zero_norm_arithmetic_failure_is_not_a_zero_gradient_fixture(self):
        row = self.row(0, 0, 0, None, 'numerical_unresolved')
        row.update(gradient_norm=0., failure_code='NUMERICAL_UNRESOLVED', failure_reason='overflowed direction')
        result = aggregate_suite([row], expected_keys=self.keys([row]))['methods']['gd']
        self.assertEqual(result['failure_rows'], 1)
        self.assertFalse(result['unqualified_comparison_eligible'])

    def test_ascent_guard_retains_pairing_without_overclaiming_roundoff(self):
        G = np.array([[1., 0.], [0., 0.]])
        tiny_negative = np.array([[-1e-15, 1.], [0., 0.]])
        m = measure(G, G, tiny_negative)
        self.assertEqual(m.status, 'ok')
        self.assertEqual(m.split_pairing, -1e-15)
        self.assertGreater(m.split_pairing_uncertainty, 1e-15)
        tiny_negative[0, 0] = -1e-5
        self.assertEqual(measure(G, G, tiny_negative).status, 'ascent')

    def test_reject_missing_duplicate_mixed_suite_and_invalid_metrics(self):
        rows = [self.row(0, 0, m, .2) for m in range(3)]
        keys = self.keys(rows)
        for bad in (rows[:-1], rows+[rows[0]], rows+[self.row(0, 0, 3, .2)],
                    [rows[0] | {'residual_relative': float('nan')}]+rows[1:],
                    [rows[0] | {'status': 'pending'}]+rows[1:],
                    [rows[0] | {'stratum_id': True}]+rows[1:]):
            with self.assertRaises(ValueError):
                aggregate_suite(bad, expected_keys=keys)
        mixed = rows+[self.row(0, 0, 0, .2, suite=1)]
        with self.assertRaises(ValueError):
            aggregate_suite(mixed, expected_keys=self.keys(mixed))
