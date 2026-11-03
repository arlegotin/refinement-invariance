# RF7A immutable authority and cold historical lineage

Status: **I1 CORRECTION VERIFIED AND COMMITTED; SCOPED RE-REVIEW PENDING; SOURCE NOT ACCEPTED**. Original implementation: Local source commit `754cc3849b69b6eb51331a7fdeae36f69249f1e6` (`feat: bind fresh execution to immutable authority and lineage`). No actual production release or completed RF7B/C claim.

True BASE `d314fb46c3a077e50e03c44a7e2af05b2556b275` on current main. RF6/BI acceptance is inherited; source changes stay in the parent Task8 ledger and eventual whole-branch review base remains `3323774`. No subagents/reviewers, push, merge, worktree switch, actual production science/report/audit, actual registry allocation, actual ID operations, or actual historical-evidence edits were performed by this worker. Generated lineage, allocations, provisions and reports/audits were temporary conformance artifacts. Controller documents were left unstaged.

## Scope and interfaces

- New immutable authorization module implements the two pinned public signatures, exact authorization/amendment fields, exact resource-update discriminator, immutable decision chain and contextual snapshots, source/provenance bindings, initial provision2 and prospective protocol3 integration.
- Historical lineage is consumed through unchanged admission1, recovery1, protocol1/2, unfinished-attempt and report-input readers. Unknown stopped costs are lineage only; fresh `prior_stages` are separate.
- Protocol3 retains its field set. Explicit authority uses real immutable allocation, null admission and false fixture claim eligibility. Null-authority fixtures retain their existing route. Actual production execution, rule-enabled owners, protected freeze/completion and resource-update lifecycle remain closed.
- R86 fixture projection preserves the unchanged config/seed validators: initial `[s,s+1]`, calibration actual first `s`, eta/selection/development `[s+1,s+2]`, frontier `[s+3,s+4]`, pilot `[p,p+1]`, confirmation `[s+5,s+6]`, with `0<=p<=s` and `s+7<=q<=6000000`. Production suites remain exact.
- R87 child rule is pinned: parent's six pre-confirmatory anchors followed by exact parent protected stage, inference3 and oracle, bound to the same parent protocol/config/source/N/settings; operation identities must deduplicate cumulative seals. RF7A proves real independent child membership. Completed-parent joins and actual child admission stay closed until RF7B's strict inference3/finalization3/index2 readers exist.
- Producer-only legacy rejection does not enter historical parsers. Historical caps, schema dispatch, original/corrected identities and claim limitations remain literal. No source/generator/seed construction or numerical algorithm is changed.

## Cold archive

`tests/results_first_history.py` constructs synthetic historical bytes once, before first publication. It allocates real temporary registry memberships; retains distinct original/corrected source snapshots and provenance; builds exact linked TRAJ-001–007 bytes and original admission; publishes stopped protocols, stage/suite/operation markers, frozen unfinished inputs, a genuine legacy report/audit, recovery binding/inventory, and a second genuine stopped input. It calls no production prepare/authorize/freeze/execute entrypoint, substitutes no published source, and fabricates no completed scientific owner. Former successful fresh legacy production tests migrate to cold readback plus before-work rejection. Explicit self-contained legacy algorithm tests remain.

## Public API and guard placement

The new module exposes exactly:

```python
prepare_results_first_authorization(config, *, allocation, historical_inputs, amendment, prior_storage_roots) -> dict
validate_results_first_authorization(ref, *, config, live=False, report_read=None) -> dict
```

Preparation returns the typed authorization receipt reference published through the fresh root's immutable `results-first-authorization/authorization.json` pointer. Validation returns the strict payload. Closed amendment/authorization fields, immutable allocation1, source/provenance, two ordered stopped inputs, contextual byte snapshots, exact resource rule, initial provision2, deterministic role projections and protocol3 authority closure are checked through existing readers. Owned report closure retains contextual documents as opaque bytes and rechecks final barriers; typed BI storage inventories remain bounded rather than flattened into alias references.

The shared producer guard validates the closed config first, rejects new legacy production before allocation/discovery/RNG/work, and checks retained fixture identity against protocol/config/manifest. Guards sit in prepare/authorize/preflight, recovery, execution owners, suite/twin execution, calibration/profile/tuning/selection, direct retention/finalization, pilot/inference producers and oracle cache misses. Complete validated legacy caches are read before new work is rejected; historical readers do not invoke producer guards. `require_execution_supported` remains closed for integrated production. Explicit-authority rule-enabled fixture owners and child admission remain closed pending RF7B.

## Verification discipline and final identity

Every RED/GREEN invocation used the locked `.venv/bin/python -m unittest ... -v`, one compute worker, and all six flags set to `1`: `PYTHONDONTWRITEBYTECODE`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `VECLIB_MAXIMUM_THREADS`, `NUMEXPR_NUM_THREADS`. Each has raw unedited combined output, actual child exit, wall elapsed, and full before/after manifests over `src/rilo/**/*.py`, `tests/**/*.py`, `bootstrap_smoke.py`, `pyproject.toml`. Source and tests were frozen throughout each command. HEAD remained true BASE for every revision-dependent test; the local commit happened after their exits. The wrapper itself exits zero after recording the child result, so the child exit in each metadata file is the authority. No intermediate failure is relabeled passing.

- Final complete manifest: `rf7a-logs/final-source-manifest.json`, 95 files, canonical digest `32d2f2053a0fb4e8de38058013232e7168353efaa8a9362a6a8ab3965aa3bf72`.
- Final byte snapshot: `rf7a-logs/final-source/`; final exact trueBASE patch: `rf7a-logs/final-candidate.patch`, SHA256 `8907b525457a1add960dde958823e4914d986b0ada72addd95e51b5e3b5cab27`.
- Original static-review snapshot remains intact: `candidate-source/`, `candidate-source-manifest.json`, `candidate.patch` (SHA256 `43d99d698de85e4a011ca80f699ce5e953940003540340adea707381bf0ec0dc`). It was the 95-test focused and 120-test adjacent candidate, digest `5599e0e09bb75e6902807b0cebb6c082b3861c8ea53db6b99baf991bfcbe39b7`.
- Only three tests differ between original and final snapshots: `tests/test_trajectories.py`, `tests/test_trajectory_analysis.py`, `tests/test_trajectory_report_read.py`. Exact delta `r89-r90-tests.patch`, SHA256 `f6d788f3310b4f987bba8c2c75218673b3b0cd4603fcad751b3a24de86c06a6c`. `final-candidate-metadata.json` proves all production source and all other tests byte-identical.
- `postcommit-proof.json` verifies all 95 current and committed files equal the frozen final manifest and the committed patch equals the final candidate. Twenty scoped source/test files committed; three controller documents remain unstaged. `candidate-metadata.json` records ten protected generator/config/engine/population/seed files byte-identical to true BASE, and no later production source changes occurred.

## Run ledger

Each row has its `.log`, `-meta.json`, `-before.json`, `-after.json` in `rf7a-logs/`. All before/after manifests compare equal. Raw unittest duration and wrapper wall duration are both retained; table seconds are wrapper wall time.

| Run | Tests | Raw result | Child exit | Wall seconds | Files |
| --- | ---: | --- | ---: | ---: | ---: |
| red-01 | 88 | FAILED (failures=3, errors=2) | 1 | 272.622172 | 94 |
| red-02 | 5 | FAILED (failures=9, errors=2) | 1 | 11.338145 | 94 |
| green-attempt-01 | 5 | FAILED (errors=3) | 1 | 27.653408 | 95 |
| green-attempt-02 | 5 | FAILED (errors=1) | 1 | 75.415566 | 95 |
| green-attempt-03 | 13 | FAILED (errors=1) | 1 | 126.615059 | 95 |
| red-projection | 3 | FAILED (failures=1, errors=1) | 1 | 15.293347 | 95 |
| red-projection-02 | 3 | FAILED (failures=2) | 1 | 17.546138 | 95 |
| green-projection | 3 | FAILED (errors=1) | 1 | 18.651608 | 95 |
| red-prefix | 1 | FAILED (failures=1) | 1 | 26.677074 | 95 |
| green-focused | 91 | FAILED (errors=6) | 1 | 583.254533 | 95 |
| red-hardening | 3 | FAILED (failures=1, errors=2) | 1 | 19.343441 | 95 |
| green-hardening | 8 | FAILED (errors=3) | 1 | 40.571831 | 95 |
| green-guards | 8 | OK | 0 | 48.986300 | 95 |
| red-root | 1 | FAILED (failures=1) | 1 | 7.766835 | 95 |
| green-final-focused | 95 | OK | 0 | 352.782490 | 95 |
| affected-01 | 120 | FAILED (failures=1, errors=5) | 1 | 693.070051 | 95 |
| affected-plot-isolated | 1 | OK | 0 | 3.100667 | 95 |
| affected-final-migrations | 77 | FAILED (failures=1) | 1 | 81.472348 | 95 |
| affected-final-trajectories | 35 | OK | 0 | 41.151158 | 95 |

Exact commands:

- `red-01`: `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_trajectory_execution_recovery tests.test_trajectory_protocol -v`
- `red-02`: `.venv/bin/python -m unittest tests.test_results_first_authorization -v`
- `green-attempt-01`: `.venv/bin/python -m unittest tests.test_results_first_authorization -v`
- `green-attempt-02`: `.venv/bin/python -m unittest tests.test_results_first_authorization -v`
- `green-attempt-03`: `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_trajectory_execution_recovery.RecoveryAuthorizationTests tests.test_trajectory_execution_recovery.RecoveryInventoryPurityTests tests.test_trajectory_execution_recovery.RecoveryPrefixTests tests.test_trajectory_execution_recovery.RecoverySingleAttemptTests tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests.test_resolved_admission_survives_document_changes_through_report_and_audit -v`
- `red-projection`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityProjectionTests -v`
- `red-projection-02`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityProjectionTests -v`
- `green-projection`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityProjectionTests -v`
- `red-prefix`: `.venv/bin/python -m unittest tests.test_results_first_authorization.ResultsFirstAuthorizationTests.test_decision_context_storage_and_role_substitutions_reject_before_discovery -v`
- `green-focused`: `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_trajectory_execution_recovery tests.test_trajectory_protocol -v`
- `red-hardening`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityClosureBoundaryTests tests.test_trajectory_execution_recovery.ReviewBoundaryRegressions.test_invalid_production_requests_do_not_start_or_poison_admission -v`
- `green-hardening`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityClosureBoundaryTests tests.test_trajectory_execution_recovery.ReviewBoundaryRegressions.test_invalid_production_requests_do_not_start_or_poison_admission tests.test_trajectory_execution_recovery.RecoveryInventoryPurityTests tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_calibration_interrupt_has_pre_collection_boundary_and_no_retry tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_safe_calibration_wrapper_binds_attempt_and_reuses_finalized_cache tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_eta_output_extension_and_lower_bound_calibration_final_seal -v`
- `green-guards`: `.venv/bin/python -m unittest tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_legacy_calibration_interruption_is_cold_and_cannot_retry tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_legacy_calibration_cache_miss_rejects_before_attempt_or_collection tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests.test_eta_output_extension_and_cold_lower_bound_calibration tests.test_results_first_authorization.AuthorityClosureBoundaryTests tests.test_trajectory_execution_recovery.RecoveryAuthorizationTests -v`
- `red-root`: `.venv/bin/python -m unittest tests.test_results_first_authorization.AuthorityProjectionTests.test_fresh_markers_partial_publication_and_omitted_storage_reject -v`
- `green-final-focused`: `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_trajectory_execution_recovery tests.test_trajectory_protocol tests.test_results_first_execution.ResultsFirstExecutionTests.test_calibration_interruption_is_owned_and_cannot_retry tests.test_results_first_execution.ResultsFirstExecutionTests.test_calibration_child_has_memory_limit_but_no_elapsed_slice -v`
- `affected-01`: `.venv/bin/python -m unittest tests.test_execution_policy tests.test_results_first_execution tests.test_trajectories tests.test_trajectory_analysis tests.test_trajectory_planning tests.test_trajectory_report_read -v`
- `affected-plot-isolated`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_new_field_operation_closure_is_required_and_guarded -v`
- `affected-final-migrations`: `.venv/bin/python -m unittest tests.test_trajectories tests.test_trajectory_analysis tests.test_trajectory_report_read -v`
- `affected-final-trajectories`: `.venv/bin/python -m unittest tests.test_trajectories -v`

## Evidence and boundaries

The final focused run includes all three required modules and the two R88 genuine owner tests: **95 tests, OK, exit 0**, unittest 352.095 seconds, wall 352.782490 seconds. Its full 95-file manifest digest is the original candidate digest above; subsequent changes were solely the three approved test migrations. This is not a full-discovery claim.

New tests prove genuine allocation/provision-backed fixture authorization; exact pointer publication/idempotence; closed payload mutations; mixed decision bytes and declared encodings; invalid context roles/source snapshots; ordered distinct stopped lineage and missing second interruption; source/config/root substitutions; initial physical-storage coverage before discovery; no work/unnamed artifacts or automatic adoption of partial authority; deterministic R86 suite projections and independent stage seed identity; real parent/child allocation snapshots; prospective protocol3 null admission/false fixture eligibility; explicit lifecycle rejection; cold readback after later journals/documents; flat contextual JSON opacity and final owned-barrier tamper rejection. Cold legacy archive readers pass under discovery/RNG sentinels.

Guard tests cover preparation, authorization, recovery, owner/phase, suite/twins, profiles/calibration, eta/selection, raw retention and finalization before work. Completed old inference/oracle readback and legacy fixture algorithm tests remain. Production cache misses reject; validated existing legacy production calibration/selection/eta caches can use the existing cold finalized readers. No completed production-science fixture was fabricated to test those caches.

R88 preserves actual useful owner assertions on a genuine schema2 null-authority operational fixture: real source/admission/owner, interruption at `_fresh_child`, no retry; actual `_worker` numerical profiles, all 38, no elapsed slice, complete finalization, cache reuse without recollection, missing-attempt rejection and unowned-retain rejection. No source/admission parser mocks grant these permissions. The historical calibration branch remains cold, incomplete and lower-bound.

Intermediate issues were retained honestly: report-stage slot mismatch; operation-accounting attempts requiring exact version filtering; BI cold reader's prohibition on `require_v2` acquisition flag; obsolete report rebuilding without retained interruption; inherited successful live production recovery/calibration test assumptions; test-only wrong allocation/RNG call signatures; predecessor proof and stray-root detection occurring too late; contextual snapshots incorrectly traversed before their authority; missing direct publication guards. Current focused output closes these cases. The three legacy profiling tests could not become legacy fixture executions because the frozen validator forbids that combination; they were migrated per R88, without changing the validator.

## Adjacent migration evidence and actual final status

`affected-01` ran all six adjacent modules: 120 tests, 1 failure and 5 errors, exit1, unittest692.317s/wall693.070051s. The failures were the old legacy admission error expectation; an invalid N14 legacy fixture pilot; a mutation of frozen bootstrap memory; another mocked fresh legacy calibration; a shared-prefix reader fixture using fresh legacy prepare; and a field-report matplotlib logarithmic-axis error. No production-source correction followed this run.

R89 changed the admission expectation to the actual earlier historical-only error under discovery/RNG/registry sentinels and checked no files appeared. Valid legacy pilot initial/max2 retains2000 samples, stream13, shift invariance, degeneracy and no expansion past2. Literal14 SD-only/2000/flat expansion is preserved via accepted results-first production-shaped pure planning (no real suites/registry), minimumN8. The old N3 arithmetic is checked independently using choose_suite_count(minimum=2), never presented as fixtureN2. The memory-unresolved inference test retains its exact64MiB config and changes only the numeric bootstrap_budget return's max_memory_bytes=1; MC unresolved, empty draws, student-t and resource_reason assertions remain.

R90 migrates child failure to a genuine schema2 null-authority operational fixture: real admission/source/owner, first actual `_worker`, second `_fresh_child` CalledProcessError, exactly2 calls, no complete calibration, retained attempt, incomplete accounting and exact known elapsed0 because no successful owner end exists. This preserves unknown work without inventing exact partial time. Shared historical-prefix readback now uses the published corrected archive input directly, preserving exact2 unfinished validations,1 recovery validation,2 unfinished rows and cold/owned equality; no live preparation occurs.

The unchanged field-operation plotting test passed isolated (`affected-plot-isolated`,1/1,2.486s unittest/3.100667s wall) and again in the full three-module migration run. No figure source or test patch was made; the original order-sensitive failure remains a concern for RF7C integrated discovery, not a claim of a plotting fix.

`affected-final-migrations` ran the three full amended modules:77 tests,76 passed and one failed newly added assertion requiring positive exact elapsed for an interrupted owner (80.852s unittest/81.472348s wall,exit1). All42 analysis/report-read tests passed, including the unchanged plotting test and exact cold-prefix counts. The sole assertion was corrected to the frozen owner contract, known_elapsed_ns0/accounting_completeFalse. `affected-final-trajectories` then ran the entire remaining amended module:35/35 passed,40.819s unittest/41.151158s wall,exit0, on final frozen bytes. Thus every affected test has a passing result after its last relevant change; the six-module run is honestly retained as failed. Required95 were not repeated solely for test-only migration, perR89/R90. This is not a full-discovery claim.

## Deliberate limitations and handoff

- Independent scoped spec/quality review is pending through the controller, using original immutable17-file candidate plus exact final3-test delta; this worker spawned no reviewer. Source remains in the same parent ledger with one eventual whole-branch review.
- RF7B owns rule-enabled lifecycle, inference3/finalization3/index2, resource renewals, completed parent/child joins, protected N2 completion and all-linked final outcomes. R87 exact9-reference child ancestry is pinned, but actual child admission is closed until strict readers exist. Parent cumulative seals must deduplicate owned operation identities; child clock starts independently.
- Public production N33 freeze, explicit-authority protected execution, new completed owners, field schema2 completion, integrated discovery and actual release remain RF7B/C work. Pure role projection and genuine child allocation are not end-to-end protected completion or child execution.
- Historical unknown elapsed remains lineage, never fictional exact deductions or new prior_stages. Existing caps/schema/source identities/claim limitations stay literal. No actual archived evidence is changed.
- The combined-run matplotlib error remains an order-sensitive verification concern despite two subsequent unchanged passes; RF7C integrated testing should revisit it. Accepted BI3 RSS diagnostic stdout remains inherited, untouched.

## Review I1 correction round1 (verified; re-review pending)

Fix BASE754cc3849b69b6eb51331a7fdeae36f69249f1e6. Sole Important I1 was confirmed against unchanged resource_provision admission/workspace semantics: require_v2 enabled current publication holds, recorded execution memory/storage limits and live alias validation even in ordinary cold authority reads. The original owned path also read a forged v1 inventory before eventual schema rejection.

Tests were added first. `i1-red` ran the two genuine new regressions:2 tests, FAILED(failures=1, errors=4), exit1,45.525s unittest/46.166155s wall; all95files frozen, digest e8aa1395928a2a27762450cbc9877f639f050849109109b60c72dd245062f756, HEAD754cc38/allflags1. Errors reproduce later hold/highRSS/lower free space/missing current registry entering ordinary cold admission; failure catches the owned path opening v1 inventory.

The correction changes only trajectory_results_first's resource acquisition: existing bounded _small_reference and _v2_shape reject an invalid initial version before inventory dispatch, on both owned/unowned paths; require_v2 now follows live, and the existing explicit post-read schema2/source/initial-chain check remains. No resource store, API, validator, numerical or generator change. Cold reads use existing current read-workspace guards; live validation still checks released v2, source, capacity and registry.

`i1-green-focused`:2/2 OK,exit0,173.604s unittest/174.248973s wall,95filesstable, digest11dc8df2611bbbad22fa0ff2a04b3f28373dd3194afba5c4d5bcb13421f0ac49, HEAD754cc38/allflags1. Genuine temporary authority/protocol/provision records survive later publication hold, RSS above historical execution allowance, free space below historical execution reserve, and missing mutable temp registry through direct authority/receipt/protocol and owned receipt/protocol/closure/barrier paths. Discovery/RNG/current journal/mutable registry file reads are trapped in cold checks. Live rejects each condition and succeeds after restoration. Cold scratch free-space exhaustion still rejects in both modes; retained inventory backing corruption still rejects; v1 rejects before its inventory read in both modes. No source/admission validator mocks grant permissions.

Full authority module plus affected protocol-shape and direct/owned closure checks completed under `i1-green-authority-closure`:20/20 OK,exit0,308.025s unittest/308.713657s wall. The20 are12 authority tests,3 protocol-shape tests and5 closure tests. All95 before/after manifests equal the I1 candidate11dc digest; allflags1 and HEADfixBASE held throughout. Exact commands and committed proof follow. Original candidate17, R89/R90 delta, final20 snapshot, every failed attempt and plotting concern remain preserved.

I1 candidate95 manifest/snapshot: `rf7a-logs/i1-source-manifest.json`, `rf7a-logs/i1-source/`; digest `11dc8df2611bbbad22fa0ff2a04b3f28373dd3194afba5c4d5bcb13421f0ac49`. Exact fix patch `i1-fix.patch`, SHA256 `4bda90f0a5dd6dadcf6a286f15ae4075c055b94e6c3e82bde17493c9a2fd2be0`; `i1-candidate-metadata.json` proves all other93 files unchanged from fixBASE. Local fix commit after actual test exits: `16b40808a1c894183d9a9a965522fdd85471066b` (`fix: keep authority resource readback cold unless live`). Scoped re-review must combine I1 fix and the pending R89/R90 test delta.

### I1 exact verification commands and final committed proof

- `i1-red`: `.venv/bin/python -m unittest tests.test_results_first_authorization.ResultsFirstAuthorizationTests.test_cold_authority_ignores_later_admission_state_but_live_rechecks tests.test_results_first_authorization.ResultsFirstAuthorizationTests.test_initial_provision_v1_rejects_before_legacy_inventory_read -v`. Child exit1, wall46.166155s, full95files stable, digest`e8aa1395928a2a27762450cbc9877f639f050849109109b60c72dd245062f756`. Raw log/meta/full before/full after preserved under that prefix.
- `i1-green-focused`: `.venv/bin/python -m unittest tests.test_results_first_authorization.ResultsFirstAuthorizationTests.test_cold_authority_ignores_later_admission_state_but_live_rechecks tests.test_results_first_authorization.ResultsFirstAuthorizationTests.test_initial_provision_v1_rejects_before_legacy_inventory_read -v`. Child exit0, wall174.248973s, full95files stable, digest`11dc8df2611bbbad22fa0ff2a04b3f28373dd3194afba5c4d5bcb13421f0ac49`. Raw log/meta/full before/full after preserved under that prefix.
- `i1-green-authority-closure`: `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_trajectory_protocol.TrajectoryProtocolTests tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_stream_prebinding_and_nested_barrier_tamper tests.test_trajectory_report_read.ReportReadScopeTests.test_failed_provision_root_pin_rolls_back_only_new_typed_registration tests.test_trajectory_report_read.ReportReadScopeTests.test_shared_historical_prefix_does_not_repeat_semantics tests.test_trajectory_report_read.ReportReadScopeTests.test_owned_tables_equal_cold_tables tests.test_trajectory_report_read.ReportReadScopeTests.test_operations_and_public_readers_are_independently_cold -v`. Child exit0, wall308.713657s, full95files stable, digest`11dc8df2611bbbad22fa0ff2a04b3f28373dd3194afba5c4d5bcb13421f0ac49`. Raw log/meta/full before/full after preserved under that prefix.

`rf7a-logs/i1-postcommit-proof.json` independently compares every current and committed byte across all95files with the I1 frozen manifest and asserts the exact committed754..16b4080 patch equals the reviewer package4bda90f0a5dd6dadcf6a286f15ae4075c055b94e6c3e82bde17493c9a2fd2be0. Final source/test digest remains`11dc8df2611bbbad22fa0ff2a04b3f28373dd3194afba5c4d5bcb13421f0ac49`. Only the authority module and its test changed in this fix commit; all other93files equal fixBASE, including the separately pending R89/R90 tests. Source/tests are clean; controller's3documents remain dirty and unstaged. No revision-dependent test ran across a HEAD change.

I1's technical correction and scoped regressions are complete; no independent-review closure or source acceptance is claimed. Root supplies the one fresh scoped re-review over original reviewed5599→current11dc, covering I1 plus the pending R89/R90 delta. Earlier raw failures, original snapshots, the order-sensitive plotting concern and all RF7B/C release limitations remain intact. No additional compute/source work is active.
