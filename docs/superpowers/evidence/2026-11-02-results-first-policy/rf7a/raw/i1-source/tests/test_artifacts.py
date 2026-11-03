"""Canonical records reject corruption rather than changing suite denominators."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import errno
import os
import stat
import threading
from concurrent.futures import ThreadPoolExecutor
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from rilo.artifacts import (IntegrityError, RowKey, SuiteKey, SuiteStore,
                            WriterBusyError, allocate_ids, load_checkpoint,
                            save_checkpoint)


def provenance():
    return dict(schema_version=1, source_tree_hash='1'*64, configuration_hash='2'*64,
                generator_hash='3'*64, dependencies_hash='4'*64, environment_hash='5'*64)


def fixture(suite_id=0):
    key = SuiteKey(0, 0, 'development', suite_id)
    rows = [dict(run_id=0, replication_id=0, phase='development', suite_id=suite_id,
                 case_id='s000-d0', method_id='gd', mass_id=0, stratum_id=0,
                 data_repetition_id=0, gradient_norm=1., residual_relative=.5,
                 status='ok', timings=[dict(repetition_id=0, elapsed_ns=100)])]
    expected = {RowKey(0, 0, 'development', suite_id, 's000-d0', 'gd', 0)}
    return key, rows, expected


def read_record(path):
    return json.loads(path.read_text())


def rewrite_record(path, mutate):
    record = read_record(path)
    mutate(record['payload'])
    raw = json.dumps(record['payload'], sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    record['sha256'] = hashlib.sha256(raw).hexdigest()
    path.write_text(json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False))


def empty_registry_fixture(path):
    """An existing durable registry independent of real project allocations."""
    payload = dict(schema_version=1, next_run_id=0, runs=[],
                   durability=dict(directory_fsync='supported', limitations=[]))
    raw = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    path.write_text(json.dumps(dict(schema_version=1, kind='registry', payload=payload,
                                   sha256=hashlib.sha256(raw).hexdigest()),
                               sort_keys=True, separators=(',', ':'), allow_nan=False))


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def store(self):
        store = SuiteStore(self.root/'run', provenance())
        self.addCleanup(store.close)
        return store

    def test_idempotent_commit_is_immutable_and_array_metadata_is_auditable(self):
        store = self.store()
        key, rows, expected = fixture()
        a = np.arange(4., dtype=np.float64).reshape(2, 2)
        path = store.commit_suite(key, rows, expected, {'factor': a})
        before = (path.stat().st_ino, path.read_bytes())
        self.assertEqual(store.commit_suite(key, rows, expected, {'factor': a}), path)
        self.assertEqual((path.stat().st_ino, path.read_bytes()), before)
        self.assertEqual(store.load_suite(key), rows)
        payload = read_record(path)['payload']
        metadata = payload['arrays']['factor']
        self.assertEqual(metadata['dtype'], '<f8')
        self.assertEqual(metadata['shape'], [2, 2])
        array_path = store.root/metadata['path']
        self.assertEqual(hashlib.sha256(array_path.read_bytes()).hexdigest(), metadata['sha256'])
        self.assertIn('directory_fsync', payload['durability'])
        changed = copy.deepcopy(rows)
        changed[0]['residual_relative'] = .75
        with self.assertRaises(IntegrityError):
            store.commit_suite(key, changed, expected, {'factor': a})
        with self.assertRaises(IntegrityError):
            store.commit_suite(key, rows, expected, {'factor': a + 1})
        self.assertEqual(path.read_bytes(), before[1])

    def test_invalid_rows_and_expected_keys_publish_nothing(self):
        store = self.store()
        key, rows, expected = fixture()
        variants = []
        for field, value in [('status', 'pending'), ('status', 'mystery'), ('gradient_norm', float('nan')),
                             ('mass_id', True), ('residual_relative', float('inf')),
                             ('failure_code', 'made_up'), ('timings', [{'elapsed_ns': float('nan')}])]:
            row = copy.deepcopy(rows[0]); row[field] = value
            variants.append([row])
        variants += [rows*2, [], [dict(rows[0], suite_id=1)], [dict(rows[0], status='failure')],
                     [dict(rows[0], status='numerical_unresolved', failure_code='NUMERICAL_UNRESOLVED')],
                     [dict(rows[0], unexpected_tuple=(1, 2))]]
        for candidate in variants:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                store.commit_suite(key, candidate, expected)
        with self.assertRaises(ValueError):
            store.commit_suite(key, rows, {RowKey(0, 0, 'development', 0, 'other', 'gd', 0)})
        self.assertEqual(store.recover()['completed_suites'], 0)
        self.assertEqual(list((store.root/'suites').glob('*.json')), [])

    def test_terminal_failure_is_retained_as_one_observation(self):
        store = self.store()
        key, rows, expected = fixture()
        rows[0].update(status='solve_failure', residual_relative=None,
                       failure_code='NUMERICAL_UNRESOLVED', failure_reason='singular fixture')
        store.commit_suite(key, rows, expected)
        self.assertEqual(store.load_suite(key), rows)
        self.assertEqual(store.recover()['completed_suites'], 1)

    def test_corrupt_or_missing_array_fails_load_and_recovery(self):
        for missing in (False, True):
            with self.subTest(missing=missing):
                store = SuiteStore(self.root/str(missing), provenance())
                self.addCleanup(store.close)
                key, rows, expected = fixture()
                path = store.commit_suite(key, rows, expected, {'factor': np.eye(2)})
                info = read_record(path)['payload']['arrays']['factor']
                array_path = store.root/info['path']
                if missing: array_path.unlink()
                else: array_path.write_bytes(b'corrupt')
                for operation in (lambda: store.load_suite(key), store.recover):
                    with self.assertRaises(IntegrityError): operation()

    def test_manifest_missing_file_duplicate_entry_and_torn_json_fail_closed(self):
        for fault in ('missing', 'duplicate', 'torn', 'hash'):
            with self.subTest(fault=fault):
                store = SuiteStore(self.root/fault, provenance())
                self.addCleanup(store.close)
                key, rows, expected = fixture()
                path = store.commit_suite(key, rows, expected)
                if fault == 'missing': path.unlink()
                elif fault == 'duplicate':
                    rewrite_record(store.manifest_path, lambda p: (p['suites'].append(copy.deepcopy(p['suites'][0])), p.update(completed_suites=2)))
                elif fault == 'torn': store.manifest_path.write_text('{')
                else: path.write_bytes(path.read_bytes()+b' ')
                with self.assertRaises(IntegrityError): store.recover()

    def test_recovery_validates_row_set_even_if_suite_hash_was_recomputed(self):
        store = self.store()
        key, rows, expected = fixture()
        path = store.commit_suite(key, rows, expected)
        rewrite_record(path, lambda p: p['rows'].append(copy.deepcopy(p['rows'][0])))
        # Remove the manifest to simulate an unindexed final; its internal checks still apply.
        store.manifest_path.unlink()
        with self.assertRaises(IntegrityError): store.recover()

    def test_provenance_is_complete_immutable_and_checked_before_resume(self):
        with self.assertRaises(ValueError): SuiteStore(self.root/'invalid', {'schema_version': 1})
        original = provenance()
        store = SuiteStore(self.root/'bound', original)
        original['configuration_hash'] = 'a'*64
        key, rows, expected = fixture()
        store.commit_suite(key, rows, expected)
        store.close()
        for field in ('source_tree_hash', 'configuration_hash', 'generator_hash', 'dependencies_hash', 'environment_hash'):
            changed = provenance(); changed[field] = 'a'*64
            with self.subTest(field=field), self.assertRaises(IntegrityError):
                SuiteStore(self.root/'bound', changed)
        with SuiteStore(self.root/'bound', provenance()) as restored:
            self.assertEqual(restored.load_suite(key), rows)

    def test_single_writer_is_enforced_across_instances_and_processes(self):
        store = self.store()
        with self.assertRaises(WriterBusyError): SuiteStore(store.root, provenance())
        code = ('from pathlib import Path; from rilo.artifacts import SuiteStore, WriterBusyError; '
                'import json,sys\ntry: SuiteStore(Path(sys.argv[1]), json.loads(sys.argv[2]))\n'
                'except WriterBusyError: sys.exit(7)\nsys.exit(0)')
        completed = subprocess.run([sys.executable, '-c', code, str(store.root), json.dumps(provenance())], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 7, completed.stderr)
        store.close()
        with self.assertRaises(RuntimeError): store.recover()
        with SuiteStore(store.root, provenance()) as reopened:
            self.assertEqual(reopened.recover()['completed_suites'], 0)

    def test_same_store_concurrent_operations_fail_instead_of_racing(self):
        store = self.store()
        key, rows, expected = fixture()
        entered, release = threading.Event(), threading.Event()
        real_write = store._write_manifest
        def paused_write(payload):
            if threading.current_thread() is threading.main_thread(): return real_write(payload)
            entered.set()
            if not release.wait(5): raise RuntimeError('test synchronization timed out')
            return real_write(payload)
        with ThreadPoolExecutor(max_workers=1) as workers:
            with patch.object(store, '_write_manifest', side_effect=paused_write):
                future = workers.submit(store.commit_suite, key, rows, expected)
                self.assertTrue(entered.wait(5))
                try:
                    with self.assertRaises(WriterBusyError): store.recover()
                    with self.assertRaises(WriterBusyError): store.close()
                finally:
                    release.set()
                future.result(timeout=5)
        self.assertEqual(store.load_suite(key), rows)

    def test_forked_store_cannot_inherit_writer_ownership(self):
        code = ('import os,sys,json; from pathlib import Path; '
                'from rilo.artifacts import SuiteStore, WriterBusyError; '
                'store=SuiteStore(Path(sys.argv[1]), json.loads(sys.argv[2])); pid=os.fork()\n'
                'if pid == 0:\n'
                ' try: store.recover()\n'
                ' except WriterBusyError: os._exit(7)\n'
                ' os._exit(0)\n'
                '_, status=os.waitpid(pid, 0); store.close(); sys.exit(os.waitstatus_to_exitcode(status))')
        result = subprocess.run([sys.executable, '-c', code, str(self.root/'fork'), json.dumps(provenance())],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 7, result.stderr)

    def test_registry_allocates_persistent_unused_ids_and_rejects_corruption(self):
        registry = self.root/'registry.json'
        self.assertEqual(allocate_ids(registry, new_run=True), (0, 0))
        self.assertEqual(allocate_ids(registry, new_run=False, run_id=0), (0, 1))
        self.assertEqual(allocate_ids(registry, new_run=True), (1, 0))
        self.assertEqual(allocate_ids(registry, new_run=False, run_id=0), (0, 2))
        for kwargs in ({'new_run': False}, {'new_run': True, 'run_id': 0},
                       {'new_run': False, 'run_id': 8}, {'new_run': 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError): allocate_ids(registry, **kwargs)
        registry.write_text('{}')
        with self.assertRaises(IntegrityError): allocate_ids(registry, new_run=True)

    def test_unsupported_directory_fsync_is_recorded_in_canonical_artifacts(self):
        real_fsync = os.fsync
        def fsync_without_directories(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EINVAL, 'directory fsync unavailable')
            return real_fsync(fd)
        with patch('rilo.artifacts.os.fsync', side_effect=fsync_without_directories):
            store = self.store()
            key, rows, expected = fixture()
            path = store.commit_suite(key, rows, expected)
            registry = self.root/'registry.json'
            allocate_ids(registry, new_run=True)
            for record in (read_record(path)['payload'], store.recover(), read_record(registry)['payload']):
                self.assertIn('durability', record)
                self.assertEqual(record['durability']['directory_fsync'], 'unsupported')
                self.assertTrue(record['durability']['limitations'])

    def test_existing_registry_refreshes_publication_durability(self):
        registry = self.root/'registry.json'
        empty_registry_fixture(registry)
        self.assertEqual(read_record(registry)['payload']['durability']['directory_fsync'], 'supported')
        real_fsync = os.fsync
        def unsupported_directory_sync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EINVAL, 'directory sync is unsupported here')
            return real_fsync(fd)
        with patch('rilo.artifacts.os.fsync', side_effect=unsupported_directory_sync):
            self.assertEqual(allocate_ids(registry, new_run=True), (0, 0))
            metadata = read_record(registry)['payload']['durability']
            self.assertEqual(metadata['directory_fsync'], 'unsupported')
            self.assertTrue(metadata['limitations'])
        self.assertEqual(allocate_ids(registry, new_run=False, run_id=0), (0, 1))
        self.assertEqual(read_record(registry)['payload']['durability'],
                         {'directory_fsync': 'supported', 'limitations': []})

    def test_existing_registry_records_unsupported_sync_after_atomic_publication(self):
        registry = self.root/'registry.json'
        empty_registry_fixture(registry)
        real_fsync = os.fsync
        parent_stat = self.root.stat()
        def unsupported_final_directory_sync(fd):
            actual = os.fstat(fd)
            if (stat.S_ISDIR(actual.st_mode)
                    and (actual.st_dev, actual.st_ino) == (parent_stat.st_dev, parent_stat.st_ino)
                    and read_record(registry)['payload']['next_run_id'] == 1):
                raise OSError(errno.EINVAL, 'publication sync became unsupported')
            return real_fsync(fd)
        with patch('rilo.artifacts.os.fsync', side_effect=unsupported_final_directory_sync):
            self.assertEqual(allocate_ids(registry, new_run=True), (0, 0))
        record = read_record(registry)['payload']
        self.assertEqual(record['next_run_id'], 1)
        self.assertEqual(record['durability']['directory_fsync'], 'unsupported')
        self.assertTrue(record['durability']['limitations'])

    def test_unsupported_new_directory_parent_sync_is_recorded(self):
        root = self.root/'new-parent'/'run'
        parent_stat = self.root.stat()
        real_fsync = os.fsync
        def unsupported_creation_parent(fd):
            actual = os.fstat(fd)
            if stat.S_ISDIR(actual.st_mode) and (actual.st_dev, actual.st_ino) == (parent_stat.st_dev, parent_stat.st_ino):
                raise OSError(errno.EINVAL, 'new directory parent sync unsupported')
            return real_fsync(fd)
        with patch('rilo.artifacts.os.fsync', side_effect=unsupported_creation_parent):
            with SuiteStore(root, provenance()) as store:
                key, rows, expected = fixture()
                path = store.commit_suite(key, rows, expected)
                for record in (read_record(path)['payload'], store.recover()):
                    self.assertEqual(record['durability']['directory_fsync'], 'unsupported')
                    self.assertTrue(record['durability']['limitations'])

    def test_resumed_manifest_records_current_sync_limit_without_rewriting_old_suite(self):
        root = self.root/'run'
        key, rows, expected = fixture()
        with SuiteStore(root, provenance()) as store:
            suite_path = store.commit_suite(key, rows, expected)
            original_suite = suite_path.read_bytes()
        real_fsync = os.fsync
        def unsupported_directory_sync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError(errno.EINVAL, 'directory sync unsupported on resume')
            return real_fsync(fd)
        with patch('rilo.artifacts.os.fsync', side_effect=unsupported_directory_sync):
            with SuiteStore(root, provenance()) as store:
                self.assertEqual(store.recover()['durability']['directory_fsync'], 'unsupported')
                self.assertEqual(store.load_suite(key), rows)
        self.assertEqual(suite_path.read_bytes(), original_suite)

    def test_non_ok_rows_require_an_explicit_nonblank_terminal_reason(self):
        store = self.store()
        key, rows, expected = fixture()
        for i, status in enumerate(('stall', 'partial_stall', 'zero_gradient', 'ascent', 'numerical_unresolved')):
            for j, reason in enumerate((None, '', '   ')):
                key, rows, expected = fixture(3*i+j)
                candidate = dict(rows[0], status=status, failure_reason=reason,
                                 gradient_norm=0. if status == 'zero_gradient' else 1.,
                                 residual_relative=None if status == 'stall' else .5)
                if status == 'numerical_unresolved': candidate['failure_code'] = 'NUMERICAL_UNRESOLVED'
                with self.subTest(status=status, reason=reason), self.assertRaises(ValueError):
                    store.commit_suite(key, [candidate], expected)

    def test_keys_reject_boolean_negative_and_oversized_ids(self):
        for value in (True, -1, 2**32):
            with self.subTest(value=value), self.assertRaises(ValueError): SuiteKey(value, 0, 'development', 0)
        with self.assertRaises(ValueError): RowKey(0, 0, '', 0, 'case', 'gd', 0)
        with self.assertRaises(ValueError): RowKey(0, 0, 'development', 0, '', 'gd', 0)


class CheckpointTests(unittest.TestCase):
    def test_checkpoint_round_trip_reproduces_rng_and_next_step_and_keeps_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'working.json'
            rng = np.random.Generator(np.random.PCG64(123))
            rng.normal(size=7)
            factor = np.array([[2., 1.], [0., 3.]])
            payload = dict(schema_version=1, provenance=provenance(), rng_state=rng.bit_generator.state,
                           iterator_position=7, accepted_step=4, effective_time=.125,
                           rewrite_position=1, timings={'elapsed_ns': 123}, masses=[1.])
            save_checkpoint(path, payload, {'factor': factor, 'state': np.eye(2)})
            draw = rng.normal(size=(2, 2))
            expected_step = factor - .01*draw
            restored, arrays = load_checkpoint(path, provenance())
            next_rng = np.random.Generator(np.random.PCG64())
            next_rng.bit_generator.state = restored['rng_state']
            np.testing.assert_array_equal(next_rng.normal(size=(2, 2)), draw)
            np.testing.assert_array_equal(arrays['factor']-.01*draw, expected_step)
            self.assertEqual(restored, payload)
            self.assertEqual(arrays['factor'].dtype, np.float64)
            save_checkpoint(path, dict(payload, accepted_step=5), {'factor': expected_step})
            self.assertEqual(load_checkpoint(path.with_name(path.name+'.previous'), provenance())[0]['accepted_step'], 4)
            self.assertEqual(load_checkpoint(path, provenance())[0]['accepted_step'], 5)
            changed = provenance(); changed['environment_hash'] = 'a'*64
            with self.assertRaises(IntegrityError): load_checkpoint(path, changed)
            path.write_bytes(b'{')
            with self.assertRaises(IntegrityError): load_checkpoint(path, provenance())

    def test_checkpoint_arrays_retain_only_two_versions_without_collecting_other_owners(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkpoint = root/'working.json'
            independent = root/'other.json'
            payload = dict(schema_version=1, provenance=provenance(), accepted_step=0)
            save_checkpoint(independent, payload, {'factor': np.array([99.])})
            with SuiteStore(root, provenance()) as store:
                key, rows, expected = fixture()
                suite = store.commit_suite(key, rows, expected, {'factor': np.array([88.])})
                for step in range(5):
                    save_checkpoint(checkpoint, dict(payload, accepted_step=step),
                                    {'factor': np.array([float(step)])})
                references = [read_record(path)['payload']['arrays']['factor']['path']
                              for path in (checkpoint, checkpoint.with_name(checkpoint.name+'.previous'), independent)]
                suite_ref = read_record(suite)['payload']['arrays']['factor']['path']
                all_arrays = {str(path.relative_to(root)) for path in root.rglob('*.npy')}
                self.assertEqual(all_arrays, set(references+[suite_ref]))
                self.assertEqual(load_checkpoint(independent, provenance())[1]['factor'][0], 99.)
                self.assertEqual(load_checkpoint(checkpoint, provenance())[1]['factor'][0], 4.)
                self.assertEqual(load_checkpoint(checkpoint.with_name(checkpoint.name+'.previous'), provenance())[1]['factor'][0], 3.)
                self.assertEqual(store.load_suite(key), rows)

    def test_checkpoint_corruption_or_invalid_arrays_never_silently_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'working.json'
            payload = dict(schema_version=1, provenance=provenance(), accepted_step=0)
            for a in (np.ones(2, dtype=np.float32), np.array([float('inf')]), np.array([1j])):
                with self.assertRaises(ValueError): save_checkpoint(path, payload, {'factor': a})
            save_checkpoint(path, payload, {'factor': np.eye(2)})
            info = read_record(path)['payload']['arrays']['factor']
            (path.parent/info['path']).unlink()
            with self.assertRaises(IntegrityError): load_checkpoint(path, provenance())


if __name__ == '__main__':
    unittest.main()
