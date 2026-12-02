"""The supported check must retain failures and stop timed-out children."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from closeout_check import run_command, verify_evidence


class CloseoutTests(unittest.TestCase):
    def test_command_retains_output_and_real_failure_code(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            result = run_command(
                [sys.executable, '-c', 'print("retained evidence", flush=True); raise SystemExit(7)'],
                cwd=root, env=os.environ.copy(), timeout=5, log_prefix=root/'failure')
            self.assertEqual(result['returncode'], 7)
            self.assertFalse(result['timed_out'])
            self.assertIn('retained evidence', Path(result['stdout_log']).read_text())

    @unittest.skipUnless(os.name == 'posix', 'process-group cleanup is supported on POSIX')
    def test_timeout_stops_a_descendant_that_ignores_term(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ready, leaked = root/'ready', root/'leaked'
            descendant = (
                'import signal,time; from pathlib import Path; '
                'signal.signal(signal.SIGTERM,signal.SIG_IGN); '
                f'Path({str(ready)!r}).write_text("ready"); '
                f'time.sleep(2); Path({str(leaked)!r}).write_text("leaked")')
            parent = (
                'import subprocess,sys,time; '
                f'subprocess.Popen([sys.executable,"-c",{descendant!r}]); '
                'print("parent started",flush=True); time.sleep(20)')
            result = run_command([sys.executable, '-c', parent], cwd=root,
                                 env=os.environ.copy(), timeout=.5, log_prefix=root/'timeout')
            self.assertTrue(result['timed_out'])
            self.assertIsNotNone(result['returncode'])
            self.assertTrue(ready.exists(), 'the descendant must really have started')
            self.assertIn('parent started', Path(result['stdout_log']).read_text())
            time.sleep(2.1)
            self.assertFalse(leaked.exists(), 'a timed-out descendant kept running')

    def test_optimized_python_cannot_skip_the_smoke_assertions(self):
        script = Path(__file__).resolve().parents[1]/'closeout_check.py'
        result = subprocess.run([sys.executable, '-O', str(script)], capture_output=True,
                                text=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn('assertions', result.stderr)

    @staticmethod
    def evidence_fixture(root):
        path = root/'scalars.json'
        path.write_text(json.dumps({'selection': {'distinct_candidate': False, 'score': .25}}))
        return {
            'schema_version': 1, 'kind': 'historical_result_projection',
            'sources': {'scalar_table': {'path': 'scalars.json',
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}},
            'selection': {'source': 'scalars.json', 'pointer': '/selection',
                          'fields': {'distinct_candidate': False, 'score': .25}},
            'study_runs': {},
        }

    def test_projection_is_compared_to_available_original_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); bundle = self.evidence_fixture(root)
            result = verify_evidence(root, bundle)
            self.assertGreater(result['verified_files'], 0)
            self.assertGreater(result['verified_projections'], 0)
            self.assertFalse(result['full_raw_semantic_replay'])
            bundle['selection']['fields']['score'] = .1
            with self.assertRaisesRegex(ValueError, 'projection'):
                verify_evidence(root, bundle)

    def test_missing_original_is_reported_without_claiming_reproduction(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); bundle = self.evidence_fixture(root)
            (root/'scalars.json').unlink()
            result = verify_evidence(root, bundle)
            self.assertEqual(result['verified_files'], 0)
            self.assertIn('scalars.json', result['missing_originals'])
            self.assertEqual(result['verified_projections'], 0)
            self.assertFalse(result['full_raw_semantic_replay'])

    def test_changed_original_is_a_failure_not_an_unavailable_input(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); bundle = self.evidence_fixture(root)
            (root/'scalars.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'hash'):
                verify_evidence(root, bundle)

    def test_decision_keeps_method_identity_at_top_level_not_in_selection_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); bundle = self.evidence_fixture(root)
            identity = {'candidate': {'weights': [0, 0, 1]}, 'comparator': {'family': 'right'}}
            bundle['selection']['fields'].update(identity)
            path = root/'scalars.json'
            path.write_text(json.dumps({'selection': bundle['selection']['fields']}))
            bundle['sources']['scalar_table']['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            decision = root/'decision.json'
            decision.write_text(json.dumps({**identity, 'mathematically_equivalent': True,
                'decision': 'no_distinct_candidate', 'selection': {'artifact': 'historical.json'}}))
            bundle['sources']['no_candidate_decision'] = {'path': 'decision.json',
                'sha256': hashlib.sha256(decision.read_bytes()).hexdigest()}
            result = verify_evidence(root, bundle)
            self.assertEqual(result['verified_projections'], 2)


if __name__ == '__main__':
    unittest.main()
