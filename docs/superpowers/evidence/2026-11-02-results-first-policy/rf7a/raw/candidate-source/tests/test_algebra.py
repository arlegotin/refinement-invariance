"""Independent deterministic theorem witnesses; random checks are supplementary."""

import math
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.rules import (MethodConfig, companion_from_power_traces, direction,
                        refinement_residual, symmetric_residual, trace_K)

RTOL, ATOL = 1e-11, 1e-13


def rule(family):
    return lambda a, g: direction(a, g, MethodConfig(family, family, None, False))


class AlgebraTests(unittest.TestCase):
    def test_sharp_shear_and_adverse_split(self):
        I = np.eye(2); N = np.array([[0., 1.], [0., 0.]])
        assert_array_equal(direction(I, N, MethodConfig('trace', 'trace', None, False)), 0*I)
        sym = rule('symmetric')
        for kappa in (1., 2., 10., 100.):
            A = np.diag([1., 1./kappa])
            defects = [np.linalg.norm(refinement_residual(sym, A, I, N, .5)),
                       np.linalg.norm(refinement_residual(sym, I, A, N, .5))]
            self.assertAlmostEqual(max(defects), (1-kappa**-2)/4, places=13)
            for family in ('gd', 'left', 'right'):
                defects = [np.linalg.norm(refinement_residual(rule(family), A, I, N, .5)),
                           np.linalg.norm(refinement_residual(rule(family), I, A, N, .5))]
                self.assertAlmostEqual(max(defects), (1-kappa**-2)/2, places=13)
        B = np.diag([1., 2.]); C = np.diag([2., 1.])
        assert_allclose(refinement_residual(sym, B, C, N, .5), 1.5*N, atol=1e-14)
        assert_array_equal(refinement_residual(lambda a, g: g.copy(), B, C, N, .5), 0*I)
        assert_array_equal(symmetric_residual(B, C, N, .5), 1.5*N)
        normalized = lambda a, g: direction(a, g, MethodConfig('s', 'symmetric', None, True))
        assert_allclose(refinement_residual(normalized, B, C, N, .5), 0, atol=1e-14)
        T = I-N
        self.assertEqual(.5*np.sum((I-T)**2), .5)
        self.assertAlmostEqual(.5*np.sum((I-.1*N-T)**2), .405, places=15)

    def test_companions_realize_unrestricted_power_traces(self):
        # Negative p2 is realized by complex eigenvalues, without complex matrices.
        assert_array_equal(companion_from_power_traces(np.array([0., -2.])), [[0., 1.], [-1., 0.]])
        for p, expected in (([6., 12., 24.], [[0., 1., 0.], [0., 0., 1.], [8., -12., 6.]]),
                            ([0., 0., 0.], [[0., 1., 0.], [0., 0., 1.], [0., 0., 0.]]),
                            ([-3.], [[-3.]])):
            C = companion_from_power_traces(np.array(p))
            assert_array_equal(C, expected)
            assert_allclose([np.trace(np.linalg.matrix_power(C, k)) for k in range(1, len(p)+1)], p, atol=ATOL)

    def test_repeated_eigenvalues_and_jordan_blocks(self):
        for H, expected in ((2*np.eye(3), 126*np.eye(3)),
                            (np.array([[2., 1.], [0., 2.]]), [[20., 0.], [8., 20.]]),
                            (np.diag([1., -1.]), [[2., 0.], [0., -2.]])):
            K, p = trace_K(H)
            assert_array_equal(K, expected)
            self.assertAlmostEqual(float(np.sum(H*K)), float(p@p), places=12)

    def test_weighted_cycles_of_both_signs(self):
        for last, expected in ((5., 30.), (-5., -30.)):
            H = np.array([[0., 2., 0.], [0., 0., 3.], [last, 0., 0.]])
            K, p = trace_K(H)
            assert_array_equal(p, [0., 0., 3*expected])
            self.assertEqual(float(np.sum(H*K)), 9*expected**2)

    def test_scalar_control(self):
        K, p = trace_K(np.array([[-6.]]))
        assert_array_equal(K, [[-6.]])
        assert_array_equal(p, [-6.])
        for family in ('left', 'right', 'symmetric', 'trace', 'central', 'bad'):
            assert_array_equal(direction(np.array([[-2.]]), np.array([[3.]]),
                                         MethodConfig(family, family, None, False)), [[12.]])

    def test_rotated_nilpotents_have_roundoff_audit(self):
        Q = np.array([[.6, -.8], [.8, .6]])
        H = Q @ np.array([[0., 1.], [0., 0.]]) @ Q.T
        K, p = trace_K(H)
        self.assertLess(np.linalg.norm(H@H), ATOL)
        self.assertLess(np.linalg.norm(p), ATOL)
        self.assertLess(np.linalg.norm(K), ATOL)
        self.assertLess(abs(float(np.sum(H*K))), ATOL)

    def test_cycle_slowdown_and_analytic_logs(self):
        for n in (2, 3, 5, 10):
            P = np.roll(np.eye(n), -1, axis=1)
            H = .1*P
            K, p = trace_K(H)
            expected = n*n*.1**(2*n)
            pairing = float(np.sum(H*K))
            self.assertGreater(pairing, 0)
            self.assertLess(abs(pairing/expected-1), 5e-14)
            analytic_log = 2*math.log(n)+2*n*math.log(.1)
            self.assertAlmostEqual(math.log(pairing), analytic_log, places=12)
            assert_allclose(p[:-1], 0, atol=0)
        # Retain the analytic log even where the direct real value underflows.
        self.assertTrue(math.isfinite(2*math.log(200)+400*math.log(.1)))
        self.assertEqual(.1**400, 0.)

    def test_conformal_metric_refinement(self):
        Q = np.array([[0., -1.], [1., 0.]])
        R = np.array([[.6, .8], [.8, -.6]])
        B, C = 2.5*Q, .3*R
        G = np.array([[1., -2.], [.5, 3.]])
        for family in ('left', 'right', 'symmetric'):
            for t in (.1, .5, .9):
                assert_allclose(refinement_residual(rule(family), B, C, G, t), 0, rtol=RTOL, atol=ATOL)

    def test_fixed_ratio_and_allocation_supremum(self):
        A, N, I = np.diag([1., .5]), np.array([[0., 1.], [0., 0.]]), np.eye(2)
        # Hand-derived U=N, V=N/4. Fixed t optimum weights are reversed.
        for t in (.1, .5, .9):
            optimal = lambda a, g: (1-t)*(a@a.T@g)+t*(g@a.T@a)
            defects = [np.linalg.norm(refinement_residual(optimal, A, I, N, t)),
                       np.linalg.norm(refinement_residual(optimal, I, A, N, t))]
            assert_allclose(defects, [t*(1-t)*.75]*2, rtol=RTOL, atol=ATOL)
        # Supremum is a limit over positive allocations, not attained at t=0.
        defects = [max(np.linalg.norm(refinement_residual(rule('symmetric'), A, I, N, t)),
                       np.linalg.norm(refinement_residual(rule('symmetric'), I, A, N, t)))
                   for t in (.1, .01, .001)]
        assert_allclose(defects, [.3375, .37125, .374625], atol=ATOL)

    def test_symmetric_formula_independent_random_consistency(self):
        # Supplementary development seed; no protected population consumption.
        rng = np.random.default_rng(np.random.SeedSequence([20261031, 1, 3]))
        for n in (2, 3, 5):
            for _ in range(5):
                B, C = np.eye(n)+.1*rng.normal(size=(n, n)), np.eye(n)+.1*rng.normal(size=(n, n))
                G, t = rng.normal(size=(n, n)), float(rng.uniform(.1, .9))
                assert_allclose(refinement_residual(rule('symmetric'), B, C, G, t),
                                symmetric_residual(B, C, G, t), rtol=RTOL, atol=ATOL)
                F = direction(B, G, MethodConfig('trace', 'trace', None, False))
                H = B.T@G
                expected_pairing = sum(float(np.trace(np.linalg.matrix_power(H, k)))**2 for k in range(1, n+1))
                self.assertAlmostEqual(float(np.sum(G*F)), expected_pairing, delta=RTOL*max(1, expected_pairing))

    def test_bad_algebra_inputs_rejected(self):
        for p in ([], [[1., 2.]], [np.nan], [1j]):
            with self.subTest(p=p), self.assertRaises(ValueError):
                companion_from_power_traces(np.array(p))
        with self.assertRaises(ValueError):
            companion_from_power_traces(np.array([1e308, 0.]))
        with self.assertRaises(ValueError):
            trace_K(1e200*np.eye(2))
        for residual in (lambda t: refinement_residual(rule('gd'), np.eye(2), np.eye(2), np.eye(2), t),
                         lambda t: symmetric_residual(np.eye(2), np.eye(2), np.eye(2), t)):
            for t in (0., 1., -.1, float('nan'), True):
                with self.subTest(t=t), self.assertRaises(ValueError):
                    residual(t)
        with self.assertRaises(ValueError):
            refinement_residual(lambda a, g: np.full_like(a, np.inf), np.eye(2), np.eye(2), np.eye(2), .5)
