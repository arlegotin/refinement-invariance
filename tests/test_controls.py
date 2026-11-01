"""Context controls: product velocities independently define the targets."""
import json
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.circuits import Circuit, represented_velocity, snapshot
from rilo import context


def fixture(depth=2, negative=False):
    base = [np.array([[1.2, .2], [-.1, .9]]),
            np.array([[.8, -.15], [.3, 1.1]]),
            np.array([[1., .1], [.2, .95]]),
            np.array([[.9, -.2], [.05, 1.]]),
            np.array([[1.1, .1], [-.1, .85]])]
    if negative:
        base[0][0] *= -1
    c = Circuit(base[:depth], np.arange(1, depth+1)/sum(range(1, depth+1)))
    return c, snapshot(c, np.array([[.3, -.4], [.2, .1]]))


class ContextTests(unittest.TestCase):
    def test_dense_context_velocity(self):
        for depth in (2, 5):
            for negative in (False, True):
                c, s = fixture(depth, negative)
                before = [a.copy() for a in c.factors]
                F, d = context.directions(c, s, 'dense_flow')
                assert_allclose(represented_velocity(c, s, F), -s.global_grad,
                                rtol=1e-11, atol=1e-13)
                self.assertEqual(d['status'], 'SUCCESS_NARROW')
                self.assertEqual(d['direction_convention'], 'unweighted_positive')
                self.assertTrue(d['solve_residuals'])
                self.assertLess(max(x['relative_residual'] for x in d['solve_residuals']), 1e-12)
                self.assertIn('diagnostic_overhead', d)
                self.assertIn('arithmetic_cost', d)
                self.assertIn('global_gradient', d['information_access'])
                json.dumps(d, allow_nan=False)
                for a, b in zip(c.factors, before):
                    assert_array_equal(a, b)

    def test_one_metric_routes(self):
        for depth in (2, 5):
            for negative in (False, True):
                c, s = fixture(depth, negative)
                factor, fd = context.directions(c, s, 'one_metric_factor')
                gram, gd = context.directions(c, s, 'one_metric_gram')
                for a, b in zip(factor, gram):
                    assert_allclose(a, b, rtol=1e-11, atol=1e-13)
                for F in (factor, gram):
                    assert_allclose(represented_velocity(c, s, F),
                                    -s.W @ s.W.T @ s.global_grad, rtol=1e-11, atol=1e-13)
                self.assertIn('suffix_gram', gd['information_access'])
                self.assertIn('suffix_factors', fd['information_access'])

    def test_reciprocal_ill_conditioned_context_is_not_silent_success(self):
        B = np.diag([1e9, 1e-9]); C = np.diag([1e-9, 1e9])
        c = Circuit([B, C], [.3, .7]); s = snapshot(c, np.ones((2, 2)))
        assert_array_equal(s.W, np.eye(2))
        for method in ('dense_flow', 'one_metric_factor', 'one_metric_gram'):
            with self.subTest(method=method), self.assertRaisesRegex(ValueError, 'NUMERICAL_UNRESOLVED'):
                context.directions(c, s, method)

    def test_invalid_method_and_snapshot(self):
        c, s = fixture()
        with self.assertRaises(ValueError):
            context.directions(c, s, 'unknown')
        other, _ = fixture(5)
        with self.assertRaises(ValueError):
            context.directions(other, s, 'dense_flow')
