"""Local rule behavior, strict configuration and diagnostic categories."""

from dataclasses import FrozenInstanceError
import json
import unittest

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.rules import MethodConfig, direction, refinement_residual, rule_metadata


class RuleTests(unittest.TestCase):
    def test_calibration_and_strict_positive_pairing(self):
        A = np.array([[1., 2.], [0., -3.]])
        G = np.array([[2., -1.], [3., .5]])
        expected = {
            'gd': [[2., -1.], [3., .5]],
            'left': [[-8., -8.], [15., 10.5]],
            'right': [[0., -9.], [4., 12.5]],
            'symmetric': [[-4., -8.5], [9.5, 11.5]],
            'mixed': [[-2., -7.1], [7.1, 9.5]],
        }
        for family, want in expected.items():
            for normalized in (False, True):
                with self.subTest(family=family, normalized=normalized):
                    cfg = MethodConfig(family, family, (.2, .3, .5) if family == 'mixed' else None, normalized)
                    assert_allclose(direction(np.eye(2), G, cfg), G, atol=1e-14)
                    F = direction(A, G, cfg)
                    assert_allclose(F, np.asarray(want)/(7 if normalized else 1), atol=1e-14)
                    self.assertGreater(float(np.sum(G*F)), 0)
                    assert_array_equal(direction(A, np.zeros_like(G), cfg), np.zeros_like(G))

    def test_invalid_weights_and_config_are_rejected(self):
        for weights in (None, (-.1, .1, 1.), (.2, .2, .2), (1., 0.),
                        (float('nan'), 0., 1.), (float('inf'), 0., 0.), (True, 0., 0.)):
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                MethodConfig('mix', 'mixed', weights, False)
        for args in (('', 'gd', None, False), ('g', 'unknown', None, False),
                     ('g', 'gd', (1., 0., 0.), False), ('g', 'gd', None, 1),
                     ('t', 'trace', None, True)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                MethodConfig(*args)

    def test_configuration_codec_is_strict_and_immutable(self):
        weights = [.2, .3, .5]
        cfg = MethodConfig('mix', 'mixed', weights, True)
        weights[:] = [1., 0., 0.]
        self.assertEqual(cfg.weights, (.2, .3, .5))
        payload = json.loads(json.dumps(cfg.to_json(), allow_nan=False))
        self.assertEqual(MethodConfig.from_json(payload), cfg)
        for payload in ({**payload, 'extra': 1}, {**payload, 'schema_version': True},
                        {**payload, 'schema_version': 2}, {'schema_version': 1}):
            with self.assertRaises(ValueError):
                MethodConfig.from_json(payload)
        with self.assertRaises(FrozenInstanceError):
            cfg.normalized = False

    def test_categories_and_costs_do_not_select_invalid_controls(self):
        for family, category, eligible in (
            ('gd', 'calibrated', True), ('left', 'calibrated', True),
            ('right', 'calibrated', True), ('symmetric', 'calibrated', True),
            ('mixed', 'calibrated', True), ('trace', 'witness', False),
            ('central', 'witness', False), ('bad', 'invalid', False), ('zero', 'invalid', False),
        ):
            cfg = MethodConfig(family, family, (1., 0., 0.) if family == 'mixed' else None, False)
            metadata = rule_metadata(cfg)
            self.assertEqual(metadata['category'], category)
            self.assertEqual(metadata['candidate_eligible'], eligible)
            self.assertEqual(metadata['information_access'], ['factor', 'local_gradient', 'fixed_config'])
            json.dumps(metadata, allow_nan=False)
        self.assertEqual(rule_metadata(MethodConfig('s', 'symmetric', None, False))['dense_products'], 4)
        self.assertEqual(rule_metadata(MethodConfig('m', 'mixed', (1., 0., 0.), False))['dense_products'], 0)
        self.assertEqual(rule_metadata(MethodConfig('t', 'trace', None, False))['dense_products'], 'n+2')

    def test_witness_and_invalid_pairings(self):
        I = np.eye(2)
        H = np.diag([1., -1.])
        assert_array_equal(direction(I, H, MethodConfig('c', 'central', None, False)), np.zeros((2, 2)))
        assert_array_equal(direction(I, H, MethodConfig('t', 'trace', None, False)), 2*H)
        G = np.array([[0., 1.], [-1., 0.]])
        self.assertEqual(np.sum(G*direction(I, G, MethodConfig('b', 'bad', None, False))), -2.)
        assert_array_equal(direction(I, G, MethodConfig('z', 'zero', None, False)), np.zeros((2, 2)))
        for family in ('trace', 'central', 'bad', 'zero'):
            rule = lambda a, g: direction(a, g, MethodConfig(family, family, None, False))
            assert_allclose(refinement_residual(rule, np.diag([-2., 1.]),
                                              np.array([[1., 1.], [0., 2.]]), G, .3), 0, atol=1e-13)

    def test_invalid_inputs_scales_and_overflow_are_rejected(self):
        cfg = MethodConfig('g', 'gd', None, False)
        for A, G in ((np.zeros((2, 2)), np.eye(2)), (np.ones((2, 3)), np.eye(2)),
                     (np.eye(2), np.eye(3)), (np.eye(2), np.eye(2)*np.nan),
                     (np.eye(2).astype(complex), np.eye(2))):
            with self.subTest(A=A, G=G), self.assertRaises(ValueError):
                direction(A, G, cfg)
        for scalar in (1e200, 1e-200):
            with self.subTest(scalar=scalar), self.assertRaises(ValueError):
                direction(scalar*np.eye(2), np.eye(2), MethodConfig('g', 'gd', None, True))
        with self.assertRaises(ValueError):
            direction(1e200*np.eye(2), np.eye(2), MethodConfig('l', 'left', None, False))
        A = np.diag([-2., 3.]); G = np.ones((2, 2)); before = A.copy()
        direction(A, G, cfg)[:] = 9
        assert_array_equal(A, before)
        assert_array_equal(G, np.ones((2, 2)))
