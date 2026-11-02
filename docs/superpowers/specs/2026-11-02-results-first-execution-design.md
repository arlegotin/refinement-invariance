# Results-first execution and completion of paired learning

**Date:** 2 November 2026. **Status:** adopted after controller self-review and a fresh builder check finding no material questions; implementation follows the linked plan. This is an execution-policy addendum to [paired training](2026-11-01-paired-training-design.md) and its parent [Task8 plan](../plans/2026-11-01-paired-training.md). The latest user instruction authorizes removing artificial time caps and continuing toward completed scientific results. It supersedes earlier future-attempt restrictions prospectively; it does not change historical decisions or eligibility.

## Outcome and scope

Complete the original paired learning-risk question: whether `right_raw` improves population prediction-risk AUC over factor `gd_raw` under the prescribed rewrites at matched gradient budget. Complete the development/frontier/pilot/protected/inference/oracle graph and the required independent replication for a positive claim. A completed negative, mixed, or scientifically imprecise result is acceptable. Elapsed execution alone must never terminate work, suppress a planned observation, prevent admission, invalidate publication, or change claim eligibility under the new policy.

New project constructors, prospective templates and ordinary CLI operations use results-first execution. Both trajectory and shared original-field live paths lose elapsed-time gates. Completed original field science is not rerun. Historical schemas remain exact, including original capped outcomes and recovery restrictions. Explicit historical reading and self-contained legacy conformance fixtures remain supported; no new actual production work is authorized under capped legacy policy.

The historical reader repair at `47b5297`/`d5569` has the controller-recorded 16 focused /231 covering /477 full gates and clean scoped review. Reuse that repair. The original blueprint was archived (controller SHA prefix `3c2e`); live blueprint SHA prefix `96b0` and documentation milestone `5101` remove active elapsed instructions. These prefixes identify handoff evidence, not substitutes for full content hashes in runtime manifests.

## Invariants

- Work on current `main`; use meaningful local commits, no push or merge. The parent Task8 ledger owns progress and final review; whole-branch base remains `3323774`.
- CPU float64, existing locked Python/NumPy/SciPy/Matplotlib environment; no new dependencies or accelerator. One scientific compute worker.
- Preserve original field evidence, run1/run2, archived source82, frozen input8f/snapshotbf1 and their registry history byte-for-byte. Append fresh allocations/decisions; never rewrite old records.
- Preserve all32strata,2development suites,4fresh all18method frontier suites, primary `right_raw`/`gd_raw` twins, H128, native gradient accounting, rewrite milestones4/16/48, numerical tolerances and optimizer/row/curve mathematics.
- Preserve exact11-word PCG64 seed construction and existing maps. Preserve training-only rate selection, evaluator isolation, full planned denominators, independent protected data and fixedN inference.
- Preserve confidence.95, h=.02, materiality.01, SD relative half-width.4 and endpoint MC threshold h/10. Never extend protected N after seeing its outcomes, retune on protected data, select favorable intervals, or repeat replications until positive.
- Keep measured physical memory/storage safeguards, real seed/namespace capacity checks, source/hash exactness, byte bounds and independent audits. Historical4GiB/8GiB envelopes remain exact historical facts; new execution uses prospectively recorded safe capacity rather than those fixed controller envelopes. Resource limitations are real limitations, not licenses to change the estimand.
- No `inf`, huge finite deadlines, replaced wallclock watchdogs, or unknown-field acceptance. No source trust bypass or reinterpretation of old failed receipts as passes.

## Version and policy contract

Add `src/rilo/execution_policy.py`, a pure module with no filesystem, discovery or RNG. Define a frozen `ExecutionPolicy` value and these interfaces:

```python
def results_first_policy() -> dict: ...
def validate_execution_policy(value: dict) -> ExecutionPolicy: ...
def policy_for_config(config: dict) -> ExecutionPolicy: ...
def elapsed_gate(policy: ExecutionPolicy, *, elapsed_ns: int,
                 legacy_limit_ns: int | None = None) -> bool: ...
```

The exact new serialized object is `{schema_version:1, kind:'results_first_execution_v1', wall_clock_termination:false, elapsed_accounting:'observed_nonoverlapping_segments'}`. Unknown/missing/extra keys and booleans masquerading as integers reject. `elapsed_gate` validates a nonnegative integer observation and returns true for results-first; legacy policy requires its original exact limit. Producers must omit time-based admission forecasts and deadlines entirely for results-first; calling this helper alone is insufficient if an earlier loop still stops.

Trajectory config uses `(schema_version:2, kind:'trajectory_config_v2')`; trajectory protocol uses `(schema_version:3, kind:'trajectory_protocol_v3')`. The config has the required `execution_policy` object; the protocol binds that config and the required `results_first_authorization` key. Its value must be a valid immutable authorization reference for production; it may be null only when `execution_scope='fixture'` and `claim_eligible=false`. Legacy trajectory configv1 and protocolv1/v2 retain exact closed validators. Original field config/protocol use schema_version2 with required `execution_policy`; preserve the original no-kind convention there. No cross-version promotion by changing a discriminator.

`default_config(root, stage, *, policy='results_first')` and `study.prospective_settings(*, policy='results_first')` default to the new version; explicit `policy='legacy_capped'` constructs legacy conformance inputs. Existing validators dispatch before parsing closed nested schemas. New resources omit `runtime_budget_seconds`, `report_budget_seconds`, `audit_budget_seconds`; new tuning omits elapsed caps and the independent trajectory setting cap; new bootstrap omits elapsed/batch/draw ceilings. Historical fields remain mandatory only in historical versions.

The exact trajectory configv2 nested deltas are:

| Object | Closed new shape and values |
| --- | --- |
| `tuning` | Keys: `suite_count`, `objective`, `arms`, `normalization`, `initial_exponents`, `expansion_step`, `exponent_bounds`, `refinement_rounds`, `adam_beta1`, `adam_beta2`, `tie_tolerance`, `tie_break`, `completion_policy`, `boundary_policy`, `retune_after_development`. Values retain their v1 scientific settings; new `completion_policy='complete_prespecified_grammar_v1'`, `boundary_policy='diagnostic_finite_domain_comparison_v1'`. Remove `max_settings_per_profile`, `max_seconds_per_profile`, `unresolved_boundary_policy`. |
| `statistics.bootstrap` | `{completion_policy:'endpoint_mc_precision_v1',resamples_per_batch:2000,min_batches:4,memory_bytes:67108864,endpoint_mc_h_fraction:0.1}`. No `max_batches`, `max_resamples`, `max_seconds`. |
| `statistics.pilot` | `{initial_suites:14,expansion_factor:2,suite_range:[7000000,8000000],expansion_reason:'SD_precision_only',sd_confidence:0.95,relative_sd_half_width:0.4,bootstrap_resamples:2000}`. Remove `max_suites`. |
| Remaining `statistics` | Preserve every v1 key/value except remove `max_n`; keep `min_n=8`, nullable `fixed_n`, and validate eventual fixedN against the confirmation namespace capacity. |
| `resources` | Keys: `memory_policy`, `storage_policy`, `reserve_suite_cost_multiplier`, `reserve_equal_n_replication`, `profiling`, `admission_policy`, `accounting`. Policies are the exact objects below; multiplier1.5, equalNtrue, unchanged closed v1 `profiling` object, `admission_policy='measured_resources_results_first_v1'`, `accounting='cumulative_nonoverlapping_scientific_execution'`. Remove fixed memory/storage bytes, standalone physical/available fractions and all elapsed budget keys. |

All other trajectory config keys retain their exact scientific v1 contract, with the version and new `execution_policy` additions above. Explicit new fixture overrides retain fixture population identity/H8/milestones[1,3,5]/fixedN2, initial pilot2 and a declared suite range wholly below6000000; allow a smaller positive `resamples_per_batch` and pilot `bootstrap_resamples` for conformance while `min_batches=4`. They never permit a production scope flag to promote fixture evidence. Schema2 fixture-development calibration may enable the unchanged closed profiling object for nonclaimable operational conformance with a validated provision/protocol, H8, milestones[1,3,5], declared profiling strata[0,16] and declared fixture suites wholly below6000000. Its collector uses the first declared fixture suite; production retains dedicated10000000. Legacy fixture profiling and profiling in other stages remain rejected. This adds no actual production authorization and changes no generator or seed map.

Original-fieldschema2 `resources` has exactly `memory_policy`, `storage_policy`, `admission_policy='measured_resources_results_first_v1'`. Field `selection` has exactly `tau_tune`, `resolution_justification`, `completion_policy='two_consecutive_refinements_v1'`; its `tau_tune`/justification retain their scientific values. `study.prospective_settings()['tuning']` has exactly `tau_tune` and that `completion_policy`. Field bootstrap budget has exactly `{completion_policy:'endpoint_mc_precision_v1',batch_resamples:1000,min_batches:4,max_memory_bytes:67108864}` wherever the protocol/pilot budget consumes it; the inherited endpoint threshold remains h/10. Field `max_q`, `max_evaluations`, `max_wall_seconds`, bootstrap `max_batches`/`max_resamples`/`max_wall_seconds` exist only in legacy shapes. Field resource forecasts retain measured seconds as diagnostics, replace fixed runtime/memory/storage budget admission keys with `resource_provision` reference, and use that strict reader for feasibility.

Task1 must migrate direct legacy-constructor callers/shared fixture builders in `tests/test_trajectories.py`, `test_trajectory_protocol.py`, `test_trajectory_execution_recovery.py`, `test_trajectory_steps.py`, `test_trajectory_native.py`, `test_study.py` and `test_trajectory_config.py` to explicit `policy='legacy_capped'` wherever their assertions concern legacy contracts. Do not weaken those assertions or make all tests legacy: new-policy tests use the new default. Task1 can construct/validate the null-authorized nonclaimable v3 fixture without the future production authorization parser. Production construction may validate the reference shape, but no new producer or production authorization verification succeeds before Task7 integration; unsupported live paths reject explicitly instead of accepting a placeholder or skipping trust checks.

Do not mutate actual checked-in source-bound configs such as `development-selected.json` or old actual protocol files. New defaults and fresh prospective templates live in explicitly new version directories (`configs/results-first/` and `configs/trajectories/results-first/`); CLI documentation/default preparation points there. Existing files remain legacy inputs where identity-bound. CLI rejects unknown explicit kinds instead of falling back to field parsing. Reading/analyzing/reporting old data remains allowed. New production execution of a capped config is rejected before discovery/draws; legacy synthetic fixtures exercise the original capped implementation directly without using actual production identities.

## Operational completion and honest timing

New resource config keeps policies rather than fixed4GiB/8GiB envelopes: `memory_policy={kind:'measured_memory_v1',physical_fraction:0.5,available_fraction:0.7}` and `storage_policy={kind:'measured_storage_provision_v1',free_growth_fraction:0.7}`. Preserve unrelated profiling/accounting fields. The provision itself lives in protocol/admission references, not inside the config it hashes, avoiding circular hashes. The memory allowance is min(half measured physical RAM,.7trustworthy currently available RAM); missing/untrustworthy available measurement follows the existing explicit fallback policy and remains visible. Do not retain the old4GiBminimum as a hidden new-policy ceiling.

Add `resource_provision.py` with `prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None) -> dict` and `validate_resource_provision(ref, *, config, live=False) -> dict`. A closed `resource_provision_v1` receipt binds config/source/policy identities, measurement references, deduplicated retained storage roots/files, occupied bytes, filesystem/free bytes, memory allowance, full planned retained-work forecast, reserve/headroom policy and previous provision reference (null initially). `previous` is a validated immutable provision reference, not a mutable object whose claims are trusted. `planned_bytes` is forecast additional retained growth, including confirmation, possible equalNreplication, inference chunks and publication; label estimates as estimates, not guaranteed upper bounds.

The controller-selected storage default permits additional growth up to floor(.7*measured free bytes), retaining30%of measured free capacity as headroom. Record total envelope=occupied+permitted growth and check the complete planned forecast against it before protected freeze. The fresh builder assesses feasibility of this chosen default; it is not an unresolved user preference. Any evidence-driven prospective change requires a controller-recorded design/config update, not changed scientific endpoints or old evidence. Filesystems are inventoried separately when roots span devices; do not add free capacities across devices for a file destined to one device. Live boundaries also check current free capacity and RSS to detect unrelated consumption.

If projected or realized storage grows, append a new provision after measuring real free headroom; use the same source/policy/config identity and link the prior receipt. Bind the adopted provision in the operation/admission ledger rather than rewriting a sealed scientific protocol; the frozen protocol authorizes only this exact provision-update rule. No automatic deletion of historical data, unrestricted allocation, changedN/precision/population, or fabricated success. Resolve genuine shortages explicitly. This is physical capacity management, not an elapsed-time stopping rule. The64MiBbootstrap working allowance remains an initial per-operation buffer choice and may use the same prospective provision mechanism when the fixedNinput/scratch requires more; chunk sizes stay bounded within the approved available memory allowance.

`_StageExecution` remains the single top-level operation owner. Its `fresh`, `suite`, `publication`, `observe_peak` and `check_boundary` methods retain exact config/protocol/source/store/registry checks and memory/storage checks. Under results-first, `check_boundary` never consults remaining time, cumulative elapsed or a last-duration forecast. Retain measured durations for receipts and forecasts. Learners receive no policy/owner beyond the existing controlled boundary mechanism.

Remove new-policy elapsed predicates in: trajectory profile search and per-pair deadline skipping; calibration worker runtime slices and subprocess timeouts; stage/suite admission; cumulative phase completion; freeze time reservation; independent oracle and report/audit; original field tuning, calibration, row admission, pilot/bootstrap and frozen forecasts. Administrative hardware probes also have no new-policy fixed timeout. Poll/yield intervals for communicating with the user are permitted; they must not kill the underlying work.

Resource status becomes a versioned observation with `memory_satisfied`, `storage_satisfied`, `accounting_complete`, observed elapsed and explicit execution-policy binding. No new `runtime_satisfied` claim is needed. Use new kind/version for changed stage/suite finalization and reservation objects, retaining unchanged numeric task/row/curve schemas. `FINALIZED_KINDS`, reference closure, cache loading and independent readers must understand new producers in the same source deliverable.

Use `trajectory_resource_receipt_v2`, `trajectory_completed_admission_v2`, `trajectory_completed_finalization_v2`, `trajectory_stage_finalization_v2` and `trajectory_reservation_v2` for these changed contracts. New selection/pilot/inference payloads use `trajectory_selection_v2`, `trajectory_pilot_v2`, `trajectory_inference_v2`; generic stage/calibration/control/oracle payloads need a new version only when their required payload schema changes, with explicit dispatch rather than optional reinterpretation of old fields. Original field admission objects use schema_version2. Each new finalization names its raw receipt, config/provision/policy bindings, journal reference, observed segment totals and terminal exclusion; readers validate the derived outcome against those observations. No v2-kind may wrap an otherwise v1capped payload as a shortcut.

New finalization excludes fictitious1second elapsed reserves and time `.overrun` markers. Preserve the64KiB terminal byte bound and explicit memory/storage checks. Journal top-level observed segments without summing nested child clocks twice. Capture substantial publication work before the terminal seal. The terminal seal's own last write is an explicitly excluded, nonrecursive boundary; a later outer operation record may measure it, but the receipt must not pretend to include itself. Reports distinguish measured elapsed, excluded terminal publication and unknown interrupted tails. Never certify total exact physical cost where the ledger provides only a lower bound.

Versioned reservation admission depends on exact plannedN, source/pilot integrity, memory and retained storage, including equalNreplication storage. Measured suite seconds and1.5cost forecasts may remain descriptive estimates, never feasibility predicates. No finite inference/oracle/report allowance is invented for uncapped operations.

## Finite rate-selection completion

Keep initial exponents[-8,-6,-4,-2,0,2,4], expansion step2 within[-16,8], two neighbor-midpoint rounds, the same Adam moment grid, training-loss AUC, tie tolerance1e-6 and existing tie order. Execute every prescribed setting and every planned pair. The independent15setting stop is redundant: the fixed grammar needs at most7initial+4one-direction outward+4midpoint settings. Replace that stop with a validated grammar invariant if useful.

New selection records `grammar_complete`, `finite_primary_trial_available`, `boundary_diagnostic` and `comparison_scope='prespecified_finite_search_policy'`. A meaningful domain-edge winner is a diagnostic, not an incomplete search or a global optimum certificate. Completed finite-domain selection can authorize a qualified frozen-policy heldout comparison. An all-incomplete primary profile remains a genuine failure. Unexecuted trials, missing denominators, incomplete Adam competitors or numerical failures cannot be hidden by the new completion label. No outcome-seeking domain extension.

Original-field new-policy selection has a different completion rule required by the active blueprint: begin its existing simplex lattice at q8, double q after each complete lattice/local-search refinement, retain the monotone best-so-far objective over all fixed/lattice/solver observations, and complete only after two consecutive refinement improvements are strictly below `tau_tune`. No new-policy `max_q=32` or `max_evaluations=10000` stop survives. Preserve all starts, tie rules, finite per-start SLSQP settings including maxiter200, recorded solver failures and the best-found/global-optimum limitation. A genuine numerical/representation/resource failure remains explicit. This convergence rule does not certify the global optimum or justify actual rerunning of completed original-field science. A deterministic tiny objective fixture must require q>32 before reaching two successive small improvements, proving the old count cap cannot terminate new selection prematurely.

## Precision-driven bootstrap with bounded retained state

Production trajectory endpoint inference starts with4independent batches of2000whole-suite resamples; original-field inference retains its1000resamples-per-batch work unit and minimum4batches. Both append complete batches until both retained endpoint statistics satisfy `sample_sd(batch_percentile_endpoint)/sqrt(B) < h/10`. Callers pass the exact config-specific batch size to the helper; no shared default silently changes field sampling. No elapsed/batch/draw ceiling exists. Preserve the current MC estimator's meaning, RNG spec, repetition order and pooled percentiles. Sign, materiality or a favorable interval cannot govern continuation.

This criterion does improve with more same-size independent batches. For a fixed finite vector of rangeR, each batch endpoint lies in that range, so its MC statistic is at most `R/(2*sqrt(B-1))`; `B > 1+25*(R/h)^2` suffices mathematically, ignoring roundoff. This is a proof of finite computable precision, not a resample cap. It does not resolve sampling uncertainty, degeneracy, percentile approximation or fixed-batch quantile bias. UInt32 repetition capacity and physical memory/storage remain genuine constraints; check capacity before a complete batch.

Add `bootstrap_samples.py` for immutable float64 chunks and exact pooled rank selection, separate from RNG/statistics. Interfaces:

```python
class BootstrapSamples:
    def __init__(self, root: Path, *, identity: dict, memory_bytes: int): ...
    def append_batch(self, values: np.ndarray, *, repetition_start: int) -> dict: ...
    def iter_batches(self) -> Iterator[np.ndarray]: ...
    def percentiles(self, probabilities: tuple[float, ...]) -> list[float]: ...
    def seal(self) -> dict: ...
def read_bootstrap_samples(ref: dict, *, memory_bytes: int) -> BootstrapSamples: ...
```

`identity` binds config/source/protocol/endpoint/RNG identity; schema is closed. Each chunk binds contiguous repetition range, count, shape, dtype and hash. A sealed manifest binds every batch and order. Retain original draw-order chunks; a deterministic bounded-fan-in external merge of sorted scratch chunks supplies the two adjacent ranks for NumPy's existing linear percentile convention. Scratch files count toward storage and may be removed only after validating the immutable source chunks and sealed result; never discard retained draw evidence. Bound buffer sizes, merge fan-in and metadata pages by memory allowance; do not concatenate all samples, retain all batch metadata in RAM without a bound, or load unbounded arrays during readback. Memory checks include input/index scratch and process RSS, not only chunk payload.

RF5 may retain verified sort scratch under the unchanged inventory retention rule; include its bytes in provisioning and reuse sorted runs/incremental bounded merges rather than duplicating a whole-pool history per batch. For bounded audit metadata, a strict typed sample root may bind and stream its journal/index/chunk closure without per-child entries/bytes in generic closure maps. Keep small root refs and protected roots, propagate stream obligations through nested/merged views, and stream-revalidate every backing hash/identity/count/order at cold finalization and owned publication/audit barriers. Prewrite output alias checks stream child inodes against the bounded output-target set. Conservative nonreusability alone is insufficient; no generic trust/hash/path waiver is permitted. Old flat closures remain exact.

The shared ResourceProvision inventory collector currently retains per-file metadata. RF5's bounded statistical/storage/audit claim does not by itself bound that upstream owner path. Keep its physical checks active and complete a dedicated bounded-inventory implementation/review before actual RF7 release; skipping sample paths or accepting this as a final end-to-end limitation is not permitted (Ruling64).

Add the opt-in numeric/controller interface in `analysis.py`:

```python
def bootstrap_interval_results_first(differences, *, rng_spec: dict, h: float,
    samples: BootstrapSamples, batch_resamples: int,
    min_batches: int = 4, boundary=None) -> dict: ...
```

The existing capped `bootstrap_interval` remains exact for legacy callers. New inference receipts reference chunk manifests rather than embedding all samples/batch endpoints. Stable scaled moments over retained batch endpoints use bounded passes; independent oracle recomputes batch quantiles, sample SD/sqrt(B), pooled linear percentiles, sample count and stopping decision from saved chunks without RNG. Small fixtures compare against current in-memory NumPy calculations within existing scientific tolerance; no optimizer/kernel/row math changes.

Batch publication has a minimal private unit journal: `begin_batch(identity, repetition_start, *, count: int) -> token`, `commit_batch(token, chunk_ref) -> receipt`, `read_committed_batches(identity) -> ordered receipts`. Start binds the expected positive integer count durably before RNG; commit verifies the chunk count and exact repetition interval against that token after immutable publication. Reuse only complete contiguous committed batches under identical identity. An unclosed started batch remains unknown physical work and blocks automatic replay/adoption. Do not bypass an unclosed outer execution marker because some chunks exist. A fully closed operation may reuse completed units; broad arbitrary-interruption resume is out of scope. Retain unknown work and obtain a fresh identity only through the controller's explicit linked-attempt decision, never automatic positive-result retries.

These journal interfaces are private methods of `BootstrapSamples`, whose constructor owns the root; supplied identity must equal its closed constructor identity. The inference helper calls `begin_batch(identity,repetition_start,count=batch_resamples)` before generating a batch, `append_batch` publishes its immutable chunk, and commit verifies the expected count before making it visible to the ordered retained sequence. Chunk identity fields are exactly `configuration_hash`, `source_tree_hash`, `protocol_hash`, `endpoint`, `rng_spec`; for field protocols use their frozen hash in `protocol_hash`. A found uncommitted file is not evidence of completed work.

## SD-only pilot and frozenN

Start14pilot suites and double the completed prefix only when the retained SD criterion is unresolved. Keep2000SD resamples per prefix, confidence.95 and relative SD interval half-width<=.4. No arbitrary28pilot or32confirmation ceiling. Freeze `N=max(8,choose_suite_count(upper_SD,.02))` once before independent protected draws. A realized protected interval may remain wider than.02; finish it and report that result without top-ups.

Existing code defines starts, not general upper ranges. This version explicitly reserves half-open namespaces: development[6000000,7000000), pilot[7000000,8000000), confirmation[8000000,9000000), frontier[9000000,10000000); dedicated calibration uses10000000. Actual development/frontier counts remain2/4. These are namespace nonoverlap bounds, not a claim that uint32 ends there. Pilot/confirmation capacity is1000000suites under this reservation; never replace it with a new smallN ceiling. All seed words still satisfy0<=word<2^32. Replication uses the same confirmation IDs and a distinct registered replication_id.

The immutable pilot base config lists only its initial14suite IDs and uses the complete closed `statistics.pilot` shape above: `{initial_suites:14,expansion_factor:2,suite_range:[7000000,8000000],expansion_reason:'SD_precision_only',sd_confidence:0.95,relative_sd_half_width:0.4,bootstrap_resamples:2000}`. Do not materialize a million-element prospective list. Add `trajectory_planning.py`:

```python
def next_pilot_prefix(used_suites: int, *, precision_satisfied: bool,
                      suite_range: tuple[int, int]) -> int | None: ...
def authorize_pilot_extension(config: dict, prior_check: dict, output: Path) -> dict: ...
def admitted_pilot_ids(config: dict, extensions: list[dict]) -> range: ...
```

The next prefix is `min(2*used_suites, range_capacity)` when unresolved and capacity remains. At capacity, return no extension and retain explicit capacity failure. Extension kind `trajectory_pilot_extension_v1` binds base config/provenance, prior complete prefix check hash, previous/next count and exact next interval. Publish before new draws; validate strictly against the SD-only condition, contiguous prefix and available source evidence. No extension mutates the base config hash. Phase driver, suite admission, pilot receipt, stage closure, `verify_pilot_plan`, freeze and independent oracle all derive the same actual admitted prefix. Failed/incomplete primary rows never authorize expansion. Equal-SD shifted/sign-reversed vectors must not change expansion.

## Fresh authorization, history and report operation policy

Add `trajectory_results_first.py` with:

```python
def prepare_results_first_authorization(config: dict, *, allocation: dict,
    historical_inputs: list[dict], amendment: dict,
    prior_storage_roots: list[Path]) -> dict: ...
def validate_results_first_authorization(ref: dict, *, config: dict,
    live: bool = False, report_read=None) -> dict: ...
```

The closed `trajectory_results_first_authorization_v1` receipt binds fresh allocation/run_id/replication0, new root, new policy/config/source manifests, append-only user-policy amendment, both stopped-attempt lineage inputs, and deduplicated shared retained-storage inventory. Full hashes/paths are mandatory. Historical inputs cannot provide selected rates or current scientific rows and cannot block new science merely because old physical elapsed is unknown. Keep separate current and historical accounting completeness. Oldv2 additional7200s/descriptive-only/one-attempt fields remain historical only. Protected v3 authorization uses this new parser, never a loosened recovery parser.

The initial calibration config hash is recorded as initial evidence, not required to equal every later selected-stage config hash. Authorization fixes run/root/source/policy and a closed role-to-root map (`calibration`, `eta_controls`, `selection`, `development`, `frontier`, `pilot`, `confirmatory`); each stage protocol separately binds its exact stage config and required predecessor receipts. Replication adds its independently allocated child identity/root through the existing parent-bound protocol mechanism. No stage may substitute an arbitrary config merely because its run_id matches.

Safe checkpoint reuse requires identical source/policy/config/deps/environment/identity and existing verified committed state. New policy/source requires a fresh run and complete calibration/eta/selection, with no run2suite pooling or changed-source continuation. Preserve old registry rows and append allocations. All linked eligible replication outcomes still qualify the parent jointly.

Historical report/audit operation policy is independent of scientific input policy. Extend report entrypoints with keyword `operation_policy=None` (default new results-first policy): `build_trajectory_report(artifact_roots, output, *, operation_policy=None)` and `audit_trajectory_report(report, *, operation_policy=None)`, threaded by generic reporting/CLI. New operation receipts use `trajectory_report_operation_v2`/`trajectory_audit_operation_v2`, bind policy, elapsed and explicit publication boundary, and have no600s pass predicate. Historical report manifests/inputs and scientific cap outcomes remain exact; new operation metadata is separate. Legacy explicit report fixtures may request capped compatibility behavior.

New report manifests use an explicit v2 contract binding the sibling terminal operation descriptor; the operation receipt hashes the full manifest, avoiding a hash cycle. Explicit legacy operation fixtures retain v1 manifests and receipts. Independent oracle operations use `trajectory_oracle_operation_v2` bound to the exact numerical receipt/config/source/policy/elapsed/publication boundary, with execution distinguished from cached readback; cached scientific outcomes remain unchanged. Oracle operation records also bind a separate static implementation source manifest/digest, captured before the final elapsed observation without discovery/RNG; historical cold validation preserves it independently of the scientific source and does not compare it to current mutable code. New `trajectory_report_input_v2` (schema_version2) adds required `operation_references` alongside the unchanged v1 fields. The builder accepts `operation_references=None`: explicit operation refs or a declared v3 protocol selects v2; wholly historical inputs remain v1. Initially only typed oracle-operation-v2 refs are admitted, each matching a declared oracle receipt/config/protocol and retained in cold/owned closure. Unknown, hidden, duplicate or mixed-version operations reject. RF6/RF7 binds these refs through the new protected/all-linked qualification path; qualification_snapshot_v1 remains exact and unfinished new qualification stays closed. Legacy TRAJ007 recovery keeps its original v1-report/v1-audit/600s proof contract; its fixtures request legacy compatibility explicitly rather than broadening that parser.

The first actual operator work after reviewed source release is historical uncapped report/audit/regeneration and four-figure inspection from the SAME frozen input8f in NEW output directories, preserving snapshotbf1/source82. Do not recapture input, regenerate science, change qualification, or overwrite failed attempts. Then execute the fresh scientific graph.

## File responsibilities and release sequencing

| Unit | Responsibilities |
| --- | --- |
| `execution_policy.py`; config/study/CLI/provenance dispatch | Pure closed policy and version parsing; new constructors/templates; exact old parsing; no scientific algorithms. |
| `runner.py`, `profiling.py`, `environment.py`, `protected.py`, `robustness.py`, field portions of `analysis.py`/`tuning.py`/`study.py` | Remove new-policy field operational caps/forecasts; complete two-small-improvement lattice/local-search refinement, retain finite per-start algorithms/best-found limitations; no rerun of old science. |
| `trajectory_execution_scope.py`, `trajectory_profiles.py`, `trajectories.py`, `trajectory_evidence.py` | Operation ownership, child resource checks, measured publication and versioned safety receipts; no optimizer math changes. |
| `trajectory_reporting.py`, `trajectory_report_inputs.py`, `trajectory_report_read.py`, `reporting.py` | Versioned report operations and typed closure support; exact historical science and output protection. |
| `bootstrap_samples.py`, `analysis.py`, `trajectory_analysis.py`, `trajectory_oracle.py` | Bounded chunk evidence, precision continuation and independent saved-sample audit. |
| `trajectory_planning.py`, `trajectory_tuning.py`, `trajectory_protocol.py`, `trajectory_config.py` | Finite search completion, pilot extension/fixedN, reservations, full versioned protocol/replication validation. |
| `trajectory_results_first.py`, evidence/provenance/CLI integration | Fresh source-bound authorization and honest historical linkage; no copied scientific observations. |

Each producer schema ships with its strict reader/oracle/closure integration in the same task. New live CLI release stays closed until all versioned routes are integrated and independently reviewed. Source/test milestones can be committed sequentially; no actual new-policy producer runs on a partly implemented schema graph.

## Actual completion and verification

After controller self-review/fresh builder check, implement and review focused tasks in the [execution plan](../plans/2026-11-02-results-first-execution.md). Preserve literal legacy fixtures rather than silently changing their defaults. Required adversarial evidence covers long clocks, late publication, full search denominator/domain edges, more-than20batch continuation, pilot third prefix/N>32, new/old version confusion, real memory/storage stops, source mismatch, unknown tails and all-linked replica qualification. Run focused checks then stable covering/full gates once appropriate; repeat for actual changes/failures, not ritual.

Source freeze precedes actual historical report and new science. The actual sequence is: historical report/audit/regeneration/fourplots; fresh allocation/calibration/eta/selection;2complete chosen-method development suites;4fresh all18method frontier suites; SD-only pilot; sealedNconfirmation; all endpoint intervals and independent oracle; one independent sameNreplication if claiming a positive primary result; new report input/audit/regeneration/plots and parent Task8/whole-branch completion. Commit the protected freeze before protected draws. Publish learning-risk findings and final-risk/cost/DID limitations. Existing parent review requirements satisfy final review; do not create a duplicate broad review merely for this addendum.
