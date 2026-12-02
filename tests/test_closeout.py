"""The supported check must retain failures and stop timed-out children."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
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

    @unittest.skipUnless(os.name == 'posix', 'process-group cleanup is supported on POSIX')
    def test_failed_parent_cannot_leave_its_worker_running(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); ready, leaked = root/'ready', root/'leaked'
            descendant = (
                'import signal,time; from pathlib import Path; '
                'signal.signal(signal.SIGTERM,signal.SIG_IGN); '
                f'Path({str(ready)!r}).write_text("ready"); '
                f'time.sleep(2); Path({str(leaked)!r}).write_text("leaked")')
            parent = (
                'import subprocess,sys,time; from pathlib import Path; '
                f'subprocess.Popen([sys.executable,"-c",{descendant!r}]); '
                f'\nwhile not Path({str(ready)!r}).exists(): time.sleep(.01)\n'
                'print("retained failure",flush=True); raise SystemExit(7)')
            result = run_command([sys.executable, '-c', parent], cwd=root,
                                 env=os.environ.copy(), timeout=5, log_prefix=root/'failed-parent')
            self.assertEqual(result['returncode'], 7)
            self.assertFalse(result['timed_out'])
            self.assertTrue(ready.exists())
            time.sleep(2.1)
            self.assertFalse(leaked.exists(), 'the failed check left its worker alive')

    def test_parent_ignoring_environment_cannot_pass_optimization_to_smoke(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copyfile(Path(__file__).resolve().parents[1]/'closeout_check.py', root/'closeout_check.py')
            package = root/'src/rilo'; package.mkdir(parents=True)
            (package/'__init__.py').write_text('')
            (root/'bootstrap_smoke.py').write_text('assert False, "assertions must run"\nprint("unsafe pass")\n')
            env = dict(os.environ, PYTHONOPTIMIZE='1')
            result = subprocess.run([sys.executable, '-E', str(root/'closeout_check.py'),
                '--timeout', '10', '--output', str(root/'logs')], env=env,
                capture_output=True, text=True, timeout=15)
            report = json.loads((root/'logs/verification.json').read_text())
            smoke = next(row for row in report['checks'] if row['name'] == 'independent-smoke')
            self.assertNotEqual(smoke['returncode'], 0, 'child optimization skipped a real failing assertion')
            self.assertEqual(result.returncode, 1)

    @unittest.skipUnless(os.name == 'posix', 'FIFO regression requires POSIX')
    def test_evidence_io_is_supervised_and_special_files_fail_closed(self):
        project = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for directory in ('src', 'tests'):
                shutil.copytree(project/directory, root/directory,
                                ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            for relative in ('closeout_check.py', 'bootstrap_smoke.py', 'configs/smoke.json',
                             'data/manifests/main_population.json', 'docs/closeout/historical-results.json'):
                target = root/relative; target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(project/relative, target)
            blocked = root/'reports/tables/scalars.json'; blocked.parent.mkdir(parents=True)
            os.mkfifo(blocked)
            process = subprocess.Popen([sys.executable, str(root/'closeout_check.py'), '--timeout', '5',
                '--output', str(root/'logs')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            finished = True
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                finished = False
                os.killpg(process.pid, signal.SIGKILL); process.wait(timeout=2)
            self.assertTrue(finished, 'historical input blocked the parent beyond the total deadline')
            report = json.loads((root/'logs/verification.json').read_text())
            self.assertIn(process.returncode, (1, 124))
            evidence = report['checks'][-1]
            self.assertEqual(evidence['name'], 'historical-summary')
            self.assertNotEqual(evidence['pid'], process.pid)
            self.assertFalse(report['passed'])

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

    def test_header_only_projection_cannot_pass_as_missing_originals(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, 'projection'):
                verify_evidence(Path(temporary), {'schema_version': 1, 'kind': 'historical_result_projection'})

    def test_published_projection_digest_covers_uncompared_provenance_fields(self):
        from closeout_check import load_bundle
        source = Path(__file__).resolve().parents[1]/'docs/closeout/historical-results.json'
        self.assertEqual(load_bundle(source)['kind'], 'historical_result_projection')
        with tempfile.TemporaryDirectory() as temporary:
            changed = json.loads(source.read_text())
            changed['study_runs']['frontier']['scientific_source_tree_hash'] = '0'*64
            path = Path(temporary)/'projection.json'; path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, 'digest'):
                load_bundle(path)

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
