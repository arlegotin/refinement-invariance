"""Observed native CPU environment and independent float64 kernel checks.

Optional OS probes have explicit missing values and reasons. No serial numbers
or unrelated identifiers are requested. Kernel failures are recorded, not hidden
by a precision/backend fallback.
"""

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

import numpy as np
import scipy
from scipy.linalg import expm, solve

JsonObject = dict[str, object]


def capability_checks() -> JsonObject:
    """Exercise each required CPU kernel against a known float64 identity."""
    matrix = np.array([[2., 1.], [0., 3.]], dtype=np.float64)
    identity = np.eye(2, dtype=np.float64)

    def qr():
        q, r = np.linalg.qr(matrix)
        actual = np.concatenate(((q @ r).ravel(), (q.T @ q).ravel()))
        expected = np.concatenate((matrix.ravel(), identity.ravel()))
        return actual, expected

    def svd():
        u, s, vh = np.linalg.svd(matrix)
        return (u * s) @ vh, matrix

    operations = {
        "multiply": lambda: (matrix @ matrix, np.array([[4., 5.], [0., 9.]])),
        "qr": qr,
        "svd": svd,
        "solve": lambda: (matrix @ solve(matrix, identity), identity),
        "expm": lambda: (
            expm(np.array([[0., 1.], [0., 0.]])),
            np.array([[1., 1.], [0., 1.]]),
        ),
    }
    results = {}
    for name, operation in operations.items():
        try:
            actual, expected = operation()
            if actual.dtype != np.dtype("float64") or not np.isfinite(actual).all():
                raise FloatingPointError("Kernel did not produce finite float64")
            error = float(np.linalg.norm(actual - expected))
            scaled = error / max(
                1., float(np.linalg.norm(actual)), float(np.linalg.norm(expected))
            )
            np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-13)
            results[name] = {
                "status": "passed", "dtype": str(actual.dtype),
                "absolute_error": error, "scaled_error": scaled, "reason": None,
            }
        except Exception as error:
            results[name] = {
                "status": "failed", "dtype": None,
                "absolute_error": None, "scaled_error": None,
                "reason": f"{type(error).__name__}: {error}",
            }
    return {
        "schema_version": 1, "dtype": "float64", "backend": "cpu",
        "passed": all(result["status"] == "passed" for result in results.values()),
        "operations": results,
    }


def _probe(command: list[str], parse=str, *, execution_policy=None) -> JsonObject:
    from .execution_policy import validate_execution_policy
    timeout=5 if execution_policy is None else None
    if execution_policy is not None:validate_execution_policy(execution_policy)
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, check=True, timeout=timeout
        )
        raw = result.stdout.strip()
        if not raw:
            raise ValueError("Empty response")
        value = parse(raw)
        return {
            "value": value, "status": "measured", "source": command, "reason": None,
        }
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        detail = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            detail += f"; {error.stderr.strip()}"
        return {
            "value": None, "status": "unavailable", "source": command,
            "reason": f"{type(error).__name__}: {detail}",
        }


def _available_memory(raw: str) -> int:
    page_match = re.search(r"page size of (\d+) bytes", raw)
    names = ("Pages free", "Pages inactive", "Pages speculative")
    counts = [re.search(rf"{name}:\s+(\d+)", raw) for name in names]
    if page_match is None or any(count is None for count in counts):
        raise ValueError("Unrecognized vm_stat page report")
    page_size = int(page_match.group(1))
    # Conservative reclaimable-page estimate, not a measured allocation budget.
    pages = [int(count.group(1)) for count in counts]
    return page_size * sum(pages)


def discover(output: Path, *, execution_policy=None) -> JsonObject:
    """Write a JSON-safe capability/provenance record to ``output``."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    def probe(command, parse=str):
        return _probe(command,parse,execution_policy=execution_policy)
    hardware = {
        "model": probe(["/usr/sbin/sysctl", "-n", "hw.model"]),
        "chip": probe(["/usr/sbin/sysctl", "-n", "machdep.cpu.brand_string"]),
        "native_architecture": probe(["/usr/bin/uname", "-m"]),
        "physical_memory_bytes": probe(["/usr/sbin/sysctl", "-n", "hw.memsize"], int),
        "available_memory_bytes": probe(["/usr/bin/vm_stat"], _available_memory),
        "power_mode": probe(["/usr/bin/pmset", "-g", "custom"]),
        "physical_cpu_count": probe(["/usr/sbin/sysctl", "-n", "hw.physicalcpu"], int),
        "translated_process": probe(["/usr/sbin/sysctl", "-n", "sysctl.proc_translated"], int),
    }
    if hardware["available_memory_bytes"]["status"] == "measured":
        hardware["available_memory_bytes"]["status"] = "estimate"
        hardware["available_memory_bytes"]["reason"] = (
            "Free + inactive + speculative pages; not a guaranteed allocation budget"
        )
    root = Path(__file__).resolve().parents[2]
    sources = {}
    for name in (
        "docs/blueprint.md", "docs/Refinement-Invariant Learning Obstruction.ipynb"
    ):
        source = root / name
        sources[name] = (
            hashlib.sha256(source.read_bytes()).hexdigest() if source.is_file() else None
        )
    layout = np.eye(2, dtype=np.float64)
    record = {
        "schema_version": 1,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "os": {
            "system": platform.system(), "release": platform.release(),
            "version": platform.version(), "macos_version": platform.mac_ver()[0] or None,
        },
        "hardware": hardware,
        "interpreter": {
            "executable": sys.executable, "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "architecture": platform.machine(),
            "pointer_bits": 8 * np.dtype(np.intp).itemsize,
        },
        "dependencies": {
            name: importlib.metadata.version(name)
            for name in ("numpy", "scipy", "pip", "setuptools", "wheel", "rilo",
                         "matplotlib", "contourpy", "cycler", "fonttools", "kiwisolver",
                         "packaging", "pillow", "pyparsing", "python-dateutil", "tzdata")
        },
        "blas": {
            "numpy": np.show_config(mode="dicts"),
            "scipy": scipy.show_config(mode="dicts"),
        },
        "layout": {
            "dtype": str(layout.dtype), "reference_order": "C",
            "c_contiguous": bool(layout.flags.c_contiguous),
            "f_contiguous": bool(layout.flags.f_contiguous),
        },
        "threads": {
            name: os.environ.get(name)
            for name in (
                "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS",
            )
        },
        "storage": {
            "path": str(output.parent.resolve()),
            "free_bytes": shutil.disk_usage(output.parent).free,
        },
        "sources": sources,
        "capabilities": capability_checks(),
    }
    output.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return record
