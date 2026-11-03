"""Finite controls distinguish exact product identities from Euler error."""
from fractions import Fraction
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.linalg import expm

from rilo.circuits import Circuit, snapshot
from rilo.rules import MethodConfig, direction, trace_K
from rilo.integrators import anchor_step, collapse_step, trace_exponential, cayley
from tests.test_controls import fixture


def product(c):
    W = np.eye(c.factors[0].shape[0])
    for A in c.factors:
        W = W @ A
    return W


class IntegratorTests(unittest.TestCase):
    def test_anchor_and_cheapest_collapse(self):
        for depth in (2, 5):
            for negative in (False, True):
                c, s = fixture(depth, negative)
                old = [a.copy() for a in c.factors]
                for eta in (0., .07):
                    target = s.W-eta*s.global_grad
                    for j in range(depth):
                        a = anchor_step(c, s, eta, j)
                        assert_allclose(product(a), target, rtol=1e-11, atol=1e-13)
                        assert_array_equal(a.masses, c.masses)
                        for k in range(depth):
                            if k != j:
                                assert_array_equal(a.factors[k], old[k])
                    for keep in (False, True):
                        a = collapse_step(c, s, eta, keep_depth=keep)
                        assert_allclose(product(a), target, rtol=1e-11, atol=1e-13)
                        self.assertEqual(len(a.factors), depth if keep else 1)
                        if keep:
                            for A in a.factors[1:]:
                                assert_array_equal(A, np.eye(2))
                        self.assertAlmostEqual(sum(a.masses), 1.)
                for a, b in zip(c.factors, old):
                    assert_array_equal(a, b)

    def test_old_snapshot_exponential_product(self):
        for depth in (2, 5):
            for negative in (False, True):
                c, s = fixture(depth, negative)
                K = trace_K(s.W.T @ s.global_grad)[0]
                for eta in (0., .07):
                    updated = trace_exponential(c, s, eta)
                    assert_allclose(product(updated), s.W @ expm(-eta*K), rtol=1e-11, atol=1e-13)
                    assert_array_equal(updated.masses, c.masses)
                    for i, A in enumerate(c.factors):
                        want = A @ expm(-eta*c.masses[i]*trace_K(A.T @ s.local_grads[i])[0])
                        assert_allclose(updated.factors[i], want, rtol=1e-11, atol=1e-13)

    def test_refreshed_gradient_breaks_exponential_identity(self):
        c, _ = fixture()
        target = np.array([[.1, .3], [-.2, .5]])
        s = snapshot(c, product(c)-target)
        exact = trace_exponential(c, s, .15)
        refreshed = c
        for i in range(2):
            now = snapshot(refreshed, product(refreshed)-target)
            factors = list(refreshed.factors)
            factors[i] = factors[i] @ expm(-.15*c.masses[i]*trace_K(factors[i].T @ now.local_grads[i])[0])
            refreshed = Circuit(factors, c.masses)
        self.assertGreater(np.linalg.norm(product(exact)-product(refreshed)), 1e-5)

    def test_euler_ladder_is_second_order_not_field_failure(self):
        c, s = fixture()
        cfg = MethodConfig('trace', 'trace', None, False)
        F = [direction(A, g, cfg) for A, g in zip(c.factors, s.local_grads)]
        K = trace_K(s.W.T @ s.global_grad)[0]
        errors = []
        for eta in (.02, .01, .005):
            euler = Circuit([A-eta*m*f for A, m, f in zip(c.factors, c.masses, F)], c.masses)
            errors.append(np.linalg.norm(product(euler)-(s.W-eta*s.W@K)))
        assert_allclose(np.array(errors[:-1])/errors[1:], [4., 4.], rtol=1e-7)

    def test_cayley_exact_rational_semigroup_failure(self):
        def C(x):
            return (1+x/2)/(1-x/2)
        self.assertEqual(C(Fraction(-1, 2)), Fraction(3, 5))
        self.assertEqual(C(Fraction(-1, 4))**2, Fraction(49, 81))
        self.assertNotEqual(Fraction(3, 5), Fraction(49, 81))
        assert_allclose(cayley(-np.eye(2)/2), .6*np.eye(2), atol=1e-15)
        assert_allclose(cayley(-np.eye(2)/4) @ cayley(-np.eye(2)/4), (49/81)*np.eye(2), atol=1e-15)
        X = np.array([[.1, .4], [-.2, .3]])
        Y = cayley(X)
        assert_allclose((np.eye(2)-X/2) @ Y, np.eye(2)+X/2, atol=1e-15)
        assert_array_equal(cayley(np.zeros((1, 1))), [[1.]])

    def test_reject_singular_endpoints_and_invalid_steps(self):
        c = Circuit([np.eye(2), np.eye(2)], [.2, .8]); s = snapshot(c, np.eye(2))
        for step in (lambda: anchor_step(c, s, 1., 0), lambda: collapse_step(c, s, 1.),
                     lambda: cayley(2*np.eye(2)), lambda: cayley(-2*np.eye(2)),
                     lambda: trace_exponential(c, s, 1e6)):
            with self.assertRaisesRegex(ValueError, 'NUMERICAL_UNRESOLVED'):
                step()
        for eta in (-.1, float('nan'), float('inf'), True):
            for step in (trace_exponential, collapse_step):
                with self.assertRaises(ValueError):
                    step(c, s, eta)
        for index in (-1, 2, True):
            with self.assertRaises(ValueError):
                anchor_step(c, s, .1, index)
