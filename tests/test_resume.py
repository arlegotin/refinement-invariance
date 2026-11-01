"""Injected interrupted filesystem operations retain exactly-once observations."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import rilo.artifacts as artifacts

from rilo.artifacts import SuiteStore
from tests.test_artifacts import fixture, provenance


class ResumeTests(unittest.TestCase):
    def test_published_orphan_is_adopted_once(self):
        with tempfile.TemporaryDirectory() as tmp, SuiteStore(Path(tmp), provenance()) as store:
            key, rows, expected = fixture()
            with patch.object(store, '_write_manifest', side_effect=OSError('interrupted after publish')):
                with self.assertRaises(OSError): store.commit_suite(key, rows, expected)
            first = store.recover()
            second = store.recover()
            self.assertEqual(first, second)
            self.assertEqual(first['completed_suites'], 1)
            self.assertEqual(len(first['suites']), 1)
            self.assertEqual(store.load_suite(key), rows)

    def test_three_windows_equal_uninterrupted_unique_keys_hashes_and_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifests = []
            for window in ('uninterrupted', 'temporary', 'published', 'manifest'):
                root = Path(tmp)/window
                with SuiteStore(root, provenance()) as store:
                    key, rows, expected = fixture()
                    arrays = {'factor': np.eye(2)}
                    if window == 'uninterrupted': store.commit_suite(key, rows, expected, arrays)
                    else:
                        real_replace = os.replace
                        def interrupted_replace(source, destination):
                            if Path(destination) == store.manifest_path: raise OSError('manifest replacement interrupted')
                            return real_replace(source, destination)
                        if window == 'temporary':
                            real_write = artifacts._atomic_write
                            def interrupted_suite_write(path, raw, **kwargs):
                                if path.parent == store.root/'suites':
                                    with patch('rilo.artifacts.os.fsync', side_effect=OSError('temporary suite write interrupted')):
                                        return real_write(path, raw, **kwargs)
                                return real_write(path, raw, **kwargs)
                            injected = patch('rilo.artifacts._atomic_write', side_effect=interrupted_suite_write)
                        elif window == 'published':
                            injected = patch.object(store, '_write_manifest', side_effect=OSError('suite published'))
                        else:
                            injected = patch('rilo.artifacts.os.replace', side_effect=interrupted_replace)
                        with injected, self.assertRaises(OSError): store.commit_suite(key, rows, expected, arrays)
                with SuiteStore(root, provenance()) as resumed:
                    if window == 'temporary':
                        self.assertEqual(resumed.recover()['completed_suites'], 0)
                        resumed.commit_suite(key, rows, expected, arrays)
                    recovered = resumed.recover()
                    recovered_again = resumed.recover()
                    self.assertEqual(recovered_again, recovered)
                    actual_rows = resumed.load_suite(key)
                    actual_keys = {tuple(row[name] for name in ('run_id','replication_id','phase','suite_id','case_id','method_id','mass_id')) for row in actual_rows}
                    self.assertEqual(actual_keys, {(0, 0, 'development', 0, 's000-d0', 'gd', 0)})
                    self.assertEqual(len(actual_rows), len(actual_keys))
                    manifests.append(recovered)
            for manifest in manifests[1:]: self.assertEqual(manifest, manifests[0])

    def test_checkpoint_failure_during_replace_preserves_last_completed_step(self):
        from rilo.artifacts import load_checkpoint, save_checkpoint
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'working.json'
            payload = dict(schema_version=1, provenance=provenance(), accepted_step=1)
            save_checkpoint(path, payload, {})
            real_replace = os.replace
            def interrupt(source, destination):
                if Path(destination) == path: raise OSError('power failure')
                return real_replace(source, destination)
            with patch('rilo.artifacts.os.replace', side_effect=interrupt), self.assertRaises(OSError):
                save_checkpoint(path, dict(payload, accepted_step=2), {})
            self.assertEqual(load_checkpoint(path, provenance())[0], payload)
            self.assertEqual(load_checkpoint(path.with_name(path.name+'.previous'), provenance())[0], payload)
