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
