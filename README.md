# Refinement-invariant learning obstruction

A research package for reproducible CPU float64 checks of local learning rules
under mass-preserving factor refinements. The mathematical inputs are
[the blueprint](docs/blueprint.md) and
[the supplied notebook](docs/Refinement-Invariant%20Learning%20Obstruction.ipynb).
Their original contents are preserved; hashes appear in the source ledger.

Task 1 implements the independent bootstrap and environment discovery (G0).
The package's theorem verification, experiment harness, baseline comparison,
protocol freeze and inference commands are subsequent work. No protected
experiments, training, performance study or optimizer-superiority result has
been produced. Bootstrap checks are numerical consistency evidence, not proofs.

The verified initial environment uses native arm64 CPython 3.12.9, NumPy 2.3.5
and SciPy 1.17.0 on macOS 26.7.1. Both distributions report Apple Accelerate in
their build configuration. Optional hardware values are recorded as unavailable
when OS probes are denied; available memory is a labeled reclaimable-page
estimate. Thread environment variables are recorded verbatim; null means unset,
and does not assert a native-library thread count. These checks establish CPU
capability, not an M3 Max performance result.

Inspect an available interpreter's version and architecture before creating a
virtual environment. For the initial native macOS 14+ arm64 / CPython 3.12 route:

```sh
/opt/homebrew/bin/python3.12 -c 'import platform, sys; print(sys.version); print(platform.machine())'
/opt/homebrew/bin/python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock.txt
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python bootstrap_smoke.py
.venv/bin/python -m unittest discover -v
.venv/bin/python -m rilo discover --output runs/environment.json
```

The first command must report `arm64`; select an existing compatible native
interpreter explicitly if it lives elsewhere. Do not alter a system Python.
`requirements.lock.txt` includes exact runtime and installation-tool versions
with hashes; `wheel-manifest.json` retains the downloaded wheel filenames,
sizes and SHA-256 values. The lock binds this wheel platform. For a different
platform, retain a separate compatible binary-wheel manifest/lock, record the
change in `protocol/amendments.jsonl`, and rerun the same checks. Do not compile
NumPy/SciPy from source or silently change precision.

`bootstrap_smoke.py` copies blueprint §§5.3–5.4 independently and imports no
package code. It checks the nilpotent/shear stall, sharp identity-insertion
bounds, adverse general split, descent pairing, simultaneous exponential step
and contextual velocity. Its successful output is `{"smoke": "passed"}`.
The small-fixture tolerances are not a condition-sweep policy.

`discover` writes a schema-versioned JSON record containing interpreter and OS,
hardware probes and missing-value reasons, dependencies, BLAS build information,
array layout, thread settings, storage, source hashes, and float64
multiplication/QR/SVD/solve/exponential checks. Kernel failures are retained.
Exit codes are 0 for completion, 2 for invalid invocation/output configuration,
and 4 for a failed numerical capability gate. Future integrity checks reserve 3.

Raw runs, environments, build outputs and generated report tables/figures are
ignored by git. `configs/smoke.json` describes only the independent G0 fixture
set; later runtime experiment configurations require their own validation.
The source ledger distinguishes inherited source inspections from new local
execution. Dependency and source notices are in `THIRD_PARTY_NOTICES.md`.
