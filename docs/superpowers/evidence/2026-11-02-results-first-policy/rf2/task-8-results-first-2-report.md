# RF2 measured physical provisioning and field operational controls

Status: DONE — source/test implementation committed and verified; controller-dispatched scoped review pending.
Base: `70e29b8c2430c3610d732e9c1eeab670bbdc4623`, current `main`. Sole source/test writer and compute owner; no subagents/reviewers, worktree, push, merge, actual science/report/audit, global registry/discovery/allocation, or actual stored evidence changed. Existing legacy tests use only their temporary stores/allocations. New capacity observations are explicitly synthetic fixtures, not measured claims about this machine.

Scope follows the RF2 brief, adopted design, RF1 contracts and controller clarification/Ruling55. Statistical pilot/bootstrap/protected execution and ordinary public production remain closed for RF5–RF7. `protected.py` retains its guard and original statistical routes. `robustness.py` and `study.py` now dispatch their operational results/admissions to strict v2 readers behind their unchanged public release guards; no partial statistical route was opened. `provenance.py` has the necessary one-line policy forwarding to new hardware discovery. Full integrated release gate remains RF7.

## Interfaces and serialized contracts for RF3/RF4/RF6/RF7

`resource_provision.prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None) -> {path, sha256}` writes three immutable files: `output`, `output.with_suffix('.inventory.json')`, `output.with_suffix('.measurement.json')`. Paths are absolute canonical paths without symlinks; roots must exist, cover the config artifact root and provision publication destination. Duplicate/nested roots canonicalize to their outermost root. The static scientific source set exactly matches `build_provenance` (src/rilo/**/*.py, tests/**/*.py, bootstrap_smoke.py, pyproject.toml), without running discovery. Config validation and new execution policy dispatch precede publication.

Closed `resource_provision_v1` fields: `schema_version=1`, `kind`, `configuration_hash`, `source_tree_hash`, `source_manifest`, `execution_policy`, `policy_hash`, `storage_roots`, `inventory`, `measurement`, `memory`, `filesystems`, `planned_bytes`, `reserve_policy`, `previous`. The last is null or an immutable exact `{path,sha256}` predecessor reference. Every predecessor is read and validated, config/source/policy remain equal, root coverage cannot shrink, and an already declared fixed N cannot change. New provisions cannot contradict an already configured fixed N. Existing receipt bytes are never rewritten.

Inventory snapshot fields: `schema_version=1`, `storage_roots`, `files`. Each file observation has `device`, `inode`, `bytes`, `sha256`, `paths` (all aliases). Hardlinks deduplicate on device/inode, so occupied bytes count physical file content once. File hashing is streamed; changes during hashing, symlinks, foreign/duplicate paths, repeated physical identities and nonregular entries reject. Measurements bind the inventory reference, discovery record, per-filesystem observations, derived memory and observed peak RSS. Measurement fields are exactly `schema_version`, `discovery`, `inventory`, `filesystems`, `memory`, `peak_rss_bytes`.

Snapshot closure semantics (Ruling55): `paths` plus an observed hash are historical measurements, not generic `{path,sha256}` scientific dependency references. Only provision/measurement/inventory/predecessor references are immutable dependencies. A generic closure walker must treat inventory file observations as opaque measured data. Cold read validates the hash-bound measurement/snapshot and independent accounting; it does not demand that a mutable checkpoint still has its former bytes. Live/readoption requires prior observed paths to remain present without symlink redirection, inventories new/current bytes exactly, and accounts current capacity. Typed scientific artifact/source validators remain responsible for immutable input contents. Provisioning never waives those checks.

Memory derives from min(floor(physical/2),floor(7*trustworthy_available/10)), with no 4GiB ceiling. Physical measurement is required. An unavailable/untrustworthy available-memory observation is retained verbatim and explicitly labels fallback `physical_half_only_available_unavailable`; otherwise policy is `measured_available_fraction`. Memory fields: `allowance_bytes`, `physical_memory_bytes`, `available_memory_bytes`, `available_policy`, `available_observation`. No synthetic observation is reported as real hardware here.

Each filesystem has `device`, exact `roots`, `free_bytes`, `occupied_bytes`, `permitted_growth_bytes=floor(7*free/10)`, `envelope_bytes=occupied+growth`, and `planned_growth_bytes`. Free capacity is never pooled across devices. Live observations require occupied <= envelope and current free >= remaining estimated growth + originally reserved 30% headroom; they also check current RSS. This is a measured policy observation, not a hard future storage guarantee.

Closed `planned_bytes` object:

- `stage`: `pre_pilot` or `protected`.
- `fixed_n`: null before N, positive integer for protected remaining work.
- `estimates`: unique-purpose objects `{purpose, root, bytes}` with canonical inventoried destination and nonnegative integer estimated additional growth.
- `unknown`: unique purpose names, disjoint from estimates.
- `precision_work`: exactly `estimate_requires_append_only_reprovisioning`.

Purposes are `current_work`, `confirmation`, `equal_n_replication`, `inference`, `publication`. Confirmation, equal-N replication, inference and publication must each be estimated or explicitly unknown. Protected forecasts require all four estimated and no unknown entries; uncertainty in precision-driven inference remains explicit through `precision_work`. Before N, unknown future requirements do not block provisioning of current known work. Estimates can be replaced only through a new linked provision; no endpoint/N/config/source changes or deletion.

`validate_resource_provision(ref, *, config, live=False) -> receipt` strictly validates closed fields, hashes, derivations, filesystem coverage, plan and complete predecessor chain. `live=True` additionally checks current source, all predecessor inventory paths, current occupied/free bytes and process RSS; genuine shortage raises `ValueError`. Cold validation does not substitute current RSS/free capacity for historical measurements. `observe_resources(validated_receipt) -> dict` obtains current measured per-device/RSS observations for the operation owner to bind; callers must first validate the receipt. `memory_admission(discovery)` exposes the same measured/fallback calculation.

`active_resource_provision(config) -> {path,sha256}` is the field adoption ledger reader. Adopt by preparing receipts under `<artifact_root>/resource-provisions/000000.json`, `000001.json`, etc. It rejects gaps or mismatched predecessor links. There is no mutable latest-pointer or provision embedded in the config it hashes. RF3 can keep its own operation-bound reference and use the common prepare/validate/observe APIs; the numbered adoption directory is field-specific.

`analysis.resource_forecast_results_first(config, forecast, *, required_n) -> dict` validates the provision with live checks. Forecast fields are exactly `h_values`, `measured_suite_seconds`, `measured_suite_bytes`, `measured_peak_rss_bytes`, `fixed_seconds`, `fixed_bytes`, `resource_provision`. N=None returns provisional/null forecasts and retains unknown requirements. A protected call requires matching complete fixed-N provision, computes descriptive seconds (fixed + N*suite), minimum retained data bytes (fixed + 2*N*suite, including possible equal-N replication), and compares data estimates plus memory allowance. Inference/publication have distinct additional provision estimates. No time ceiling or maximum N is introduced. This is an operational feasibility helper, not protected-data authorization or a new statistical implementation.

Field completed admission uses `schema_version=2` and has exact fields `stage`, `config`, `execution_policy`, `resource_provision`, `artifact_hash`, `cost_hash`, `resource_gate`, `operation_journal`, `accounted_experiment_ns`, `retained_case_processing_ns`, `retained_calibration_ns`, `accounting_complete`, `boundary` plus schema. There is no `runtime_budget_satisfied`. Existing private runner signatures remain; `_complete_admission` returns `(gate, invocation_ns, accounted_ns, None)` on v2. Public runner signatures and closed production guards are unchanged.

The new resource gate has schema2, `status`, `failure_code`, `failure_reason`, `execution_policy`, `resource_provision`, `memory_satisfied`, `storage_satisfied`, `accounting_complete=False`, `memory_allowance_bytes`, `whole_run_peak_rss_bytes`, `current_process_peak_rss_bytes`, and `filesystems`. Filesystem observations contain `device`, `occupied_bytes`, `free_bytes`, `remaining_planned_bytes`, `storage_satisfied`; strict readback recomputes each outcome against the bound provision, including free-headroom shortage. Memory retains all stage/current peaks and conservative allowances. Legacy admission/resource-failure schemas and exact runtime comparison remain unchanged.

`<stage>-operation.json` is the raw, provenance-bound observation checkpoint referred to by `operation_journal`. Its inner `operation` schema2 fields are `stage`, `configuration_hash`, `source_tree_hash`, `execution_policy`, `resource_provision`, `resource_gate`, `segments`, `observed_elapsed_ns`, `accounting_complete=False`, `boundary`. Segments are exactly retained-prior-work and current-invocation with nonnegative integer elapsed_ns; their sum is checked. Nested calibration/stage/case durations are minimum coverage checks, not added again. Accounting is conservatively a lower bound because uncheckpointed interruptions are not reconstructable. A raw observation without its sealed admission fails closed as unknown terminal tail. Final admission excludes its own preparation/publication/verification and checks a 64KiB terminal bound (including conservative checkpoint/provenance-envelope space). Immediately before writing, it rechecks source, RSS and free capacity, and reserves another 64KiB within the measured filesystem envelope/headroom; no fictitious elapsed reserve is introduced. A later reader's time/RSS does not change an archived completed decision.

`select_local_rules` keeps legacy budget semantics. New budget is exactly `{completion_policy:'two_consecutive_refinements_v1'}`; q starts at8 and doubles until two consecutive complete-refinement improvements are strictly less than tau_tune. All existing starts, SLSQP maxiter200, objective/tie rules, failed solver observations, best-so-far history and best-found limitation stay intact. New optional keyword `boundary=None` lets the owner check resources before caches/refinement allocation, at local starts and periodically during objective evaluations. Field `_selection` supplies a provision/source/RSS/storage boundary. `validate_results_first_selection(result,tau_tune)` validates completion grammar, full family/lattice/start coverage, monotone minima and exact two-small-improvement termination; the new field admission reader invokes it, preventing capped selection promotion.

`collect_profiles` uses timeout=None for results-first and the exact remaining legacy timeout otherwise. `environment._probe` / `discover` accept optional `execution_policy`; explicit results-first policy has no timeout. `build_provenance` forwards a v2 config's policy. Legacy discovery's default timeout and observed identity format are retained.

## TDD and verification record

All unittest commands use this exact prefix:

```
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
```

Raw logs live in `.superpowers/sdd/2026-11-01-paired-training/results-first-2-logs/` (ignored; no force tracking).

## Operational-wrapper completion (controller clarification)

The controller requested completing development/frontier/stress result assembly in RF2 rather than leaving legacy runtime-key assumptions for RF7. Private operational components `_run_development(config)`, `study._run_frontier(config,selection)` and `robustness._run_robustness(config)` perform validated config/temporary registry/source-bound work; public `run_phase`/`run_frontier`/`run_robustness` still reject new-policy execution at the integrated release guard. Tests call these actual lower-level components with valid temporary allocated configs/provisions and synthetic environment observations; there is no test flag, ambient trust override, guard patch or actual project identity.

Development schema2 result assembly reports policy, `memory_satisfied`, `storage_satisfied`, `accounting_complete` and observed elapsed, with no runtime-budget outcome. Frontier schema2 keeps its existing scientific payload/manifest/selection binding and uses nested schema2 operation admission. Stress retains the unchanged numeric schema1 artifact and writes schema2 `stress_admission` with `{schema_version, artifact_hash, operation_admission}`; the returned operation result is schema2. The v2 stress reader validates its raw artifact hash, operation journal and retained elapsed, and the frontier reader validates its exact config, selection, completed manifest and elapsed coverage.

Shared operation-admission exact fields: `schema_version=2`, `stage` (`frontier` or `stress` here), `execution_policy`, `resource_provision`, `resource_gate`, `operation_journal`, `accounted_experiment_ns`, `accounting_complete=False`, `boundary`. The stage journal is named `<stage>-operation.json` and uses the same closed raw observation schema described above. `_read_field_operation_admission` and `_read_field_operation_journal` perform independent typed validation; callers do not trust claimed outcomes. Terminal `_admit_terminal_field_receipt` applies measured physical checks and the 64KiB reserve before publishing each new terminal outcome. Legacy wrapper results/readers remain on their original runtime path.

Archived complete field components load their retained rows/calibration/selection/admission without live resource re-admission. Exact source/config/provenance still must match; current observer time/RSS cannot relabel a completed outcome. Missing terminal admission with an existing operation journal remains an unknown tail and does not silently resume. Fresh operations retain physical checks before calibration, selection and row execution.

Remaining guards are intentional: public new-policy field/trajectory execution (`require_execution_supported`), v2 field pilot validation, original-field new bootstrap/pilot numeric completion, and v2 protected/freeze/replication execution stay closed pending RF5/RF6/RF7. This commit does not supply a temporary bootstrap or statistical pilot implementation. RF7 still owns full integrated release/authorization and any actual producer action.

## Exact test commands and outcomes

Below `PY` means the exact environment prefix above followed by `.venv/bin/python -m unittest`; each command ran with `-v`. Standard output/error was redirected to the named raw log. Exit codes come from tool completion; seconds and counts are unittest's own recorded summaries.

A — required RF2 focused command:
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner tests.test_tuning tests.test_analysis tests.test_confirmation tests.test_robustness -v
```
B — initial new components:
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner.ResultsFirstFieldOperationsTests tests.test_tuning.TuningTests.test_field_refinements_beyond_q32_reach_tau_resolution -v
```
C — first hardening RED:
```
.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_measurement_publication_destination_must_be_inventoried tests.test_tuning.TuningTests.test_results_first_checks_resources_before_refinement_allocation tests.test_runner.ResultsFirstFieldOperationsTests.test_new_admission_reader_rejects_capped_selection_and_journal_tampering -v
```
D — hardening components:
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner.ResultsFirstFieldOperationsTests tests.test_tuning.TuningTests.test_field_refinements_beyond_q32_reach_tau_resolution tests.test_tuning.TuningTests.test_results_first_checks_resources_before_refinement_allocation -v
```
E — protected forecast RED:
```
.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_protected_provision_cannot_contradict_configured_n tests.test_resource_provision.ResourceProvisionTests.test_prospective_forecast_rechecks_live_headroom -v
```
F — initial covering command:
```
.venv/bin/python -m unittest tests.test_execution_policy tests.test_freeze tests.test_study tests.test_cli tests.test_resume tests.test_reporting tests.test_environment.EnvironmentTests.test_optional_os_commands_unavailable_are_explicit tests.test_environment.EnvironmentTests.test_float64_capabilities tests.test_environment.EnvironmentTests.test_failed_capability_is_recorded tests.test_environment.EnvironmentTests.test_malformed_os_responses_are_unavailable tests.test_environment.EnvironmentTests.test_denied_os_probes_retain_operating_system_reason tests.test_environment.EnvironmentTests.test_bootstrap_is_independent_and_passes -v
```
G — terminal storage RED:
```
.venv/bin/python -m unittest tests.test_runner.ResultsFirstFieldOperationsTests.test_slow_field_rows_and_completed_admission_use_measured_provision -v
```
H — wrapper RED:
```
.venv/bin/python -m unittest tests.test_runner.ResultsFirstFieldOperationsTests.test_development_operational_wrapper_dispatches_and_cold_reuses_v2 tests.test_study.StudyTests.test_frontier_operational_wrapper_dispatches_and_cold_reuses_v2 tests.test_robustness.RobustnessTests.test_stress_operational_wrapper_dispatches_and_cold_reuses_v2 -v
```
I — wrapper GREEN:
```
.venv/bin/python -m unittest tests.test_runner.ResultsFirstFieldOperationsTests tests.test_study.StudyTests.test_frontier_operational_wrapper_dispatches_and_cold_reuses_v2 tests.test_robustness.RobustnessTests.test_stress_operational_wrapper_dispatches_and_cold_reuses_v2 -v
```
J — final broad affected gate, BEFORE the last strict-type reader changes:
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner tests.test_tuning tests.test_analysis tests.test_confirmation tests.test_robustness tests.test_study tests.test_execution_policy tests.test_freeze tests.test_cli tests.test_resume tests.test_reporting -v
```
K — final type-hardening RED:
```
.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_rehashed_provision_rejects_boolean_policy_alias tests.test_runner.ResultsFirstFieldOperationsTests.test_new_admission_reader_rejects_capped_selection_and_journal_tampering tests.test_tuning.TuningTests.test_field_refinements_beyond_q32_reach_tau_resolution -v
```
L — committed-final-source verification after type hardening:
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner.ResultsFirstFieldOperationsTests tests.test_tuning tests.test_study tests.test_robustness tests.test_execution_policy -v
```

| Command | Raw log | Tests | Seconds | Exit | Outcome |
| --- | --- | ---: | ---: | ---: | --- |
| A | `red.log` | 95 | 70.253 | 1 | FAILED (failures=5, errors=3) |
| B | `green-attempt1.log` | 8 | 1.074 | 1 | FAILED (errors=5) |
| B | `green-attempt2.log` | 8 | 1.654 | 1 | FAILED (failures=1) |
| B | `green-components.log` | 8 | 1.698 | 0 | OK |
| C | `red-hardening.log` | 3 | 0.516 | 1 | FAILED (failures=2, errors=1) |
| D | `green-hardening.log` | 13 | 3.444 | 0 | OK |
| A | `green-focused.log` | 100 | 71.108 | 0 | OK |
| E | `red-forecast.log` | 2 | 0.275 | 1 | FAILED (failures=2) |
| A | `green-focused-final.log` | 102 | 69.895 | 0 | OK |
| F | `green-covering.log` | 79 | 69.440 | 0 | OK |
| G | `red-terminal-storage.log` | 1 | 1.099 | 1 | FAILED (failures=1) |
| H | `red-wrappers.log` | 3 | 0.044 | 1 | FAILED (errors=3) |
| I | `green-wrappers-attempt1.log` | 6 | 5.426 | 1 | FAILED (errors=1) |
| I | `green-wrappers.log` | 6 | 5.877 | 0 | OK |
| J | `green-final-affected.log` | 178 | 142.475 | 0 | OK |
| K | `red-types.log` | 3 | 1.902 | 1 | FAILED (failures=3) |
| L | `green-final-types-components.log` | 60 | 12.919 | 0 | OK |

Initial RED correctly exposed five missing-provision assertions, capped-only profiling (`runtime_budget_seconds` lookup), missing provisioning import, and legacy-only tuning budget dispatch. All 87 pre-existing tests passed on that RED. Intermediate GREEN attempts are preserved, not hidden: the first exposed macOS `/var` symlink aliases in the new fixtures (fixtures now use canonical resolved temporary paths); the second correctly rejected a synthetic 700KB growth envelope too small for the complete selection artifacts (the full operational fixture now honestly provisions 70MB measured synthetic growth). The wrapper attempt exposed a fixture whose base method list had not yet adopted selected candidate/comparator IDs; the fixture now supplies those explicit selected methods to the actual frontier constructor.

Additional REDs exposed uncatalogued publication storage, missing refinement allocation guard, capped selection promotion, frozen-N mismatch, stale free-headroom feasibility, terminal storage shortage, unavailable wrapper dispatch, and integer/boolean policy/improvement aliases. Their corresponding GREEN logs preserve evidence. The final type-only delta is confined to explicit `validate_execution_policy` calls in new provision/resource/admission/journal readers, strict raw accounting-flag type/value, and positive numeric validation of retained refinement improvements, plus those regressions. It changes no legacy/scientific algorithm or operation assembly. The controller expressly approved final targeted affected validation after this delta; it passed all60 tests. The earlier178-test gate is labeled pre-hardening rather than represented as a final-current full rerun. Six unchanged environment checks are covered in F.

## Commit, manifest, preservation and self-review

DONE source implementation, ready for controller-dispatched review. Local commit `fbaf1876f637e379dc49b246ca2986eee141ff00` (`feat: admit field work by measured physical resources`): 14 source/test files,1074 insertions,47 deletions. No push/merge/worktree change. Root-owned `docs/superpowers/paired-training-controller-decisions.md` was left unstaged and uncommitted.

Complete final scientific source manifest: `.superpowers/sdd/2026-11-01-paired-training/task-8-results-first-2-source-manifest.json`. It records the committed final candidate, all82 source/test/project file hashes, and source tree hash `1723da5353decece0ca49d28d9f96629b9b650571e357b4e083492a53c861ac8`. Generated after commit using the locked interpreter and `resource_provision.source_manifest()`/`provenance.digest()`; exit0, wall0.076s. No discovery or scientific RNG was invoked. Manifest/readme/log/report material remains ignored; nothing was force-tracked.

Both `git diff --check` and `git diff --cached --check` passed (exit0). Explicit preservation check passed (exit0):
```
git diff --quiet 70e29b8c2430c3610d732e9c1eeab670bbdc4623 -- src/rilo/trajectory_engine.py src/rilo/trajectory_steps.py src/rilo/trajectory_native.py src/rilo/trajectory_state.py src/rilo/trajectory_tasks.py src/rilo/generators.py data/manifests/seed_maps.json data/manifests/trajectory_seed_maps.json configs docs/blueprint.md docs/Refinement-Invariant\ Learning\ Obstruction.ipynb
```
The checked-in actual configs, original/frozen evidence and mathematical kernels/maps are outside the source/test diff. No historical store or mutable actual registry was opened as a fixture. No old exact-live85 preservation script was run; the authorized revised live blueprint/original archive distinction remains unchanged. Final status contains only the controller-owned decisions edit.

Self-review traced all remaining elapsed/count branches. Tuning's q/evaluation/time predicates and profile timeout are explicit legacy branches. The new field completion reader rejects old-budget selection even if its wrappers are rehashed. Original field bootstrap/pilot and protected forecast/runtime branches remain behind their explicit unsupported-route guards. Development/frontier/stress new operation/result assembly no longer indexes legacy runtime or fixed-memory/storage keys. Existing completed legacy admission readers and count-budget tests remain exact. Independent source/config/provision/manifest/hash checks remain in every new producer-reader path; provisioning never substitutes for typed scientific input validation.

No blocking concerns remain within RF2. Limitations are explicit: actual production is still closed; RF5/RF6 own statistical/protected completion and RF7 owns integration/full release. Resource forecasts are estimates with append-only reprovisioning, not time/memory/accuracy guarantees. Historical inventory aliases describe observations; scientific immutability is enforced by owning readers. Observed field timing is conservatively incomplete for uncheckpointed interruptions, and an unsealed raw operation blocks automatic adoption. This task did not establish actual hardware feasibility or execute/reopen completed original field science.

# RF2 fix round 1/5 — completed

FIX_BASE `fbaf1876f637e379dc49b246ca2986eee141ff00`. Read the complete fresh source review and exact open-findings brief before editing; both Important findings were verified against the current counter/root-device code. This appendix supersedes the initial no-blocker assessment for the reviewed defects. Both are fixed in local commit `eb43839ae59350ece1158965bdd7cc29ae4f14d5` — `fix: verify field search coverage and nested device capacity` (4 files,313 insertions,26 deletions). Status: DONE, ready for controller-dispatched fresh scoped review. No subagents/reviewers, new dependencies, actual project operations or public release were performed.

## Important finding 1: complete selection denominator

The previous reader could accept the metadata-only eleven-evaluation counterexample. Its targeted RED reproduced that acceptance and five independently inconsistent mutations of a real temporary result: duplicated fixed comparator identity, removed mandatory fixed start with adjusted declared counts, duplicate start coordinates, missing start-source labels, and an omitted plateau representative. Six assertion failures across two tests established the defect before changing the producer/reader.

The results-first producer now saves the observations needed for independent structural reconstruction; merely increasing a lower-bound constant would not have proved the requested coverage. New-policy `q_history[*].families[*]` adds mandatory `lattice_scores`, an ordered list of the observed finite scores corresponding exactly to `simplex_lattice(q)`. New-policy `solver_outcomes[*]` adds mandatory `evaluations_before`, `evaluations_after`, and `objective_evaluations`. The latter is an ordered list of closed `{weights, status, score, feasible}` observations, one for every attempted objective callback. `weights` contains the three observed finite coordinates, or null for a nonfinite coordinate; `status` is `finite` or `numerical_unresolved`, with null score/false feasibility for an unresolved call. A numerical exception remains explicit, including its last attempted evaluation; it is not counted as a successful solve. The feasible final-point score remains in the existing `objective` field and consumes one additional evaluation exactly when final feasibility holds.

These fields are emitted only for the new completion-policy budget. Explicit legacy capped selections keep their old schema and observations byte shape; objective invocation order, numerical objective, fixed comparator set, all starts, SLSQP maxiter200, tolerance, tie rules, failure treatment and q/tau stopping algorithm are unchanged. No new max-q, evaluation or elapsed ceiling was added. Earlier unreleased new-policy selection payloads without the complete observation fields now reject; they are not silently promoted. No actual new-policy evidence existed or was migrated.

`validate_results_first_selection` now:

- Validates all eight fixed comparator records in the prescribed order, including exact method identity, coefficients, tie metadata and methods hash, then derives the fixed comparator from those scores.
- Requires every lattice score, reconstructs its exact lattice coordinate order and connected plateau representatives without evaluating the scientific objective, and derives each mandatory lattice contribution to the running denominator.
- Reconstructs required unique starts and their order/source labels from fixed weights, all retained successful prior optima, all prior best points and recomputed lattice plateau minima. A declared start count is checked against this reconstructed set, not treated as evidence itself.
- Reads every local outcome once in that order, reconciles each before/after counter with the retained callback trace plus its feasible final-point score, checks reported nfev against the trace length and nit against the unchanged finite200 bound, and preserves explicit solver/numerical failures.
- Reconstructs feasible solver observations, per-solver best evidence, monotone global minima, refinement improvements, exact total evaluations, the chosen best-found candidate and its score. Missing/extra outcomes, missing trace entries, omitted lattice scores, duplicate starts and altered source labels reject. The best-found/global-optimum limitation remains unchanged.

A literal constant-objective fixture requires1,550 evaluations:1,526 fixed/lattice scores plus24 feasible final scores. A history-start fixture requires1,610:1,526 plus28 starts with two callback scores and one final score each. A numerical-exception fixture requires1,574:1,526 plus24 starts with two attempted calls and no final score. These hand-derived counts are asserted. The non-small-improvement fixture still completes q8/16/32/64/128, exceeds10,000 evaluations, retains a20,000-second observed duration, and its genuine complete payload now passes the strict reader explicitly. No objective/RNG is rerun during readback.

Self-review added a targeted zero-score regression: six boolean aliases in retained best/minimum/candidate score/weights and candidate/comparator method metadata were accepted by Python equality. RED reproduced all six. Numeric validators and canonical method/weight comparisons now reject them; the final covering run includes those cases.

## Important finding 2: nested filesystem coverage

The previous root canonicalization discarded an explicitly supplied nested mount. Targeted RED reproduced omission of that root and allowed an undeclared mounted device to publish a receipt (three assertion failures across two tests).

Canonicalization now removes a nested root only when its nearest declared ancestor has the same device. A different-device nested root remains explicit. Inventory traversal deduplicates visited paths when outer and nested walks overlap, in addition to the existing physical device/inode hardlink deduplication. Each traversed file/directory and each forecast destination must belong to the device of its nearest declared root; an undeclared crossing rejects before successful publication, even if its retained file or forecast could otherwise be hidden in an outer traversal.

Producer, cold reader and live observation now independently require every inventoried/forecast device to be represented exactly once in the filesystem records, with exact root coverage. Inventory file observations must match the device of their declared owning root. Live observations reject newly introduced undeclared crossings and missing/duplicate device records rather than omitting their bytes. Capacity/free space is still never pooled across devices. Receipt/measurement/inventory field schemas are unchanged; only root canonicalization and coverage validation are strengthened.

The nested-device fixture supplies synthetic device metadata,7 retained bytes on the child mount and123 forecast growth bytes destined there. It verifies two filesystem records, exactly7 total occupied bytes, one retained path occurrence, and correct child-device forecast allocation. A child-only free-space shortage produces `storage_satisfied=False` and live validation failure. A rehashed receipt/measurement with the child filesystem removed fails cold validation. Separate undeclared-crossing cases reject producer publication, forecasts to the undeclared device, live observation and live validation. Existing sibling-device, same-device nested-root, hardlink, symlink, deletion, config/N/source, physical RSS and headroom tests remain green. These are synthetic capacity regressions, not claims about actual hardware.

## Fix1 exact TDD and final verification

All commands below use the exact single-thread/no-bytecode environment prefix already recorded above. Raw output remains in `results-first-2-logs/`; exit codes were captured from tool completion and counts/elapsed are unittest summaries.

Device RED:
```
.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_explicit_nested_device_is_inventoried_planned_and_checked_live tests.test_resource_provision.ResourceProvisionTests.test_undisclosed_nested_device_rejects_before_publication_and_live -v
```
Device GREEN:
```
.venv/bin/python -m unittest tests.test_resource_provision -v
```
Selection RED:
```
.venv/bin/python -m unittest tests.test_tuning.TuningTests.test_results_first_reader_rejects_eleven_evaluation_metadata_only_search tests.test_tuning.TuningTests.test_results_first_reader_reconstructs_fixed_lattice_and_unique_start_coverage -v
```
Selection GREEN:
```
.venv/bin/python -m unittest tests.test_tuning -v
```
Observation-type RED:
```
.venv/bin/python -m unittest tests.test_tuning.TuningTests.test_results_first_retained_score_and_method_fields_reject_boolean_aliases -v
```
Required affected covering command (both covering logs below):
```
.venv/bin/python -m unittest tests.test_resource_provision tests.test_tuning tests.test_runner.ResultsFirstFieldOperationsTests tests.test_study tests.test_robustness tests.test_execution_policy -v
```

| Raw log | Tests | Seconds | Exit | Outcome |
| --- | ---: | ---: | ---: | --- |
| `fix1-red-devices.log` | 2 | 0.057 | 1 | FAILED (failures=3) |
| `fix1-green-devices.log` | 13 | 0.585 | 0 | OK |
| `fix1-red-selection.log` | 2 | 0.055 | 1 | FAILED (failures=6) |
| `fix1-green-selection.log` | 22 | 4.242 | 0 | OK |
| `fix1-green-covering.log` | 65 | 15.109 | 0 | OK; before final observation-type hardening |
| `fix1-red-observation-types.log` | 1 | 0.300 | 1 | FAILED (failures=6) |
| `fix1-green-final-covering.log` | 66 | 14.101 | 0 | OK; committed final source |

Source stayed fixed during the final66-test gate and was not edited afterward. No unrelated broad/full gate was repeated; RF7 still owns integrated full release verification. `git diff --check` and `git diff --cached --check` passed, exit0. Explicit unchanged kernel/seed/config/blueprint check against FIX_BASE passed, exit0:
```
git diff --quiet fbaf1876f637e379dc49b246ca2986eee141ff00 -- src/rilo/trajectory_engine.py src/rilo/trajectory_steps.py src/rilo/trajectory_native.py src/rilo/trajectory_state.py src/rilo/trajectory_tasks.py src/rilo/generators.py data/manifests/seed_maps.json data/manifests/trajectory_seed_maps.json configs docs/blueprint.md docs/Refinement-Invariant\ Learning\ Obstruction.ipynb
```

Complete committed candidate source manifest: `.superpowers/sdd/2026-11-01-paired-training/task-8-results-first-2-fix1-source-manifest.json`,82 files, source tree hash `a74f811d1e5f161f8b37f02fe58d30a2becbf1443b3608503648ced4bb5ce5ca`, commit `eb43839ae59350ece1158965bdd7cc29ae4f14d5`. Generated after commit using the locked interpreter and the unchanged source-manifest helper, exit0, wall0.078s; no discovery/RNG. Prior manifests/reports/logs and controller-owned untracked durable evidence remain intact and unstaged. Root's decisions document remains unstaged. No ignored files were force-tracked.

Fix1 self-review found no remaining blocker within these two findings. Public execution, protected/statistical completion and trajectory/report integration guards remain exactly as documented in the initial handoff; no guard was removed. Actual hardware/capacity feasibility remains RF8 after RF7 freeze, and is not established by these fixtures. Existing H1/RF1 registry Minor carry-forwards remain controller-owned final triage items. Fresh scoped review is for the controller to dispatch after this DONE handoff.
