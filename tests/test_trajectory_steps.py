"""Transactional field integration against independent finite-step fixtures."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import unittest
import warnings
from unittest.mock import patch

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

from rilo.circuits import Circuit, snapshot, represented_velocity
from rilo.trajectory_config import default_config
from rilo.trajectory_tasks import BatchView, RegressionTask, regression_loss
from rilo.trajectory_steps import (
    TrainingPoint, NumericalTrialRejection, batch_hash, training_point,
    field_directions, propose, field_step, dense_gd_step,
    rewrite_with_diagnostics, finite_controls,
)


def product(circuit):
    W = np.eye(circuit.factors[0].shape[0])
    for A in circuit.factors:
        W = W @ A
    return W


class TrajectoryStepsTests(unittest.TestCase):
    def setUp(self):
        config = default_config(Path('/tmp/trajectory-steps-fixture'), 'development', policy='legacy_capped')
        self.numerics = config['numerics']
        self.methods = {m['method_id']: dict(m, rate=.1) for m in config['method_configs']}
        self.state = dict(schema_version=1, accepted_updates=0, numerics=copy.deepcopy(self.numerics))
        self.c = Circuit([np.array([[1.2, .1], [-.1, .8]]),
                          np.array([[.9, -.2], [.15, 1.1]])], [.3, .7])
        self.batch = BatchView(np.array([[1., 0., 1., 0.], [0., 1., 0., 1.]]),
                               np.array([[.2, .1, .2, .1], [-.1, .4, -.1, .4]]))

    def test_proposal_applies_sign_and_unequal_mass_once_from_old_snapshot(self):
        p = training_point(product(self.c), self.batch)
        s = snapshot(self.c, p.G)
        F, _ = field_directions(self.c, s, self.methods['gd_raw'])
        result = propose(self.c, s, F, .03, self.state)
        for i, (A, m, g) in enumerate(zip(self.c.factors, [.3, .7], s.local_grads)):
            assert_allclose(result.circuit.factors[i], A-.03*m*g, rtol=0, atol=1e-15)
        self.assertEqual(result.state['accepted_updates'], 1)
        self.assertEqual(self.state['accepted_updates'], 0)
        self.assertFalse(np.shares_memory(result.circuit.factors[0], self.c.factors[0]))

    def test_same_product_snapshot_from_different_factorization_is_rejected(self):
        original = Circuit([np.eye(2), np.eye(2)], [.5, .5])
        changed = Circuit([2*np.eye(2), .5*np.eye(2)], [.5, .5])
        stale = snapshot(original, .5*np.eye(2))
        assert_array_equal(product(changed), stale.W)
        old_state = copy.deepcopy(self.state)
        for name in ('gd_raw', 'dense_flow', 'one_metric_factor', 'trace_exponential'):
            with self.subTest(method=name):
                with self.assertRaisesRegex(ValueError, 'snapshot'):
                    field_directions(changed, stale, self.methods[name])
        with self.assertRaisesRegex(ValueError, 'snapshot'):
            propose(changed, stale, list(stale.local_grads), .1, self.state)
        # Fresh caches for the actual factors remain admissible without any
        # training-gradient evaluation, including an independently copied circuit.
        fresh = snapshot(changed, stale.global_grad)
        equivalent = Circuit(list(changed.factors), changed.masses)
        with patch('rilo.trajectory_steps.regression_loss_grad', side_effect=AssertionError('hidden gradient')):
            fields, _ = field_directions(equivalent, fresh, self.methods['gd_raw'])
            result = propose(equivalent, fresh, fields, .1, self.state)
        assert_array_equal(fields[0], .25*np.eye(2))
        assert_array_equal(fields[1], np.eye(2))
        assert_array_equal(result.circuit.factors[0], 1.9875*np.eye(2))
        assert_array_equal(result.circuit.factors[1], .45*np.eye(2))
        self.assertEqual(self.state, old_state)

    def test_snapshot_validation_rejects_inconsistent_factor_specific_caches(self):
        s = snapshot(self.c, .5*np.eye(2))
        altered = (
            replace(s, prefix=(s.prefix[0], s.prefix[1]+.25*np.eye(2), s.prefix[2])),
            replace(s, suffix=(s.suffix[0], s.suffix[1]+.25*np.eye(2), s.suffix[2])),
            replace(s, local_grads=(s.local_grads[0]+.25*np.eye(2), s.local_grads[1])),
            replace(s, global_grad=.7*np.eye(2)),
        )
        old_factors = [A.tobytes() for A in self.c.factors]
        for index, bad in enumerate(altered):
            with self.subTest(cache=index):
                with self.assertRaisesRegex(ValueError, 'snapshot'):
                    field_directions(self.c, bad, self.methods['gd_raw'])
                with self.assertRaisesRegex(ValueError, 'snapshot'):
                    propose(self.c, bad, list(s.local_grads), .1, self.state)
        self.assertEqual(old_factors, [A.tobytes() for A in self.c.factors])
        self.assertEqual(self.state['accepted_updates'], 0)

    def test_derivative_matches_independent_centered_finite_difference(self):
        p = training_point(product(self.c), self.batch)
        for name in ('gd_raw', 'right_normalized', 'dense_flow', 'one_metric_factor',
                     'trace_exponential', 'anchor', 'collapse'):
            with self.subTest(name=name):
                result = field_step(self.c, self.batch, self.methods[name], .001, self.state, self.numerics, point=p)
                d = result.diagnostics
                self.assertEqual(d['status'], 'accepted')
                velocity = np.array(d['velocity'])
                h = 1e-6
                independent = (regression_loss(p.W+h*velocity, self.batch.X, self.batch.Y)-
                               regression_loss(p.W-h*velocity, self.batch.X, self.batch.Y))/(2*h)
                self.assertAlmostEqual(d['directional_derivative'], independent, places=8)
                self.assertLess(d['directional_derivative'], 0)

    def test_reused_training_point_avoids_gradient_calls_and_checks_identity(self):
        p = training_point(product(self.c), self.batch)
        ordinary = field_step(self.c, self.batch, self.methods['gd_raw'], 30., self.state, self.numerics)
        with patch('rilo.trajectory_steps.regression_loss_grad', side_effect=AssertionError('hidden gradient')):
            reused = field_step(self.c, self.batch, self.methods['gd_raw'], 30., self.state, self.numerics, point=p)
        assert_array_equal(product(ordinary.circuit), product(reused.circuit))
        self.assertEqual(reused.diagnostics['gradient_evaluations'], 0)
        self.assertGreater(reused.diagnostics['objective_evaluations'], 1)
        for bad in (TrainingPoint(p.W+.1, p.loss, p.G, p.batch_hash),
                    TrainingPoint(p.W, p.loss, p.G, 'wrong-batch')):
            with self.assertRaises(ValueError):
                field_step(self.c, self.batch, self.methods['gd_raw'], .1, self.state, self.numerics, point=bad)

    def test_armijo_rejections_preserve_all_inputs_and_have_fixed_trial_cap(self):
        p = training_point(product(self.c), self.batch)
        s = snapshot(self.c, p.G)
        rng = np.random.default_rng(917)
        before = ([A.tobytes() for A in self.c.factors], json.dumps(self.state, sort_keys=True),
                  [a.tobytes() for a in (s.W, s.global_grad, *s.local_grads, *s.prefix, *s.suffix)],
                  copy.deepcopy(rng.bit_generator.state))
        result = field_step(self.c, self.batch, self.methods['gd_raw'], 1e18, self.state, self.numerics, point=p)
        self.assertEqual(result.diagnostics['status'], 'line_search_failed')
        self.assertEqual(result.diagnostics['trial_count'], 24)
        self.assertEqual(len(result.diagnostics['trials']), 24)
        assert_array_equal(product(result.circuit), product(self.c))
        self.assertEqual(result.state, self.state)
        after = ([A.tobytes() for A in self.c.factors], json.dumps(self.state, sort_keys=True),
                 [a.tobytes() for a in (s.W, s.global_grad, *s.local_grads, *s.prefix, *s.suffix)],
                 rng.bit_generator.state)
        self.assertEqual(before, after)

    def test_finite_factor_product_return_backtracks_to_an_accepted_update(self):
        c = Circuit([np.eye(2), np.eye(2)], [.5, .5])
        batch = BatchView(np.eye(2), np.zeros((2, 2)))
        point = training_point(np.eye(2), batch)
        old_factors = [A.tobytes() for A in c.factors]
        old_state = copy.deepcopy(self.state)
        with patch('rilo.trajectory_steps.regression_loss_grad', side_effect=AssertionError('hidden gradient')):
            result = field_step(c, batch, self.methods['gd_raw'], 8., self.state,
                                self.numerics, point=point)
        self.assertEqual(result.diagnostics['status'], 'accepted')
        self.assertEqual(result.diagnostics['eta'], 2.)
        self.assertEqual([t['eta'] for t in result.diagnostics['trials']], [8., 4., 2.])
        self.assertEqual([t['reason'] for t in result.diagnostics['trials']],
                         ['product_return', 'factor_endpoint', 'armijo'])
        self.assertEqual(result.diagnostics['rejected_trials'], 2)
        self.assertEqual(result.diagnostics['gradient_evaluations'], 0)
        self.assertEqual(result.diagnostics['objective_evaluations'], 1)
        self.assertEqual(result.diagnostics['loss_after'], .03125)
        for A in result.circuit.factors:
            assert_array_equal(A, .5*np.eye(2))
        self.assertEqual(result.state['accepted_updates'], 1)
        self.assertEqual(old_factors, [A.tobytes() for A in c.factors])
        self.assertEqual(self.state, old_state)

    def test_endpoint_floor_singular_trials_and_context_solve_domain(self):
        c = Circuit([np.eye(2)], [1.])
        b = BatchView(np.sqrt(2)*np.eye(2), np.zeros((2, 2)))
        p = training_point(np.eye(2), b)
        s = snapshot(c, p.G)
        before = (c.factors[0].tobytes(), json.dumps(self.state, sort_keys=True),
                  [a.tobytes() for a in (s.W, s.global_grad, *s.prefix, *s.suffix, *s.local_grads)])
        for F in ([np.eye(2)], [np.diag([1.-1e-12, 0.])]):
            with self.assertRaises(NumericalTrialRejection):
                propose(c, s, F, 1., self.state)
        self.assertEqual(before, (c.factors[0].tobytes(), json.dumps(self.state, sort_keys=True),
                                 [a.tobytes() for a in (s.W, s.global_grad, *s.prefix, *s.suffix, *s.local_grads)]))
        result = field_step(c, b, self.methods['gd_raw'], 1., self.state, self.numerics)
        self.assertEqual(result.diagnostics['trials'][0]['reason'], 'factor_endpoint')
        self.assertEqual(result.diagnostics['status'], 'accepted')
        self.assertEqual(result.diagnostics['eta'], .5)
        # Two admissible individual factors have an inadmissible solved suffix.
        a = np.diag([1., 1e-7])
        deep = Circuit([np.eye(2), a, a], [.2, .3, .5])
        old_factors = [a.tobytes() for a in deep.factors]
        failed = field_step(deep, b, self.methods['dense_flow'], .1, self.state, self.numerics)
        self.assertEqual(failed.diagnostics['status'], 'numerical_unresolved')
        self.assertEqual(failed.state, self.state)
        self.assertEqual(failed.diagnostics['trial_count'], 0)
        self.assertEqual(old_factors, [a.tobytes() for a in deep.factors])

    def test_dense_singular_endpoint_is_accepted_and_factor_controls_reject_it(self):
        c = Circuit([np.eye(2)], [1.])
        b = BatchView(np.sqrt(2)*np.eye(2), np.zeros((2, 2)))
        # Exactly representable Lx=1 with X=I and b=2: eta=2.
        b = BatchView(np.eye(2), np.zeros((2, 2)))
        dense = dense_gd_step(np.eye(2), b, self.methods['dense_gd'], 2., self.state, self.numerics)
        assert_array_equal(dense.W, np.zeros((2, 2)))
        self.assertEqual(dense.diagnostics['status'], 'accepted')
        self.assertTrue(dense.diagnostics['endpoint']['singular'])
        for name in ('anchor', 'collapse'):
            result = field_step(c, b, self.methods[name], 2., self.state, self.numerics)
            self.assertEqual(result.diagnostics['eta'], 1.)
            self.assertEqual(result.diagnostics['trials'][0]['reason'], 'factor_endpoint')

    def test_context_metadata_and_local_adapter_never_share_context(self):
        p = training_point(product(self.c), self.batch); s = snapshot(self.c, p.G)
        _, local = field_directions(self.c, s, self.methods['right_raw'])
        _, context = field_directions(self.c, s, self.methods['dense_flow'])
        self.assertEqual(local['information_access'], ['factor', 'local_gradient', 'fixed_config'])
        self.assertIn('global_gradient', context['information_access'])
        task = RegressionTask(np.tile(np.eye(2), 4), np.tile(np.eye(2), 4), np.eye(2), np.eye(2), 0.)
        with self.assertRaises(ValueError):
            field_step(self.c, task, self.methods['gd_raw'], .1, self.state, self.numerics)
        with self.assertRaises(ValueError):
            dense_gd_step(np.eye(2), task, self.methods['dense_gd'], .1, self.state, self.numerics)

    def test_anchor_and_collapse_match_dense_product_at_accepted_eta(self):
        p = training_point(product(self.c), self.batch)
        for name in ('anchor', 'collapse'):
            result = field_step(self.c, self.batch, self.methods[name], .02, self.state, self.numerics, point=p)
            assert_allclose(product(result.circuit), p.W-.02*p.G, rtol=1e-13, atol=1e-15)
        self.assertEqual(len(result.circuit.factors), 1)

    def test_convergence_trace_stall_plateau_and_sign_jump_are_distinct(self):
        c = Circuit([np.eye(2)], [1.])
        b = BatchView(np.eye(2), np.eye(2))
        converged = field_step(c, b, self.methods['gd_raw'], .1, self.state, self.numerics)
        self.assertEqual(converged.diagnostics['status'], 'converged')
        self.assertEqual(converged.state, self.state)
        # Nonzero nilpotent gradient has all power traces zero.
        nilpotent = np.array([[0., 1.], [0., 0.]])
        b = BatchView(np.eye(2), np.eye(2)-2*nilpotent)
        stalled = field_step(c, b, self.methods['trace_exponential'], .1, self.state, self.numerics)
        self.assertEqual(stalled.diagnostics['status'], 'control_stall')
        self.assertEqual(stalled.state, self.state)
        tiny_trace = BatchView(np.eye(2), (1.-1e-8)*np.eye(2))
        rounded = field_step(c, tiny_trace, self.methods['trace_exponential'], 1e-10, self.state, self.numerics)
        self.assertEqual(rounded.diagnostics['status'], 'control_stall')
        self.assertEqual(rounded.diagnostics['termination_reason'], 'numerical_plateau')
        b = BatchView(np.eye(2), -np.eye(2))
        jumped = field_step(c, b, self.methods['gd_raw'], 1.5, self.state, self.numerics)
        self.assertEqual(jumped.diagnostics['endpoint']['factor_sign_jumps'], [False])
        # Odd n detects determinant component jumps without rejecting them.
        odd = Circuit([np.eye(1)], [1.]); ob = BatchView([[1.]], [[-1.]])
        jumped = field_step(odd, ob, self.methods['gd_raw'], .75, self.state, self.numerics)
        self.assertEqual(jumped.diagnostics['endpoint']['factor_sign_jumps'], [True])
        plateau = field_step(c, b, self.methods['gd_raw'], 1e-20, self.state, self.numerics)
        self.assertEqual(plateau.diagnostics['termination_reason'], 'eta_min')
        b = BatchView(1e8*np.eye(2), (1.-1e-12)*1e8*np.eye(2))
        plateau = field_step(c, b, self.methods['gd_raw'], 1e-25, self.state, self.numerics)
        self.assertEqual(plateau.diagnostics['status'], 'numerical_plateau')

    def test_rewrite_preserves_product_mass_and_retains_backward_diagnostics(self):
        p = training_point(product(self.c), self.batch)
        S = np.array([[1.4, .2], [0., 1/1.4]])
        old = [a.tobytes() for a in self.c.factors]
        updated, d = rewrite_with_diagnostics(self.c, p, self.methods['right_raw'], S, .5, self.numerics)
        assert_allclose(product(updated), p.W, rtol=1e-14, atol=1e-15)
        assert_array_equal(updated.masses, [.3, .35, .35])
        self.assertEqual(old, [a.tobytes() for a in self.c.factors])
        self.assertEqual(d['status'], 'rewritten')
        self.assertLess(d['product_error']['scaled'], 1e-8)
        self.assertLess(d['product_error']['backward'], d['backward_bound'])
        self.assertLess(d['gate_error']['backward'], d['backward_bound'])
        self.assertGreater(d['velocity_discrepancy']['relative'], .01)
        _, compatible = rewrite_with_diagnostics(self.c, p, self.methods['trace_exponential'], S, .5, self.numerics)
        self.assertLess(compatible['velocity_discrepancy']['relative'], 1e-12)
        with patch('rilo.trajectory_steps.regression_loss_grad', side_effect=AssertionError('rewrite refreshed gradient')):
            step = field_step(updated, self.batch, self.methods['right_raw'], .01,
                              self.state, self.numerics, point=p)
        self.assertEqual(step.diagnostics['status'], 'accepted')
        self.assertEqual(step.diagnostics['gradient_evaluations'], 0)
        # Local GD changes its actual represented field at this split.
        _, gd = rewrite_with_diagnostics(self.c, p, self.methods['gd_raw'], S, .5, self.numerics)
        self.assertGreater(gd['velocity_discrepancy']['absolute'], 1e-3)
        failed, d = rewrite_with_diagnostics(self.c, p, self.methods['dense_flow'], np.diag([1., 1e-12]), .5, self.numerics)
        self.assertEqual(d['status'], 'numerical_unresolved')
        assert_array_equal(product(failed), p.W)

    def test_eta_controls_separate_euler_product_error_from_field_discrepancy(self):
        p = training_point(product(self.c), self.batch)
        control = finite_controls(self.c, p, self.methods['right_raw'], 2.**-8, self.numerics)
        self.assertEqual(control['effective_time_divisors'], [1, 2, 4])
        errors = [item['linearization_error'] for item in control['single_steps']]
        assert_allclose(np.array(errors[:-1])/errors[1:], [4., 4.], rtol=1e-7)
        # Fixed old gradient substeps converge toward a common finite-time flow.
        products = [np.array(item['W']) for item in control['effective_time_steps']]
        self.assertGreater(np.linalg.norm(products[0]-products[1]), np.linalg.norm(products[1]-products[2]))
        self.assertEqual(control['gradient_evaluations'], 0)

    def test_eta_ladder_converges_to_analytic_velocity_without_extra_gradients(self):
        p = training_point(product(self.c), self.batch)
        s = snapshot(self.c, p.G)
        F, _ = field_directions(self.c, s, self.methods['gd_raw'])
        velocity = represented_velocity(self.c, s, F)
        errors = []
        for exponent in range(-4, -15, -1):
            eta = 2.**exponent
            result = propose(self.c, s, F, eta, self.state)
            errors.append(np.linalg.norm((product(result.circuit)-p.W)/eta-velocity))
        assert_allclose(np.array(errors[:-1])/errors[1:], np.full(10, 2.), rtol=1e-5)

    def test_dense_rejected_trials_are_pure_and_do_not_emit_overflow_warnings(self):
        W = np.eye(2); old = W.tobytes(); original = copy.deepcopy(self.state)
        with warnings.catch_warnings():
            warnings.simplefilter('error', RuntimeWarning)
            result = dense_gd_step(W, self.batch, self.methods['dense_gd'], 1e200,
                                   self.state, self.numerics)
        self.assertEqual(result.diagnostics['status'], 'line_search_failed')
        self.assertEqual(result.diagnostics['trial_count'], 24)
        self.assertEqual(old, W.tobytes())
        self.assertEqual(result.state, original)
        self.assertEqual(self.state, original)

    def test_numerical_initial_gradient_failure_is_retained(self):
        c = Circuit([1e200*np.eye(2)], [1.])
        b = BatchView(np.eye(2), np.zeros((2, 2)))
        with warnings.catch_warnings():
            warnings.simplefilter('error', RuntimeWarning)
            result = field_step(c, b, self.methods['gd_raw'], .1, self.state, self.numerics)
        self.assertEqual(result.diagnostics['status'], 'numerical_unresolved')
        self.assertEqual(result.state, self.state)

        assert_array_equal(result.circuit.factors[0], c.factors[0])
        # Finite individual factors can overflow when their product is formed.
        c = Circuit([1e200*np.eye(2), 1e200*np.eye(2)], [.3, .7])
        result = field_step(c, b, self.methods['gd_raw'], .1, self.state, self.numerics)
        self.assertEqual(result.diagnostics['status'], 'numerical_unresolved')
        self.assertEqual(result.diagnostics['gradient_evaluations'], 0)
        self.assertEqual(result.state, self.state)

    def test_public_proposal_rejects_nonfinite_gradient_scale_without_state_mutation(self):
        c = Circuit([np.eye(2)], [1.])
        s = snapshot(c, 1e200*np.eye(2))
        with self.assertRaises(NumericalTrialRejection):
            propose(c, s, [np.zeros((2, 2))], .1, self.state)
        self.assertEqual(self.state['accepted_updates'], 0)

    def test_fixed_policy_invalid_invocation_and_initial_scale_are_explicit(self):
        for update in ({'eta0': True}, {'eta0': 0.}, {'eta0': float('nan')}):
            with self.assertRaises(ValueError):
                field_step(self.c, self.batch, self.methods['gd_raw'], update['eta0'], self.state, self.numerics)
        invalid = copy.deepcopy(self.numerics)
        invalid['factor_endpoint']['record_determinant_signs'] = 1
        with self.assertRaises(ValueError):
            field_step(self.c, self.batch, self.methods['gd_raw'], .1, self.state, invalid)
        with self.assertRaises(ValueError):
            field_step(self.c, self.batch, self.methods['gd_raw'], .1,
                       dict(self.state, initial_gradient_norm=None), self.numerics)
        c = Circuit([np.eye(2)], [1.])
        b = BatchView(np.eye(2), (1.-1e-6)*np.eye(2))
        state = dict(self.state, accepted_updates=1, initial_gradient_norm=1e6)
        result = field_step(c, b, self.methods['gd_raw'], .1, state, self.numerics)
        self.assertEqual(result.diagnostics['status'], 'converged')
        self.assertEqual(result.state, state)
        self.assertEqual(result.diagnostics['initial_gradient_norm'], 1e6)
        self.assertAlmostEqual(result.diagnostics['convergence_tolerance'], 1e-4)

    def test_finite_control_initial_context_failure_is_retained(self):
        a = np.diag([1., 1e-7])
        c = Circuit([np.eye(2), a, a], [.2, .3, .5])
        p = training_point(product(c), self.batch)
        result = finite_controls(c, p, self.methods['dense_flow'], .01, self.numerics)
        self.assertEqual(result['status'], 'numerical_unresolved')
        self.assertEqual(result['gradient_evaluations'], 0)
        self.assertTrue(all(x['status'] == 'numerical_unresolved' for x in result['single_steps']))

    def test_observational_timing_windows_are_disjoint_and_outside_state(self):
        p = training_point(product(self.c), self.batch)
        fresh = field_step(self.c, self.batch, self.methods['gd_raw'], .1, self.state, self.numerics)
        reused = field_step(self.c, self.batch, self.methods['gd_raw'], .1, self.state, self.numerics, point=p)
        dense = dense_gd_step(p.W, self.batch, self.methods['dense_gd'], .1, self.state, self.numerics, point=p)
        failed = field_step(self.c, self.batch, self.methods['gd_raw'], 1e18, self.state, self.numerics, point=p)
        for result in (fresh, reused, dense, failed):
            t = result.diagnostics['timing_ns']
            self.assertEqual(set(t), {'gradient', 'objective_trial', 'context', 'total'})
            self.assertTrue(all(type(x) is int and x >= 0 for x in t.values()))
            self.assertEqual(t['total'], t['gradient']+t['objective_trial']+t['context'])
            if result.diagnostics['gradient_evaluations'] == 0:
                self.assertEqual(t['gradient'], 0)
            self.assertNotIn('timing_ns', result.state)
        assert_array_equal(product(fresh.circuit), product(reused.circuit))
        _, rewrite = rewrite_with_diagnostics(self.c, p, self.methods['right_raw'],
                                              np.diag([2., .5]), .5, self.numerics)
        self.assertEqual(set(rewrite['timing_ns']), {'rewrite', 'total'})
        self.assertEqual(rewrite['timing_ns']['rewrite'], rewrite['timing_ns']['total'])


if __name__ == '__main__':
    unittest.main()
