# RF3 trajectory ownership, calibration, resources and finalization

Status: DONE — source/test implementation committed and verified; controller-dispatched scoped review pending.

BASE: `7ca3e6b06c8466669316852248e2da13ba4d748d`, current `main`. Sole source/test writer and compute owner; no subagents/reviewers, worktree switch, push, merge, actual project science/report/audit, discovery, global registry or ID allocation. Test operations use temporary self-contained fixtures, real source/config/protocol/provenance/provision validation, and explicitly synthetic physical-capacity observations. Existing legacy tests retain their temporary conformance contexts. No trust flag or release-guard patch was introduced.

The controller's pending edits to the decision ledger, adopted spec and plan are coordination documents, intentionally excluded from my source commit. Historical actual evidence, original field outputs, stopped attempts, source82/input8f/snapshotbf1 and registry history were not modified. Preservation remains 84 live blueprint items plus the original archive; this task creates no replacement actual evidence.

## Scope and decisions

RF1/RF2 APIs are consumed directly. The only common resource change is Ruling56's metadata-only current physical inventory. Initial/reprovision snapshots still stream and hash retained payloads. Immutable scientific artifacts, source/config/protocol, inventory/measurement and predecessor references retain their typed hash checks. No parallel resource inventory policy or trust cache was added.

Ruling57 authorizes schema2 fixture-development profiling, retaining fixture population/H8/milestones[1,3,5], the closed profiling object and nonclaimability. The collector requires declared profiling strata 0 and 16, draws the first declared fixture suite ID (21 in the test), and never draws actual calibration suite 10000000 for fixtures. Legacy production-only profiling validation and production suite10000000 stay unchanged. No mathematical generator, optimizer, native solver, row/curve or seed construction was changed.

The new cold protocol field `resource_provision` may be null only in RF1's empty, nonclaimable fixture construction shape: prior stages, finalization evidence, allocation/admission, selection, pilot, reservation and parent remain empty/null. A live fixture requires a valid provision. Every operational receipt binds a non-null provision and exact protocol/config/source. Changing a kind around capped payloads cannot supply that binding.

Operational owners no longer call the unfinished bootstrap helper. Selection, pilot, inference, protected freeze and actual production remain explicitly closed for RF5/RF6/RF7. Eta controls are operational despite their historical `purpose='selection'`; the owner distinguishes `operation_kind='eta_controls'` from rate search. There is no temporary statistical helper or favorable-outcome route.

## API and serialized contracts

`prepare_trajectory_protocol(..., results_first_authorization=None, resource_provision=None)` adds only the keyword provision argument. A v3 protocol has the original closed protocol fields plus both `results_first_authorization` and `resource_provision`. The provision is external to the config it hashes. Cold and live validation dispatch on exact protocol/config versions before provenance/discovery/draws. Legacy v1/v2 shapes remain unchanged. The public RF7 guard still rejects every actual v3 production context.

`_StageExecution` constructor and `fresh`, `suite`, `publication`, `observe_peak`, `check_boundary` signatures are unchanged. New owners start elapsed observation before cold protocol/provision admission; validate all existing parent journals with the strict shared parser; reject unknown/malformed tails before discovery; and hold the validated common provision. `remaining_ns` has no results-first value and raises if mistakenly requested. New admission has schema2 and closed fixture fields: `schema_version`, `admitted`, `claim_eligible`, `configuration_hash`, `purpose`, `suite_id`, `execution_policy`, `resource_provision`, `protocol_hash`, immutable `protocol`, and the three `prior_scientific_elapsed_ns`, `prior_retained_artifact_bytes`, `prior_peak_rss_bytes` observations (zero for current fixture admission). RF7's still-inaccessible production admission branch additionally binds its existing allocation/admission evidence.

`resource_receipt(..., resource_provision=None)` adds the optional keyword. Schema1 output is unchanged. Schema2 requires the provision, and the independent `validate_resource_receipt(value, config, *, source_tree_hash=None)` recomputes physical and accounting status without live discovery/RSS/free-space substitution. Exact new fields:

- `schema_version=2`, `kind='trajectory_resource_receipt_v2'`, `execution_policy`, `resource_provision`.
- `status`, `reasons`, `memory_admission`, `peak_rss_bytes`, `storage_bytes`, `filesystems`, `elapsed_ns`.
- Boolean `memory_satisfied`, `storage_satisfied`, `accounting_complete`.
- `final_receipt_reserved_bytes=65536`, `terminal_exclusion='terminal_seal_preparation_and_write'`.

Each filesystem observation keeps the reviewed common shape: `device`, `occupied_bytes`, `free_bytes`, `remaining_planned_bytes`, `storage_satisfied`. The cold reader recomputes the planned-growth remainder, per-device envelope, original 30% headroom, memory allowance, aggregate bytes, exact coverage, terminal 64KiB bound, reasons and status. It does not accept a runtime outcome or reserve. The producer/reader use the provision's measured memory rule, without the historical fixed4GiB ceiling.

`trajectory_completed_admission_v2` retains the old numeric/timing/row fields and adds full `config`, `execution_policy`, `resource_provision`, with `schema_version=2`. Its exact fields are: `schema_version`, `provenance`, `suite_key`, `claim_eligible`, `status`, `planned_rows`, `completed_rows`, `failed_rows`, `resource_gate`, `elapsed_ns`, `timing_ns`, `timing_policy`, `data_elapsed_ns`, `evaluator_elapsed_ns`, `summary_index_ref`, `direct_work_refs`, `known_direct_solver_elapsed_ns`, `known_replayed_direct_solver_attempts`, `accounting_status`, `admission`, `receipt_allowance`, `config`, `execution_policy`, `resource_provision`. New `receipt_allowance` is exactly `{bytes:65536, terminal_exclusion:'terminal_seal_preparation_and_write'}`; it contains no elapsed reserve.

`trajectory_completed_finalization_v2` has: `schema_version=2`, `status`, `suite_key`, `provenance`, `receipt_sha256`, `journal_sha256`, `accounting_status`, `final_checks_passed`, `measured_peak_rss_bytes`, `measured_storage_bytes`, `measured_cumulative_elapsed_ns`, `measured_suite_elapsed_ns`, `finalization_elapsed_ns`, `reserved_seal`, `configuration_hash`, `execution_policy`, `resource_provision`, `resource_gate`. It binds the exact raw admission and final resource observation. New suite journals are exactly start/finalization_start/end, with exact nonnegative observed end durations. Missing seals, interrupted/unknown events, mismatched config/protocol/provision, changed row denominators or invented failure counts cannot become completed observations. The reader retains original task/row/curve/direct-work/summary validation.

Generic numerical stage/calibration/control payloads keep their existing v1 kind because their numerical schema is unchanged. The changed safety seal is `trajectory_stage_finalization_v2`, with exact fields: `schema_version=2`, `raw`, `journal`, `configuration_hash`, `execution_policy`, `resource_provision`, `resource_gate`, `resource_passed`, `accounting_status`, immutable `protocol`, `operation_journals`, `segments`, `measured_finalization_ns`, `finalized_elapsed_ns`, `peak_rss_bytes`, `retained_bytes`, `terminal_reserve_bytes=65536`, `terminal_exclusion`. `segments` contains exactly `prior_operations_ns` and `current_operation_ns`; their sum is the finalized elapsed observation. Immutable snapshots of the parent journals independently derive that same sum. Snapshots include a provisional end for the currently observed prefix; the real parent journal closes normally after terminal publication and readback. This is an explicit snapshot boundary, not a claim that the terminal seal timed itself.

Large payload/array/pointer work and resource/source checks precede that final snapshot. The remaining bounded seal preparation/write is explicitly excluded, with no invented1second. A later outer owner record can measure that excluded work. No new time `.overrun` marker is emitted. Existing legacy1second arithmetic and overrun outcomes remain intact. `resource_totals` takes the maximum new cumulative prefix per root, then incorporates any later closed outer journal duration; it does not sum overlapping anchors or nested child timing. Unknown later tails still make aggregate accounting incomplete.

`read_stage_receipt` dispatches on the owner config and exact seal kind. It validates the provision, protocol, raw payload, immutable journal snapshots and derived safety result. New calibration readback checks the configured fixture/actual suite namespace, nonclaimability, 38 profiles and exact ordered method/dimension coverage. New seals cannot promote capped selection/pilot/inference payloads. New scientific payload versions are reserved for RF5/RF6.

`EvidenceClosure` recognizes v3 protocols/configv2 and strictly reads completed-admission-v2 before traversal; final seal dependencies, provision/measurement/inventory/predecessor refs and immutable parent snapshots all enter closure. Observed inventory aliases remain measured `paths[]`, never adopted as scientific content dependencies. `_ReportReadScope` follows the new stage reader and marks reads nonreusable while the common provision validator owns cold hash checks; it does not grant a reusable proof over dependencies it has not owned. New cold read tests prohibit environment discovery and physical reprobes.

Reservation v2 is structurally defined but deliberately cannot produce an accepted result before RF6 provides a verified `trajectory_pilot_v2`. Its closed fields are `schema_version=2`, `kind='trajectory_reservation_v2'`, `configuration_hash`, `source_tree_hash`, `provenance`, `execution_policy`, `resource_provision`, immutable `pilot`, `status`, `fixed_n`, `protected_batches`, `multiplier=1.5`, `equal_n_replication=true`, `prior_elapsed_ns`, `suite_elapsed_ns`, `suite_bytes`, `prior_retained_bytes`, `peak_rss_bytes`, `reserved_suite_bytes`, `accounting_complete`. It requires the complete fixed-N provision and matching immutable pilot. Suite elapsed is descriptive only. The planned confirmation/equal-N byte estimates and measured memory drive feasibility; there is no inference/oracle/report seconds allowance. `verify_pilot_plan` explicitly rejects new policy pending RF6 instead of interpreting capped pilot evidence. RF6 must integrate its real pilot reader and tests; RF7 must integrate actual authorization/admission closure before release.

## TDD and verification

Every unittest command below has this exact prefix:

```
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest
```

All named commands end in `-v`; stdout/stderr are retained in `.superpowers/sdd/2026-11-01-paired-training/results-first-3-logs/`. No log/report was force tracked.

A (required combined command):
```
tests.test_results_first_execution tests.test_trajectory_execution_recovery tests.test_trajectory_protocol tests.test_trajectories -v
```
B: `tests.test_results_first_execution -v`.
C:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_cold_admission_time_is_in_parent_observation tests.test_results_first_execution.ResultsFirstExecutionTests.test_rehashed_suite_journal_with_unknown_event_cannot_complete tests.test_results_first_execution.ResultsFirstExecutionTests.test_null_provision_and_unfinished_statistics_remain_closed -v
```
D:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_fixture_calibration_cannot_promote_identity_or_relax_legacy tests.test_results_first_execution.ResultsFirstExecutionTests.test_calibration_child_has_memory_limit_but_no_elapsed_slice -v
```
E: `tests.test_results_first_execution.ResultsFirstExecutionTests.test_same_parent_stage_anchors_are_counted_once_and_eta_is_operational -v`.
F:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_malformed_parent_journal_rejects_before_discovery tests.test_results_first_execution.ResultsFirstExecutionTests.test_completed_failure_count_is_derived_from_retained_rows -v
```
G: `tests.test_results_first_execution.ResultsFirstExecutionTests.test_long_work_and_terminal_publication_are_observations -v`.

| Log | Command | Tests / result | Seconds | Exit |
| --- | --- | --- | --- | --- |
| exploratory-red.log | A | 115; 10 errors; INVALID baseline evidence | 179.896 | 1 |
| red.log | A | 115; expected 9 missing-API errors across 5 new cases; all110legacy passed | 186.575 | 1 |
| iteration1.log | B | 5; 2 errors (fixture calibration scope and missing snapshot directory) | 11.252 | 1 |
| iteration2.log | G | 1 passed | .641 | 0 |
| hardening-red.log | C | 3; 2 failures (cold admission excluded; unknown journal event accepted) | 9.733 | 1 |
| calibration-red.log | D | 2 errors (Ruling57 fixture calibration unavailable) | .306 | 1 |
| iteration3.log | B | 9 passed | 18.962 | 0 |
| eta-accounting-red.log | E | 1 error (nonstatistical eta purpose blocked) | .439 | 1 |
| owner-accounting-red.log | E | 1 failure (overlapping parent prefix double counted) | 3.104 | 1 |
| owner-accounting-green.log | E | 1 passed | 3.167 | 0 |
| reader-hardening-red.log | F | 2 failures (malformed parent reached discovery; invented failed_rows accepted) | 8.466 | 1 |
| reader-hardening-green.log | F | 2 passed | 7.827 | 0 |
| component-green.log | B | 12 passed | 33.563 | 0 |

The exploratory run is not acceptance evidence: after its five new cases failed, source editing overlapped the remaining provenance tests, creating one unrelated legacy source-integrity error. I saved working edits outside source, restored all changed implementation files to exact BASE while retaining the new tests, and reran A with source/tests held unchanged until completion. `red.log` is that stable RED. No later source/test edits overlapped an active test command.

The long suite fixture executes every actual fixture row with a shared fake top-level clock above360000seconds, then verifies cached admission. Calibration executes the real numerical worker inline while replacing only subprocess launch, with38children advancing the shared parent clock by20000seconds each: finalized owner total is exactly760000seconds, not twice that sum. Production ID10000000 is never used by these fixtures. Stage terminal publication advances the owner clock by a further2000seconds after the last seal write; that excluded duration appears only in the subsequently closed outer owner journal. All18method rows and original numerical kernels remain unchanged.

## Self-review and remaining limits

Self-review specifically checked every remaining `remaining_ns`/runtime-key access in touched routes: new operational branches return/dispatch before legacy predicates; statistical branches stay explicitly closed. Cached suite reads use the strict v2 reader and no elapsed eligibility test. Legacy finalized arithmetic is selected explicitly by version, with mandatory old elapsed fields retained.

The common current inventory still checks symlinks, nonregular files, retained-path deletion, exact declared device coverage, hardlink aliases and separate filesystem headroom. Only payload rehashing moved out of frequent capacity observation. Full snapshot hashing and immutable dependency validation remain unchanged.

Full integrated scientific/release verification is RF7, as required by the brief; no completed original field science is rerun. Reservation-v2 scientific acceptance is unexercisable until RF6's pilot producer/reader exists and remains closed. Actual authorization/provision adoption across stages/replication remains RF7. Scoped independent review is controller-owned and pending this report's DONE handoff.

Final command outcomes, commit and source manifest appear below.

## Final self-review deltas and gates

The first combined candidate run (`candidate-gate.log`) ran122tests in200.968s and exited1 with one error: `StageFinalizationTests.test_suite_storage_forecast_uses_unequal_increments_excluding_external_prior`. Its historical minimal helper fixture omits a version discriminator; indexing it broke that pre-existing helper contract. The final `_receipt_elapsed_allowance` keeps omitted-discriminator legacy arithmetic, but rejects explicit unknown, bool, float or mixed kind/version tags. Only exact schema2 with the new resource-gate kind and terminal-exclusion allowance gets zero elapsed reserve. Owning completed-admission readers invoke this dispatch before derived arithmetic and retain exact seal version checks. This intermediate run is FAILED, never GREEN.

The cheap-boundary self-review adjustment preserves memory-only `work_start`, `work_end`, `control`. Full config/source/protocol/store checks and physical capacity traversal occur at owning row/data/child/publication/admission/operation-end boundaries. A real fake peak still blocks each cheap boundary. The focused RED caught an expensive source traversal there; GREEN covers that behavior and the historical minimal helper regression together. No cache/trust flag was introduced.

The final new stage payload check runs in both producer and independent reader: numerical version remains exact integer1, explicit payload kind must agree, any nested config/search_config must equal the owner config, accounting status is exact/lower_bound, resource outcome is Boolean, and fixture operational payloads cannot promote claim eligibility. This rejects capped nested configs even if a new owner/provision wrapper is rehashed around them.

The consolidated typed-closure fix covers both direct cold and owned reads. A new completed admission or finalization must have its exact `completed-admission-<suite-digest>.json` or `completed-finalization-<suite-digest>.json` path; its traversed payload is compared to the independently validated canonical payload and the exact traversed hash is rechecked. Closure then retains the existing `finalized_suites` evidence set, including the companion admission/seal, suite journal, canonical suite, summary index/summaries and direct-work/journal evidence. A new stage seal must occupy the exact pointer-bound file named by its validated raw receipt, have exactly that validated seal payload, and pass a post-validation hash recheck. Rehashed copied wrappers cannot inherit another file's authority. No generic reader redesign or deferred H1 work was included.

Additional commands use the same exact environment/Python prefix above:

H RED:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_gradient_and_control_boundaries_remain_memory_only -v
```
H GREEN:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_gradient_and_control_boundaries_remain_memory_only tests.test_trajectory_protocol.StageFinalizationTests.test_suite_storage_forecast_uses_unequal_increments_excluding_external_prior -v
```
I:
```
tests.test_trajectory_protocol.StageFinalizationTests.test_suite_reserve_dispatch_requires_exact_explicit_versions tests.test_results_first_execution.ResultsFirstExecutionTests.test_new_stage_cannot_wrap_capped_payload_or_promote_fixture_claim -v
```
J:
```
tests.test_results_first_execution tests.test_resource_provision tests.test_trajectory_config tests.test_execution_policy tests.test_trajectory_protocol.StageFinalizationTests tests.test_trajectory_report_read tests.test_trajectory_reporting tests.test_runner.ResultsFirstFieldOperationsTests -v
```
K:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_suite_completion_and_cold_reader_reject_missing_or_promoted_seal tests.test_results_first_execution.ResultsFirstExecutionTests.test_long_work_and_terminal_publication_are_observations -v
```
L:
```
tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_reporting -v
```
M:
```
tests.test_results_first_execution.ResultsFirstExecutionTests.test_suite_completion_and_cold_reader_reject_missing_or_promoted_seal -v
```

| Log | Command | Tests / result | Seconds | Exit |
| --- | --- | --- | --- | --- |
| candidate-gate.log | A | 122; 1 legacy helper error | 200.968 | 1 |
| boundary-red.log | H RED | 1 failure | .487 | 1 |
| boundary-green.log | H GREEN | 2 passed | .176 | 0 |
| green.log | A | 123 passed; required combined GREEN before final strict-wrapper/closure deltas | 176.429 | 0 |
| version-wrapper-red.log | I | 2; 10 failure instances across malformed versions/wrappers | .457 | 1 |
| version-wrapper-green.log | I | 2 passed | .347 | 0 |
| affected-green.log | J | 90 passed; final version/payload rules, before closure copy/companion refinement | 83.127 | 0 |
| copied-wrapper-red.log | K | 2 failures (copied admission and copied stage seal accepted) | 5.900 | 1 |
| copied-wrapper-green.log | K | 2 passed | 5.619 | 0 |
| candidate-closure-green.log | L | 46 passed; canonical-path delta before companion retention | 75.293 | 0 |
| direct-closure-red.log | M | 1 failure (standalone closure omitted companion seal/journal) | 5.269 | 1 |
| direct-closure-green.log | K | 2 passed; exact file/payload/hash and companion references | 6.957 | 0 |

The last change touches only new-kind closure dispatch and its direct/owned regressions. Per the controller, final affected closure checks cover that delta without repeating unchanged legacy/numerical suites. The123-test combined GREEN and90-test affected run remain correctly labeled evidence for their respective preceding candidates. All source/test files stayed unchanged during every stable command.


## Final source handoff

- Commit: `f859547fb79eeaa52a50bec1b2e2649cd54afc9a` (`feat: complete trajectory work without elapsed gates`).
- Base: `7ca3e6b06c8466669316852248e2da13ba4d748d`; baseline scientific source manifest82/hash`a74f811d1e5f161f8b37f02fe58d30a2becbf1443b3608503648ced4bb5ce5ca`.
- Final scientific source manifest: 83files; hash `ed32f0327a0a3795d1dfd71a766e6c121db78d7f80935bc2eb1eaf26361a4ada`. Exact path→SHA256 mapping: `results-first-3-logs/source-manifest.json`, rechecked after commit with byte-for-byte equality. The extra source-set file is the new fixture test module, not an actual artifact/config.
- Final affected command L: `final-closure-green.log`,46tests in79.761s, OK, exit0, on the exact committed source/test bytes. Required combined command A previously passed123/123; affected command J passed90/90 before the isolated new-closure delta. Exact candidate/delta scopes are documented above; no failed run is presented as a passing gate.
- `git diff --check` and `git diff --cached --check` both exited0. Source/test worktree is clean after commit; only the controller-owned decision/spec/plan files remain modified and unstaged.
- Read-only comparison showed no changes to trajectory_engine.py, trajectory_native.py, trajectory_steps.py, trajectory_tasks.py, trajectory_tuning.py, trajectory_seed_maps.json or trajectory_population.json.

The commit contains9source files and2test files,879insertions/47deletions. No forced tracking of the ignored report/log workspace. No push/merge. No actual producer/report/audit or scientific ID allocation was performed.

Remaining limits are intentional: actual release/authorization stays RF7-closed; selection/pilot/inference/protected completion stays RF5/RF6-closed; reservation-v2 acceptance requires RF6's real verified pilot; new common-provision cold report reads are conservatively nonreusable rather than inventing a proof cache. No additional unresolved self-review Critical/Important finding remains; independent scoped review is still the controller's next step. Prior registry-path Minor remains deferred to RF7; no broader H1 triage was undertaken.

## FIX1 — review Important I1/I2 (2026-11-02)

Fix base: `f859547fb79eeaa52a50bec1b2e2649cd54afc9a`. Read the full fresh review and the controller's round1 open-findings contract before changing source. This round addresses only I1 (unbounded snapshot publication after the final observation, seal-only byte accounting) and I2 (missing receipt-derived root equality). M1 remains deferred to RF7/final triage; M2 test-location consolidation is accepted by Ruling58. The original report and every earlier log remain intact.

Commit: `5d98cde174202f849632ad41ffc693a569c6a1e6` (`fix: bound stage terminal writes and bind receipt roots`). Only `src/rilo/trajectory_evidence.py` and `tests/test_results_first_execution.py` changed:279 insertions/23 deletions. No common capacity implementation changed, so the contract's conditional additional resource-provision suite was unnecessary. The requested affected gate includes the RF3 resource boundary fixtures and the unchanged legacy finalization/report reader coverage.

### Final producer/reader contract

The public function signatures are unchanged. The unreleased results-first `trajectory_stage_finalization_v2` closed payload replaces `operation_journals` with `operation_journal_index`, an ordinary immutable `{path,sha256}` reference. All other seal fields remain as documented above, including segments, observed finalized duration, physical gate/provision and the65536-byte terminal reserve. No legacy v1 shape/arithmetic changed, and no fallback accepts the superseded pre-fix v2 shape.

The new index is plain canonical JSON in `trajectory_evidence/operation-journals-<digest(index)>.json`. Its exact fields are:

- `schema_version`: exact integer1;
- `kind`: `trajectory_operation_journal_index_v1`;
- `configuration_hash`: digest of the owning config;
- `artifact_root`: exact resolved owning root;
- `current_journal`: exact owner `journal_origin`;
- `journals`: entries with exactly `origin` and `snapshot`, where `origin` is the absolute original execution journal and `snapshot` is `{path,sha256}`;
- `policy`: `exact journal prefixes; only current owner final start is observed open`.

Each snapshot stores the exact source journal bytes at `trajectory_evidence/execution-<digest(decoded bytes)>.jsonl`; no virtual end is written into that snapshot. Snapshot publication, hashing, index publication/hashing, and protocol-reference hashing all finish before the final resource receipt/boundary and elapsed sample. The physical retained-byte observation therefore includes all bulk snapshot/index material; the observed current parent duration includes its publication work. Only the finalization journal end and bounded seal are written afterward. Their exact serialized byte lengths are added and checked against65536 BEFORE either terminal write. The final journal hash is computed from its existing bounded start plus the prepared end. There is no history-count limit, elapsed cap, fictional second or oversized reserve.

The index distinguishes a genuinely closed history from the current observed prefix. Producer validation temporarily supplies a zero-duration end only to check that current-prefix structure; that zero is never serialized or charged. Independent readback supplies exactly one virtual end using `segments.current_operation_ns` to the known current owner's final open start. All earlier starts in that snapshot and every other snapshot must be genuinely closed; sticky unknown tails, unpaired ends, missing current prefixes and foreign configurations reject. The total parser-derived duration must equal both the sealed segments sum and raw-base plus measured finalization duration. Origins must be distinct recognized operation journals in the same root; index/config/root/current-owner identities and content-addressed paths are checked. Rehashed duplicate/foreign/missing origins, already closed current snapshots, earlier unknown current tails, foreign config and open prior journals all reject.

The independent reader additionally checks the actual final journal-end bytes plus actual traversed seal bytes against65536, and compares that seal to the validated envelope. It does not silently accept padded terminal records. Existing cold and owned `EvidenceClosure` traversal retains the new index and every immutable snapshot through their explicit references; it does not retain or pretend to close the mutable live owner journal. Both closure modes give the same reference set. Existing exact canonical seal path/payload/hash and companion checks remain in place; no generic closure redesign or proof cache was added.

For I2, the common v2 reader resolves the raw receipt-derived root and requires equality with owner root and owner-config artifact root before accepting resource/protocol/index evidence. The shared v2 numerical-payload validator also requires any top-level artifact root to resolve to that same config root, in producer and reader. The complete raw/seal/finalization-journal/snapshot/index graph cannot move to an unprovisioned sibling while borrowing the original authorization. Tests rehash that entire graph, retain original owner/config/provision identities and check rejection through direct read, cold closure, owned read and owned closure. A separately forged top-level artifact root receives the same four-mode rejection.

### FIX1 exact commands and evidence

All commands ran from the repository root. Every unittest command used this exact prefix:

```
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest
```

Each suffix below was followed by ` > .superpowers/sdd/2026-11-01-paired-training/results-first-3-fix1-logs/<log> 2>&1`. Raw stdout/stderr is retained in that ignored directory; none was force-tracked.

N:
```
tests.test_results_first_execution.ResultsFirstReviewFixTests -v
```
O:
```
tests.test_results_first_execution.ResultsFirstReviewFixTests.test_cold_stage_reader_checks_combined_terminal_bytes -v
```
P:
```
tests.test_results_first_execution.ResultsFirstReviewFixTests.test_terminal_combined_bound_is_checked_before_either_write -v
```
Q (required final affected gate):
```
tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_reporting tests.test_trajectory_protocol.StageFinalizationTests -v
```

| Log | Command / source | Tests / exact outcome | Seconds | Exit |
| --- | --- | --- | --- | --- |
| red.log | N, FIX_BASE, first3 new regressions | `Ran 3 tests`; `FAILED (failures=10)` |1.459|1|
| terminal-reader-red.log | O, FIX_BASE | `Ran 1 test`; `FAILED (failures=1)` |.506|1|
| green-candidate.log | N, first implementation candidate,4 tests then present | `Ran 4 tests`; `OK` |1.594|0|
| terminal-producer-red.log | P, exact FIX_BASE restored, initial assertion | `Ran 1 test`; `FAILED (failures=1)` |.527|1|
| terminal-producer-red-final.log | P, exact FIX_BASE restored, final assertion | `Ran 1 test`; `FAILED (failures=1)` |.550|1|
| green.log | N, final source/test bytes | `Ran 7 tests`; `OK` |4.017|0|
| affected-green.log | Q, final source/test bytes | `Ran 62 tests`; `OK` |89.908|0|

The initial stable RED measured93380 terminal bytes against65536 with400 valid closed prior pairs; the whole relocated graph and foreign top-level root were accepted in all eight mode/mutation combinations; a real simulated post-snapshot physical shortage also failed to block publication. The separate cold-reader RED accepted a rehashed final journal end padded by65536bytes.

The producer-bound test deliberately serializes a seal padded to exactly65536bytes, making the journal-end addition exceed the total reserve. The first RED assertion expected an error containing `bound`; old code instead wrote both terminal files and only then rejected noncanonical seal JSON. That log is retained as an intermediate assertion-design failure, not final acceptance evidence. The final test accepts that parser error and checks the actual write boundary: old source fails with `2 != 1` journal records, while final source refuses before the end append or seal write. For these two RED runs, the implementation candidate was saved as `green-candidate-source.py` outside the scientific source set, the implementation source restored exactly from FIX_BASE, and the candidate restored only after each command completed. No source/test edit overlapped ANY FIX1 test command, including RED and affected gates.

The final7-test focused class also checks exact current-prefix bytes, immutable index/snapshot retention in both closure modes, seven independently rehashed malformed-prefix/index mutations, and long-history elapsed/storage accounting. The long-history case advances the observed parent clock by20000seconds during the real bulk snapshot write and supplies only65536+32bytes of growth headroom at the final boundary; it passes without elapsed gating and asserts all snapshot writes preceded that boundary. The physical-shortage case lowers free headroom to65535bytes after bulk publication and verifies no passing seal exists. Fixtures retain genuine source/config/protocol/provision validation; only physical observations/clock or the specific terminal-serialization fault are synthetic. No authorization guard, trust flag, actual project science, project reporting/audit, discovery campaign or allocation was introduced.

### FIX1 self-review and committed source binding

Self-review checked write ordering, exact combined terminal bytes before either write, explicit observed-prefix semantics, rejection of prior unknown tails, per-root/config origin binding, derived segment arithmetic, immutable closure retention and whole-graph relocation. Root equality executes before resource/index acceptance in direct and owned readback. The legacy finalizer remains untouched. Current-owner mutable closure after the observation is intentionally outside the sealed prefix and remains accounted in the outer owner journal; the seal does not claim physical closure. Bulk journal history still consumes memory/time/storage proportional to retained history, but is fully before the final observation and existing physical safeguards; there is no new arbitrary cap.

`git diff --check` and `git diff --cached --check` exited0. All83 scientific source files were compared byte-for-byte with the final candidate manifest after commit and individually hashed from `git show <commit>:<path>`. Complete committed manifest: `.superpowers/sdd/2026-11-01-paired-training/task-8-results-first-3-fix1-source-manifest.json`. This is an explicit bound wrapper with `schema_version`, `kind`, `fix_base`, `commit`, `source_tree_hash`, `file_count` and `source_manifest` (the complete path→SHA256 mapping), not a flat map. Its source set matches `build_provenance`: all `src/rilo/**/*.py`, `tests/**/*.py`, `bootstrap_smoke.py` and `pyproject.toml`. Count83; source-tree hash `1a7d2d6dcd89870aefcc5dabe4feccdf4f0d9c59deee3c34ba7a8c7492836c18`. The pre-gate flat map is also retained as `results-first-3-fix1-logs/final-candidate-source-manifest.json`.

The five protected trajectory mathematical/generator modules and trajectory seed/population manifests were compared to FIX_BASE and remain byte-identical. Source/test worktree is clean after the local commit; the controller-owned decision/spec/plan changes and untracked durable `rf3/` evidence remain unstaged. Report/logs/manifest remain in the same ignored workspace. No worktree, push, merge, subagent or reviewer was used. Actual release remains RF7-closed; unfinished statistical routes and reservation scientific construction remain RF5/RF6-closed. No overall Task8 completion is claimed. I1/I2 have passing focused/affected evidence; the controller's fresh scoped review is next.
