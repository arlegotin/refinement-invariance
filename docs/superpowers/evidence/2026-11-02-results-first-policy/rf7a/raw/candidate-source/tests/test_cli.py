"""CLI errors are return codes, so callers can dispatch safely."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rilo.__main__ import main


class CliTests(unittest.TestCase):
    def test_report_and_audit_default_operations_survive_600_seconds(self):
        from rilo.trajectory_report_inputs import build_trajectory_report_input, REPORT_STAGES
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            root=Path(tmp)
            stages={s:dict(status='not_run',reason='not scheduled',receipts=[],protocols=[]) for s in REPORT_STAGES}
            build_trajectory_report_input(root/'input/report-input.json',stages=stages,controls_reason='not scheduled')
            with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,700*10**9]):
                self.assertEqual(main(['report','--artifact-root',str(root/'input'),'--output',str(root/'report')]),0)
            with patch('rilo.trajectory_reporting.perf_counter_ns',side_effect=[0,701*10**9]):
                self.assertEqual(main(['audit-artifacts','--report',str(root/'report')]),0)
            operation=json.loads((root/'report/report-operation.json').read_bytes())
            self.assertEqual(operation['kind'],'trajectory_report_operation_v2')
            self.assertEqual(operation['elapsed_ns'],700*10**9)

    def test_unknown_command_returns_config_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(["unknown"]), 2)

    def test_missing_or_extra_arguments_return_config_error(self):
        for args in ([], ["discover"], ["discover", "--output"], ["discover", "--output", "unused.json", "--bogus"]):
            with self.subTest(args=args), redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)

    def test_discover_writes_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "environment.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["discover", "--output", str(output)]), 0)
            self.assertEqual(json.loads(output.read_text())["schema_version"], 1)

    def test_help_returns_success(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--help"]), 0)

    def test_failed_numerical_gate_retains_discovery_and_returns_four(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "environment.json"
            with patch("numpy.linalg.svd", side_effect=RuntimeError("no SVD")), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["discover", "--output", str(output)]), 4)
            self.assertFalse(json.loads(output.read_text())["capabilities"]["passed"])

    def test_unwritable_output_returns_config_error(self):
        with tempfile.TemporaryDirectory() as temporary, redirect_stderr(io.StringIO()):
            self.assertEqual(main(["discover", "--output", temporary]), 2)

    def test_missing_freeze_consumes_no_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'protected.json'; path.write_text('{"schema_version":1,"phase":"confirmatory"}')
            with patch('rilo.runner.generate_case') as generate, redirect_stderr(io.StringIO()):
                self.assertEqual(main(['run','--phase','confirmatory','--config',str(path)]),2)
            generate.assert_not_called()

    def test_scientific_validation_commands(self):
        config=Path(__file__).resolve().parents[1]/'configs/smoke.json'
        for command in ('verify-theory','validate-harness','baseline-checks'):
            with self.subTest(command=command), redirect_stdout(io.StringIO()):
                self.assertEqual(main([command,'--config',str(config)]),0)

    def test_runner_errors_have_distinct_exit_codes(self):
        from rilo.artifacts import IntegrityError
        from rilo.runner import GateError
        config=Path(__file__).resolve().parents[1]/'configs/smoke.json'
        for error, code in ((ValueError('bad config'),2),(IntegrityError('corrupt'),3),(GateError('unresolved'),4)):
            with self.subTest(code=code), patch('rilo.runner.verify_theory',side_effect=error), redirect_stderr(io.StringIO()):
                self.assertEqual(main(['verify-theory','--config',str(config)]),code)

    def test_unrepresentable_positive_config_integers_return_two(self):
        source=Path(__file__).resolve().parents[1]/'configs/smoke.json'
        for field in ('runtime_budget_seconds','memory_budget_bytes'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as tmp:
                config=json.loads(source.read_text());config['resources'][field]=10**400
                path=Path(tmp)/'config.json';path.write_text(json.dumps(config))
                with redirect_stderr(io.StringIO()),redirect_stdout(io.StringIO()):
                    self.assertEqual(main(['verify-theory','--config',str(path)]),2)

    def test_final_resource_overrun_returns_four_with_complete_suite(self):
        from rilo.artifacts import allocate_ids,SuiteStore
        from tests.test_runner import fake_profiles
        source=Path(__file__).resolve().parents[1]/'configs/smoke.json'
        for resource in ('memory','storage'):
            with self.subTest(resource=resource),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);config=json.loads(source.read_text())
                config.update(artifact_root=str(root/'run'),registry_path=str(root/'registry.json'))
                config['run_id'],config['replication_id']=allocate_ids(Path(config['registry_path']),new_run=True)
                if resource=='memory':config['resources']['memory_budget_bytes']=10000
                else:config['resources']['storage_budget_bytes']=800000
                path=root/'config.json';path.write_text(json.dumps(config))
                output=io.StringIO();peak=[1];commit=SuiteStore.commit_suite
                def publish(store,*args,**kwargs):
                    result=commit(store,*args,**kwargs)
                    if resource=='memory':peak[0]=20000
                    return result
                with patch('rilo.runner.collect_profiles',side_effect=fake_profiles),patch('rilo.runner._whole_peak',side_effect=lambda:peak[0]),patch.object(SuiteStore,'commit_suite',publish),redirect_stdout(output):
                    self.assertEqual(main(['run','--phase','development','--config',str(path)]),4)
                result=json.loads(output.getvalue())
                self.assertEqual(result['completed_suites'],1)
                self.assertEqual(result['resource_gate']['failure_code'],'RESOURCE_BLOCKED')
