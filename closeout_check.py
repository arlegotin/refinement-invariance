#!/usr/bin/env python3
"""Bounded deterministic checks and historical-summary readback; no study run."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent
BUNDLE_SHA256 = '8f1b2d044e59bc650cf238369a49a463aa74c14a4ec62697694ef4e312d01091'
FOCUSED_TESTS = (
    'tests.test_algebra.AlgebraTests.test_sharp_shear_and_adverse_split',
    'tests.test_algebra.AlgebraTests.test_companions_realize_unrestricted_power_traces',
    'tests.test_rules.RuleTests.test_witness_and_invalid_pairings',
    'tests.test_rules.RuleTests.test_calibration_and_strict_positive_pairing',
    'tests.test_gradients.GradientTests.test_velocity_matches_simultaneous_product_derivative',
    'tests.test_controls.ContextTests.test_dense_context_velocity',
    'tests.test_integrators.IntegratorTests.test_old_snapshot_exponential_product',
    'tests.test_integrators.IntegratorTests.test_refreshed_gradient_breaks_exponential_identity',
    'tests.test_metrics.MetricTests.test_case_mass_then_equal_stratum_mean_is_one_observation',
    'tests.test_metrics.MetricTests.test_failures_retained_without_success_subset_primary',
)


def _stop_group(process):
    # Each child starts a new session. Kill its descendants too, including a
    # descendant that ignores TERM after its parent has already exited.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            pass
        if sig == signal.SIGTERM:
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                pass
    process.wait(timeout=1)


def run_command(command, *, cwd, env, timeout, log_prefix):
    """Retain real exit/output and stop the owned process group on timeout."""
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('timeout must be positive and finite')
    prefix = Path(log_prefix).resolve()
    stdout_path, stderr_path = Path(str(prefix)+'.stdout'), Path(str(prefix)+'.stderr')
    started = time.monotonic()
    timed_out = False
    with stdout_path.open('xb') as stdout, stderr_path.open('xb') as stderr:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=stdout,
                                   stderr=stderr, start_new_session=True)
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _stop_group(process)
        except BaseException:
            _stop_group(process)
            raise
        if process.returncode != 0 and not timed_out:
            _stop_group(process)
    return {'command': list(command), 'returncode': process.returncode,
            'pid': process.pid,
            'timed_out': timed_out, 'elapsed_seconds': time.monotonic()-started,
            'stdout_log': str(stdout_path), 'stderr_log': str(stderr_path)}


def _within(root, relative):
    path = Path(relative)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('evidence paths must be relative to this checkout')
    return root/path


def _pointer(value, pointer):
    for token in pointer.split('/')[1:] if pointer else ():
        token = token.replace('~1', '/').replace('~0', '~')
        value = value[int(token)] if isinstance(value, list) else value[token]
    return value


def load_bundle(path):
    """The published v1 summary is frozen, including its provenance fields."""
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != BUNDLE_SHA256:
        raise ValueError('published historical projection digest mismatch')
    return json.loads(raw)


def verify_evidence(root, bundle, *, deadline=None):
    """Check available originals; absence never becomes a raw-replay claim."""
    if bundle.get('schema_version') != 1 or bundle.get('kind') != 'historical_result_projection':
        raise ValueError('unsupported historical projection')
    if (not isinstance(bundle.get('sources'), dict) or not bundle['sources'] or
            not isinstance(bundle.get('selection'), dict) or not bundle['selection'].get('fields') or
            not isinstance(bundle.get('study_runs'), dict)):
        raise ValueError('incomplete historical projection')
    root = Path(root)
    verified, missing, documents = set(), set(), {}
    projections = 0

    def budget():
        if deadline is not None and time.monotonic() >= deadline:
            raise TimeoutError('historical readback exceeded the work deadline')

    def original(path, expected):
        budget()
        file = _within(root, path)
        if not file.exists():
            missing.add(path)
            return
        if not file.is_file():
            raise ValueError(f'historical input is not a regular file: {path}')
        digest = hashlib.sha256()
        with file.open('rb') as stream:
            while block := stream.read(1024*1024):
                budget(); digest.update(block)
        if digest.hexdigest() != expected:
            raise ValueError(f'historical hash mismatch: {path}')
        verified.add(path)

    sources = bundle.get('sources', {})
    for entry in sources.values():
        if 'path' in entry and 'sha256' in entry:
            original(entry['path'], entry['sha256'])
    for path, digest in sources.get('configs', {}).items():
        original(path, digest)
    manifest = sources.get('report_manifest', {})
    for path, digest in manifest.get('outputs', {}).items():
        original(str(Path(manifest['path']).parent/path), digest)
    for run in bundle.get('study_runs', {}).values():
        entry = run.get('suite_manifest')
        if entry:
            original(entry['path'], entry['sha256'])

    def fields(path, pointer, expected):
        nonlocal projections
        budget()
        if path not in verified:
            return
        if path not in documents:
            file = _within(root, path)
            if file.stat().st_size > 32*1024*1024:
                raise ValueError(f'projection source exceeds the bounded JSON read: {path}')
            documents[path] = json.loads(file.read_bytes())
        value = _pointer(documents[path], pointer)
        if {key: value[key] for key in expected} != expected:
            raise ValueError(f'historical projection mismatch: {path}#{pointer}')
        projections += 1

    for key in ('population', 'selection'):
        entry = bundle.get(key)
        if entry:
            fields(entry['source'], entry['pointer'], entry['fields'])
    selection = bundle.get('selection')
    decision = sources.get('no_candidate_decision')
    if selection and decision:
        selected = selection['fields']
        fields(decision['path'], '', {
            'candidate': selected['candidate'], 'comparator': selected['comparator'],
            'mathematically_equivalent': not selected['distinct_candidate'],
            'decision': 'no_distinct_candidate',
        })
    scalar = sources.get('scalar_table', {}).get('path')
    for run in bundle.get('study_runs', {}).values():
        fields(scalar, run['scalar_pointer'], run['scalar_fields'])
        fields(run['config_path'], '', run['config_root_fields'])
        timing = run['timing_config']
        fields(run['config_path'], timing['pointer'], timing['fields'])
        for method in run['methods'].values():
            fields(scalar, method['pointer'], method['fields'])
        for suite in run['suite_manifest']['suites']:
            fields(run['suite_manifest']['path'], suite['pointer'], suite['fields'])
    return {'verified_files': len(verified), 'verified_projections': projections,
            'missing_originals': sorted(missing), 'full_raw_semantic_replay': False,
            'scope': 'Direct available hashes and selected scalar/config projections; no raw recomputation.'}


def _positive_seconds(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError('timeout must be positive and finite')
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--timeout', type=_positive_seconds, default=120,
                        help='total work deadline in seconds (default:120), plus bounded child cleanup')
    parser.add_argument('--output', type=Path, help='new directory for retained logs; existing paths are rejected')
    args = parser.parse_args(argv)
    if sys.flags.optimize:
        print('Run normal Python: smoke assertions must be enabled (no -O).', file=sys.stderr)
        return 2
    if os.name != 'posix':
        print('This bounded runner currently supports POSIX process groups (macOS/Linux).', file=sys.stderr)
        return 2
    started = time.monotonic()
    deadline = started+args.timeout
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    output = (args.output or ROOT/'runs'/'closeout'/f'{stamp}-{os.getpid()}').resolve()
    try:
        output.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        print(f'Cannot create a fresh log directory: {error}', file=sys.stderr)
        return 2
    env = os.environ.copy()
    env.pop('PYTHONOPTIMIZE', None)
    env.update({key: '1' for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                                   'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS', 'PYTHONDONTWRITEBYTECODE')})
    env['PYTHONPATH'] = str(ROOT/'src')+os.pathsep+str(ROOT)
    env['MPLCONFIGDIR'] = str(output/'matplotlib')
    probe = ('import sys,platform,json,numpy,scipy,rilo; '
             'from pathlib import Path; '
             'print(json.dumps(dict(python=sys.version,machine=platform.machine(),assertions_enabled=not sys.flags.optimize,'
             'numpy=numpy.__version__,scipy=scipy.__version__,source=str(Path(rilo.__file__).resolve()))))')
    commands = [('environment', [sys.executable, '-c', probe]),
                ('independent-smoke', [sys.executable, str(ROOT/'bootstrap_smoke.py')])]
    for command in ('verify-theory', 'validate-harness', 'baseline-checks'):
        commands.append((command, [sys.executable, '-m', 'rilo', command, '--config', str(ROOT/'configs/smoke.json')]))
    commands.append(('focused-tests', [sys.executable, '-m', 'unittest', '-v', *FOCUSED_TESTS]))
    evidence_probe = ('import json; from closeout_check import ROOT,load_bundle,verify_evidence; '
                      'print(json.dumps(verify_evidence(ROOT,load_bundle('
                      'ROOT/"docs/closeout/historical-results.json"))))')
    commands.append(('historical-summary', [sys.executable, '-c', evidence_probe]))
    report = {'kind': 'rilo_closeout_check_v1', 'started_utc': stamp,
              'scope': 'Finite deterministic implementation checks; no new study or historical semantic replay.',
              'work_timeout_seconds': args.timeout, 'checks': []}
    code = 0
    try:
        for name, command in commands:
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise TimeoutError('total work deadline reached before the next check')
            result = run_command(command, cwd=ROOT, env=env, timeout=remaining, log_prefix=output/name)
            result['name'] = name
            report['checks'].append(result)
            state = 'TIMEOUT' if result['timed_out'] else 'PASS' if result['returncode'] == 0 else 'FAIL'
            print(f'{name}: {state}', flush=True)
            if result['timed_out'] or result['returncode'] != 0:
                code = 124 if result['timed_out'] else 1
                break
        if code == 0:
            report['historical_evidence'] = json.loads(Path(report['checks'][-1]['stdout_log']).read_bytes())
            evidence = report['historical_evidence']
            print(f'historical summary: {evidence["verified_files"]} original files and '
                  f'{evidence["verified_projections"]} projections checked; '
                  f'{len(evidence["missing_originals"])} originals unavailable; full raw replay NOT run')
    except TimeoutError as error:
        report['error'] = str(error); code = 124
    except KeyboardInterrupt:
        report['error'] = 'interrupted; active child group terminated'; code = 130
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        report['error'] = str(error); code = 1
    report.update(passed=code == 0, exit_code=code, elapsed_seconds=time.monotonic()-started)
    (output/'verification.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(f'Verification record: {output / "verification.json"}')
    if code:
        print('Check failed; retained stdout/stderr and the verification record contain the evidence.', file=sys.stderr)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
