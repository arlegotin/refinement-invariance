"""Independent recurrence, Wolfe, budget and restart checks on tiny fixed data."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np

from rilo.trajectory_config import default_config
from rilo.trajectory_tasks import BatchView, RegressionTask
from rilo.trajectory_native import (NativeState, initial_native_state, native_step,
                                    lbfgs_direction, curvature_history,
                                    pack_native_state, restore_native_state,
                                    least_squares)


CONFIG = default_config(Path('.'), 'development', policy='legacy_capped')
NUMERICS = CONFIG['numerics']


def method(name, **changes):
    value = copy.deepcopy(next(m for m in CONFIG['method_configs'] if m['method_id'] == name))
    if name == 'dense_adam':
        value['rate'] = .03
    value.update(changes)
    return value


def batch():
    X = np.array([[1., 0., 1., -1.], [0., 2., 1., 1.]])
    return BatchView(X, np.array([[.5, -.8], [.2, 1.4]]) @ X)


class NativeTests(unittest.TestCase):
    def test_adam_two_steps_all_four_profiles_match_independent_recurrence(self):
        # Catches beta swaps, missing bias correction, epsilon placement and decay.
        data = batch()
        for b1 in (0., .9):
            for b2 in (.99, .999):
                with self.subTest(beta1=b1, beta2=b2):
                    cfg = method('dense_adam', beta1=b1, beta2=b2)
                    expected = np.eye(2); m = np.zeros((2, 2)); v = m.copy()
                    state = initial_native_state(expected, cfg, NUMERICS)
                    for t in (1, 2):
                        G = (expected @ data.X-data.Y) @ data.X.T/4
                        m = b1*m+(1-b1)*G
                        v = b2*v+(1-b2)*G*G
                        expected = expected-.03*(m/(1-b1**t))/(np.sqrt(v/(1-b2**t))+1e-8)
                        result = native_step(state.W, data, cfg, state, NUMERICS, remaining_gradients=8)
                        np.testing.assert_allclose(result.W, expected, rtol=1e-14, atol=1e-15)
                        np.testing.assert_allclose(result.state.first_moment, m, rtol=1e-14)
                        np.testing.assert_allclose(result.state.second_moment, v, rtol=1e-14)
                        self.assertEqual(result.state.accepted_updates, t)
                        self.assertEqual(result.diagnostics['gradient_evaluations'], 1)
                        self.assertEqual(result.diagnostics['combined_evaluations'], 1)
                        self.assertEqual(result.diagnostics['objective_only_evaluations'], 1)
                        self.assertEqual(result.diagnostics['acceptance_gradient_evaluations'], 1)
                        state = result.state

    def test_adam_failed_nonfinite_proposal_is_one_transaction_without_backtracking(self):
        cfg = method('dense_adam', rate=1.7e308)
        data = BatchView(np.eye(2), -np.eye(2))
        state = initial_native_state(np.full((2, 2), -1.7e308), cfg, NUMERICS)
        # A finite cached ordinary point isolates proposal overflow from input loss.
        from rilo.trajectory_steps import TrainingPoint, batch_hash
        point = TrainingPoint(state.W, 1., np.ones((2, 2)), batch_hash(data))
        state = replace(state, point=point)
        result = native_step(state.W, data, cfg, state, NUMERICS, remaining_gradients=8)
        self.assertFalse(result.diagnostics['accepted'])
        self.assertEqual(result.diagnostics['status'], 'numerical_unresolved')
        self.assertEqual(result.diagnostics['trial_count'], 1)
        self.assertEqual(result.state.accepted_updates, 0)
        np.testing.assert_array_equal(result.state.first_moment, state.first_moment)
        np.testing.assert_array_equal(result.state.second_moment, state.second_moment)
        np.testing.assert_array_equal(result.W, state.W)

    def test_integer_zero_beta_profile_accepted_by_runtime_config_trains_identically(self):
        # The runtime configuration explicitly admits integer beta1=0.
        W = np.eye(2); data = batch(); a_cfg = method('dense_adam', beta1=0)
        b_cfg = method('dense_adam', beta1=0.)
        a = native_step(W, data, a_cfg, initial_native_state(W, a_cfg, NUMERICS), NUMERICS,
                        remaining_gradients=8)
        b = native_step(W, data, b_cfg, initial_native_state(W, b_cfg, NUMERICS), NUMERICS,
                        remaining_gradients=8)
        np.testing.assert_array_equal(a.W, b.W)

    def test_two_loop_direction_matches_independently_formed_inverse_bfgs(self):
        s = (np.array([[1., .3], [0., -.2]]), np.array([[.2, -.1], [.4, .1]]))
        A = np.diag([1., 2., 3., 4.])
        y = tuple((A @ p.ravel()).reshape(2, 2) for p in s)
        H = np.eye(4)*(np.vdot(s[-1], y[-1])/np.vdot(y[-1], y[-1]))
        for si, yi in zip(s, y):
            u, v = si.ravel(), yi.ravel(); rho = 1/(u @ v)
            H = (np.eye(4)-rho*np.outer(u, v)) @ H @ (np.eye(4)-rho*np.outer(v, u))+rho*np.outer(u, u)
        G = np.array([[.7, -.2], [.4, 1.]])
        np.testing.assert_allclose(lbfgs_direction(G, s, y).ravel(), -H @ G.ravel(), rtol=1e-14)
        np.testing.assert_array_equal(lbfgs_direction(G, (), ()), -G)

    def test_curvature_skip_keeps_existing_history_and_retains_only_latest_ten(self):
        s = np.array([[1., 0.], [0., 0.]])
        y = np.array([[1e-14, 1.], [0., 0.]])
        ss, ys, skipped = curvature_history((s,), (s,), s, y)
        self.assertTrue(skipped)
        np.testing.assert_array_equal(ss[0], s)
        for i in range(11):
            ss, ys, skipped = curvature_history(ss, ys, (i+2)*s, 2*(i+2)*s)
            self.assertFalse(skipped)
        self.assertEqual(len(ss), 10)
        np.testing.assert_array_equal(ss[0], 3*s)

    def test_lbfgs_strong_wolfe_and_counts_every_actual_call(self):
        cfg = method('dense_lbfgs'); data = batch(); W = np.eye(2)
        state = initial_native_state(W, cfg, NUMERICS)
        from rilo import trajectory_native as native
        with patch.object(native, 'regression_loss_grad', wraps=native.regression_loss_grad) as combined, \
             patch.object(native, 'regression_loss', wraps=native.regression_loss) as objectives:
            result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=8)
        self.assertTrue(result.diagnostics['accepted'])
        G0 = (W @ data.X-data.Y) @ data.X.T/4
        loss0 = np.sum((W @ data.X-data.Y)**2)/8
        G1 = (result.W @ data.X-data.Y) @ data.X.T/4
        loss1 = np.sum((result.W @ data.X-data.Y)**2)/8
        alpha = result.diagnostics['alpha']; p = result.direction
        self.assertLessEqual(loss1, loss0+1e-4*alpha*np.vdot(G0, p))
        self.assertLessEqual(abs(np.vdot(G1, p)), .9*abs(np.vdot(G0, p)))
        self.assertEqual(result.diagnostics['gradient_evaluations'], combined.call_count)
        self.assertEqual(result.diagnostics['combined_evaluations'], combined.call_count)
        self.assertEqual(result.diagnostics['objective_only_evaluations'], objectives.call_count)
        self.assertEqual(result.diagnostics['objective_evaluations'], combined.call_count+objectives.call_count)
        self.assertEqual(result.diagnostics['acceptance_gradient_evaluations'], combined.call_count)
        self.assertEqual(state.accepted_updates, 0)
        np.testing.assert_array_equal(state.W, W)

    def test_lbfgs_hard_cap_preserves_last_accepted_model_at_every_trial_budget(self):
        cfg = method('dense_lbfgs'); data = batch(); W = np.eye(2)
        state = initial_native_state(W, cfg, NUMERICS)
        for cap in (0, 1):
            result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=cap)
            self.assertFalse(result.diagnostics['accepted'])
            self.assertEqual(result.diagnostics['status'], 'budget_exhausted')
            self.assertEqual(result.diagnostics['gradient_evaluations'], cap)
            self.assertIsNone(result.diagnostics['acceptance_gradient_evaluations'])
            np.testing.assert_array_equal(result.W, W)
            self.assertEqual(result.state.accepted_updates, 0)
        accepted = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=8)
        boundary = accepted.diagnostics['acceptance_gradient_evaluations']
        for cap in range(boundary+1):
            capped = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=cap)
            self.assertEqual(capped.diagnostics['accepted'], cap == boundary)
            np.testing.assert_array_equal(capped.W, W if cap < boundary else accepted.W)

    def test_lbfgs_abort_after_accepted_state_retains_history_cache_and_counts_work(self):
        cfg = method('dense_lbfgs'); data = batch()
        first = native_step(np.eye(2), data, cfg, initial_native_state(np.eye(2), cfg, NUMERICS), NUMERICS,
                            remaining_gradients=8)
        from rilo import trajectory_native as native
        # A short descent direction fails curvature at alpha=1 and requires
        # another actual gradient after expansion; the real Wolfe search runs.
        real = native.lbfgs_direction
        with patch.object(native, 'lbfgs_direction', side_effect=lambda *args: .001*real(*args)):
            result = native_step(first.W, data, cfg, first.state, NUMERICS, remaining_gradients=1)
        self.assertEqual(result.diagnostics['status'], 'budget_exhausted')
        self.assertEqual(result.diagnostics['gradient_evaluations'], 1)
        self.assertTrue(result.diagnostics['current_gradient_reused'])
        np.testing.assert_array_equal(result.W, first.W)
        np.testing.assert_array_equal(result.state.history_s[0], first.state.history_s[0])
        np.testing.assert_array_equal(result.state.point.G, first.state.point.G)

    def test_non_descent_lbfgs_direction_has_no_gradient_fallback(self):
        cfg = method('dense_lbfgs'); data = batch(); W = np.eye(2)
        state = initial_native_state(W, cfg, NUMERICS)
        G = (W @ data.X-data.Y) @ data.X.T/4
        with patch('rilo.trajectory_native.lbfgs_direction', return_value=G):
            result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=8)
        self.assertEqual(result.diagnostics['status'], 'non_descent_direction')
        self.assertFalse(result.diagnostics['accepted'])
        np.testing.assert_array_equal(result.W, W)

    def test_state_codec_resume_preserves_full_history_and_next_accepted_state(self):
        cfg = method('dense_lbfgs'); data = batch()
        result = native_step(np.eye(2), data, cfg, initial_native_state(np.eye(2), cfg, NUMERICS), NUMERICS,
                             remaining_gradients=8)
        metadata, arrays = pack_native_state(result.state)
        json.dumps(metadata, allow_nan=False)
        restored = restore_native_state(metadata, arrays)
        self.assertFalse(arrays.flags.writeable)
        self.assertFalse(restored.W.flags.writeable)
        self.assertFalse(np.shares_memory(restored.history_y[0], arrays))
        expected = native_step(result.W, data, cfg, result.state, NUMERICS, remaining_gradients=8)
        actual = native_step(restored.W, data, cfg, restored, NUMERICS, remaining_gradients=8)
        np.testing.assert_array_equal(expected.W, actual.W)
        em, ea = pack_native_state(expected.state); am, aa = pack_native_state(actual.state)
        self.assertEqual(em, am); np.testing.assert_array_equal(ea, aa)
        self.assertEqual(actual.diagnostics['gradient_evaluations'], expected.diagnostics['gradient_evaluations'])
        self.assertTrue(actual.diagnostics['current_gradient_reused'])

    def test_adam_codec_resume_preserves_moments_and_bias_counter(self):
        cfg = method('dense_adam'); data = batch()
        first = native_step(np.eye(2), data, cfg, initial_native_state(np.eye(2), cfg, NUMERICS), NUMERICS,
                            remaining_gradients=8)
        restored = restore_native_state(*pack_native_state(first.state))
        a = native_step(first.W, data, cfg, first.state, NUMERICS, remaining_gradients=8)
        b = native_step(restored.W, data, cfg, restored, NUMERICS, remaining_gradients=8)
        np.testing.assert_array_equal(a.W, b.W)
        np.testing.assert_array_equal(a.state.second_moment, b.state.second_moment)

    def test_full_ten_pair_history_codec_preserves_order_and_next_update(self):
        cfg = method('dense_lbfgs'); data = batch(); W = np.eye(2)
        first = native_step(W, data, cfg, initial_native_state(W, cfg, NUMERICS), NUMERICS,
                            remaining_gradients=8)
        ss = tuple(np.array([[1., .01*i], [.03*i, .5]]) for i in range(10))
        ys = tuple(np.array([[2., .01*i], [.06*i, 1.5]]) for i in range(10))
        state = replace(first.state, accepted_updates=10, history_s=ss, history_y=ys)
        restored = restore_native_state(*pack_native_state(state))
        self.assertEqual(len(restored.history_s), 10)
        for got, want in zip(restored.history_y, ys):
            np.testing.assert_array_equal(got, want)
        a = native_step(state.W, data, cfg, state, NUMERICS, remaining_gradients=8)
        b = native_step(restored.W, data, cfg, restored, NUMERICS, remaining_gradients=8)
        self.assertTrue(a.diagnostics['accepted'])
        np.testing.assert_array_equal(a.W, b.W)
        self.assertEqual(len(a.state.history_s), 10)
        np.testing.assert_array_equal(a.state.history_s[0], ss[1])
        am, aa = pack_native_state(a.state); bm, ba = pack_native_state(b.state)
        self.assertEqual(am, bm); np.testing.assert_array_equal(aa, ba)

    def test_wolfe_failure_retains_prior_state_and_reports_performed_work(self):
        cfg = method('dense_lbfgs'); data = batch(); W = np.eye(2)
        state = initial_native_state(W, cfg, NUMERICS)
        from rilo import trajectory_native as native
        real = native.lbfgs_direction
        with patch.object(native, 'lbfgs_direction', side_effect=lambda *args: 1e-8*real(*args)):
            result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=128)
        self.assertEqual(result.diagnostics['status'], 'wolfe_failure')
        self.assertFalse(result.diagnostics['accepted'])
        self.assertTrue(result.diagnostics['line_search_warnings'])
        self.assertGreater(result.diagnostics['gradient_evaluations'], 1)
        self.assertEqual(result.state.accepted_updates, 0)
        np.testing.assert_array_equal(result.W, W)

    def test_nonfinite_current_gradient_and_adam_moment_failures_are_counted_and_pure(self):
        cfg = method('dense_adam'); W = np.eye(2)
        for data, initial in ((BatchView(np.eye(2), np.zeros((2, 2))), np.full((2, 2), 1e308)),
                              (BatchView(1e155*np.eye(2), np.ones((2, 2))), np.zeros((2, 2)))):
            state = initial_native_state(initial, cfg, NUMERICS)
            with np.errstate(all='raise'):
                result = native_step(initial, data, cfg, state, NUMERICS, remaining_gradients=8)
            self.assertEqual(result.diagnostics['status'], 'numerical_unresolved')
            self.assertEqual(result.diagnostics['combined_evaluations'], 1)
            self.assertEqual(result.diagnostics['gradient_evaluations'], 1)
            self.assertEqual(result.diagnostics['objective_only_evaluations'], 0)
            self.assertEqual(result.state.accepted_updates, 0)
            np.testing.assert_array_equal(result.state.first_moment, state.first_moment)
            json.dumps(result.diagnostics, allow_nan=False)

    def test_nonfinite_endpoint_diagnostics_are_rejected_as_numerical_failure(self):
        # Finite inputs can overflow a singular-value calculation; finite JSON
        # must survive without trying to attach infinity to a failed result.
        cfg = method('dense_adam'); data = batch(); W = np.eye(2)
        from rilo import trajectory_native as native
        with patch.object(native.np.linalg, 'svd', return_value=np.array([np.inf, 1.])):
            result = native_step(W, data, cfg, initial_native_state(W, cfg, NUMERICS), NUMERICS,
                                 remaining_gradients=8)
        self.assertEqual(result.diagnostics['status'], 'numerical_unresolved')
        self.assertFalse(result.diagnostics['accepted'])
        json.dumps(result.diagnostics, allow_nan=False)

    def test_codec_and_invocations_reject_invalid_shape_dtype_version_config_and_batch(self):
        cfg = method('dense_adam'); state = initial_native_state(np.eye(2), cfg, NUMERICS)
        metadata, arrays = pack_native_state(state)
        for bad in (arrays[:-1], arrays.astype(np.float32), arrays.reshape(3, 4), np.full(arrays.shape, np.nan)):
            with self.assertRaises(ValueError):
                restore_native_state(metadata, bad)
        for key, value in (('schema_version', 2), ('dimension', True), ('accepted_updates', -1), ('extra', 1)):
            corrupted = dict(metadata, **{key:value})
            with self.assertRaises(ValueError):
                restore_native_state(corrupted, arrays)
        for cap in (-1, True, 1.5, 129):
            with self.assertRaises(ValueError):
                native_step(state.W, batch(), cfg, state, NUMERICS, remaining_gradients=cap)
        with self.assertRaises(ValueError):
            native_step(state.W, batch(), method('dense_adam', beta1=0.), state, NUMERICS, remaining_gradients=8)
        with self.assertRaises(ValueError):
            native_step(np.zeros((2, 2)), batch(), cfg, state, NUMERICS, remaining_gradients=8)
        with self.assertRaises(ValueError):
            initial_native_state(np.eye(2), method('dense_adam', beta1=.5), NUMERICS)

    def test_cached_gradient_cannot_be_reused_for_different_batch(self):
        cfg = method('dense_lbfgs'); data = batch()
        first = native_step(np.eye(2), data, cfg, initial_native_state(np.eye(2), cfg, NUMERICS), NUMERICS,
                            remaining_gradients=8)
        changed = BatchView(data.X, data.Y+1)
        with self.assertRaises(ValueError):
            native_step(first.W, changed, cfg, first.state, NUMERICS, remaining_gradients=8)

    def test_direct_drivers_fit_full_rank_data_and_accept_singular_solution(self):
        X = np.array([[1., 0., 1.], [0., 1., 2.]])
        target = np.array([[1., 2.], [0., 0.]])
        data = BatchView(X, target @ X)
        for driver in ('gelsy', 'gelsd'):
            result = least_squares(data, driver)
            np.testing.assert_allclose(result.W, target, atol=2e-15)
            self.assertEqual(result.metadata['rank'], 2)
            self.assertEqual(result.metadata['cond'], 1e-12)
            self.assertLess(result.metadata['loss'], 1e-28)
            self.assertTrue(result.metadata['endpoint']['singular'])
            self.assertEqual(result.metadata['gradient_evaluations'], 0)

    def test_direct_rank_cutoff_reports_rank_deficient_design_without_normal_equations(self):
        X = np.diag([1., 1e-14]); data = BatchView(X, np.eye(2) @ X)
        for driver in ('gelsy', 'gelsd'):
            result = least_squares(data, driver)
            self.assertEqual(result.metadata['rank'], 1)
            np.testing.assert_allclose(result.W, np.diag([1., 0.]), atol=1e-15)
        with self.assertRaises(ValueError):
            least_squares(data, 'normal_equations')

    def test_learner_isolation_and_dense_singular_domain(self):
        data = batch()
        task = RegressionTask(np.tile(data.X, 2), np.tile(data.Y, 2), np.eye(2), np.eye(2), 0.)
        with patch('rilo.trajectory_tasks.population_risk', side_effect=AssertionError('oracle leaked')):
            for name in ('dense_adam', 'dense_lbfgs'):
                cfg = method(name); W = np.zeros((2, 2))
                result = native_step(W, data, cfg, initial_native_state(W, cfg, NUMERICS), NUMERICS,
                                     remaining_gradients=8)
                self.assertTrue(result.diagnostics['accepted'])
                with self.assertRaises(ValueError):
                    native_step(W, task, cfg, initial_native_state(W, cfg, NUMERICS), NUMERICS,
                                remaining_gradients=8)
            for driver in ('gelsy', 'gelsd'):
                self.assertTrue(np.isfinite(least_squares(data, driver).W).all())
                with self.assertRaises(ValueError):
                    least_squares(task, driver)

    def test_convergence_preserves_accepted_state_and_never_spends_phantom_gradients(self):
        data = BatchView(np.eye(2), np.eye(2)); W = np.eye(2)
        for name in ('dense_adam', 'dense_lbfgs'):
            cfg = method(name); state = initial_native_state(W, cfg, NUMERICS)
            result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=8)
            self.assertEqual(result.diagnostics['status'], 'converged')
            self.assertEqual(result.diagnostics['gradient_evaluations'], 1)
            self.assertEqual(result.state.accepted_updates, 0)
            self.assertIsNone(result.diagnostics['acceptance_gradient_evaluations'])

    def test_adam_rounding_plateau_is_not_useful_convergence_or_an_accepted_update(self):
        cfg = method('dense_adam', rate=1e-320); W = np.ones((2, 2)); data = batch()
        state = initial_native_state(W, cfg, NUMERICS)
        result = native_step(W, data, cfg, state, NUMERICS, remaining_gradients=8)
        self.assertEqual(result.diagnostics['status'], 'numerical_plateau')
        self.assertFalse(result.diagnostics['accepted'])
        self.assertGreater(result.diagnostics['gradient_norm'], result.diagnostics['convergence_tolerance'])
        self.assertEqual(result.state.accepted_updates, 0)

    def test_timings_are_disjoint_nonnegative_observations_and_diagnostics_finite_json(self):
        for name in ('dense_adam', 'dense_lbfgs'):
            cfg = method(name); W = np.eye(2)
            result = native_step(W, batch(), cfg, initial_native_state(W, cfg, NUMERICS), NUMERICS,
                                 remaining_gradients=8)
            json.dumps(result.diagnostics, allow_nan=False)
            clock = result.diagnostics['timing_ns']
            self.assertEqual(set(clock), {'gradient', 'objective_trial', 'context', 'total'})
            self.assertTrue(all(type(t) is int and t >= 0 for t in clock.values()))
            self.assertEqual(clock['total'], clock['gradient']+clock['objective_trial']+clock['context'])
            if name == 'dense_lbfgs':
                second = native_step(result.W, batch(), cfg, result.state, NUMERICS, remaining_gradients=0)
                self.assertEqual(second.diagnostics['timing_ns']['gradient'], 0)
        for driver in ('gelsy', 'gelsd'):
            clock = least_squares(batch(), driver).metadata['timing_ns']
            self.assertEqual(clock['total'], clock['gradient']+clock['objective_trial']+clock['context'])
            self.assertEqual(clock['gradient'], 0)


if __name__ == '__main__':
    unittest.main()
