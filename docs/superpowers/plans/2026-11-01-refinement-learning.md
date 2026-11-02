# Refinement-Invariant Learning Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce an auditable mathematical reproduction and general-rewrite diagnostic study, with conditional training experiments only when their scientific gate is met.

**Architecture:** A small `src/rilo` package separates local rules, contextual controls, immutable circuit snapshots, measurement, and canonical artifact storage. Development selection and pilot calibration precede a hashed protocol freeze; protected results aggregate whole paired suites. Reports derive from persisted artifacts and preserve negative and inconclusive outcomes.

**Tech Stack:** Native Python 3.12 baseline, CPU float64 NumPy/SciPy, standard-library unittest/JSON/dataclasses, optional locked plotting or high-precision packages when justified.

**Spec:** [Research PoC specification](../specs/2026-11-01-refinement-learning-design.md). Read it together with [blueprint](../../blueprint.md); the [original notebook](../../Refinement-Invariant%20Learning%20Obstruction.ipynb) is mathematical provenance. Tasks 1–11 are complete on the applicable predeclared no-candidate branch: code independently reviewed; actual development, matched frontier and stress completed; artifact audit and independent regeneration passed. Checked steps describe completion of their applicable branch, not execution of omitted pilot/seal/protected commands. Conditional Task12 was not admitted. See the [execution summary](../../../reports/execution-summary.md) for actual evidence and the authorized post-study fixture/presentation amendment.

## Global Constraints

- Use the current branch; make meaningful commits at independently verified milestones.
- Use real, square, invertible factors; the main theorem has n >= 2, with n = 1 as a control.
- Use CPU float64 as the reference; local rules receive only their factor, local gradient, and fixed method configuration.
- Use unweighted positive directions F; apply the negative sign and positive mass exactly once in represented velocities.
- Preserve total mass 1 in experiments and use one immutable old-gradient snapshot for every simultaneous trial.
- Use NumPy, SciPy, and standard-library unittest for the required path; lock the discovered native environment before scientific execution.
- Use master seed 20261031 and namespaces development=1, pilot=2, confirmatory=3, robustness=4, timing_order=5, trajectories=6, bootstrap=7.
- Use the 270-stratum, 810-case-per-suite main population and suite index as the independent statistical unit.
- Never drop planned failures or report a zero-rule stall as an invariance success.
- Preserve source/configuration/dependency/environment provenance and exactly-once completed-suite accounting across recovery.
- Keep training, large-scale measurements, and practical optimizer claims conditional on their declared gates.

## Review Focus

1. Zero/nonfinite directions can manufacture a low discrepancy score; Task 5 tests null/stall/ascent semantics, Task 9 blocks incomplete primary comparisons.
2. Unequal masses or mutable arrays can break compatibility despite a frozen dataclass; Tasks 2 and 4 test mass conservation, read-only copies, and old-gradient behavior.
3. A benign W can conceal ill-conditioned factors and context solves; Tasks 4, 5 and 10 retain condition/solve diagnostics and never silently regularize.
4. An interruption after suite publication can duplicate or lose observations; Task 6 injects every publication-window failure and Task 7 verifies end-to-end resume.
5. Timing/method order, source drift or a fresh process can change data or contaminate confirmation; Tasks 5, 7 and 9 test seed independence, provenance rejection, and sealed protected phases.

---

## File structure and shared data decisions

Create the package at this repository's root. The two supplied documents remain unchanged. `artifacts.py` is an explicit addition to the blueprint tree. Tests use `unittest.TestCase` and `numpy.testing`; all snippets below are assertions inside those test methods, with imports from the named interfaces. Add `tests/__init__.py` so targeted dotted-module commands work.

| Files | Owns |
|---|---|
| `pyproject.toml`, `requirements.lock.txt`, `bootstrap_smoke.py`, `THIRD_PARTY_NOTICES.md`, `.gitignore`, `README.md` | Installation, reference environment, independent smoke, attribution and truthful execution status |
| `src/rilo/__init__.py`, `__main__.py`, `environment.py` | CLI dispatch and discovery |
| `src/rilo/circuits.py`, `rules.py`, `context.py`, `integrators.py` | Circuit algebra, local methods, contextual methods and finite steps |
| `src/rilo/generators.py`, `metrics.py`, `artifacts.py`, `runner.py` | Cases, measurements, persistence and orchestration |
| `src/rilo/tuning.py`, `analysis.py`, `reporting.py` | Selection, frozen inference and artifact-driven reporting |
| `protocol/theory.md`, `claims.md`, `source_ledger.jsonl`, `decisions.jsonl`, `amendments.jsonl`, `confirmatory.json` | Proofs, claim registry, inherited source limitations, decisions and immutable methodological records |
| `configs/{smoke,development,pilot,confirmatory,stress,trajectories}.json`, `data/manifests/registry.json` | Versioned config templates and stable ID allocation |
| `tests/test_*.py` | Independent contracts and recovery tests |
| `runs/`, `reports/{tables,figures}/`, `reports/findings.md` | Ignored raw artifacts/exports; concise tracked findings with artifact hashes |

Use frozen dataclasses for typed records and explicit JSON codecs. `Array` means a finite float64 `numpy.ndarray`; `JsonObject` means `dict[str, object]` restricted to JSON values. `MethodConfig(method_id: str, family: str, weights: tuple[float,float,float] | None, normalized: bool)` belongs to `rules.py`; local families are `gd`, `left`, `right`, `symmetric`, `mixed`, `trace`, `central`, `bad`, `zero`. A mixed rule requires nonnegative weights summing to one. Invalid controls have explicit metadata and never enter candidate selection.

`Case` in `generators.py` contains `case_id`, `stratum_id`, `data_repetition_id`, `B`, `C`, `G`, `seed_material`, and prescribed/realized condition metadata. `Measurement` in `metrics.py` contains both direction norms, residual metrics, pairings/cosines/gains/speeds, angle, `status`, and optional failure code/reason. Undefined values are `None`, never NaN. `SuiteKey(run_id:int, replication_id:int, phase:str, suite_id:int)` and `RowKey(..., case_id:str, method_id:str, mass_id:int)` belong to `artifacts.py`; all integer IDs are nonnegative and seed words must be below 2**32, excluding bool.

All config objects have `schema_version=1`, reject unknown fields, and serialize with `allow_nan=False`. The runtime common config contains `phase`, `run_id`, `replication_id`, `suite_ids`, `method_configs`, `population`, `numerics`, `timing`, `resources`, and `artifact_root`. `population` is a named frozen population plus its explicit maps/weights; `numerics` records fixture tolerances and the condition-aware error policy; `timing` records warm-up, repeats, order seed and measurement boundaries; `resources` records memory/storage limits, observational runtime forecasts and admission policy. Earlier schemas with elapsed-time budgets are historical compatibility; future execution follows the [results-first design](../specs/2026-11-02-results-first-execution-design.md) and [completion plan](2026-11-02-results-first-execution.md). Phase-specific additions are defined in Tasks 8, 9 and 12. Versioned development/trajectory templates may have null calibration values; runtime validation rejects those values before executing the dependent phase. CI smoke uses complete tiny configs rather than a protected population.

Tasks 1–11 first build and test the required package. Exploratory development/pilot previews may run earlier, but the production development, pilot, final freeze and protected experiments run only in Task 11 after the code is stable. Use the authoritative source-tree hash in spec §8 and keep git revision as additional provenance. This prevents the later CLI/reporting changes or a protocol-only commit from invalidating a just-frozen run. A subsequent scientific source change requires fresh calibration/freeze as appropriate and a linked run; no old freeze is overwritten.

## Task 1: Establish provenance, native capability and independent bootstrap (WP00)

**Files:** Create root installation/status files, `src/rilo/{__init__,__main__,environment}.py`, `tests/{__init__,test_environment,test_cli}.py`, `configs/smoke.json`, `protocol/{claims.md,source_ledger.jsonl,decisions.jsonl,amendments.jsonl}`.

**Interfaces:** `environment.discover(output: Path) -> JsonObject`; `environment.capability_checks() -> JsonObject`; `__main__.main(argv: list[str] | None = None) -> int`; independent `bootstrap_smoke.smoke() -> dict[str,str]`.

- [x] **Step 1: Write failing environment/CLI tests.** `test_unknown_command_returns_config_error` asserts `self.assertEqual(main(["unknown"]), 2)`; `test_discovery_schema` asserts `self.assertEqual(discover(output)["schema_version"], 1)`. Mock optional OS commands so unavailable fields are explicit and do not masquerade as measured values. Assert `capability_checks()` records passing float64 multiply/QR/SVD/solve/expm, and discovery writes actual interpreter architecture and dependency versions. Test source hashes against the two values in spec §1.
- [x] **Step 2: Run `python3 -m unittest tests.test_environment tests.test_cli -v`.** Expect import/interface failures before implementation. Once tests exist, any available bootstrap interpreter can run discovery tests; numerical tests require the selected environment below.
- [x] **Step 3: Implement installation and discovery.** Inspect interpreter, OS and wheel compatibility first. Use a native compatible CPU set, preferring NumPy 2.3.5/SciPy 1.17.0; record any difference. Create `.venv`, install binary wheels, retain a hashed wheel manifest in addition to the exact lock, and install editable `rilo` with `--no-deps`. Do not mutate system Python or launch a source build. Copy blueprint §§5.3–5.4 into the independent bootstrap, including shear, sharp bounds, adverse split, descent, exponential and context assertions; it must not import `rilo`.
- [x] **Step 4: Verify G0.** Run `.venv/bin/python bootstrap_smoke.py`, `.venv/bin/python -m unittest tests.test_environment tests.test_cli -v`, and `.venv/bin/python -m rilo discover --output runs/environment.json`. Expect `{"smoke":"passed"}`, passing tests and an honest capability record. Confirm hashes of original inputs remain unchanged. If native dependencies are unavailable, record the gate and continue only documentation that does not require execution.
- [x] **Step 5: Commit verified source/config/provenance files** with `chore: establish reproducible CPU research environment`. Ignore `.venv`, bytecode, raw runs and generated report tables/figures; do not stage downloaded wheels or machine-specific discoveries. Add only explicit task paths.

## Task 2: Implement circuit snapshots, gradients and mass-preserving rewrites (WP02 foundation)

**Files:** Create `src/rilo/circuits.py`, `tests/test_circuits.py`, `tests/test_gradients.py`.

**Interfaces:** `Circuit(factors: list[Array], masses: Array)`; `CircuitSnapshot(W, prefix, suffix, global_grad, local_grads)` with read-only array copies; `snapshot(circuit: Circuit, G: Array) -> CircuitSnapshot`; `represented_velocity(circuit: Circuit, snap: CircuitSnapshot, directions: list[Array]) -> Array`; `split_gate(circuit: Circuit, index:int, B:Array, C:Array, t:float, *, rtol:float, atol:float) -> tuple[Circuit,JsonObject]`; `merge_gates(circuit: Circuit, index:int) -> tuple[Circuit,JsonObject]`.

- [x] **Step 1: Write failing algebra/gradient tests.** In `test_snapshot_product_and_isolation`, for factors diag(1,2), diag(2,1), masses (.3,.7), use `assert_array_equal(snap.W, 2*np.eye(2))` and `self.assertFalse(snap.W.flags.writeable)`. Assert prefix/suffix endpoints I and local gradients equal the two chain-rule expressions. A split of a mass-.6 gate at t=.25 must produce masses .15 and .45 and preserve all other gates. Mutating source arrays after snapshot must not alter it; assigning to snapshot arrays must fail. Invalid shape, singular/nonfinite factor, zero/negative mass, nonunit mass sum, t endpoints and mismatched B@C must raise `ValueError`.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_circuits tests.test_gradients -v`.** Expect missing-interface failures.
- [x] **Step 3: Implement the interfaces.** Copy/validate inputs, build prefix/suffix once, and apply the sign only in `represented_velocity`. Numerical product equality uses supplied tolerances; no silent mass normalization. Merge adjacent gates by multiplication and mass addition. In gradient tests use the centered geometric step ladder on `L(W)=||W-T||^2/2`; retain evidence of a stable finite-difference range.
- [x] **Step 4: Verify.** Run the two test modules; expect all tests to pass, represented velocity equal to the independently expanded product derivative, and split/merge round trips preserving W and total mass at the recorded tolerance.
- [x] **Step 5: Commit** with `feat: add immutable circuit algebra and mass-preserving rewrites`.

## Task 3: Reproduce the local theorem package and quantitative extension (WP01)

**Files:** Create `src/rilo/rules.py`, `tests/test_algebra.py`, `tests/test_rules.py`, `protocol/theory.md`; extend `protocol/claims.md`.

**Interfaces:** `MethodConfig` as defined above; `direction(A:Array, G:Array, config:MethodConfig) -> Array`; `trace_K(H:Array) -> tuple[Array,Array]`; `companion_from_power_traces(p:Array) -> Array`; `refinement_residual(rule: Callable[[Array,Array],Array], B:Array, C:Array, G:Array, t:float) -> Array`; `symmetric_residual(B:Array,C:Array,G:Array,t:float) -> Array`; `rule_metadata(config:MethodConfig) -> JsonObject`.

- [x] **Step 1: Write failing deterministic tests with independent expected values.** Put these assertions in `test_sharp_shear_and_adverse_split`, plus separate tests for identity calibration/strict positive pairing for all calibrated families and rejection of invalid weights:

```python
I = np.eye(2); N = np.array([[0., 1.], [0., 0.]])
assert_array_equal(direction(I, N, MethodConfig("trace", "trace", None, False)), 0*I)
for kappa in (1., 2., 10., 100.):
    A = np.diag([1., 1./kappa])
    sym = lambda a,g: direction(a,g,MethodConfig("sym","symmetric",None,False))
    defects = [np.linalg.norm(refinement_residual(sym,A,I,N,.5)),
               np.linalg.norm(refinement_residual(sym,I,A,N,.5))]
    self.assertAlmostEqual(max(defects), (1-kappa**-2)/4, places=13)
B = np.diag([1.,2.]); C = np.diag([2.,1.])
assert_allclose(refinement_residual(sym,B,C,N,.5), 1.5*N, atol=1e-14)
gd = lambda a,g: g.copy()
assert_array_equal(refinement_residual(gd,B,C,N,.5), 0*I)
```

Also test companions with p=(0,-2), repeated eigenvalues/Jordan blocks, weighted cycles of both product signs, scalar n=1, rotated nilpotents, trace-square pairing, the central rule's larger stall set, and the bad rule's skew pairing -2. `test_conformal_metric_refinement` uses B=bQ, C=cR with nonunit positive b,c and orthogonal Q,R; assert raw left/right/symmetric residuals vanish within fixture tolerances, without imposing that expectation on normalized GD. Fixed-t minimax tests use `(1-t)U+tV` and check `t*(1-t)*||U-V||` at t=.1,.5,.9.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_algebra tests.test_rules -v`.** Expect missing implementations, not unexplained fixture errors.
- [x] **Step 3: Implement the local rules and independent residual formulas.** Reject overflow, nonfinite/zero scalar scale, and implicit damping. Record calibrated/witness/invalid categories and operation counts. Write the complete companion/classification/nilpotent/degree/Lipschitz proofs, finite-step telescoping proof and fixed-ratio identity-insertion deduction in `protocol/theory.md`, followed by equal/unequal/allocation-supremum minimax results, finite-gain bound and adverse example. Attribute classical ingredients using inherited ledger statuses; do not claim new source inspection.
- [x] **Step 4: Verify G1's local algebra.** Run both modules and `bootstrap_smoke.py`. For cycle n={2,3,5,10}, epsilon=.1, assert measured pairing matches `n*n*epsilon**(2*n)` within declared relative error; retain analytic log-values separately to catch underflow. Record randomized consistency seeds separately from deterministic proof evidence.
- [x] **Step 5: Commit** with `feat: reproduce obstruction and sharp identity-insertion diagnostics`.

## Task 4: Add contextual and finite-step controls (WP01/WP03)

**Files:** Create `src/rilo/context.py`, `src/rilo/integrators.py`, `tests/test_controls.py`, `tests/test_integrators.py`.

**Interfaces:** `context.directions(circuit:Circuit,snap:CircuitSnapshot,method_id:str) -> tuple[list[Array],JsonObject]` for `dense_flow`, `one_metric_factor`, `one_metric_gram`; `integrators.trace_exponential(circuit:Circuit,snap:CircuitSnapshot,eta:float) -> Circuit`; `anchor_step(circuit:Circuit,snap:CircuitSnapshot,eta:float,index:int) -> Circuit`; `collapse_step(circuit:Circuit,snap:CircuitSnapshot,eta:float,keep_depth:bool=False) -> Circuit`; `cayley(X:Array) -> Array`.

- [x] **Step 1: Write failing tests.** On fixed well-conditioned depth-2/5 circuits with unequal masses, `test_dense_context_velocity` uses `F, diagnostics = context.directions(circuit,snap,"dense_flow")` and `assert_allclose(represented_velocity(circuit,snap,F), -G, rtol=1e-11, atol=1e-13)`. Assert one-metric velocity `-W@W.T@G`, Gram/factor-route agreement, anchor/collapse product `W-eta*G`, and trace exponential product `W@expm(-eta*K)`. Test positive and negative determinant factors, eta=0, rejected singular endpoints, solve-residual reporting, and no input mutation. A test-only refreshed-gradient implementation must differ on a fixed noncommuting fixture. Exact rational Cayley checks use `fractions.Fraction` to establish 3/5 != 49/81, then compare the floating implementation.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_controls tests.test_integrators -v`.** Expect missing-interface failures.
- [x] **Step 3: Implement context with left/right solves and explicit diagnostics.** Anchor uses the full eta correction, without multiplying by the anchor mass. Collapse uses W directly, or `(W,I,...,I)` when depth is required, with valid conserved masses. Use one old snapshot throughout exponential steps. Reject numerical singularity/solve failures explicitly; no pseudoinverse fallback. Label exact-control arithmetic separately from diagnostic overhead.
- [x] **Step 4: Verify.** Run both modules and earlier algebra tests. Add a reciprocal-factor stress fixture with W=I but ill-conditioned B,C: either validate its independent backward/solve errors or return `NUMERICAL_UNRESOLVED`; never report silent success. Use an eta ladder to distinguish O(eta²) Euler product error from field invariance.
- [x] **Step 5: Commit** with `feat: add exact contextual and finite-step reference controls`.

## Task 5: Define the frozen population, seed contract and metrics (WP02)

**Files:** Create `src/rilo/generators.py`, `src/rilo/metrics.py`, `tests/test_generators.py`, `tests/test_metrics.py`; create `configs/{development,stress}.json` templates and stable enumeration maps in `data/manifests/`.

**Interfaces:** `Case`, `Measurement` as above; `child_rng(namespace:str, *, run_id:int, replication_id:int, phase:str, suite_id:int=0, stratum_id:int=0, data_repetition_id:int=0, repetition_id:int=0, mass_id:int|None=None, stream_id:int=0) -> tuple[np.random.Generator,list[int]]`; `main_strata() -> tuple[JsonObject,...]`; `generate_case(stratum:JsonObject, *, run_id:int,replication_id:int,phase:str,suite_id:int,data_repetition_id:int=0) -> Case`; `measure(G:Array,parent:Array,split:Array) -> Measurement`; `aggregate_suite(rows:list[JsonObject], *, expected_keys:set[tuple]) -> JsonObject`.

- [x] **Step 1: Write failing seed/population/metric tests.** In `test_seed_words_population_size_and_stalls`, pin the seed derivation's words and mass-slot rules:

```python
_, words = child_rng("confirmatory",run_id=0,replication_id=0,phase="confirmatory")
self.assertEqual(words, [20261031,3,0,0,3,0,0,0,0,0,0])
self.assertEqual(len(main_strata()), 270)
G = np.array([[0.,1.],[0.,0.]]); Z = np.zeros((2,2))
self.assertIsNone(measure(G,Z,Z).residual_relative)
self.assertEqual(measure(G,Z,Z).status, "stall")
self.assertEqual(measure(G,G,Z).residual_relative, 2.)
self.assertEqual(measure(G,G,G).residual_relative, 0.)
```

Test bool/negative/out-of-range seed rejection, stress→robustness aliases, disjoint namespaces, and subprocess determinism under different `PYTHONHASHSEED`. Timing permutations/method order must leave case arrays identical. All five families have unit gradient norm; the nilpotent family has rank one and numerically zero square. Preserve derived-C cases with condition above 10. Test zero G, one/both zero directions, nonfinite inputs, ascent and nearly cancelling directions without NaN JSON.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_generators tests.test_metrics -v`.** Expect missing implementations.
- [x] **Step 3: Implement blueprint §§6.4, 6.5 and 10.1 verbatim in behavior.** Stable stratum order is dimension, regime, ordered condition pair, family; preserve listed order. Generate 270 independent base cases and reuse each at three masses/all methods. Use case means across masses then equal stratum means. Compute angles only with defined denominators; preserve stalls/failure counts and parent/split diagnostics. Do not accept missing or duplicate row keys in aggregation.
- [x] **Step 4: Verify.** Run both modules; generate one development suite and assert 810 unique case/mass combinations per method, equal weights summing to one and no method-specific case rejection. Ensure main conditioning and scale draws match the specified QR/log-singular-value construction, including kappa=1 and determinant signs.
- [x] **Step 5: Commit** with `feat: add reproducible rewrite population and failure-aware metrics`.

## Task 6: Build atomic completed-suite storage and recovery (WP02)

**Files:** Create `src/rilo/artifacts.py`, `tests/test_resume.py`, `tests/test_artifacts.py`; initialize the registry schema in `data/manifests/registry.json`.

**Interfaces:** `SuiteKey`, `RowKey`; `SuiteStore(root:Path,provenance:JsonObject)` with `commit_suite(key:SuiteKey, rows:list[JsonObject], expected_keys:set[RowKey], arrays:dict[str,Array]|None=None) -> Path`, `recover() -> JsonObject`, `load_suite(key:SuiteKey) -> list[JsonObject]`; `allocate_ids(registry:Path, *, new_run:bool, run_id:int|None=None) -> tuple[int,int]`; `save_checkpoint(path:Path,payload:JsonObject,arrays:dict[str,Array]) -> None`; `load_checkpoint(path:Path,expected_provenance:JsonObject) -> tuple[JsonObject,dict[str,Array]]`.

- [x] **Step 1: Write failing recovery tests in temporary directories.** `test_published_orphan_is_adopted_once` injects failure after publication, runs `store.recover()` twice, and asserts `self.assertEqual(store.load_suite(key), rows)` with the same single suite present in the manifest. Also inject interruptions during temporary suite write and during manifest replacement. Assert the recovered uninterrupted and interrupted runs have exactly equal unique row keys, suite hashes and completed counts. A repeated identical commit reuses the file; conflicting content, missing/corrupt arrays, duplicate keys, pending rows, nonfinite JSON and changed provenance fail. Round-trip RNG state and arrays must reproduce the next draw/step.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_resume tests.test_artifacts -v`.** Expect missing store interfaces.
- [x] **Step 3: Implement array-first fsync/atomic publication, immutable suite files and reconciled manifests.** Use explicit single-writer run ownership; concurrent access fails rather than races. Persist array dtype/shape/hash and directory-sync limitations. Working checkpoints are separate from completed observations. An orphan manifest reference to missing/corrupt data is an integrity failure; no silent skipping. Source/config/environment drift must be checked before computation resumes.
- [x] **Step 4: Verify.** Run both modules, including a torn manifest, corrupted checkpoint, orphan final suite and duplicate manifest entry. Expect either exact reconciliation or explicit integrity failure, never an altered scientific denominator.
- [x] **Step 5: Commit** with `feat: add atomic suite persistence and interruption-safe recovery`.

## Task 7: Wire the measurement runner and validation CLI (WP02/WP03)

**Files:** Create `src/rilo/runner.py`, `tests/test_runner.py`; extend `__main__.py`, `tests/test_cli.py`, `configs/smoke.json` and method registries.

**Interfaces:** `runner.load_config(path:Path, *, expected_phase:str|None=None) -> JsonObject`; `run_suite(config:JsonObject,suite_id:int,store:SuiteStore) -> JsonObject`; `run_phase(config:JsonObject) -> JsonObject`; `verify_theory(config:JsonObject) -> JsonObject`; `validate_harness(config:JsonObject) -> JsonObject`; `baseline_checks(config:JsonObject) -> JsonObject`. CLI accepts `verify-theory --config`, `validate-harness --config`, `baseline-checks --config`, and `run --phase {development,pilot,confirmatory,stress,trajectories} --config`; dependent phases are gated until implemented.

- [x] **Step 1: Write failing end-to-end tests.** `test_missing_freeze_consumes_no_data` invokes `main(["run","--phase","confirmatory","--config",str(config_path)])`, asserts return code 2 and `mock_generate_case.assert_not_called()`. A tiny fixed suite must emit one row per expected method/case/mass and retain invalid-control failures. Assert discovery/theory/harness/baseline commands exit 0 when their expected equalities and failures are detected. Unknown fields, wrong phase, nonfinite/missing config values exit 2; corrupt artifacts exit 3; unresolved resource/numerical gates exit 4. Stop/resume after a case and after suite publication must match uninterrupted output.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_runner tests.test_cli -v`.** Expect missing dispatch/runner behavior.
- [x] **Step 3: Implement orchestration and measurement boundaries.** Evaluate strict local functions without snapshot access; dispatch context through separate adapters. Capture absolute/scaled/backward residuals, solve/condition diagnostics, operation metadata and status. Warm kernels, use `perf_counter_ns`, randomize method order with timing seeds, and store repetitions within rows. Collect per-method RSS in fresh sequential subprocesses; record baseline and platform units. Enforce measured/configured resource admission and retain failures as terminal rows. Calibration overhead stays outside method-update timing but inside experiment totals.
- [x] **Step 4: Verify G2/G3.** Run `python -m rilo verify-theory --config configs/smoke.json`, `validate-harness` with the same config, and `baseline-checks --config configs/development.json` with a completed prospective development config. Use `.venv/bin/python` for each. Then run `.venv/bin/python -m unittest discover -s tests -v`. Expect both known true identities and named invalid controls to be detected; all tests pass.
- [x] **Step 5: Commit** with `feat: add validated field measurement runner and CLI`.

## Task 8: Select strong local baselines on development data (WP03/WP04)

**Files:** Create `src/rilo/tuning.py`, `tests/test_tuning.py`; extend development config, runner dispatch, method metadata and decision records.

**Interfaces:** `component_grams(case:Case,t:float,normalized:bool) -> dict[str,Array]` with keys `parent`, `split`, `residual`; `cached_r(grams:dict[str,Array],weights:Array) -> float`; `simplex_lattice(q:int) -> Array`; `select_local_rules(cases:list[Case], *, tau_tune:float,budget:JsonObject) -> JsonObject`. Result contains candidate/comparator `MethodConfig` JSON, fixed-method scores, full starts/solver outcomes, q history, stopping status, operation-count tie breaks, and `distinct_candidate:bool`.

Development selection records `tau_tune`, its resolution justification, prescribed lattice/refinement work and full evaluation counts. Continue until two consecutive refinements and their local searches meet `tau_tune`. Historical `max_q`, `max_evaluations` and elapsed-budget fields remain part of old sealed configs; prospectively admitted completion must use the results-first policy rather than an elapsed-time cutoff. Missing scientific resolution definitions block selection. Pilot config uses `phase="pilot"` and the same population/method definitions, with separately allocated suite seeds; it adds h, SD-precision criterion, bootstrap calibration budget and resource forecast settings. Neither phase can borrow the other's seed namespace.

- [x] **Step 1: Write failing selection tests.** `test_simplex_lattice` asserts `self.assertEqual(simplex_lattice(8).shape, (45,3))` and `assert_allclose(simplex_lattice(8).sum(axis=1), 1.)`. Compare cached r to direct residual norms for raw/normalized families and verify all fixed comparator weights are evaluated. Use deterministic objective fixtures to test boundary optima, connected plateau representatives, unsuccessful SLSQP, two-consecutive-refinement stopping and honest historical budget-exhaustion compatibility. Exact score ties must honor product count, support size, raw-first then lexicographic weights. If the candidate equals the best fixed comparator, `distinct_candidate` must be false.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_tuning -v`.** Expect missing implementation.
- [x] **Step 3: Implement equal-data/equal-objective development selection.** Refine q=8,16,32,... with the specified SLSQP starts. Record every start and status; never promote solver failure to a certificate. Validate feasibility rather than silently clipping invalid coefficients. Stop on the prospectively justified `tau_tune` resolution criterion, label uncertified results best-found, and retain duplicates among the eight fixed methods. Optional finite-set certification can be added only with separate numerical checks; it is not required here.
- [x] **Step 4: Verify.** Run the module tests and `.venv/bin/python -m rilo run --phase development --config configs/development.json` after recording actual `tau_tune`, resource and timing values. Expect selection artifacts to hash to the exact cases/methods used and no pilot/protected seed consumption. Compare the selected comparator against all eight recorded scores under the same tie rule.
- [x] **Step 5: Commit** with `feat: add development-only selection against strong local comparators`.

## Task 9: Calibrate, freeze and implement paired suite inference (WP04)

**Files:** Create `src/rilo/analysis.py`, `tests/test_analysis.py`, `tests/test_freeze.py`, `protocol/confirmatory.json`, `configs/{pilot,confirmatory}.json`; extend CLI and runner.

**Interfaces:** `choose_suite_count(sd_upper:float,h:float, *, minimum:int=2) -> int`; `paired_interval(differences:Array,confidence:float=.95) -> JsonObject`; `bootstrap_interval(differences:Array, *, rng_spec:JsonObject,h:float,budget:JsonObject) -> JsonObject`; `freeze_protocol(protocol:JsonObject,output:Path) -> JsonObject`; `validate_frozen_run(config:JsonObject,protocol:JsonObject,actual_provenance:JsonObject) -> None`; `analyze_suites(store:SuiteStore,protocol:JsonObject,phase:str) -> JsonObject`. CLI adds `freeze --protocol PATH`, `analyze --phase PHASE --protocol PATH`.

Freeze fields: common config/maps/weights plus selection artifact hash, primary candidate/comparator IDs, metric `suite_mean_r`, unit `suite_index`, planned suite IDs/N, h, pilot SD upper estimate/SD-precision criterion, `tau_tune`, missing/failure policy, confidence .95, interval type `paired_student_t`, bootstrap percentile/batch/MC-precision policy and seed specification, exact source/generator/dependency/environment hashes, memory/storage limits and timing measurement boundaries, expected row keys and `distinct_candidate`. Include a no-comparison reason when false. `freeze --protocol` seals a fully populated draft atomically; it must never infer protected results or overwrite an existing differing freeze.

- [x] **Step 1: Write failing statistical/freeze tests.** `test_paired_interval_uses_suite_count` sets `d=np.array([-.2,-.1,0,.1,.2])`, `result=paired_interval(d)`, and asserts `result["n"] == 5`, `abs(result["mean"]) < 1e-15`, and `result["half_width"]` equals `scipy.stats.t.ppf(.975,4)*np.std(d,ddof=1)/np.sqrt(5)`. The interval result also includes `lower`, `upper`, and `degenerate`. Check suite means rather than 810 nested observations. Assert chosen N>=2 and computed t half-width <=h. Test identical differences produce an explicit degenerate flag, bootstrap resamples whole pairs reproducibly, opposite interval signs trigger sensitivity, missing/stalled primary rows block unqualified superiority, and scientifically unresolved bootstrap MC precision remains explicit. Historical time-truncated artifacts remain unresolved; future batches finish under the results-first policy. Every missing freeze field/hash drift must fail before any protected RNG call.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_analysis tests.test_freeze -v`.** Expect missing implementations.
- [x] **Step 3: Implement pilot and inference.** Use disjoint pilot seeds and an initial roughly 14-suite SD calibration, expanding only to satisfy the recorded SD-precision criterion. Record a precision/compute curve and an upper SD estimate; iterate Student-t N and enforce memory/storage limits while recording runtime costs. Bootstrap endpoint MC variability is estimated across independent batches; complete the prospectively declared batches until below h/10 or retain an explicitly unresolved precision result under the declared scientific resampling policy; elapsed duration is not a stopping criterion. Preserve both primary and sensitivity intervals, full failure denominators, and no-candidate/resource-limited branches. Append amendments instead of rewriting a sealed protocol.
- [x] **Step 4: Verify freeze/inference behavior.** Run the two test modules. Use synthetic pilot data and a complete temporary protocol in tests to check sealed self-hashes, unconsumed protected seeds, feasible fixed N and no-comparison/resource branches. An optional exploratory pilot uses `.venv/bin/python -m rilo run --phase pilot --config configs/pilot.json`. Keep the production protocol unsealed until Task 11; it binds the final scientific source, not this intermediate revision.
- [x] **Step 5: Commit** source, protocol/config templates and decision records with `feat: add pilot calibration and frozen paired-suite inference`. Keep environment/raw pilot outputs in hashed external artifacts; final calibration/sealing happens in Task 11.

## Task 10: Implement protected comparison and targeted robustness/replication (WP05/WP07)

**Files:** Extend `runner.py`, `analysis.py`, `__main__.py`, `configs/stress.json`; create `tests/test_confirmation.py`, `tests/test_robustness.py`; append protocol decisions/amendments only as needed.

**Interfaces:** `run_confirmation(config:JsonObject,protocol:JsonObject) -> JsonObject`; `run_robustness(config:JsonObject) -> JsonObject`; `confirm_replication(protocol:JsonObject, *, registry:Path) -> JsonObject`; CLI adds `confirm-replication --protocol PATH`. Replication allocates/persists a fresh replication ID, retains frozen scientific settings and independently checks the symmetric residual oracle.

- [x] **Step 1: Write failing integration tests.** `test_confirmation_retains_planned_count` uses a tiny sealed protocol with N=2 and asserts `result["completed_suites"] == 2` and `result["planned_suites"] == 2`; these summary fields are required from `run_confirmation`. Require the full row set with no duplicate seeds; resumed execution produces identical completed counts. A source/generator/config drift rejects before execution. Test no-candidate suppression of superiority, a valid negative comparison, numerical failure retention, and no early exit when interim intervals look favorable. Stress fixtures cover transpose/orthogonal rotations, independent scales, unequal/near-endpoint masses, near-nilpotents, reciprocal factors, condition-cap composition and repeated split/merge chains.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_confirmation tests.test_robustness -v`.** Expect missing protected orchestration.
- [x] **Step 3: Implement exact planned execution and replication.** Preserve all cases and condition/solve failures. Distinguish input prescribed conditions from derived conditions. Only add larger dimensions when measured admission and a named uncertainty justify them. A fresh empirical positive claim needs fresh suite seeds/replication and independent algebra; negative findings need no artificial positive branch. Any inspected invalid run is retained and repaired through amendment/fresh confirmation.
- [x] **Step 4: Verify protected orchestration on tiny fixtures.** Run the integration tests, including temporary sealed protocols and CLI subprocesses. Expect exact planned counts, both intervals, per-stratum/failure tables and an explicit claim status, without consuming production protected seeds. Production G5/G7 execution follows the final freeze in Task 11. If no distinct candidate or infeasible precision is later recorded, skip the redundant protected claim and produce descriptive/negative/inconclusive artifacts instead.
- [x] **Step 5: Commit** implementation and methodological records with `feat: add protected rewrite comparison and independent replication`. Never commit generated results as unexplained benchmark numbers.

## Task 11: Generate and audit the final research record (WP08)

**Files:** Create `src/rilo/reporting.py`, `tests/test_reporting.py`, `reports/findings.md`; extend CLI, README, claim registry and notices/lock if plotting is added.

**Interfaces:** `build_report(artifact_roots:list[Path],output:Path) -> JsonObject`; `audit_artifacts(report:Path) -> JsonObject`; CLI `report --output PATH` and `audit-artifacts --report PATH`. Record artifact roots in a report manifest so regeneration never depends on hidden chat state.

- [x] **Step 1: Write failing report tests.** A tiny valid negative run must generate findings, machine-readable tables, hashes and scope-qualified claims. `test_report_preserves_adverse_split_and_interval_labels` asserts `self.assertIn("1.5", findings)` and `self.assertIn("paired_student_t", findings)`, with matching structured claim/interval entries so incidental text cannot satisfy the test. Require both interval labels, strongest comparator, selection trace, failures and executed/conditional stage table. Reject a missing/corrupt reference, claimed-but-unexecuted stage, placeholder hash, nonfinite JSON and absent source limitation. Regeneration from canonical suites must reproduce scalar tables; figures derive from those tables.
- [x] **Step 2: Run `.venv/bin/python -m unittest tests.test_reporting -v`.** Expect missing interfaces.
- [x] **Step 3: Implement artifact-driven reporting.** Export the four required figure families from spec §10/blueprint §10.3; use analytic logs and underflow markers on cycle plots. Install/lock a plotting dependency only at this stage if needed. Keep exact curves free of confidence bands and distinguish protected/exploratory/deterministic evidence. Include hardware/backend, setup/steady/amortized costs, local/context information differences and every pursued claim's outcome. README states exactly which stages ran and on which machine.
- [x] **Step 4: Verify all code before production calibration.** Run `.venv/bin/python -m unittest discover -s tests -v`. Expect all tests to pass, then commit the completed source/lock with `feat: complete auditable research reporting`. Do not edit scientific source after the production freeze; a defect requires an amendment and fresh linked run.
- [x] **Step 5: Run final development and pilot calibration.** Execute `.venv/bin/python -m rilo run --phase development --config configs/development.json` and `.venv/bin/python -m rilo run --phase pilot --config configs/pilot.json` with final code and disjoint fresh IDs. Populate the production protocol/config from these artifacts, record selection and resource decisions, and expect a feasible fixed N or an explicit no-candidate/resource-limited branch.
  **Actual Step 5 branch:** Development completed and admitted on two full suites. Best-found candidate equals the fixed right rule exactly; recorded no-candidate decision applies under spec §7/E3 and §11/G4. Pilot was not executed and no SD-precision criterion is claimed achieved.

- [x] **Step 6: Seal the final protocol and execute G4/G5/G7.** Run `.venv/bin/python -m rilo freeze --protocol protocol/confirmatory.json`. Commit the sealed protocol/config/decision records with `docs: freeze general-rewrite confirmation protocol`; this commit changes no scientific source-tree hash. When admitted, run `run --phase confirmatory --config configs/confirmatory.json`, `analyze --phase confirmatory --protocol protocol/confirmatory.json`, `run --phase stress --config configs/stress.json`, and `confirm-replication --protocol protocol/confirmatory.json`, all via `.venv/bin/python -m rilo`. Expect exact frozen suite counts, both intervals and retained failures. No-candidate/resource-limited branches skip the redundant superiority comparison and retain a complete descriptive/negative/inconclusive record.
  **Actual Step 6 branch:** No pilot, seal, confirmatory test or replication was executed. Commit `afab4c2` recorded the hash-bound no-candidate decision and prospective diagnostic configs before diagnostic draws. Full two-suite matched frontier and targeted stress completed and passed resource admission; no superiority claim or protected interval exists.

- [x] **Step 7: Verify G8 and commit the findings.** Run `.venv/bin/python -m rilo report --output reports/` and `.venv/bin/python -m rilo audit-artifacts --report reports/findings.md`, then regenerate to a temporary output to compare scalar tables/hashes. Expect integrity checks and regeneration to pass; unperformed optional work stays conditional. Commit concise findings/README/protocol updates with `docs: publish auditable obstruction study and evidence boundaries`. The result may validly be negative, replication-only or inconclusive.

**Actual Step 7:** Artifact audit passed with 71 references and three actual runs; independent regeneration reproduced all six outputs byte-for-byte. Four figures visually inspected. A recorded post-study amendment corrects condition-panel axes/legend and isolates two tests from the correctly advanced live registry; genuine N=2 uncertainty limits and all scalar values are unchanged. Covering amendment tests pass and the final full suite passed 244 tests in 132.558s; the amended actual audit and all-six-output byte-identical regeneration also pass. Historical scalar hash is unchanged; see the execution summary.

## Task 12: Conditional paired training diagnostics (WP06)

**Actual admission decision:** Not admitted (`STUDY-003`). No differentiated local candidate; completed contextual algebra checks do not define an application-level trajectory question or justify added context against anchor/collapse. No training source or runs were added.

**Subsequent linked admission:** User instructed proceed with this stage. See
[paired-training supplement](../specs/2026-11-01-paired-training-design.md) and
[execution plan](2026-11-01-paired-training.md), admission TRAJ-001. The historical
STUDY-003 decision remains unchanged; no training result has yet been produced.

**Entry gate:** Execute only for a recorded scientifically meaningful trajectory question after validated algebra/harness and, normally, the general-rewrite comparison. A favorable p-value is not required. Complete/freeze the separate trajectory protocol first. This task is not on the required completion path; if admitted before Task 11, include its artifacts in that report, otherwise issue a linked report amendment.

**Files:** Extend `generators.py`, `integrators.py`, `runner.py`, `analysis.py`, `reporting.py`; create `tests/test_trajectories.py`, `protocol/trajectories.json`, complete `configs/trajectories.json`; update lock/notices only for justified new dependencies.

**Interfaces:** `RegressionTask(X:Array,Y:Array,T:Array,covariance:Array,noise_std:float)`; `generate_regression_task(config:JsonObject,seed_spec:JsonObject) -> RegressionTask`; `regression_loss_grad(W:Array,X:Array,Y:Array) -> tuple[float,Array]`; evaluator-only `population_risk(W:Array,task:RegressionTask) -> float`; `StepResult(circuit:Circuit,state:JsonObject,diagnostics:JsonObject)`; `propose(circuit:Circuit,snap:CircuitSnapshot,directions:list[Array],eta:float,state:JsonObject) -> StepResult`; `run_twins(task:RegressionTask,config:JsonObject,store:SuiteStore) -> JsonObject`. Optimizer adapters receive X/Y and declared state/context, never T/covariance or population risk.

- [ ] **Step 1: Write failing population/step/twin tests.** `test_regression_gradient` sets `loss,G=regression_loss_grad(W,task.X,task.Y)` and uses `assert_allclose(G,(W@task.X-task.Y)@task.X.T/task.X.shape[1])` plus an independent finite-difference ladder. Check b=4n, W0=I, SO(n) target orientations and geometric-mean-one singular values, target/covariance conditions `{1,10}`, nonnormal amplitudes `{.25,1}`, label-noise std `0` or `.01*sqrt(tr(T@Sigma@T.T)/n)`, and population-risk formula including `n*noise_std**2/2`. Rejected trials must preserve factors, state, snapshot and RNG; accepted trials apply old gradients simultaneously. Identical no-rewrite twins stay equal, a rewrite preserves pre-update W/mass, eta halving matches analytic fields, and checkpoint round-trip reproduces the next accepted step. Opposite determinant components are separate stress outcomes; failures to reach targets are right-censored.
- [ ] **Step 2: Run `.venv/bin/python -m unittest tests.test_trajectories -v`.** Expect missing implementations.
- [ ] **Step 3: Implement the conditional algorithms and protocol.** Freeze actual dimensions, depths, horizon, rewrite milestones, minibatch/order streams, risk/loss thresholds, numeric invertibility floor, backtracking factor/Armijo constant/trial limit, learning-rate brackets and state transport/reset names. Include dense QR/SVD least squares, dense GD/Adam/L-BFGS, factor GD, selected blend, contextual flow, anchor and collapse. For Adam implement frozen beta1/beta2/epsilon/bias correction/no weight decay and development search beta1 `{0,.9}`, beta2 `{.99,.999}`, stability-bracketed rates; expand meaningful boundary optima. Preserve Adam/L-BFGS native semantics separately from Euler-with-backtracking field comparisons. Charge all tuning/rejected-step/context/rewrite costs. Broader fixed-rank or stateful invariance claims remain outside this task until their documented comparators/state transport are planned and reproduced.
- [ ] **Step 4: Verify G6 then update reporting.** Run the trajectory tests and full suite; execute `.venv/bin/python -m rilo run --phase trajectories --config configs/trajectories.json` only after the separate protocol passes the same completeness/provenance gate. Confirm paired batch streams and schedules, training/population-risk/timing outputs and censored failures, then rerun report/audit commands. A gain that does not transfer remains a field-diagnostic finding.
- [ ] **Step 5: Commit** source, frozen trajectory config/protocol and interpreted findings with `feat: add gated paired rewrite trajectory diagnostics`.

## Coverage and execution handoff

| Spec requirement | Owning tasks |
|---|---|
| Provenance/global constraints, hardware admission | 1, 7, 9, 11 |
| M1 classification, nilpotency, degree, slowdown | 3 |
| M2 exponential/old-gradient/Cayley distinction | 2, 4 |
| M3 minimax and fixed-ratio strengthening | 3 |
| M4 adverse split and independent residual | 3, 10, 11 |
| M5 calibrated, invalid and contextual controls | 3, 4, 7, 8 |
| API/information boundaries/immutability | 2, 4, 7 |
| E1 population/RNG; E2 metrics/failures | 5, 7, 9 |
| E3 fair best-found selection | 8 |
| Protected inference and amendments | 9, 10 |
| Canonical persistence/recovery | 6, 7 |
| Resource/timing/RSS and final report | 1, 7, 10, 11 |
| Conditional trajectory stage | 12 |

Before implementation, review the design and this plan. Current-branch work and milestone commits are already requested; do not create a worktree. Execution method has not been selected. Native execution is the proposed default here because the core tasks share numerical and persistence contracts and the required study is one package. Subagent-driven execution is also available if selected. Neither execution route should start from the documentation request alone.
