"""Circuit ownership, product orientation, and conservative rewrite contracts."""

from dataclasses import FrozenInstanceError
import json
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.circuits import (
    Circuit, CircuitSnapshot, merge_gates, represented_velocity, snapshot, split_gate,
)

RTOL, ATOL = 1e-11, 1e-13


class CircuitTests(unittest.TestCase):
    def test_snapshot_product_and_isolation(self):
        A, B = np.diag([1., 2.]), np.diag([2., 1.])
        masses = np.array([.3, .7])
        G = np.array([[0., 1.], [-2., 3.]])
        circuit = Circuit([A, B], masses)
        snap = snapshot(circuit, G)
        assert_array_equal(snap.W, 2*np.eye(2))
        self.assertFalse(snap.W.flags.writeable)
        assert_array_equal(snap.prefix[0], np.eye(2))
        assert_array_equal(snap.suffix[-1], np.eye(2))
        assert_array_equal(snap.prefix[1], A)
        assert_array_equal(snap.suffix[1], B)
        assert_array_equal(snap.prefix[-1], snap.W)
        assert_array_equal(snap.suffix[0], snap.W)
        assert_array_equal(snap.local_grads[0], G @ B.T)
        assert_array_equal(snap.local_grads[1], A.T @ G)
        A[:] = 9
        B[:] = 8
        masses[:] = 7
        G[:] = 6
        assert_array_equal(snap.W, 2*np.eye(2))
        assert_array_equal(snap.global_grad, [[0., 1.], [-2., 3.]])
        assert_array_equal(circuit.factors[0], np.diag([1., 2.]))
        assert_array_equal(circuit.masses, [.3, .7])
        self.assertEqual(circuit.factors[0].dtype, np.float64)
        for array in (snap.W, snap.global_grad, *snap.prefix, *snap.suffix, *snap.local_grads):
            self.assertFalse(array.flags.writeable)
            with self.assertRaises(ValueError):
                array[0, 0] = 100
        self.assertIsInstance(snap.prefix, tuple)
        self.assertIsInstance(snap.suffix, tuple)
        self.assertIsInstance(snap.local_grads, tuple)
        with self.assertRaises(FrozenInstanceError):
            snap.W = np.eye(2)

    def test_snapshot_constructor_copies_arrays(self):
        source = np.eye(2)
        snap = CircuitSnapshot(source, [source, source], [source, source], source, [source])
        source[:] = 9
        for array in (snap.W, snap.global_grad, *snap.prefix, *snap.suffix, *snap.local_grads):
            assert_array_equal(array, np.eye(2))
            self.assertFalse(array.flags.writeable)

    def test_noncommuting_product_orientation(self):
        A = np.array([[1., 2.], [0., 1.]])
        B = np.array([[1., 0.], [3., 1.]])
        C = np.diag([-2., 3.])
        G = np.array([[2., -1.], [3., .5]])
        snap = snapshot(Circuit([A, B, C], np.array([.2, .3, .5])), G)
        assert_array_equal(snap.W, [[-14., 6.], [-6., 3.]])
        assert_array_equal(snap.local_grads[0], G @ (B @ C).T)
        assert_array_equal(snap.local_grads[1], A.T @ G @ C.T)
        assert_array_equal(snap.local_grads[2], (A @ B).T @ G)

    def test_invalid_circuits(self):
        I = np.eye(2)
        invalid = [
            ([], []), ([np.ones((2, 3))], [1.]),
            ([np.empty((0, 0))], [1.]), ([I, np.eye(3)], [.5, .5]),
            ([np.array([[1., 2.], [2., 4.]])], [1.]),
            ([I * np.nan], [1.]), ([np.diag([1., np.inf])], [1.]),
            ([I.astype(complex) + 1j], [1.]),
            ([I, I], [0., 1.]), ([I, I], [-.2, 1.2]),
            ([I, I], [.3, .6]), ([I], [np.nan]), ([I], [np.inf]),
            ([I, I], [1.]), ([I], [[1.]]),
        ]
        for factors, masses in invalid:
            with self.subTest(factors=factors, masses=masses):
                with self.assertRaises(ValueError):
                    Circuit(factors, np.asarray(masses))

    def test_invalid_mass_sum_overflow_is_value_error(self):
        with self.assertRaises(ValueError):
            Circuit([np.eye(2), np.eye(2)], np.array([1e308, 1e308]))

    def test_valid_masses_are_never_normalized(self):
        masses = np.array([.4, .6 - 1e-14])
        circuit = Circuit([np.eye(2), np.eye(2)], masses)
        assert_array_equal(circuit.masses, masses)

    def test_nonfinite_computed_products_are_rejected(self):
        huge = 1e308 * np.eye(2)
        circuit = Circuit([huge, huge], np.array([.5, .5]))
        with self.assertRaises(ValueError):
            snapshot(circuit, np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            merge_gates(circuit, 0)
        unit = Circuit([np.eye(2)], np.array([1.]))
        with self.assertRaises(ValueError):
            split_gate(unit, 0, huge, huge, .5, rtol=RTOL, atol=ATOL)
        finite = Circuit([1e150*np.eye(2), 1e150*np.eye(2)], np.array([.5, .5]))
        snap = snapshot(finite, np.zeros((2, 2)))
        with self.assertRaises(ValueError):
            represented_velocity(finite, snap, [1e200*np.eye(2), np.eye(2)])

    def test_scalar_and_ill_conditioned_invertible_controls(self):
        scalar = snapshot(Circuit([np.array([[-2.]])], np.array([1.])), np.array([[3.]]))
        assert_array_equal(scalar.W, [[-2.]])
        assert_array_equal(scalar.local_grads[0], [[3.]])
        # A condition threshold must not silently shrink the invertible domain.
        circuit = Circuit([np.diag([1., 1e-20])], np.array([1.]))
        self.assertEqual(circuit.factors[0][1, 1], 1e-20)

    def test_invalid_global_gradient(self):
        circuit = Circuit([np.eye(2)], np.array([1.]))
        for G in (np.eye(3), np.ones(2), np.full((2, 2), np.nan), np.eye(2) * 1j):
            with self.subTest(G=G), self.assertRaises(ValueError):
                snapshot(circuit, G)

    def test_split_masses_unchanged_gates_and_round_trip(self):
        A = np.array([[1., 2.], [0., 1.]])
        B = np.diag([1., 2.])
        C = np.array([[2., 1.], [0., 1.]])
        D = np.diag([-1., 3.])
        circuit = Circuit([A, B @ C, D], np.array([.1, .6, .3]))
        old = snapshot(circuit, np.eye(2))
        refined, split_event = split_gate(circuit, 1, B, C, .25, rtol=RTOL, atol=ATOL)
        assert_allclose(refined.masses, [.1, .15, .45, .3], rtol=RTOL, atol=ATOL)
        for actual, expected in zip(refined.factors, [A, B, C, D], strict=True):
            assert_array_equal(actual, expected)
        assert_allclose(snapshot(refined, np.eye(2)).W, old.W, rtol=RTOL, atol=ATOL)
        merged, merge_event = merge_gates(refined, 1)
        assert_allclose(snapshot(merged, np.eye(2)).W, old.W, rtol=RTOL, atol=ATOL)
        assert_allclose(merged.masses, circuit.masses, rtol=RTOL, atol=ATOL)
        assert_array_equal(circuit.masses, [.1, .6, .3])
        self.assertEqual(len(circuit.factors), 3)
        B[:] = 99
        C[:] = 99
        assert_array_equal(refined.factors[1], np.diag([1., 2.]))
        for event in (split_event, merge_event):
            self.assertEqual(event['schema_version'], 1)
            json.dumps(event, allow_nan=False)
        self.assertEqual(split_event['rtol'], RTOL)
        self.assertEqual(split_event['atol'], ATOL)

    def test_split_uses_supplied_product_tolerances(self):
        circuit = Circuit([np.eye(2)], np.array([1.]))
        C = np.diag([1. + 5e-9, 1.])
        with self.assertRaises(ValueError):
            split_gate(circuit, 0, np.eye(2), C, .5, rtol=1e-11, atol=0.)
        refined, _ = split_gate(circuit, 0, np.eye(2), C, .5, rtol=1e-8, atol=0.)
        assert_allclose(snapshot(refined, np.eye(2)).W, np.eye(2), rtol=1e-8, atol=0.)

    def test_invalid_split(self):
        circuit = Circuit([np.eye(2)], np.array([1.]))
        for t in (0., 1., -.1, 1.1, np.nan, np.inf):
            with self.subTest(t=t), self.assertRaises(ValueError):
                split_gate(circuit, 0, np.eye(2), np.eye(2), t, rtol=RTOL, atol=ATOL)
        for B, C in ((2*np.eye(2), np.eye(2)), (np.zeros((2, 2)), np.eye(2)),
                     (np.eye(3), np.eye(3)), (np.eye(2), np.full((2, 2), np.inf))):
            with self.subTest(B=B, C=C), self.assertRaises(ValueError):
                split_gate(circuit, 0, B, C, .5, rtol=RTOL, atol=ATOL)
        for rtol, atol in ((-1., ATOL), (RTOL, -1.), (np.inf, ATOL), (RTOL, np.nan)):
            with self.subTest(rtol=rtol, atol=atol), self.assertRaises(ValueError):
                split_gate(circuit, 0, np.eye(2), np.eye(2), .5, rtol=rtol, atol=atol)

    def test_invalid_rewrite_indices(self):
        circuit = Circuit([np.eye(2), np.eye(2)], np.array([.4, .6]))
        for index in (-1, 2, .5, True):
            with self.subTest(split_index=index), self.assertRaises(ValueError):
                split_gate(circuit, index, np.eye(2), np.eye(2), .5, rtol=RTOL, atol=ATOL)
        for index in (-1, 1, 2, .5, True):
            with self.subTest(merge_index=index), self.assertRaises(ValueError):
                merge_gates(circuit, index)

    def test_velocity_sign_and_mass_once(self):
        A = np.array([[1., 2.], [0., 1.]])
        B = np.array([[1., 0.], [3., 1.]])
        C = np.diag([-2., 3.])
        circuit = Circuit([A, B, C], np.array([.2, .3, .5]))
        snap = snapshot(circuit, np.ones((2, 2)))
        F = [np.array([[1., -2.], [3., 0.]]), np.eye(2), np.array([[0., 4.], [-1., 2.]])]
        expected = -.2 * F[0] @ B @ C - .3 * A @ F[1] @ C - .5 * A @ B @ F[2]
        assert_allclose(represented_velocity(circuit, snap, F), expected, rtol=RTOL, atol=ATOL)
        assert_array_equal(represented_velocity(circuit, snap, [np.zeros((2, 2))]*3), np.zeros((2, 2)))

    def test_velocity_rejects_invalid_directions(self):
        circuit = Circuit([np.eye(2)], np.array([1.]))
        snap = snapshot(circuit, np.eye(2))
        for F in ([], [np.eye(2), np.eye(2)], [np.eye(3)], [np.full((2, 2), np.nan)], [1j*np.eye(2)]):
            with self.subTest(F=F), self.assertRaises(ValueError):
                represented_velocity(circuit, snap, F)
