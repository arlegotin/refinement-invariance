"""Discovery must report observations, preserve provenance and exercise float64."""

import ast
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest.mock import patch

from rilo.environment import capability_checks, discover


ROOT = Path(__file__).resolve().parents[1]
SOURCE_HASHES = {
    "docs/blueprint.md": "96b0d50dce722439f3c35181e66566bc2f01cb3a0383540a5ed23164e0f5f103",
    "docs/Refinement-Invariant Learning Obstruction.ipynb": "a50d87b15fcaa3a9d4bf7bb49cc18844750fe1f697c461ff5eea3e9510cc8758",
}
ORIGINAL_SOURCE_HASHES = {
    "docs/superpowers/evidence/2026-11-02-results-first-policy/originals/docs/blueprint.md":
        "3c2e3141fae888a8255f62331b7a8c08c7800afb2b403b6e6e54471d519d86c1",
    "docs/Refinement-Invariant Learning Obstruction.ipynb":
        "a50d87b15fcaa3a9d4bf7bb49cc18844750fe1f697c461ff5eea3e9510cc8758",
}


class EnvironmentTests(unittest.TestCase):
    def test_discovery_schema(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "nested" / "environment.json"
            record = discover(output)
            self.assertEqual(record["schema_version"], 1)
            self.assertEqual(json.loads(output.read_text()), record)
            self.assertEqual(record["interpreter"]["executable"], sys.executable)
            self.assertEqual(record["interpreter"]["architecture"], platform.machine())
            for name in ("numpy", "scipy", "pip", "setuptools", "wheel", "rilo"):
                self.assertEqual(record["dependencies"][name], importlib.metadata.version(name))
            self.assertTrue(record["blas"]["numpy"])
            self.assertTrue(record["blas"]["scipy"])
            self.assertGreater(record["storage"]["free_bytes"], 0)
            self.assertEqual(record["layout"]["dtype"], "float64")
            self.assertEqual(record["sources"], SOURCE_HASHES)

    def test_optional_os_commands_unavailable_are_explicit(self):
        with tempfile.TemporaryDirectory() as temporary:
            with patch("rilo.environment.subprocess.run", side_effect=FileNotFoundError("missing")):
                record = discover(Path(temporary) / "environment.json")
        for key in ("model", "chip", "physical_memory_bytes", "available_memory_bytes", "power_mode", "native_architecture"):
            self.assertIsNone(record["hardware"][key]["value"])
            self.assertEqual(record["hardware"][key]["status"], "unavailable")
            self.assertTrue(record["hardware"][key]["reason"])

    def test_float64_capabilities(self):
        checks = capability_checks()
        self.assertEqual(checks["schema_version"], 1)
        self.assertEqual(checks["dtype"], "float64")
        self.assertTrue(checks["passed"])
        for name in ("multiply", "qr", "svd", "solve", "expm"):
            with self.subTest(operation=name):
                self.assertEqual(checks["operations"][name]["status"], "passed")
                self.assertEqual(checks["operations"][name]["dtype"], "float64")
                self.assertLess(checks["operations"][name]["absolute_error"], 1e-11)

    def test_failed_capability_is_recorded(self):
        with patch("numpy.linalg.svd", side_effect=RuntimeError("SVD unavailable")):
            checks = capability_checks()
        self.assertFalse(checks["passed"])
        self.assertEqual(checks["operations"]["svd"]["status"], "failed")
        self.assertIn("SVD unavailable", checks["operations"]["svd"]["reason"])
        self.assertEqual(checks["operations"]["multiply"]["status"], "passed")
        json.dumps(checks, allow_nan=False)

    def test_malformed_os_responses_are_unavailable(self):
        import subprocess

        malformed = subprocess.CompletedProcess([], 0, stdout="unexpected output", stderr="")
        with tempfile.TemporaryDirectory() as temporary:
            with patch("rilo.environment.subprocess.run", return_value=malformed):
                record = discover(Path(temporary) / "environment.json")
        self.assertIsNone(record["hardware"]["available_memory_bytes"]["value"])
        self.assertEqual(record["hardware"]["available_memory_bytes"]["status"], "unavailable")

    def test_denied_os_probes_retain_operating_system_reason(self):
        import subprocess

        denied = subprocess.CalledProcessError(1, ["sysctl"], stderr="Operation not permitted")
        with tempfile.TemporaryDirectory() as temporary:
            with patch("rilo.environment.subprocess.run", side_effect=denied):
                record = discover(Path(temporary) / "environment.json")
        self.assertIsNone(record["hardware"]["physical_memory_bytes"]["value"])
        self.assertIn("Operation not permitted", record["hardware"]["physical_memory_bytes"]["reason"])

    def test_supplied_sources_are_unchanged(self):
        # The authorized live blueprint and archived mathematical source have
        # distinct identities. The original notebook remains pinned unchanged.
        for name, expected in (SOURCE_HASHES | ORIGINAL_SOURCE_HASHES).items():
            with self.subTest(source=name):
                self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), expected)

    def test_bootstrap_is_independent_and_passes(self):
        import bootstrap_smoke

        self.assertEqual(bootstrap_smoke.smoke(), {"smoke": "passed"})
        tree = ast.parse((ROOT / "bootstrap_smoke.py").read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                self.assertFalse(any(name.name.startswith("rilo") for name in node.names))
            if isinstance(node, ast.ImportFrom):
                self.assertFalse((node.module or "").startswith("rilo"))
