# RF4 uncapped historical report, audit and oracle operations

Base: `6d747c53adc3454941e3444ad1b4ce63fb09f7b4`. Controller owns fresh scoped review and final RF7 release/full gate. Source task only: no actual report, historical input capture, scientific compute, live discovery, registry allocation, push, merge or worktree switch. Fixtures use temporary directories; real numerical methods, seeds, statistics and protected qualification mathematics are unchanged.

## Decisions and interfaces

Controller Rulings 59/60/61 are binding: `task-8-results-first-4-interface-rulings.md`. Existing `trajectory_recovery.py` and TRAJ007 v1-manifest/v1-audit/600s admission remain unchanged. Only the legacy recovery fixture now requests explicit old operation compatibility.

The pure `execution_policy.operation_policy(value=None)` normalizes `None` to the existing results-first policy, validates a closed serialized results-first object, or validates an exact existing `ExecutionPolicy`. Explicit legacy values come from `policy_for_config(legacy_config)`. Strings, invented policies, missing/extra policy keys, boolean durations and huge deadline fields reject. No parallel policy type or new deadline parameter.

Public report interfaces now accept the independent keyword `operation_policy=None`: `build_trajectory_report(artifact_roots, output, *, operation_policy=None)`, `audit_trajectory_report(report, *, operation_policy=None)`, generic `build_report` and `audit_artifacts`. Existing CLI dispatch automatically consumes these new defaults; no legacy CLI flag is added. `_retain_oracle(config, *, operation_policy=None)` independently controls the oracle operation; existing numerical/scientific finalization still follows its scientific config.

Ruling: publish the bulk report manifest before the final elapsed observation. Its v2 operation descriptor names the exact sibling receipt path/kind/policy; the bounded terminal receipt hashes the manifest. This avoids circular hashes, measures bulk manifest publication and explicitly excludes only terminal receipt preparation/write. Cost if wrong: terminal overhead is omitted from the observation; that exclusion is stated rather than presented as recursively exact physical cost.

Ruling: retain old scientific scalar/figure bytes and scientific/capped eligibility unchanged. New timing and policy appear in separate operation receipts. Existing cached oracle payloads, pointers, seals and failed outcomes are preserved. Fresh independent audit and cached receipt readback have distinct operation modes; cache readback cannot acquire a fresh-audit label. Existing old scalar600s facts remain historical bytes; tables backed by new protocolv3 instead state that report/audit policy is independent and found in operation receipts.

Ruling: integrate explicit new FIELD manifests through the existing typed retained-report context mechanism, and oracle operations through operation-owned semantic reads. Preserve R1 byte/parser parity, closure guards, contextual/source-ledger/admission exclusions and independently fresh audit scope. The new operation locations are canonical siblings or canonical content-addressed files and introduce no inherited relative-wrapper namespace. Existing H1 remains parked for final controller triage; no sixth H1 loop or general reader redesign.

## Serialized contracts

- `trajectory_report_manifest_v2` (schema2) retains exactly the old trajectory manifest fields and adds required `operation`.
- `field_report_manifest_v2` (schema2) retains old FIELD manifest scientific fields, removes embedded `reporting_elapsed_ns`/`reporting_cost_boundary`, and adds exact `kind` and required `operation`. Old no-kind schema1 remains exact.
- Report descriptor: exactly `{path:'report-operation.json',kind:'trajectory_report_operation_v2' or 'field_report_operation_v2',execution_policy:<strict results_first_execution_v1>}`. The required terminal receipt is independently pinned/read and checked against this descriptor and exact manifest hash; it is not added to historical scientific tables.
- `trajectory_report_operation_v2`, `trajectory_audit_operation_v2`, `field_report_operation_v2`, `field_audit_operation_v2`: exactly `schema_version=2`, `kind`, strict `execution_policy`, nonnegative integer `elapsed_ns`, exact `boundary`, plain immutable `report_manifest` reference. Terminal canonical size is bounded to65536 bytes. No allowance, elapsed pass predicate or configurable deadline.
- Explicit trajectory legacy operation keeps the original v1 receipt schema,600s gate and boundary. Default audit can independently audit an old manifest. Strict optional legacy receipt parsing rejects mixed new-kind wrappers while preserving absent-receipt historical interpretation. Legacy FIELD manifest/audit shapes remain unchanged when explicitly requested.
- `trajectory_oracle_operation_v2`: exactly `schema_version=2`, `kind`, `mode`, full `config`, `configuration_hash`, scientific `source_tree_hash`, strict `execution_policy`, plain immutable `protocol` ref, typed finalized numerical `oracle` ref, nonnegative integer `elapsed_ns`, exact `boundary`, inline `implementation_source_manifest` and `implementation_source_tree_hash`. Modes are only `fresh_independent_audit`/`cached_receipt_readback`. Config/source/protocol/receipt/root and canonical namespace agree. Numerical `trajectory_oracle_v1` required schema is unchanged. The immutable plain operation JSON is stored at `<artifact_root>/trajectory_evidence/oracle-operation-<digest>.json`; `oracle-operation.json` is only the separate latest pointer. Combined terminal operation+pointer bytes are bounded to65536 before either terminal write; all validation/bulk references precede the final observation. The sidecar is diagnostic operation evidence and never overrides numerical `passed`/resource outcomes.
- `trajectory_report_input_v2` (schema2) retains exactly v1 top-level fields plus required `operation_references` list. `build_trajectory_report_input(...,operation_references=None)` preserves v1 for old inputs with no explicit field; any explicit list (including empty) or declared protocolv3 selects v2. V1 rejects the new field; mixed/unknown versions, malformed lists, unknown/duplicate operations and hidden/mismatched oracle/protocol ownership reject. Only typed oracle-operation-v2 refs are currently admitted. Cold and owned closure retain declared immutable dependencies; neither adopts the mutable latest pointer or later operation work. `qualification_snapshot_v1` stays unchanged.

The oracle `source_tree_hash` binds scientific protocol/numerical provenance. Separately, its full static implementation manifest binds current source/test/bootstrap/pyproject bytes and digest, collected without discovery/RNG before the final observation. Cold readers validate recorded safe paths/hash forms/digest and required checker components, never equality to current live files. Recorded historical implementation may legitimately differ from current code. The inline manifest paths are identity metadata, never references that adopt mutable source files into scientific closure. Reports retain their existing separate renderer identity. RF6/RF7 owns new protected/all-linked-replica qualification and operation authorization binding before actual release; that route remains closed.

## TDD and verification

Every test invocation used the locked `.venv` and single-thread prefix:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
```

Required focused command:

```sh
.venv/bin/python -m unittest tests.test_trajectory_reporting tests.test_trajectory_report_read tests.test_reporting tests.test_cli -v
```

Initial RED: `task-8-results-first-4-red.log`;71 tests in97.547s,exit1,1 failure/3 expected missing-interface errors; wrapper98.316954292s. Failure: required operation descriptor missing; errors: missing operation_policy keyword in trajectory/field builders and migrated explicit legacy fixture. No unrelated provenance failure. Source and tests were manually held unchanged throughout.

Intermediate GREEN1: `task-8-results-first-4-green1.log`;73 tests in104.428s,exit1,1 error; wrapper105.178350334s. Root cause: legacy recovery fixture consumed new defaults while its old TRAJ007 parser deliberately requires v1/600s proof. Controller directed explicit legacy fixture compatibility, preserving recovery source. All other73-run cases passed. Source/tests were held unchanged throughout.

Subsequent commands/logs carry exact command arrays, exits, elapsed and source/test SHA snapshots in sibling JSON metadata. For every listed run `source_tests_stable=true`.

|Run/log suffix|Tests|unittest seconds|wrapper seconds|Exit|Result|
|---|---:|---:|---:|---:|---|
|contract-red|2|3.318|3.954177625|1|FAILED (failures=1, errors=1)|
|contract-green|3|5.654|6.327867917|1|FAILED (errors=1)|
|contract-green2|3|6.475|7.190874083|0|OK|
|labels-red|1|1.960|2.617495666|1|FAILED (failures=1)|
|closed-input-red|1|0.003|0.631952084|1|FAILED (failures=1)|
|contract-green3|4|7.640|8.316483208|0|OK|
|baseline-red|10|11.017|11.772631750|1|FAILED (failures=3, errors=11)|
|focused-green|78|132.256|133.012903042|0|OK|
|final-gate|220|302.951|303.726292375|0|OK|
|identity-red|1|2.808|3.464325958|1|FAILED (failures=1)|
|identity-green|1|3.071|3.751155458|0|OK|
|terminal-reader-red|2|5.426|6.372092250|1|FAILED (failures=3)|
|terminal-reader-red2|2|5.298|6.223771000|1|FAILED (failures=5)|
|final-identity-affected|62|54.136|55.001993250|0|OK|

Contract-red captured missing oracle operation module and ignored mixed operation kind. Contract-green's sole error traced strict immutable-reference fields rejecting a typed ref at the filesystem hash boundary; the reader now projects only path/hash for byte verification while preserving kind validation. Contract-green2 passed that correction plus unchanged recovery proof reuse. Labels-red captured an operative600s field on new-science tables. Closed-input-red captured empty malformed operation arguments being coerced to[]; the builder now rejects them before capture.

The final stable-baseline RED safely backed up implementation outside source, temporarily restored all production files to true BASE (removing the two new modules), retained final regression tests, ran ten new cases and restored implementation only after the process finished. Its3 failures/11 errors include subtest errors from absent new interfaces/receipts/kinds and CLI elapsed termination; no provenance drift or unrelated failure was used as intended RED. Baseline source/tests stayed unchanged during the full command. Temporary backup was `/tmp/rf4-green-source`.

New regressions cover SAME frozen old science under rendering/audit/regeneration beyond600s, exact scalar/figure output equality, unchanged input bytes, no discovery/RNG/resampling, fresh oracle versus cache operation scope, retained old failed oracle outcome/pointer bytes, explicit legacy600s behavior, rehashed source/oracle/elapsed/mode/extra-field tampering, operation ownership/duplicate/omission/mixed versions, required FIELD operation closure/barrier, new-input version/list strictness, new-science labels and CLI default behavior. Existing tamper, rehashed omission, symlink/hardlink, parser parity, alias, failure/denominator, proof, unfinished-tail and resource/finalization coverage runs in final affected gate. The FIELD write guard additionally covers its new operation target.

Pre-identity combined affected command:

```sh
.venv/bin/python -m unittest tests.test_trajectory_reporting tests.test_trajectory_report_read tests.test_reporting tests.test_cli tests.test_execution_policy tests.test_results_first_execution tests.test_trajectory_protocol tests.test_trajectory_execution_recovery tests.test_trajectories -v
```

This pre-identity gate passed220/220 tests and includes all required focused modules plus affected pure policy, RF3 execution/resource/closure, numerical oracle/protocol, legacy recovery and trajectory engine tests. The project-wide integrated gate is intentionally RF7 per binding brief; no unrelated broad rerun or fresh review was dispatched here.

Ruling 61 then required separate operation implementation identity. Identity-red captured the missing manifest; identity-green passed after adding full static identity. Self-review further captured terminal-reader-red/RED2: cold/owned oracle readers could accept canonical-only length checks with raw padding or a receipt whose combined pointer exceeded65536, and report readers could accept oversized raw whitespace. RED2 records all five cold/owned/report assertion failures. New readers now reject actual oversized report/oracle bytes, noncanonical oracle content hashes and combined canonical operation+pointer overflow. Old receipt contracts are unchanged.

Final metadata/reader-delta affected command (no unchanged broad rerun per controller):

```sh
.venv/bin/python -m unittest tests.test_trajectory_reporting.TrajectoryReportingTests tests.test_trajectory_report_read tests.test_trajectory_protocol.TrajectoryOracleTests tests.test_trajectory_protocol.ProducerAttemptAndIndependentOracleTests tests.test_trajectory_protocol.StageFinalizationTests tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_reporting.ReportingTests.test_field_results_first_operations_preserve_scalar_and_figure_bytes tests.test_cli.CliTests.test_report_and_audit_default_operations_survive_600_seconds -v
```

It covers new static identity capture, recorded-versus-live identity independence, rehashed bad digest/hash/path/missing-checker rejection, terminal padding/combined-bound checks, all changed report-input/oracle/closure paths, old proof/physical finalization, exact old recovery interpretation, FIELD shared receipt and CLI behavior.

## Self-review and remaining limits

- Scientific numerical/seed/optimizer/statistical implementation, old artifacts and registry history are untouched. New operation receipts never enter scientific elapsed sums or claim qualification. Report/audit failures on true integrity, numerical, missing output, alias, physical write or resource errors remain failures.
- R1 proof/context/byte barriers remain operation-owned; the new oracle proof delegates every protocol/stage dependency through the existing owner. RF3 provision cold checks retain their conservative nonreusable marker. No arbitrary inventory/progress paths become scientific dependencies.
- Historical report/audit/regeneration does not newly call live `resource_totals`; frozen operation/journal snapshots remain the source of scientific costs. The explicit after-capture later-cache-operation/pointer mutation regression leaves frozen tables unchanged. `_retain_oracle` already used the live helper as a scientific producer; this task does not broaden that forecasting role.
- New protected qualification/operation authorization, production release and independent all-linked replication binding remain RF6/RF7. New-stage/statistical producer closure is not bypassed. Existing H1, RF3M1 timing label and RF1 registry-path triage remain controller-owned; no unrelated cleanup.
- Terminal receipt preparation/writes are explicitly excluded, not recursively self-measured. Measurements remain observations; lower-bound interrupted historical evidence never becomes exact from elapsed removal.
- Parent modified only adopted spec/plan/controller-decisions docs during this task. They remain unstaged for the controller's later evidence commit; source commit will contain only the13 RF4 source/test files.

## Committed source and status

Implementation complete in local commit `27790ce4ec15c072518675e1ee452781ed3533ca` (`feat: publish historical reports with measured elapsed costs`),13 source/test files,588 insertions/49 deletions. Final post-identity affected gate:62 tests in54.136s,exit0,wrapper55.001993250s; source/tests stable. Pre-identity combined gate:220 tests in302.951s,exit0,wrapper303.726292375s. Final `git diff --cached --check` was clean before commit.

Full committed source manifest: `task-8-results-first-4-source-manifest.json`,85 files including all source/tests plus bootstrap_smoke.py/pyproject.toml; source tree hash `a8b3c57f9a275a0c3b8e76fb6db59d935e40d2ffba46acac2bbf6dfc54c3d204`. Every manifest hash was checked against committed git blob bytes and every final-gate source/test hash matches. Manifest file SHA256 `08f3bf1603bcd332e30b061b52b21e1129ca8acd5f285d7ccfe0c28880d9da6a`. Complete path/hash mapping is in that sibling JSON, not merely a changed-file list.

Only the controller's three adopted-doc changes remain unstaged; RF4 source/tests are clean and committed. Report, raw logs, source snapshots and exact command metadata remain in this ignored parent workspace; nothing was force tracked. No live release, push/merge or fresh review was performed. Controller can dispatch the scoped review from true BASE through this commit. H1 and deferred RF1/RF3/final-release items remain disclosed above.
