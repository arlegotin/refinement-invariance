# Refinement-invariant learning obstruction

A research package for reproducible CPU float64 checks of local learning rules
under mass-preserving factor refinements. The mathematical inputs are
[the blueprint](docs/blueprint.md) and
[the supplied notebook](docs/Refinement-Invariant%20Learning%20Obstruction.ipynb).
Their original contents are preserved; hashes appear in the source ledger.

The package now implements theorem and harness checks, local/context controls,
reproducible development selection, pilot calibration, protocol sealing,
confirmation, stress diagnostics, fresh replication, and artifact-driven reports.
**Actual development is complete and admitted:** two full suites, 12,960 rows,
and no distinct candidate beyond the existing raw right-sided rule. The recorded
[no-candidate decision](protocol/no-candidate.json) omits the redundant pilot,
protocol seal, protected superiority comparison and replication under the
predeclared applicability gate. Their precision targets are not claimed achieved.
The full matched-case frontier and stress diagnostics are prepared but not yet
executed. The isolated earlier N=1 preview is excluded from this study.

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

The completed code stage is exercised on the native arm64 CPython 3.12.9 /
NumPy 2.3.5 / SciPy 1.17.0 CPU environment described above. Matplotlib 3.10.7
and its complete installed runtime dependency closure are now pinned in the
wheel manifest/lock, included in discovery, and attributed in the notices.
Matplotlib uses a writable temporary cache and the Agg static backend.
Actual M3 Max production hardware/backend records will be retained with the
study; sandbox-denied probes are never silently attached to unsandboxed results.

`configs/study.json` records prospective settings without allocating IDs. The
pilot starts at 14 suites and may expand 14→28→56 solely for SD precision.
Its criterion is a **95% bootstrap SD interval relative half-width <= 0.4**,
not a 20% interval half-width: roughly 20% relative SD standard error at N=14
corresponds to about 38% normal-approximation 95% half-width. The upper pilot SD
still determines confirmation N for h=0.01. Production suite IDs start at
1,000,000 / 2,000,000 / 3,000,000 / 4,000,000 for development/pilot/confirmation/
stress; the separate exploratory frontier starts at 5,000,000. Fresh replication
keeps suite IDs and allocates a new replication ID. Settings are prospective
engineering choices, not evidence of feasibility.

After code review and production calibration, the supported execution commands
are:

```sh
.venv/bin/python -m rilo run --phase development --config configs/development.json
.venv/bin/python -m rilo run --phase pilot --config configs/pilot.json
.venv/bin/python -m rilo freeze --protocol protocol/confirmatory.json
.venv/bin/python -m rilo run --phase confirmatory --config configs/confirmatory.json --protocol protocol/confirmatory.json
.venv/bin/python -m rilo analyze --phase confirmatory --protocol protocol/confirmatory.json
.venv/bin/python -m rilo run --phase stress --config configs/stress.json
.venv/bin/python -m rilo confirm-replication --protocol protocol/confirmatory.json
.venv/bin/python -m rilo report --artifact-root runs/study --output reports/
.venv/bin/python -m rilo audit-artifacts --report reports/findings.md
```

The checked-in runtime templates still require allocated IDs and observed
calibration bindings. They are not a completed production protocol. Production
commands must use one consistent authorized hardware-discovery permission
context. Complete no-candidate and resource-limited outcomes are valid research
results; redundant superiority comparisons and optional trajectories stay gated.

`rilo.study.record_diagnostics(config, output)` retains deterministic gates,
exact shear curves and analytic cycle logs. `frontier_config` and `run_frontier`
execute the prospectively declared, separately rooted matched-case frontier
(candidate, eight fixed locals, three contextual controls) without retuning or
pooling with protected inference. The frontier records its own final admission
and reuses completed artifacts without redrawing cases.

Report roots contain `report-input.json` with exactly `schema_version: 1` and a
`references` list. Each reference has unique `role`, `kind` (`run`, `protocol`,
`diagnostics`, `source_ledger`, or `theory`), absolute `path`, and actual file-byte
`sha256`. A `run` points to its retained runtime configuration; a `protocol`
points to the matching seal. The manifest records all input roots, canonical
suite/checkpoint/provenance dependencies, output hashes and separately measured
reporting overhead. With no `--artifact-root`, `report` reuses the existing report
manifest's roots, or defaults to `runs/study` for first generation.

Reports regenerate scalar tables from complete canonical suites and reuse both
cached protected intervals. The audit verifies historical evidence, complete row
plans, claim/stage tables, findings, and re-renders all four figures from the saved
scalar table. Exact curves have no confidence bands; sampled descriptive means
use suite-level uncertainty and cannot silently discard failed method rows.
Bitwise figure regeneration requires the retained plotting environment. The
source ledger preserves inherited access limitations; its title/date corrections
were transcribed from intact inherited records, with no new literature retrieval.
