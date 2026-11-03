"""Trajectory evidence is complete, bounded and recovered only through committed refs."""
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from rilo import artifacts
from rilo.artifacts import RowKey, SuiteKey, SuiteStore, IntegrityError
from rilo.circuits import Circuit
from rilo.trajectory_artifacts import (publish_curve_chunk, validate_curve_chain,
    load_curve_chunk, publish_task_case, load_task_case, publish_terminal_state,
    load_terminal_state, pack_model_state, restore_model_state,
    save_twin_state, restore_twin_state, validate_trajectory_rows)
from rilo.trajectory_native import initial_native_state, native_step
from rilo.trajectory_tasks import generate_regression_case
from rilo.provenance import digest, build_provenance
from tests.test_artifacts import provenance, fixture as field_fixture
from tests.test_trajectory_config import fixture_config

ARMS = ('rewritten', 'unrewritten')


def record(arm, budget, elapsed=10):
    return dict(arm=arm, budget=budget, loss=1., total_risk=2., excess_risk=2.,
                gradient_norm=None, metrics_failure_reason=None, diagnostics={}, elapsed_ns=elapsed)


def cost(gradients=1):
    return dict(elapsed_ns=10, gradient_evaluations=gradients,
                combined_evaluations=gradients, objective_only_evaluations=0,
                objective_evaluations=gradients, rejected_trials=0,
                recovery_elapsed_ns=0, replayed_gradient_evaluations=0)


class TrajectoryArtifactTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = fixture_config(self.root)
        self.provenance = provenance() | dict(row_schema='trajectory_v1', configuration_hash=digest(self.config))
        self.key = RowKey(11, 0, 'trajectories', 21, 'tr-s000-d0', 'gd_raw', 0)
        self.suite = SuiteKey(11, 0, 'trajectories', 21)
        self.case = generate_regression_case(self.config, dict(run_id=11, replication_id=0,
            stage='development', suite_id=21, stratum_id=0, data_repetition_id=0))
        self.task_ref = publish_task_case(self.root, self.case, self.provenance)
        self.optimizer = dict(schema_version=1, accepted_updates=0, numerics=self.config['numerics'])
        self.circuit = Circuit([np.eye(2), np.eye(2)], [.5, .5])

    def row(self, key=None, failure=False):
        key = key or self.key
        row = key.to_json() | dict(row_schema='trajectory_v1', provenance=self.provenance,
            task_ref=self.task_ref, horizon=8, status='failure' if failure else 'ok',
            failure_reason='failed solve' if failure else None)
        if key.method_id.startswith('least_squares_'):
            row.update(kind='direct', attempts=1, outer_elapsed_ns=12,
                gradient_evaluations=0, terminal_ref=None, metrics=None, solver_metadata=None)
            return row
        refs = {arm: publish_terminal_state(self.root, key, arm, self.provenance,
            self.circuit, self.optimizer) for arm in ARMS}
        records = [record(arm, k) for arm in ARMS for k in range(1, 9)]
        tail = publish_curve_chunk(self.root, key, 0, None, records,
                                   np.repeat(np.eye(2)[None], 16, axis=0))
        row.update(kind='pair', curve_tail=tail, arms={arm: dict(status='budget_exhausted',
            failure_reason=None, gradient_evaluations=8, curve_points=8,
            terminal_ref=refs[arm], cost=cost(8), diagnostics={}) for arm in ARMS})
        return row

    def checkpoint(self, tail=None, pending=None):
        metadata, vector = pack_model_state(self.circuit, self.optimizer)
        records = pending or []
        return dict(schema_version=1, kind='twin_state_v1', row_schema='trajectory_v1',
            provenance=self.provenance, key=self.key.to_json(), task_ref=self.task_ref,
            models={arm: metadata for arm in ARMS},
            progress={arm: dict(gradient_evaluations=0, curve_points=0, event_index=0,
                status='running', failure_reason=None, diagnostics={}) for arm in ARMS},
            costs={arm: cost(0) for arm in ARMS}, active_arm='rewritten',
            rng_states={'rewrite': np.random.PCG64(112).state}, curve_tail=tail,
            next_sequence=0 if tail is None else 1, pending_records=records), {
                'rewritten': vector, 'unrewritten': vector.copy(),
                'pending_products': np.repeat(np.eye(2)[None], len(records), axis=0)}

    def test_pair_and_direct_failures_are_complete_without_measurement_fields(self):
        pair = self.row(); direct_key = replace(self.key, method_id='least_squares_qr')
        direct = self.row(direct_key, failure=True)
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            store.commit_suite(self.suite, [pair, direct], {self.key, direct_key})
            self.assertEqual(store.load_suite(self.suite), [pair, direct])
            self.assertEqual(store.recover()['completed_suites'], 1)
            self.assertNotIn('r', pair); self.assertNotIn('gradient_norm', direct)
            self.assertIsNone(direct['terminal_ref']); self.assertIsNone(direct['solver_metadata'])
            self.assertEqual(store.recover()['row_schema'], 'trajectory_v1')

    def test_rows_reject_missing_extra_conflicting_and_invented_failure_observations(self):
        row = self.row()
        mutations = [lambda r: r.update(r=0), lambda r: r.update(status='pending'),
            lambda r: r.update(mass_id=1), lambda r: r.update(kind='direct'),
            lambda r: r['arms']['rewritten'].update(curve_points=7),
            lambda r: r['arms']['rewritten'].update(status='numerical_unresolved'),
            lambda r: r['arms']['rewritten'].update(extra=0),
            lambda r: r.update(provenance=provenance())]
        for mutate in mutations:
            changed = copy.deepcopy(row); mutate(changed)
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                validate_trajectory_rows([changed], {self.key}, self.provenance)
        for rows in ([], [row, row]):
            with self.assertRaises(ValueError): validate_trajectory_rows(rows, {self.key}, self.provenance)
        direct_key = replace(self.key, method_id='least_squares_svd')
        for field, value in [('metrics', {'loss': 0., 'total_risk': 0., 'excess_risk': 0., 'rank': 2}),
                             ('failure_reason', None), ('attempts', 0), ('gradient_evaluations', 1),
                             ('solver_metadata', {}), ('terminal_ref', row['arms']['rewritten']['terminal_ref'])]:
            direct = self.row(direct_key, failure=True); direct[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_trajectory_rows([direct], {direct_key}, self.provenance)

    def test_curve_chain_integrity_and_orphans_are_not_adopted(self):
        first = publish_curve_chunk(self.root, self.key, 0, None, [record('rewritten', 1)], np.eye(2)[None])
        orphan = publish_curve_chunk(self.root, self.key, 1, first, [record('rewritten', 2, 20)], (2*np.eye(2))[None])
        replay = publish_curve_chunk(self.root, self.key, 1, first, [record('rewritten', 2, 30)], (2*np.eye(2))[None])
        self.assertNotEqual(orphan, replay)
        self.assertEqual(validate_curve_chain(self.root, first, self.key)['point_counts'], {'rewritten': 1, 'unrewritten': 0})
        self.assertEqual(validate_curve_chain(self.root, replay, self.key)['chunks'], [first, replay])
        np.testing.assert_array_equal(load_curve_chunk(self.root, replay, self.key)[1][0], 2*np.eye(2))
        for sequence, previous, records in [(2, first, [record('rewritten', 2)]),
                                          (1, first, [record('rewritten', 3)])]:
            with self.assertRaises(ValueError):
                publish_curve_chunk(self.root, self.key, sequence, previous, records, np.eye(2)[None])
        with self.assertRaises(IntegrityError): validate_curve_chain(self.root, replay, replace(self.key, suite_id=22))
        path = self.root/replay['path']; path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(IntegrityError): validate_curve_chain(self.root, replay, self.key)

    def test_curve_and_evidence_missing_arrays_fail_before_suite_publication(self):
        row = self.row()
        payload = json.loads((self.root/row['arms']['rewritten']['terminal_ref']['path']).read_text())['payload']
        (self.root/payload['arrays']['model']['path']).unlink()
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            with self.assertRaises(IntegrityError): store.commit_suite(self.suite, [row], {self.key})
            self.assertEqual(list((self.root/'suites').glob('*.json')), [])
        with self.assertRaises(IntegrityError): load_terminal_state(self.root, row['arms']['rewritten']['terminal_ref'], self.key, 'unrewritten', self.provenance)

    def test_saved_task_evidence_reconstructs_without_generating(self):
        with patch('rilo.trajectory_tasks.generate_regression_case', side_effect=AssertionError('no draws')):
            case = load_task_case(self.root, self.task_ref, self.key, self.provenance)
        np.testing.assert_array_equal(case.task.X, self.case.task.X)
        np.testing.assert_array_equal(case.task.T, self.case.task.T)
        self.assertEqual(case.descriptor, self.case.descriptor)
        with self.assertRaises(IntegrityError): load_task_case(self.root, self.task_ref, replace(self.key, case_id='tr-s003-d0'), self.provenance)
        payload = json.loads((self.root/self.task_ref['path']).read_text())['payload']
        (self.root/payload['arrays']['T']['path']).write_bytes(b'bad')
        with self.assertRaises(IntegrityError): load_task_case(self.root, self.task_ref, self.key, self.provenance)

    def test_typed_factor_adam_lbfgs_and_dense_state_roundtrip(self):
        for model, optimizer in [(self.circuit, self.optimizer), (np.zeros((2, 2)), self.optimizer)]:
            metadata, vector = pack_model_state(model, optimizer)
            restored, state = restore_model_state(metadata, vector)
            self.assertEqual(state, optimizer)
            if isinstance(model, Circuit):
                np.testing.assert_array_equal(restored.masses, [.5, .5])
                np.testing.assert_array_equal(restored.factors[0], np.eye(2))
            else: np.testing.assert_array_equal(restored, model)
        for mid in ('dense_adam', 'dense_lbfgs'):
            method = next(m for m in self.config['method_configs'] if m['method_id'] == mid)
            state = initial_native_state(np.eye(2), method, self.config['numerics'])
            state = native_step(state.W, self.case.task.batch_view(), method, state,
                                self.config['numerics'], remaining_gradients=8).state
            meta, vector = pack_model_state(state)
            restored, optimizer = restore_model_state(meta, vector)
            self.assertIsNone(optimizer)
            self.assertEqual(restored.accepted_updates, state.accepted_updates)
            np.testing.assert_array_equal(restored.W, state.W)
            if mid == 'dense_adam':
                np.testing.assert_array_equal(restored.first_moment, state.first_moment)
                np.testing.assert_array_equal(restored.second_moment, state.second_moment)
            else:
                self.assertEqual(len(restored.history_s), len(state.history_s))
                for a, b in zip(restored.history_y, state.history_y): np.testing.assert_array_equal(a, b)
                np.testing.assert_array_equal(restored.point.G, state.point.G)
            with self.assertRaises(ValueError): restore_model_state(meta, vector.astype(np.float32))

    def test_checkpoint_bounds_exact_rng_and_configuration_binding(self):
        state, arrays = self.checkpoint()
        path = self.root/'live.json'; save_twin_state(path, state, arrays)
        restored, loaded = restore_twin_state(path, self.provenance, self.config)
        self.assertEqual(restored, state)
        self.assertGreater(restored['rng_states']['rewrite']['state']['state'], 2**53)
        self.assertEqual(set(loaded), {'rewritten', 'unrewritten', 'pending_products'})
        for field, value in [('pending_records', [record('rewritten', k) for k in range(1, 66)]),
                             ('history', []), ('row_schema', 'field_v1')]:
            bad = copy.deepcopy(state); bad[field] = value
            with self.assertRaises(ValueError): save_twin_state(path, bad, arrays)
        changed = copy.deepcopy(self.config); changed['method_configs'][0]['rate'] *= 2
        with self.assertRaises(IntegrityError): restore_twin_state(path, self.provenance, changed)
        for _ in range(4): save_twin_state(path, state, arrays)
        self.assertEqual(load_task_case(self.root, self.task_ref, self.key, self.provenance).descriptor, self.case.descriptor)

    def test_checkpoint_replacement_crash_preserves_old_chain_and_replay(self):
        state, arrays = self.checkpoint(); path = self.root/'live.json'
        save_twin_state(path, state, arrays)
        tail = publish_curve_chunk(self.root, self.key, 0, None, [record('rewritten', 1)], np.eye(2)[None])
        advanced = copy.deepcopy(state); advanced.update(curve_tail=tail, next_sequence=1)
        advanced['progress']['rewritten'].update(gradient_evaluations=1, curve_points=1)
        advanced['costs']['rewritten'] = cost(1)
        real = artifacts._atomic_write
        def crash(target, raw, **kwargs):
            if target == path: raise RuntimeError('before replacement')
            return real(target, raw, **kwargs)
        with patch('rilo.artifacts._atomic_write', side_effect=crash), self.assertRaises(RuntimeError):
            save_twin_state(path, advanced, arrays)
        restored, _ = restore_twin_state(path, self.provenance, self.config)
        self.assertIsNone(restored['curve_tail'])
        replay = publish_curve_chunk(self.root, self.key, 0, None, [record('rewritten', 1, 99)], np.eye(2)[None])
        advanced['curve_tail'] = replay; save_twin_state(path, advanced, arrays)
        restored, _ = restore_twin_state(path, self.provenance, self.config)
        self.assertEqual(restored['curve_tail'], replay); self.assertNotEqual(tail, replay)

    def test_suite_and_manifest_crash_recovery_counts_exactly_once(self):
        row = self.row()
        for after in (False, True):
            # Reuse identical immutable evidence and remove only the suite index for each crash window.
            with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
                real = artifacts._atomic_write
                def crash(path, raw, **kwargs):
                    if path == store.manifest_path:
                        if after: real(path, raw, **kwargs)
                        raise RuntimeError('manifest boundary')
                    return real(path, raw, **kwargs)
                with patch('rilo.artifacts._atomic_write', side_effect=crash), self.assertRaises(RuntimeError):
                    store.commit_suite(self.suite, [row], {self.key})
            with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as recovered:
                self.assertEqual(recovered.recover()['completed_suites'], 1)
                self.assertEqual(recovered.load_suite(self.suite), [row])
            for path in (self.root/'suites').glob('*.json'): path.unlink()
            (self.root/'manifest.json').unlink()

    def test_direct_success_and_partial_pair_failure_preserve_evidence(self):
        from rilo.trajectory_native import least_squares
        from rilo.trajectory_tasks import population_risk, population_excess_risk
        key = replace(self.key, method_id='least_squares_svd')
        result = least_squares(self.case.task.batch_view(), 'gelsd')
        row = self.row(key, failure=True)
        row.update(status='ok', failure_reason=None,
            outer_elapsed_ns=result.metadata['timing_ns']['total']+1,
            terminal_ref=publish_terminal_state(self.root, key, 'direct', self.provenance, result.W),
            solver_metadata=result.metadata,
            metrics=dict(loss=result.metadata['loss'], rank=result.metadata['rank'],
                         total_risk=population_risk(result.W, self.case.task),
                         excess_risk=population_excess_risk(result.W, self.case.task)))
        pair = self.row(); pair.update(status='failure', failure_reason='retained plateau')
        pair['curve_tail'] = publish_curve_chunk(self.root, self.key, 0, None,
            [record('rewritten', 1)], np.eye(2)[None])
        for arm, count in [('rewritten', 1), ('unrewritten', 0)]:
            pair['arms'][arm].update(status='numerical_plateau', failure_reason='unchanged product',
                gradient_evaluations=count, curve_points=count, cost=cost(count))
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            store.commit_suite(self.suite, [pair, row], {self.key, key})
            self.assertEqual(len(store.load_suite(self.suite)), 2)

    def test_completed_arm_cannot_invent_unspent_nonconverged_curve(self):
        row = self.row()
        row['arms']['rewritten'].update(status='completed', gradient_evaluations=0, cost=cost(0))
        with self.assertRaises(ValueError): validate_trajectory_rows([row], {self.key}, self.provenance)

    def test_checkpoint_rejects_unbounded_or_conflicting_progress_and_model_updates(self):
        state, arrays = self.checkpoint(); path = self.root/'live.json'
        mutations = [lambda s: s['progress']['rewritten'].update(gradient_evaluations=129),
            lambda s: s['progress']['rewritten'].update(event_index=1),
            lambda s: s['models']['rewritten']['optimizer_state'].update(accepted_updates=1, initial_gradient_norm=1.),
            lambda s: s['progress']['rewritten'].update(status='completed'),
            lambda s: s['rng_states']['rewrite']['state'].update(state=1.25)]
        for index, mutate in enumerate(mutations):
            changed = copy.deepcopy(state); mutate(changed)
            with self.subTest(mutation=index), self.assertRaises(ValueError): save_twin_state(path, changed, arrays)

    def test_maximum_pending_buffer_and_checkpoint_gc_do_not_delete_evidence(self):
        records = [record('rewritten', k) for k in range(1, 65)]
        state, arrays = self.checkpoint(pending=records)
        state['progress']['rewritten'].update(gradient_evaluations=64, curve_points=64)
        state['costs']['rewritten'] = cost(64)
        path = self.root/'live.json'; save_twin_state(path, state, arrays)
        terminal = publish_terminal_state(self.root, self.key, 'rewritten', self.provenance, self.circuit, self.optimizer)
        tail = publish_curve_chunk(self.root, self.key, 0, None, records, arrays['pending_products'])
        state.update(curve_tail=tail, next_sequence=1, pending_records=[])
        arrays['pending_products'] = np.empty((0, 2, 2), dtype=np.float64)
        for i in range(4):
            arrays['rewritten'] = arrays['rewritten'].copy()
            arrays['rewritten'][0] += .01
            save_twin_state(path, state, arrays)
        self.assertEqual(validate_curve_chain(self.root, tail, self.key)['point_counts']['rewritten'], 64)
        model, _ = load_terminal_state(self.root, terminal, self.key, 'rewritten', self.provenance)
        np.testing.assert_array_equal(model.factors[0], np.eye(2))
        # Latest and previous vectors plus shared unchanged arm/empty pending only.
        self.assertLessEqual(len(list(self.root.glob('checkpoint_arrays-*/*.npy'))), 4)
        state['pending_records'] = records+[record('rewritten', 65)]
        arrays['pending_products'] = np.repeat(np.eye(2)[None], 65, axis=0)
        with self.assertRaises(ValueError): save_twin_state(path, state, arrays)

    def test_native_full_history_and_moments_survive_actual_checkpoint(self):
        for mid in ('dense_adam', 'dense_lbfgs'):
            key = replace(self.key, method_id=mid)
            cfg = next(m for m in self.config['method_configs'] if m['method_id'] == mid)
            native = initial_native_state(np.eye(2), cfg, self.config['numerics'])
            if mid == 'dense_lbfgs':
                ss = tuple((i+1)*np.eye(2) for i in range(10))
                native = replace(native, accepted_updates=10, initial_gradient_norm=2.,
                                 history_s=ss, history_y=tuple(2*x for x in ss))
            else:
                native = replace(native, accepted_updates=10, initial_gradient_norm=2.,
                                 first_moment=np.full((2, 2), .125), second_moment=np.full((2, 2), .25))
            metadata, vector = pack_model_state(native)
            state, arrays = self.checkpoint(); state['key'] = key.to_json()
            for arm in ARMS:
                state['models'][arm] = metadata; arrays[arm] = vector
                state['progress'][arm].update(gradient_evaluations=10)
                state['costs'][arm] = cost(10)
            # Exercise durable vectors at the generic H128 bound; no scientific calls.
            path = self.root/(mid+'.json'); save_twin_state(path, state, arrays)
            saved, loaded = artifacts.load_checkpoint(path, self.provenance)
            restored, _ = restore_model_state(saved['models']['rewritten'], loaded['rewritten'])
            self.assertEqual(restored.accepted_updates, 10)
            if mid == 'dense_lbfgs':
                self.assertEqual(len(restored.history_s), 10)
                for i, (s, y) in enumerate(zip(restored.history_s, restored.history_y)):
                    np.testing.assert_array_equal(s, (i+1)*np.eye(2))
                    np.testing.assert_array_equal(y, 2*(i+1)*np.eye(2))
            else:
                np.testing.assert_array_equal(restored.first_moment, np.full((2, 2), .125))
                np.testing.assert_array_equal(restored.second_moment, np.full((2, 2), .25))

    def test_forged_content_addressed_chain_gaps_cycles_and_missing_arrays_reject(self):
        import rilo.trajectory_artifacts as ta
        first = publish_curve_chunk(self.root, self.key, 0, None, [record('rewritten', 1)], np.eye(2)[None])
        payload = json.loads((self.root/first['path']).read_bytes())['payload']
        for mutate in [lambda p: p.update(sequence=2),
                       lambda p: p['records'][0].update(budget=2),
                       lambda p: p.update(previous_ref=first),
                       lambda p: p['arrays']['products'].update(path='../../outside.npy')]:
            changed = copy.deepcopy(payload); mutate(changed)
            raw = json.dumps(dict(schema_version=1, kind='trajectory_curve_v1', payload=changed,
                sha256=hashlib.sha256(json.dumps(changed, sort_keys=True, separators=(',', ':')).encode()).hexdigest()),
                sort_keys=True, separators=(',', ':')).encode()
            digest_ = hashlib.sha256(raw).hexdigest()
            ref = dict(path=f'trajectory_curves/{digest_}.json', sha256=digest_)
            (self.root/ref['path']).write_bytes(raw)
            with self.assertRaises(IntegrityError): validate_curve_chain(self.root, ref, self.key)
        # No finite set of content hashes can construct a real SHA256 self-cycle;
        # inject the loader boundary to exercise the defensive visited-set guard.
        cyclic = copy.deepcopy(payload); cyclic['previous_ref'] = first
        with patch.object(ta, 'load_curve_chunk', return_value=(cyclic, np.eye(2)[None])):
            with self.assertRaises(IntegrityError): validate_curve_chain(self.root, first, self.key)
        (self.root/payload['arrays']['products']['path']).unlink()
        with self.assertRaises(IntegrityError): validate_curve_chain(self.root, first, self.key)

    def test_existing_completed_suite_revalidates_evidence_and_schema_tag(self):
        row = self.row()
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            path = store.commit_suite(self.suite, [row], {self.key})
        from tests.test_artifacts import rewrite_record
        rewrite_record(path, lambda payload: payload.update(row_schema='field_v1'))
        (self.root/'manifest.json').unlink()
        with self.assertRaises(IntegrityError): SuiteStore(self.root, self.provenance, row_schema='trajectory_v1')

    def test_native_and_field_failure_statuses_and_replayed_costs_are_retained(self):
        base = self.row()
        for status in ('line_search_failed', 'non_descent', 'control_stall', 'wolfe_failure', 'non_descent_direction'):
            row = copy.deepcopy(base); row.update(status='failure', failure_reason='adapter termination')
            row['arms']['rewritten'].update(status=status, failure_reason='adapter termination')
            validate_trajectory_rows([row], {self.key}, self.provenance)

    def test_replay_costs_do_not_advance_authoritative_budget(self):
        state, arrays = self.checkpoint()
        state['costs']['rewritten'].update(replayed_gradient_evaluations=2,
            combined_evaluations=2, objective_evaluations=2, recovery_elapsed_ns=5)
        path = self.root/'replay.json'; save_twin_state(path, state, arrays)
        restored, _ = restore_twin_state(path, self.provenance, self.config)
        self.assertEqual(restored['costs']['rewritten']['combined_evaluations'], 2)
        self.assertEqual(restored['progress']['rewritten']['gradient_evaluations'], 0)

    def test_mode_cannot_be_relabelled_on_an_open_store(self):
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            with self.assertRaises(AttributeError): store.row_schema = 'field_v1'
            self.assertEqual(store.recover()['row_schema'], 'trajectory_v1')

    def test_pending_diagnostics_cannot_be_published_as_completed_points(self):
        point = record('rewritten', 1); point['diagnostics'] = {'rewrite': {'status': 'pending'}}
        with self.assertRaises(ValueError):
            publish_curve_chunk(self.root, self.key, 0, None, [point], np.eye(2)[None])

    def test_evidence_records_directory_durability_limitations(self):
        with patch('rilo.artifacts._sync_directory', return_value=False):
            ref = publish_curve_chunk(self.root, self.key, 0, None,
                [record('rewritten', 1)], np.eye(2)[None])
        payload, _ = load_curve_chunk(self.root, ref, self.key)
        self.assertEqual(payload['durability']['directory_fsync'], 'unsupported')
        self.assertTrue(payload['durability']['limitations'])

    def test_unavailable_curve_metrics_are_explicit_failure_evidence_not_complete_observations(self):
        row = self.row()
        point = record('rewritten', 1)
        point.update(total_risk=None, excess_risk=None, metrics_failure_reason='risk arithmetic overflow')
        tail = publish_curve_chunk(self.root, self.key, 0, None, [point], np.eye(2)[None])
        row.update(status='failure', failure_reason='evaluator failed', curve_tail=tail)
        for arm, count in [('rewritten', 1), ('unrewritten', 0)]:
            row['arms'][arm].update(status='numerical_unresolved', failure_reason='evaluator failed',
                gradient_evaluations=count, curve_points=count, cost=cost(count),
                diagnostics={'termination': {'status': 'numerical_unresolved', 'message': 'risk arithmetic overflow'}})
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            store.commit_suite(self.suite, [row], {self.key})
            self.assertEqual(store.load_suite(self.suite)[0]['arms']['unrewritten']['diagnostics'],
                row['arms']['unrewritten']['diagnostics'])
        point['metrics_failure_reason'] = None
        with self.assertRaises(ValueError):
            publish_curve_chunk(self.root, self.key, 0, None, [point], np.eye(2)[None])

    def test_successful_rows_reject_null_curve_metrics_before_publication(self):
        row = self.row()
        points = [record(arm, k) for arm in ARMS for k in range(1, 9)]
        points[0].update(loss=None, metrics_failure_reason='loss unavailable')
        row['curve_tail'] = publish_curve_chunk(self.root, self.key, 0, None, points,
            np.repeat(np.eye(2)[None], 16, axis=0))
        with SuiteStore(self.root, self.provenance, row_schema='trajectory_v1') as store:
            with self.assertRaises(IntegrityError): store.commit_suite(self.suite, [row], {self.key})

    def test_terminal_checkpoint_retains_diagnostics_without_any_curve_points(self):
        state, arrays = self.checkpoint()
        state['progress']['rewritten'].update(status='numerical_unresolved', failure_reason='initial evaluation failed')
        state['progress']['rewritten']['diagnostics'] = {'step': {'status': 'numerical_unresolved',
            'gradient_norm': None, 'message': 'initial evaluation failed'}}
        state['progress']['unrewritten']['diagnostics'] = {}
        path = self.root/'failure.json'; save_twin_state(path, state, arrays)
        restored, _ = restore_twin_state(path, self.provenance, self.config)
        self.assertEqual(restored['progress']['rewritten']['diagnostics'], state['progress']['rewritten']['diagnostics'])

    def test_impossible_packed_depth_and_physical_counters_are_rejected(self):
        with self.subTest(kind='depth'), self.assertRaises(ValueError):
            pack_model_state(Circuit([np.eye(2)]*6, np.full(6, 1/6)), self.optimizer)
        row = self.row(); row['arms']['rewritten']['cost'].update(combined_evaluations=7, objective_evaluations=7)
        with self.assertRaises(ValueError): validate_trajectory_rows([row], {self.key}, self.provenance)

    def test_wrong_modes_reject_and_default_field_envelopes_stay_unchanged(self):
        for mode, prov in [('field_v1', self.provenance), ('trajectory_v1', provenance()), ('invented', provenance())]:
            with self.assertRaises(ValueError): SuiteStore(self.root/mode, prov, row_schema=mode)
        key, rows, expected = field_fixture()
        with SuiteStore(self.root/'field', provenance()) as store:
            path = store.commit_suite(key, rows, expected)
            raw = path.read_bytes()
            payload = json.loads(raw)['payload']
            self.assertNotIn('row_schema', payload)
            self.assertNotIn('row_schema', store.recover())
            old_payload = dict(schema_version=1, key=key.to_json(), provenance=provenance(),
                expected_keys=[k.to_json() for k in sorted(expected)], rows=rows, arrays={},
                durability=payload['durability'])
            old_hash = hashlib.sha256(json.dumps(old_payload, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            old_bytes = json.dumps(dict(schema_version=1, kind='suite', payload=old_payload, sha256=old_hash),
                                   sort_keys=True, separators=(',', ':')).encode()
            self.assertEqual(raw, old_bytes)
        legacy, _ = build_provenance({'kind': 'legacy-fixture'})
        trajectory, _ = build_provenance(self.config)
        self.assertNotIn('row_schema', legacy)
        self.assertEqual(trajectory['row_schema'], 'trajectory_v1')
