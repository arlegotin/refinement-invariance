"""Independent centered-loss checks for local gradients and output derivatives."""

import unittest
import numpy as np
from numpy.testing import assert_allclose

from rilo.circuits import Circuit, represented_velocity, snapshot


def gradient_ladder():
    """Return retained (step, analytic, centered, absolute error) evidence."""
    factors = [np.array([[1.2, .3], [-.2, .9]]),
               np.array([[.8, -.4], [.1, 1.1]]),
               np.array([[1., .2], [.3, -1.2]])]
    target = np.array([[.1, 1.], [-.7, .3]])
    directions = [np.array([[.5, -.3], [.2, .1]]),
                  np.array([[-.2, .4], [.6, -.1]]),
                  np.array([[.3, .2], [-.1, .5]])]
    W = factors[0] @ factors[1] @ factors[2]
    circuit = Circuit(factors, np.array([.2, .3, .5]))
    snap = snapshot(circuit, W - target)
    analytic = sum(float(np.sum(Gi * E)) for Gi, E in zip(snap.local_grads, directions, strict=True))

    def loss(step):
        A, B, C = [A + step*E for A, E in zip(factors, directions, strict=True)]
        return .5 * float(np.sum((A @ B @ C - target)**2))

    return [(float(h), analytic, (centered := (loss(h) - loss(-h))/(2*h)), abs(centered - analytic))
            for h in np.geomspace(1e-1, 1e-10, 10)]


class GradientTests(unittest.TestCase):
    def test_centered_loss_gradient_has_stable_range(self):
        ladder = gradient_ladder()
        errors = np.array([row[3] for row in ladder])
        self.assertLess(errors[2], errors[0] * 2e-4, msg=str(ladder))
        # Three consecutive steps establish a range instead of picking one winner.
        self.assertTrue(np.all(errors[3:6] < 1e-7), msg=str(ladder))
        self.assertGreater(errors[-1], np.min(errors), msg=str(ladder))

    def test_each_local_gradient_matches_centered_loss(self):
        factors = [np.array([[1.2, .3], [-.2, .9]]), np.array([[.8, -.4], [.1, 1.1]])]
        target = np.array([[.1, 1.], [-.7, .3]])
        E = np.array([[.5, -.3], [.2, .1]])
        W = factors[0] @ factors[1]
        snap = snapshot(Circuit(factors, np.array([.4, .6])), W-target)
        for i in range(2):
            errors = []
            for h in np.geomspace(1e-2, 1e-7, 6):
                losses = []
                for sign in (1., -1.):
                    perturbed = [A.copy() for A in factors]
                    perturbed[i] += sign*h*E
                    losses.append(.5 * np.sum((perturbed[0] @ perturbed[1] - target)**2))
                errors.append(abs((losses[0]-losses[1])/(2*h) - np.sum(snap.local_grads[i]*E)))
            with self.subTest(gate=i):
                self.assertTrue(np.all(np.array(errors[:4]) < 1e-8), msg=str(errors))

    def test_velocity_matches_simultaneous_product_derivative(self):
        A = np.array([[1., .5], [-.2, 1.]])
        B = np.array([[.7, -.3], [.4, 1.2]])
        C = np.array([[1.1, .2], [.1, -.8]])
        masses = np.array([.2, .3, .5])
        circuit = Circuit([A, B, C], masses)
        snap = snapshot(circuit, np.array([[.3, -.4], [.7, .2]]))
        F = list(snap.local_grads)
        V = represented_velocity(circuit, snap, F)
        errors = []
        for h in np.geomspace(1e-2, 1e-6, 5):
            plus = (A-h*.2*F[0]) @ (B-h*.3*F[1]) @ (C-h*.5*F[2])
            minus = (A+h*.2*F[0]) @ (B+h*.3*F[1]) @ (C+h*.5*F[2])
            errors.append(float(np.linalg.norm((plus-minus)/(2*h)-V)))
        self.assertLess(errors[2], errors[0]*2e-4, msg=str(errors))
        assert_allclose((plus-minus)/(2*h), V, rtol=1e-8, atol=1e-10)
