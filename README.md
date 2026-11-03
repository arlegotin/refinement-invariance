# Refinement-invariant learning obstruction

Can a learning rule behave the same when a matrix factorization is rewritten without changing the represented model? This project studies that question. Its mathematical obstruction concerns continuous, factor-local rules on real invertible square matrices of dimension at least two; it does not rule out useful learning algorithms. Reproducible CPU float64 checks support the obstruction and test its assumptions. The mathematical inputs are
[the blueprint](docs/blueprint.md) and
[the supplied notebook](docs/Refinement-Invariant%20Learning%20Obstruction.ipynb).
The [original blueprint](docs/superpowers/evidence/2026-11-02-results-first-policy/originals/docs/blueprint.md) and notebook bytes are preserved; the current blueprint records the results-first continuation. Hashes appear in the source ledger.

The package now implements theorem and harness checks, local/context controls,
reproducible development selection, pilot calibration, protocol sealing,
confirmation, stress diagnostics, fresh replication, and artifact-driven reports.
**Original instantaneous-study development is complete and admitted:** two full suites, 12,960 rows,
and a best-found search returning the existing raw right-sided rule exactly.
This is not a continuum-optimality certificate. The recorded
[no-candidate decision](protocol/no-candidate.json) omits the redundant pilot,
protocol seal, protected superiority comparison and replication under the
predeclared applicability gate. Their precision targets are not claimed achieved.
All 675 targeted stress rows passed independent formula checks. The separate
full matched-case frontier completed with 19,440/19,440 rows ok and passed
resource admission. The report audit passed, and independent regeneration
reproduced the scalar table, findings and four figures byte-for-byte.
See the [execution summary](reports/execution-summary.md)
for the scientific results, actual units, costs and limitations. Conditional
training trajectories were not admitted; no differentiated local candidate or
application-value question emerged. The earlier N=1 preview is excluded.

**The capped training attempts did not complete the learning comparison.** It asks whether lower rewrite sensitivity improves prediction risk within a fixed training budget. The original run stopped after an execution defect, with four partial rows and no complete suites; its [interruption report](reports/trajectories/run-1-interrupted/findings.md) passed audit and regeneration. One prospectively authorized corrected run has completed fresh calibration, eta controls and tuning. Both primary methods exhausted their fixed tuning allowance, so the search does not establish optimizer superiority. The corrected attempt finalized one 576-row development suite, then its runtime gate rejected the second suite before it started. The planned two-suite comparison and four-suite frontier were therefore not completed; no protected learning inference or replication ran. The retained single suite is not substituted for the planned comparison. These results leave practical learning benefit unresolved; engineering validation does not establish better optimization. The corrected historical report build also exceeded its runtime allowance; its frozen input is preserved, and a corrected audit pass is not claimed. See the [execution notes](docs/paired-training-execution.md), [design](docs/superpowers/specs/2026-11-01-paired-training-design.md), and [known reader limitation](docs/superpowers/paired-training-known-limitations.md). Original reports remain unchanged.

**Results-first continuation is in progress.** The [execution plan](docs/superpowers/plans/2026-11-02-results-first-execution.md) and [policy design](docs/superpowers/specs/2026-11-02-results-first-execution-design.md) replace elapsed-time stopping with completion of the declared scientific work and precision criteria, under measured memory/storage safeguards. Implementation and verification are still underway; the complete protected test pipeline has not passed, and the decisive fresh training experiment has not started. The goal is a complete comparison and audited publication, including a negative outcome. Software tests establish implementation behavior; learning claims require the fresh experiment. Follow the [current status](docs/paired-training-execution.md).

The actual study ran on an Apple M3 Max with 36 GiB physical RAM, native arm64
CPython 3.12.9, NumPy 2.3.5 and SciPy 1.17.0 on macOS 26.7.1. Both numerical
distributions report Apple Accelerate in their build configuration. Optional
hardware values are recorded as unavailable
when OS probes are denied; available memory is a labeled reclaimable-page
estimate. Thread environment variables are recorded verbatim; null means unset,
and does not assert a native-library thread count. The retained synthetic
timings characterize these diagnostic workloads; they do not establish
training or practical optimizer superiority.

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
Actual M3 Max hardware/backend records are retained with each study phase;
sandbox-denied probes are never attached to unsandboxed results.

`configs/study.json` records the settings declared before allocation. On a
distinct-candidate branch the pilot would start at 14 suites and expand
14→28→56 solely for SD precision; this study did not enter that branch.
Its criterion is a **95% bootstrap SD interval relative half-width <= 0.4**,
not a 20% interval half-width: roughly 20% relative SD standard error at N=14
corresponds to about 38% normal-approximation 95% half-width. The upper pilot SD
still determines confirmation N for h=0.01. Production suite IDs start at
1,000,000 / 2,000,000 / 3,000,000 / 4,000,000 for development/pilot/confirmation/
stress; the separate exploratory frontier starts at 5,000,000. Fresh replication
keeps suite IDs and allocates a new replication ID. These precision settings
remain unexecuted; completed resource receipts separately establish admission
for the phases that actually ran.

The actual study used these development and stress commands at historical
scientific source `ced296c6…16d35`, after source review:

```sh
.venv/bin/python -m rilo run --phase development --config configs/development.json
.venv/bin/python -m rilo run --phase stress --config configs/stress.json
```

The historical frontier invocation used the retained selection binding,
without a new search:

```sh
.venv/bin/python - <<'PY_FRONTIER'
from rilo.configuration import read_json
from rilo.study import run_frontier
run_frontier(read_json("configs/frontier.json"), read_json("protocol/no-candidate.json")["selection"])
PY_FRONTIER
```

After the study, authorized amendments isolated registry tests, corrected the
condition plot, and required all eligible linked replications to support a
parent's replicated-improvement label. The original-study post-amendment, pre-follow-up source was therefore
`d39d9120…905a1ca`; raw study data and all six no-candidate report outputs are
unchanged. The separate original trajectory attempt used `79ea96a7…2edc0e`; its single corrected descriptive recovery uses `82a17092…4a055`. Current code can report/audit historical artifacts, but live generation or resume with the
old study configs correctly rejects the changed source hash. Running the
historical measurement commands requires the exact recorded science source;
a new study requires fresh linked IDs/configuration and prospective settings.
Do not replace recorded IDs, configs or provenance in place. See the
[amendment record](protocol/amendments.jsonl). The fixture/renderer amended full suite
passed 244 tests before the final publication-classification correction. That
correction passed all 27 reporting/study covering tests. Fresh full-suite
validation then passed 246 tests, and the actual-artifact audit passed with
71 references, three runs and the unchanged scalar hash.
`configs/pilot.json`, `configs/confirmatory.json` and
`protocol/confirmatory.json` remain unused templates, not a production seal.
All actual commands used one consistent authorized native hardware context.

With the retained input index and complete artifact roots, regenerate and audit:

```sh
.venv/bin/python -m rilo report --artifact-root runs/study --output reports/
.venv/bin/python -m rilo audit-artifacts --report reports/findings.md
```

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
cached protected intervals when an applicable protected comparison was executed.
This no-candidate study has no protected intervals; descriptive suite intervals
are explicitly labeled and do not substitute for them. The audit verifies
historical evidence, complete row plans, claim/stage tables, findings, and
re-renders all four figures from the saved scalar table. Exact curves have no confidence bands; sampled descriptive means
use suite-level uncertainty and cannot silently discard failed method rows.
Bitwise figure regeneration requires the retained plotting environment. The
source ledger preserves inherited access limitations; its title/date corrections
were transcribed from intact inherited records, with no new literature retrieval.
