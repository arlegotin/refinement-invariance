# BI3 — typed inventory closure and integrated memory evidence

Status: DONE — FIX ROUND2 implemented and verified; fresh controller scoped review pending. Implementation/evidence status only; actual/source release remains held.

True BASE: `1e4d066949d4fafb6a410e733b665bf17d30ac88`, current `main`. Accepted BI2 source/test digest: `241991f12d0b7ab21ad6bdc83976e99294d8d00d85f42259c8d3a20f2fc4cdbd` (89 files). The initial BI3 candidate changed six source modules and three test modules, including one new test module. FIX ROUND1 also changes two existing test modules under Ruling76; the complete BI3 task changes six source and five test modules. No push, branch/worktree switch, worker/reviewer spawn, actual project science/report/audit/discovery, project registry mutation, or project ID allocation occurred. All evidence uses temporary deterministic fixtures. Controller documentation was committed separately as `049e6aa2dece488a7f06e700c19f4433a519f5a6`; it is absent from the BI3 source commit.

## Contracts and implementation

The descriptor hook is `_ReportReadScope.resource_inventory(ref, *, memory_bytes=67108864) -> dict`; `EvidenceClosure.resource_inventory(ref)` admits its root, and `_ClosureView.resource_inventories` propagates its immutable obligation. The exact BI1 reader checks the descriptor and full backing stream in the existing bounded workspace. Maps contain explicit roots, never inventory aliases. Observed payload paths stay opaque historical measurements; changing their current content does not rewrite historical inventory arithmetic or create a scientific dependency. Mutable holds remain live-adoption state.

Controller Ruling71 resolved the concrete composition gap: a descriptor-only hook would leave generic traversal expanding `provision.previous` into an unbounded byte/value graph. The authorized narrow `_ReportReadScope.resource_provision(ref, *, config, memory_bytes=67108864)`, `EvidenceClosure.resource_provision(ref, *, config)`, and `_ClosureView.resource_provisions` retain one typed root obligation keyed by absolute provision path/hash plus the digest of the exact validated configuration. Flat closure contains the explicit provision root and current inventory descriptor. Ancestor provisions, all measurements, ancestor descriptors, and all inventory backings remain typed children. The chain is validated through BI2's existing strict cold semantics and disk-backed history, not a generic trust flag or a source-identity waiver.

Each validation computes a constant-state SHA-256 aggregate over deterministic child path/hash references and the verified full file identity `(device, inode, size, mtime_ns, ctime_ns)`. Full stream/hash/accounting/chain semantics and this identity aggregate are replayed at cold `result()` and every owned barrier, including before publication writes. The identity checks retain the existing open/read/path race guards. Byte-identical inode replacement is detected. Membership lookup traverses only small hash-bound metadata with bounded disk-backed cycle state; a positive match still requires the full chain replay. No per-ancestor generic byte cache, identity set, or owner map is introduced. Root state can scale with explicitly admitted independent roots, as designed.

Owner declarations are fully hash/semantic validated before typed authority is installed. Prebinding occurs before generic retain/raw/JSONL and flat/deferred probing. A backing listed before its descriptor is streamed under that exact verified owner, then the frozen flat closure equality still rejects its extraneous flattened reference. Unowned filename lookalikes follow ordinary checks. Generic raw reads cannot reenter a bound backing stream. Deferred planning uses an independent tentative scope; invalid enclosing semantic validation rolls back new typed root authority and pins. Nested views carry expected fingerprints and exact config identity, and a mismatching merged fingerprint is rejected before installation. Resource obligations make semantic proofs conservatively nonreusable; R1 byte, namespace, proof ownership, and ordinary flat-reference checks remain intact.

Output protection streams every typed child inode against the bounded set of publication targets, including predecessor children. It does not ban outputs merely because they share an inventoried storage root. The filename-independent protection-only walker recognizes strictly hash-bound v2 declarations, validates all typed child bytes/headers/refs/roots/version/cycles, and grants no report authority. This narrow private walker is needed because the unchanged public protection call receives flat references without a validated config. Owned publication additionally replays the stored full-identity aggregate before writes, so replacing a child path byte-identically cannot let an output hardlink overwrite the original consumed inode. Changed declaration hashes fail rather than disappearing from recognition. Cold `InventoryResourceError` shortage classification is preserved.

Private receipt-reader propagation reaches trajectory gate/seal readers; completed-suite closure binds the already validated config/provision before its generic evidence walk. FIELD retained closure receives exact typed obligations and output protection. Public report/reference shapes and resource receipt validation signatures remain unchanged. Historical v1 remains cold-readable and legacy flat closure remains exact. RF5's independent sample/chunk validation is unchanged, including its output/barrier behavior. The strict initial trajectory protocol/gate/seal provision equality required by R69 remains unchanged. Future RF7 mutable resource-head kinds, callbacks, and adoption contracts are not implemented.

## Regression and integration coverage

The named tests cover genuine protocol admission at 1 versus 80 aliases with fixed closure size; mutable observed payloads; descriptor/backing hash/count/root/owner tampering; backing-first forged flat lists under cold and owned readers; nested closure merge and later backing mutation; descriptor/backing hardlink outputs; ordinary unowned files; non-JSON-suffix typed descriptors; direct raw reentry; invalid enclosing protocol authority rollback; rejected merged fingerprint authority rollback; completed admission and FIELD/deferred prebinding; counterfeit owner and non-boolean flag rejection; and real publication failure before a target hardlink can be overwritten.

The chain test constructs valid homogeneous histories of length 1 and 35, replays owned closure/barriers in fresh children, asserts the same three flat references, three ordinary dependencies, one inventory root, and one provision root, and tests historical child mutation, nested propagation, and replacement/output aliases. This bounds retained metadata in chain length as well as stream size for the exercised fixtures.

The saved-batch integration test crosses 26 deterministic saved batches through the real results-first trajectory owner publication boundary. It retains RF5 chunks, hardlink aliases, and real sort scratch; independently sums unique `(device, inode)` file sizes and checks observed occupied bytes; drives the actual capacity guard with a genuine zero-free observation and requires `TrajectoryResourceStop`; then checks typed report validation and independent RF5 chunk tamper rejection. No RNG, scientific math, admission formula, or physical guard is bypassed.

Fresh-process RSS modes are initial preparation, reprovision, cold provision read, FIELD owner boundary, trajectory owner boundary, cold report closure, and owned report closure. Fixtures contain 1,000 versus 20,000 retained entries, 75% hardlinks plus distinct payload files, retained 1 MiB sort scratch, and a fixed storage-root set. A read trap rejects whole inventory backing reads; the accepted BI1 reader uses bounded I/O. Default W is 64 MiB; the existing workspace uses its admitted SQLite/buffer budgets. Tests require absolute RSS <=512 MiB and large-minus-small <=32 MiB separately for each path. Capacity seams return the identical synthetic free-space observation through nonrecording functions and bounded scalar telemetry, while real physical guards continue to execute. The source memory admission remains min(floor(.5 physical), floor(.7 trustworthy available)); original 30% free-space headroom and fallback policy are unchanged. These fixture results establish finite-size bounds under fixed roots, not an arbitrary-input/runtime bound or atomic filesystem snapshot guarantee.

## Honest intermediate evidence

All RED and GREEN commands freeze the complete source/test set until the subprocess exits, including failing and misselected commands. Raw logs and JSON records are preserved in `bi3-logs/`. The harness records exact command/environment, unittest exit (distinct from the harness process exit), elapsed time, complete before/after maps, their equality, and canonical SHA-256 digest.

RED1 exposed intended missing typed API/whole-backing reads and an ancillary RSS fixture `_storage_admits` arity error. RED2 corrected that fixture on unchanged implementation; RED3 exposed child stderr explicitly instead of hiding it behind `CalledProcessError`. The latter meaningful RED reached the actual generic whole-backing read. The first run is not represented as entirely intended failures.

GREEN2 failed both a genuine completed-admission config-owner gap and the RSS instrumentation seam: `Mock(return_value=...)` retained `call_args_list` proportional to the physical-guard invocation count, producing a 1,022,525,440-byte trajectory observation. This was a measurement-harness error, not accepted production-growth evidence. Only the measurement seam changed to a nonrecording function/scalar counter; W, actual guard calls, absolute RSS, and growth assertions stayed unchanged. GREEN3 passed its intended cases but also included a nonexistent FIELD test class selector and therefore exited nonzero. Its raw loader error is retained. A first non-JSON-output subtest created a hardlink after identity pinning, so its rejection could come from ctime mismatch; RED7 moved alias creation before pinning and independently demonstrated the real protection gap before the fix. Further focused REDs demonstrated failed-owner registration, deferred whole-stream probing, missing local owner propagation/raw reentry, merged-fingerprint installation, and changed-declaration/counterfeit-owner/boolean-hook defects. Each was followed by relevant GREEN evidence.

Final gate records, exact commands, RSS observations, commit proof, and complete 90-file static manifest are appended below after verification.

## Reviewed candidate verification and committed identity

Commit: `495d225e3df138b37c5cc65f1348ca9efa662a01` (`feat: stream resource inventory through report barriers`). Parent is the controller documentation milestone `049e6aa2dece488a7f06e700c19f4433a519f5a6`; true task BASE is unchanged. The scoped commit contains exactly the nine source/test paths listed in [post-commit-proof.json](bi3-logs/post-commit-proof.json), and its index is empty. At candidate handoff, the complete committed 90-file source/test manifest equaled that candidate gate before/after maps and then-current worktree; the final fix identity is recorded below. Canonical manifest digest: `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`. `git diff --check` passed.

The pre-final-fix eight-module covering gate passed 165 tests at digest `4d20edfb264491b9bdc3b6c8cf7aa2af81e467de514cd8721f8d9d36abc7e7fe`. Read-only review identified a direct-registration failure path: a provision first pinned as generic bytes, then replaced byte-identically, could leave a new inventory root after its final inode check failed. RED9 reproduced it. The narrow fix restores prior explicit-root registrations and removes only newly installed candidate pins/dependencies. The test also preserves an already valid inventory registration. GREEN7 passed 41 focused/affected tests on the final digest. The controller approved final full discovery as final-source coverage of all eight required modules, avoiding an extra separate repeated covering command.

Reviewed-candidate full discovery: **625 tests, exit 1, 1363.150420 seconds, complete source/test pre/post stability true**. This is the full gate for the reviewed candidate after the direct-registration rollback fix; the later static review findings remain open. Every retained gate below has its own exact command, log, manifest maps, digest, exit, and timing; all show stable complete source/test maps. The `green-*` label records intent, not a fabricated passing result for failed intermediate attempts.

Environment for every gate and inherited RSS child: `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. All interpreter commands use the locked `.venv/bin/python`. The raw harness returns its own successful completion after recording a failing unittest process; the table below reports the **unittest exit**.

| Gate | Tests | Exit | Elapsed seconds | Source/test stable | Evidence |
|---|---:|---:|---:|---|---|
| red-01 | 158 | 1 | 315.512342 | true | [log](bi3-logs/red-01.log), [full record](bi3-logs/red-01.json) |
| red-02 | 3 | 1 | 28.382872 | true | [log](bi3-logs/red-02.log), [full record](bi3-logs/red-02.json) |
| red-03 | 1 | 1 | 28.738902 | true | [log](bi3-logs/red-03.log), [full record](bi3-logs/red-03.json) |
| green-01 | 5 | 0 | 12.642242 | true | [log](bi3-logs/green-01.log), [full record](bi3-logs/green-01.json) |
| red-04 | 2 | 1 | 2.624376 | true | [log](bi3-logs/red-04.log), [full record](bi3-logs/red-04.json) |
| green-02 | 47 | 1 | 624.545601 | true | [log](bi3-logs/green-02.log), [full record](bi3-logs/green-02.json) |
| red-05 | 1 | 1 | 0.925015 | true | [log](bi3-logs/red-05.log), [full record](bi3-logs/red-05.json) |
| green-03 | 4 | 1 | 32.609742 | true | [log](bi3-logs/green-03.log), [full record](bi3-logs/green-03.json) |
| green-04 | 13 | 0 | 725.620066 | true | [log](bi3-logs/green-04.log), [full record](bi3-logs/green-04.json) |
| red-06 | 2 | 1 | 1.356263 | true | [log](bi3-logs/red-06.log), [full record](bi3-logs/red-06.json) |
| red-07 | 1 | 1 | 0.983266 | true | [log](bi3-logs/red-07.log), [full record](bi3-logs/red-07.json) |
| green-05 | 37 | 0 | 33.095447 | true | [log](bi3-logs/green-05.log), [full record](bi3-logs/green-05.json) |
| red-08 | 1 | 1 | 1.778784 | true | [log](bi3-logs/red-08.log), [full record](bi3-logs/red-08.json) |
| green-06 | 15 | 0 | 7.836999 | true | [log](bi3-logs/green-06.log), [full record](bi3-logs/green-06.json) |
| green-covering | 165 | 0 | 1146.581990 | true | [log](bi3-logs/green-covering.log), [full record](bi3-logs/green-covering.json) |
| red-09 | 1 | 1 | 1.090075 | true | [log](bi3-logs/red-09.log), [full record](bi3-logs/red-09.json) |
| green-07 | 41 | 0 | 29.532662 | true | [log](bi3-logs/green-07.log), [full record](bi3-logs/green-07.json) |
| green-full | 625 | 1 | 1363.150420 | true | [log](bi3-logs/green-full.log), [full record](bi3-logs/green-full.json) |

Exact child commands (the harness launch prepends `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/gate_runner.py LABEL` to the module arguments):

- `red-01`: `.venv/bin/python -m unittest tests.test_resource_inventory tests.test_resource_provision tests.test_resource_inventory_integration tests.test_trajectory_report_read tests.test_trajectory_reporting tests.test_bootstrap_samples tests.test_results_first_execution tests.test_trajectory_execution_recovery -v`; source digest `8cdad96c8948b53774b5302d84714a3e535418da0a59852f6b0c098ebc2162d0`.
- `red-02`: `.venv/bin/python -m unittest tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_owner_provision_and_report_paths_have_bounded_rss tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_stream_prebinding_and_nested_barrier_tamper tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_chain_metadata_barriers_and_prewrite_identity_are_bounded -v`; source digest `4027c5fe5a918a200bd04cc8ab988251fe3f879e376d3f734a89e3d999b3192c`.
- `red-03`: `.venv/bin/python -m unittest tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_owner_provision_and_report_paths_have_bounded_rss -v`; source digest `665db652bdad9d84bd496638d7163defbfddd9003ce4a6d740a0767fbeb7522e`.
- `green-01`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_stream_is_typed_without_alias_dependencies tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_stream_prebinding_and_nested_barrier_tamper tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_output_hardlinks_and_wrong_descriptor_owner_reject tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_chain_metadata_barriers_and_prewrite_identity_are_bounded tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_more_than_twenty_saved_batches_keep_physical_guards -v`; source digest `0da71acc1d707709e65bcab538a7609b28e895150adaec201ebf933510637093`.
- `red-04`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_invalid_typed_owner_does_not_install_stream_authority tests.test_trajectory_reporting.InventoryReportBoundaryTests -v`; source digest `da20b22ca60847154c53f3598c20a9128b8b2c64ba0b672165a8da14cec2bf1e`.
- `green-02`: `.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_reporting.InventoryReportBoundaryTests tests.test_resource_inventory_integration tests.test_results_first_execution -v`; source digest `59551635c255336d3eb6dad372d3828af08076a998b217fd71541ad61c491d40`.
- `red-05`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_field_and_deferred_wrapper_prebinding -v`; source digest `dc6465016fdf3f93062bd20f3e5452cfd6f8633759bc5875ebdb9dbb50857aff`.
- `green-03`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_field_and_deferred_wrapper_prebinding tests.test_results_first_execution.ResultsFirstExecutionTests.test_suite_completion_and_cold_reader_reject_missing_or_promoted_seal tests.test_trajectory_report_read.ReportReadScopeTests.test_inventory_chain_metadata_barriers_and_prewrite_identity_are_bounded tests.test_trajectory_execution_recovery.FieldReportClosureTests -v`; source digest `1080c16c0d4f06820b83ffeb73ea79c286f21abec864d1ccff29aa174da8164f`.
- `green-04`: `.venv/bin/python -m unittest tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_owner_provision_and_report_paths_have_bounded_rss -v`; source digest `4ed6462fc4917e7069f81dfd259eef846b8bc9fd8635c4db2b0b3d61ba972859`.
- `red-06`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_bound_inventory_child_keeps_local_owner_and_cannot_enter_raw_reads tests.test_trajectory_report_read.ReportReadScopeTests.test_bad_merged_inventory_fingerprint_does_not_install_authority -v`; source digest `f0b2311f4333aa410b999ccee75a529686717e5623618c9868e9994fb9255df4`.
- `red-07`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_bound_inventory_child_keeps_local_owner_and_cannot_enter_raw_reads -v`; source digest `440e4d037336ba83174c3dfe79bd07ad54918beb92abe85aeab38c7875982ea6`.
- `green-05`: `.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_reporting.InventoryReportBoundaryTests tests.test_bootstrap_samples -v`; source digest `63b190b97674cad2657c0f211ad66e154cd13574e78921c53101b315a04e9d21`.
- `red-08`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_changed_inventory_declaration_and_counterfeit_reader_reject -v`; source digest `8e45a0213b4178b51b42f516405c7e8ef0aa631dcbd751dec7779906cf9ac748`.
- `green-06`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_changed_inventory_declaration_and_counterfeit_reader_reject tests.test_trajectory_report_read.ReportReadScopeTests.test_bound_inventory_child_keeps_local_owner_and_cannot_enter_raw_reads tests.test_trajectory_reporting.InventoryReportBoundaryTests tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests -v`; source digest `4d20edfb264491b9bdc3b6c8cf7aa2af81e467de514cd8721f8d9d36abc7e7fe`.
- `green-covering`: `.venv/bin/python -m unittest tests.test_resource_inventory tests.test_resource_provision tests.test_resource_inventory_integration tests.test_trajectory_report_read tests.test_trajectory_reporting tests.test_bootstrap_samples tests.test_results_first_execution tests.test_trajectory_execution_recovery -v`; source digest `4d20edfb264491b9bdc3b6c8cf7aa2af81e467de514cd8721f8d9d36abc7e7fe`.
- `red-09`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_failed_provision_root_pin_rolls_back_only_new_typed_registration -v`; source digest `95f7205e5c3438f6613b685164de1674bd5a98a19c3edb1576b6a21df5304a1f`.
- `green-07`: `.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_reporting.InventoryReportBoundaryTests tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests -v`; source digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`.
- `green-full`: `.venv/bin/python -m unittest discover -v`; source digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`.

## Reviewed-candidate fresh-process RSS

All RSS quantities below are bytes from final full discovery; the 512 MiB absolute ceiling is 536,870,912 bytes and the 32 MiB growth ceiling is 33,554,432 bytes. Capacity checks are bounded scalar telemetry of actual guard calls, not retained call records.

| Path | 1,000 entries RSS | 20,000 entries RSS | Growth | Guard calls small / large |
|---|---:|---:|---:|---:|
| prepare | 85,065,728 | 100,532,224 | 15,466,496 | 4,668 / 90,168 |
| reprovision | 85,164,032 | 102,187,008 | 17,022,976 | 7,225 / 140,225 |
| cold | 84,230,144 | 98,287,616 | 14,057,472 | 2,532 / 50,032 |
| field | 86,835,200 | 103,284,736 | 16,449,536 | 20,586 / 400,586 |
| trajectory | 112,181,248 | 130,367,488 | 18,186,240 | 46,434 / 901,434 |
| report-cold | 108,658,688 | 128,827,392 | 20,168,704 | 25,323 / 500,323 |
| report-owned | 108,314,624 | 130,908,160 | 22,593,536 | 40,598 / 800,598 |

| Chain length | Fresh-process RSS bytes | Flat refs | Ordinary dependencies | Inventory roots | Provision roots |
|---:|---:|---:|---:|---:|---:|
| 1 | 105,070,592 | 3 | 3 | 1 | 1 |
| 35 | 107,053,056 | 3 | 3 | 1 | 1 |

The exact same RSS tests passed earlier in GREEN4 and pre-final-fix covering; their complete observations remain in the corresponding raw logs. Candidate-source values above verify this reviewed candidate; they do not resolve the open static findings. The earlier recording-Mock measurements remain preserved solely as failed instrumentation evidence.

## Self-review and remaining limits

Reviewed the complete six-module source diff and three-module test diff against the named task and R71: exact descriptor and config-bound provision ownership, streamed full-identity fingerprints, prebinding before generic reads, nested propagation, failed-registration rollback, prewrite output aliases, conservative proof nonreuse, and legacy/RF5/R1/R69 preservation. No new source dependency, scientific hash waiver, schema promotion, project/count/runtime cap, actual execution, or future RF7 kind was introduced. BI1 inventory implementation, scientific math/data, RNG/seed maps, precision/confidence/materiality, physical memory/storage admission formulas, append-only identities, and initial-provision binding are unchanged.

At candidate handoff, static review had identified 2 Important unresolved findings after the passing focused gates: FIELD predecessor backing prebinding and direct pin/raw predecessor interception. The exact findings are retained in bounded-inventory-task-3-review.md and bounded-inventory-task-3-open-findings-round1.md. This commit pins the reviewed candidate for FIX_BASE; BI3 is not complete. The controller must release the original-actor fix round before source/test edits. Full discovery also failed three assertions: two supplied-blueprint hash expectations and the unchanged RF5 audit tracemalloc limit (1,962,649 bytes versus 1,048,576). The blueprint and both failing test modules, plus bootstrap_samples.py, are byte-identical to true BASE; full-failure-baseline-identities.json records their exact hashes. The two blueprint expectations are therefore a preexisting mismatch. The RF5 result is retained for focused triage, not dismissed as a source-independent failure merely because its module is unchanged. All seven BI3 RSS modes passed. No source identity expectation or RF5 bound was weakened. The evidence is finite-size synthetic coverage with fixed root count; explicit independent root state can grow with admitted roots, and streaming can take time proportional to history/inventory size and repeat at barriers. The retained BI2 observation that a trajectory constructor acquisition may surface `InventoryResourceError` before the later `TrajectoryResourceStop` catch remains an existing RF7/final-triage item; this task does not relabel historical cold shortages or alter that ownership boundary. Controller scoped review and the existing RF7 integrated release/source freeze still precede actual results-first execution.

## Reviewed-candidate complete static source/test manifest

Manifest definition: all `src/rilo/**/*.py`, all `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`, statically enumerated without scientific discovery. This is the entire committed set, including unchanged files. The digest is SHA-256 of UTF-8 JSON with sorted keys and compact separators `(",", ":")`. The standalone artifact is [source-manifest.json](bi3-logs/source-manifest.json); [post-commit-proof.json](bi3-logs/post-commit-proof.json) independently hashes each committed blob.

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "5cb78378d3b2bd2a6e59bef9c93db50b970d3771c0e41862c0f3c485b4fd05d1",
  "src/rilo/artifacts.py": "00b37b5c45b5113c5b10aa32a55d0f444da7c6f97b510b0113032491ecebed10",
  "src/rilo/bootstrap_samples.py": "60f1dbd3fed7ae492bdf54cf45d5fbe8efe1f1d50a0faadf8e954cd17e57c698",
  "src/rilo/case_failures.py": "051e7d26a5b9f024bd801514f58e291199694d09fb72dd9b3c67f3f9aef0e69e",
  "src/rilo/circuits.py": "7a2d01b910112206058cf9788461858f7de4c8077e4d9ad970323df5501d7979",
  "src/rilo/configuration.py": "1ccd923948d83f21555d55b315275f8adc8f2306f6a0b0b32eb704b8a20688a4",
  "src/rilo/context.py": "89479850195820d5273b6b8b5513e6458bbf6bbad69fec49dfc307fedc0ecfd8",
  "src/rilo/environment.py": "ab6b98106fbdd4e9e34ff9ad4d6706d2aebbadd33495ae6d5a951d30e2c1cb53",
  "src/rilo/execution_policy.py": "0fc41532462b9bf1a61d43742f6fefc306c49183a215c9e401854a8b929727a3",
  "src/rilo/generators.py": "e82435c5f594e9352f40490c9138d9cb7c3dcd8c7bd58d6af15c0a9e86788738",
  "src/rilo/integrators.py": "bc8dc330917aa86e53fb80cb196411b3f717814d23e2e94e3ec97654a3d612de",
  "src/rilo/metrics.py": "96fb90c100e71d97827c9f65432ff6b2a0c3c92ee12837760d10dde02d2b3372",
  "src/rilo/profiling.py": "b493245aff386996ce8d0770f507e02431b33e6aa353ab1a0bec55daa67f9428",
  "src/rilo/protected.py": "b42071377c532ec1e84a6af2c4398cf3d93259f5b78a6c3404d275190bfc42fd",
  "src/rilo/provenance.py": "82a9f5c308e90ed02aabf4b0b20b0190e7fdee117875674b06f978a9a6095020",
  "src/rilo/report_figures.py": "249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735",
  "src/rilo/report_operations.py": "d2b385dbd1550b8484f9b8b2c379853d00f1c719a3ebeebcc683b284d456f192",
  "src/rilo/reporting.py": "eefa33daff1425a9c85d7614df2de7313f685c1acbf73b2afcfe37a17d20838c",
  "src/rilo/resource_inventory.py": "d994b56c9d2744a21c831c7bf059bef46d62eb61ac668b8de7da9c4b2f8eef69",
  "src/rilo/resource_provision.py": "47917a3c817201ef4020a4547f25cfcf8b74409b842b7e76727c21119af2fa54",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "c4c0ee3a00fc5543ccb5e4b926df553b0267eca275963ef66258ba3ce79bab0a",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "909de72a91936b6de560e51994db5de93173e1099e9d28318b2749b8c12d4983",
  "src/rilo/trajectory_execution_scope.py": "d889e48f0f7f6c3c0776dcc9f6598f0bbf217c9e4cc8893ce77e5ed3557dc0f7",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "d4c2b5edb3788beb30adb169324f07ae66d62066fbba79b157fadb5704f9c2bb",
  "src/rilo/trajectory_protocol.py": "5ae46ff46588e2bd1c434b654a5a50a466b60852e7712fc12d5b330e46ff95f7",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "76d40d94148e78e130cccd4847473c5791e6dd2c4cb4d09b10ea0401e04a72a3",
  "src/rilo/trajectory_report_read.py": "c5c04c12e23888a102c046a109daad7f685d7e374b1ea7b2912ed6a77c381750",
  "src/rilo/trajectory_reporting.py": "6607884f0aa0f45ade90211240fd57e72a9e1eb36536fadc5de84074917ef168",
  "src/rilo/trajectory_state.py": "75d497064eab4e707d06e49916446e18fc9ee6e3624753f9bca12e485e005c34",
  "src/rilo/trajectory_steps.py": "217b26fe5708f3f032a298e92d84c9b28d1e26ad64b859fac179b8526020d034",
  "src/rilo/trajectory_tasks.py": "31cbd63558642a3ee54db6b003bbf6de2e68e9756f5d42c31b1abff9112386ca",
  "src/rilo/trajectory_tuning.py": "0b62b002059b4bf103f531b9a376c62630e4e25408ea2283d491f786b313713d",
  "src/rilo/trajectory_unfinished.py": "456ff7de6a3450f4cd1a2962a5ca9af12931d050b0f9839f32f773ad404af104",
  "src/rilo/tuning.py": "97989159975a10eb63483bceb0479ffc3150b8bb21fc1f723de5deae9ba08f89",
  "src/rilo/validation.py": "32afb2d34a42e08b09321fcf02bc3facde634e751ca8555f2cc43d4f189e9305",
  "tests/__init__.py": "7f88a9c9df94e9801b7cfd3601596bcafaefdd6265d9386038bf6d918e5877eb",
  "tests/test_algebra.py": "441b63099c7defd0682399a5d961b4f0c79aadb44d294d0a828741ad065404fd",
  "tests/test_analysis.py": "5f38bae87ed0f6bd453526d38cd6509d37c47b86c668104c815b7da6ae527f6e",
  "tests/test_artifacts.py": "400688f14cfddf224a9dfaf94253838f08508cd3ed867ef6c0ae1ecc03631537",
  "tests/test_bootstrap_samples.py": "d7711346e546b9f1a9049da62bfcb11574cee1d6b4438e37da1b817b0902056f",
  "tests/test_circuits.py": "f200792e92cb5bb46e79f067fcb4d294d406ae664bcade30a738353d730f584c",
  "tests/test_cli.py": "cd23d26a13a06a40860fb6e0bd56a7c175058b8ccf5488392c549fb1675b5529",
  "tests/test_confirmation.py": "120737a687d8d59d6cd5a1528eeee7ca2ca23c53e47a62f58753444ac42ea2c3",
  "tests/test_controls.py": "964511d47c4523d6954844b7ee09e09578d6c2963cb21f9efc219de9cb5509ca",
  "tests/test_environment.py": "8f0365640d8a079725e87749a4ca2c632b7ede80fa5afb89cb56bdaec56b7513",
  "tests/test_execution_policy.py": "5e156fb7bce71ae89dcc8be3504f5faadaf81d96e3fac4c63b260d09320a9c0b",
  "tests/test_freeze.py": "722f5ab1bb52e15b2dc3ec4435e0b85a2d11df311779db3eab8b1c894fdc427a",
  "tests/test_generators.py": "c6c1780ea12c5f3122a6292b08d9e397b02a1e4595463295e281790c62182ba3",
  "tests/test_gradients.py": "62ae1c33e59b71aa2aa4e66eb841dd0bb3c96f60704797c3304dfcc0e9f1163b",
  "tests/test_integrators.py": "a456ed05fd830b40f63f6592b038952efaae306052dd46a343bd76d0645e6719",
  "tests/test_metrics.py": "cee972676e54efd730c8a2bb7d0e52ad0f2737beaaf037cce4a8544001f0ba10",
  "tests/test_reporting.py": "a903ebd6368fc3a28c0560a01c1348e7b20e89f2c26cb57a10d0faf9b2ee6d9e",
  "tests/test_resource_inventory.py": "f655d846dd6482d9b23b365d2f7a1d8124734bd427282b1bdee7f529699c1786",
  "tests/test_resource_inventory_integration.py": "d8a341cd600808b895708210b9d052f1a1b0c0fcac0ec5dfe5c5229e811d4a8f",
  "tests/test_resource_provision.py": "52070d7a9b668da1ec01d3322456c444124f70414998a4fb3d8e675e7108dc9f",
  "tests/test_results_first_execution.py": "541db3e82770b36e07442f5a5b49b072cef77e01820719f116b34a70a9ae9e23",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "4d12d9a66b71ea848ebf43cc6485b8ca732af6b41a927372d495528fafe63422",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "7106d8aee329ae83351606a9c963bfb131474092e4ecc3b69f9f54e068c19327",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "7fb1db9b04462335976c572a3ac4674959277782cb41d73b05cd85b061106baa",
  "tests/test_trajectory_report_read.py": "e6817666dabd9de0ce9151a3a2475202bb31793968f455f6170e596e2bea7ebd",
  "tests/test_trajectory_reporting.py": "6d9fc1ea183a240fd7bfbb5818156350aa46dc1a87380f4dcd85c3e5630b26f5",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```

## FIX ROUND1 — completed implementation

Released by controller against exact FIX_BASE `495d225e3df138b37c5cc65f1348ca9efa662a01`, complete source digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`. The controller verified both source/full patches against the reviewed frozen candidate. Scope is the two Important findings in `bounded-inventory-task-3-open-findings-round1.md`, plus Ruling76's test-only current/archive source expectations and evidence-led RF5 memory measurement correction. Original full625/exit1 and all intermediate failures remain preserved. No actual project execution or downstream release is authorized.

RF5 diagnosis was performed on unchanged FIX_BASE before a harness edit. `rf5_diagnose.py prefix` loads the full discovery suite and runs only its first47tests through the failing memory test: it reproduced a1,953,981-byte traced peak in19.028933s,exit1,complete90-file stability true. Entry tracing was false with current/peak `(0,0)` and no `PYTHONTRACEMALLOC`; the stale-tracing/old-peak hypothesis is therefore false. A loaded-suite single-target run passed with38,508-byte peak in4.849895s, showing that module loading alone does not reproduce the failure. The failing prefix snapshot attributes1,922,416 bytes in one allocation to stdlib `pathlib.py:404`, which calls `sys.intern` on path components.

A second frozen47-test diagnostic wrapped only `sys.intern` to record unusually large changes: interning the20-character string `chunk-0000000089.f64` increased traced current bytes from25,891 to1,948,371; measured audit peak was1,958,492. This directly locates the order-sensitive allocation in interpreter interning overhead, consistent with an intern-table resize, rather than a retained audit batch graph. Diagnostic snapshot/entry-state/allocation events, exact commands/environments, full before/after manifests and raw failing outputs are preserved in `bi3-logs/fix1-rf5-{prefix,loaded,prefix-intern}.{json,log}`. No production bootstrap/math implementation was changed.

Under Ruling76 and explicit controller confirmation, the test now invokes the identical128-batch measurement helper in a fresh child. The original1MiBworking-memory and5MiBRSS-growth assertions, warm audit,512draws, and retained-object check are unchanged. The fixed loaded47-test prefix passed in21.332334s with complete source/test stability (`fix1-rf5-prefix-fixed`). This controls unrelated prior-process intern-table state rather than dropping or increasing a bound. The full bootstrap module and affected-source gate remain required; the final RF7 full release gate remains mandatory. This targeted validation does not relabel the old failing full log GREEN.

The genuine FIELD regression prepares and reprovisions two real FIELD receipts with distinct backing paths, adds a validated FIELD run configuration and a real empty SuiteStore namespace to the retained report fixture, and demonstrates a passing baseline without any fabricated completed resource owner. Frozen `fix1-red-01` ran4tests/exit1 in1.794650s: intended cold/owned predecessor whole-read traps, late invalid-output owner pollution, three raw/pin/input routes, and the two existing environment hash assertions. The I2 raw-boundary repair and R76 test updates passed `fix1-green-01`10/10 in6.013237s; RF5 child traced peak41,915 bytes, RSS growth180,224 bytes. An expanded `fix1-red-02` also proves that a predecessor backing falsely declared as an input run role must be intercepted before metadata reads;1test with6expected subtest failures,exit1,1.922613s,stable. At that intermediate checkpoint, I1 source integration and affected coverage remained in progress; the final results follow.

## FIX ROUND1 final verification and committed identity

Fix commit **`db186a190c7782618c0e64320c8ba952af27ff06`** (`fix: guard ancestor inventory reads and isolate memory checks`), parent/FIX_BASE `495d225e3df138b37c5cc65f1348ca9efa662a01`. Exactly eight authorized source/test paths are committed; controller decisions/design/plan edits remain unstaged. The complete current **90-file** source/test digest is **`253fe3955a9a7d64564a5900fd9f860272b469f9eea33e42730e31a9fd988ba4`**. Every committed blob equals the worktree and both final frozen gates. The index is empty. [Post-commit proof](bi3-logs/fix1-post-commit-proof.json), [static preservation proof](bi3-logs/fix1-static-preservation.json), and [complete current manifest](bi3-logs/fix1-source-manifest.json) are retained. `git diff --check` passed.

**I1:** Ruling77 permits the existing hash-bound protection-only walker at the FIELD pre-read boundary. It streams full child validation while retaining only explicit provision roots and their original complete identity fingerprints; `config=None` grants no closure, admission or cache authority. A bounded membership lookup rejects ancestor backings used as declared input/config metadata before ordinary reads. The actual validated FIELD config must then pass strict provision semantics and match the original fingerprint before temporary ownership is admitted. The active/caller scope receives roots only after the complete FIELD report, including outputs, succeeds. Transactional root adoption preserves prior registrations and rolls back new typed pins/maps on failure. Ordinary legacy metadata follows its existing reads without a new W/16 size ceiling. No per-ancestor identity or byte graph is retained.

The genuine FIELD tests pass in both cold and owned routes with two independently prepared provision receipts and distinct backing files. They cover a valid baseline; predecessor backing before its root; a forged run-role pointing to that backing with the valid config elsewhere; a later invalid output preserving preexisting descriptor authority; and byte-identical replacement of a historical measurement between protection and strict binding. The latter requires rejection against the original fingerprint, preventing identity refresh. Every backing path is exercised under the unsized-read trap.

**I2:** The common `_raw` boundary now checks ancestor membership before opening a stream for generic reads. Its path-only lookup is rejection-only; typed admission still supplies and checks the exact hash. No growing ancestor map is installed. The real distinct-backing chain rejects `_raw`, `pin`, `read_input`, and `bytes` reentry before an unsized read and leaves the backing out of ordinary dependency/path maps; unrelated ordinary input pinning still works.

**Ruling76:** Discovery expectations now pin the authorized live blueprint (`96b0d50dce722439f3c35181e66566bc2f01cb3a0383540a5ed23164e0f5f103`), while the archived original blueprint (`3c2e3141fae888a8255f62331b7a8c08c7800afb2b403b6e6e54471d519d86c1`) and original notebook (`a50d87b15fcaa3a9d4bf7bb49cc18844750fe1f697c461ff5eea3e9510cc8758`) remain separately asserted. Production discovery/provenance is unchanged. RF5 measured-helper AST is exactly identical to the original FIX_BASE test body:128batches/512draws,1MiBworking bound and5MiBRSS-growth bound remain unchanged. Only the parent test launches that measurement in a fresh interpreter; no production bootstrap/oracle code, threshold, or scientific arithmetic changed. The direct sys.intern allocation evidence supports process-history-dependent runtime intern-table resizing; it does not establish arbitrary-process total-memory bounds. Fresh-child results have an explicit controlled runtime baseline.

The first I1 focused GREEN attempt (`fix1-green-02`) passed both new regressions but exited1 with15 existing FIELD hash-tamper subtest errors: pre-read recognition raised `ValueError` instead of the historical `IntegrityError`. The source correction restores that integrity classification and preserves `InventoryResourceError` unchanged. The test expectations were not weakened. Focused `fix1-green-03` then passed5tests, and final affected coverage passed111tests. All intermediate logs remain intact.

**Final affected gate:111/111, exit0, 173.077386s, stable. Final loaded discovery-prefix reproduction:47/47, exit0, 20.641756s, stable.** Both use the complete current digest above. The affected command includes full trajectory report-read, full trajectory reporting, full FIELD reporting, historical admission/FIELD closure, environment, full bootstrap tests, and the26-saved-batch owner/sample integration. The final47-test prefix was repeated after the later shared-reader edits to bind the original full-only failure reproduction to this exact final source.

All gates/diagnostics use the locked interpreter and `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. Source/tests stayed frozen through every subprocess exit. The table records actual child/test exits, including failures, not the gate harness exit.

| Fix gate/diagnostic | Tests | Exit | Elapsed seconds | Complete source/test stable | Evidence |
|---|---:|---:|---:|---|---|
| fix1-rf5-prefix | 47 | 1 | 19.028933 | true | [log](bi3-logs/fix1-rf5-prefix.log), [record](bi3-logs/fix1-rf5-prefix.json) |
| fix1-rf5-loaded | 1 | 0 | 4.849895 | true | [log](bi3-logs/fix1-rf5-loaded.log), [record](bi3-logs/fix1-rf5-loaded.json) |
| fix1-rf5-prefix-intern | 47 | 1 | 18.128626 | true | [log](bi3-logs/fix1-rf5-prefix-intern.log), [record](bi3-logs/fix1-rf5-prefix-intern.json) |
| fix1-red-01 | 4 | 1 | 1.794650 | true | [log](bi3-logs/fix1-red-01.log), [record](bi3-logs/fix1-red-01.json) |
| fix1-green-01 | 10 | 0 | 6.013237 | true | [log](bi3-logs/fix1-green-01.log), [record](bi3-logs/fix1-green-01.json) |
| fix1-rf5-prefix-fixed | 47 | 0 | 21.332334 | true | [log](bi3-logs/fix1-rf5-prefix-fixed.log), [record](bi3-logs/fix1-rf5-prefix-fixed.json) |
| fix1-red-02 | 1 | 1 | 1.922613 | true | [log](bi3-logs/fix1-red-02.log), [record](bi3-logs/fix1-red-02.json) |
| fix1-red-03 | 1 | 1 | 2.592428 | true | [log](bi3-logs/fix1-red-03.log), [record](bi3-logs/fix1-red-03.json) |
| fix1-green-02 | 43 | 1 | 34.045172 | true | [log](bi3-logs/fix1-green-02.log), [record](bi3-logs/fix1-green-02.json) |
| fix1-green-03 | 5 | 0 | 4.690220 | true | [log](bi3-logs/fix1-green-03.log), [record](bi3-logs/fix1-green-03.json) |
| fix1-covering | 111 | 0 | 173.077386 | true | [log](bi3-logs/fix1-covering.log), [record](bi3-logs/fix1-covering.json) |
| fix1-rf5-prefix-final | 47 | 0 | 20.641756 | true | [log](bi3-logs/fix1-rf5-prefix-final.log), [record](bi3-logs/fix1-rf5-prefix-final.json) |

Exact commands and complete source digests:

- `fix1-rf5-prefix`: `/Users/artemlegotin/Documents/git_alter/refinement-invariance/.venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/rf5_diagnose.py prefix`; digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`.
- `fix1-rf5-loaded`: `/Users/artemlegotin/Documents/git_alter/refinement-invariance/.venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/rf5_diagnose.py loaded`; digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`.
- `fix1-rf5-prefix-intern`: `/Users/artemlegotin/Documents/git_alter/refinement-invariance/.venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/rf5_diagnose.py prefix-intern`; digest `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`.
- `fix1-red-01`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority tests.test_trajectory_report_read.ReportReadScopeTests.test_previous_inventory_backing_cannot_enter_raw_pin_or_input tests.test_environment.EnvironmentTests.test_discovery_schema tests.test_environment.EnvironmentTests.test_supplied_sources_are_unchanged -v`; digest `059bbbf565cf0bf94b21c8aa50c4957b0514c2e20949be3f62f20e6c054723ef`.
- `fix1-green-01`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_previous_inventory_backing_cannot_enter_raw_pin_or_input tests.test_environment tests.test_bootstrap_samples.BootstrapSamplesTests.test_audit_memory_growth_is_bounded_across_many_batches -v`; digest `3cb3979a9872475b6ff4595e56e9641fdbfc66d7f416dafcc6095d7a573f4b4c`.
- `fix1-rf5-prefix-fixed`: `/Users/artemlegotin/Documents/git_alter/refinement-invariance/.venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/rf5_diagnose.py prefix-fixed`; digest `e6d603074f422786a80bd025f50b9e7508b3bfeab26e9beea1db12824bfe14bf`.
- `fix1-red-02`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority -v`; digest `aef28dfed762af09333c84bcd9a2ed372a5b88c152a80ddde53253775e876c98`.
- `fix1-red-03`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority -v`; digest `6b288fd3dfd61fa00d3fa9ab84ceca26d547672d785ca3fd8b2cc08582981d82`.
- `fix1-green-02`: `.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_reporting.InventoryReportBoundaryTests tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests -v`; digest `dd41c4b52d14f83d7bffe06dfd36df022bce9a5918c396dc6445970b64f8505f`.
- `fix1-green-03`: `.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority tests.test_trajectory_report_read.ReportReadScopeTests.test_previous_inventory_backing_cannot_enter_raw_pin_or_input tests.test_trajectory_report_read.ReportReadScopeTests.test_failed_provision_root_pin_rolls_back_only_new_typed_registration tests.test_trajectory_report_read.ReportReadScopeTests.test_bad_merged_inventory_fingerprint_does_not_install_authority tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests.test_field_manifest_hashes_every_declared_member_and_output -v`; digest `253fe3955a9a7d64564a5900fd9f860272b469f9eea33e42730e31a9fd988ba4`.
- `fix1-covering`: `.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_reporting tests.test_reporting tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_environment tests.test_bootstrap_samples tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_more_than_twenty_saved_batches_keep_physical_guards -v`; digest `253fe3955a9a7d64564a5900fd9f860272b469f9eea33e42730e31a9fd988ba4`.
- `fix1-rf5-prefix-final`: `/Users/artemlegotin/Documents/git_alter/refinement-invariance/.venv/bin/python .superpowers/sdd/2026-11-01-paired-training/bi3-logs/rf5_diagnose.py prefix-final`; digest `253fe3955a9a7d64564a5900fd9f860272b469f9eea33e42730e31a9fd988ba4`.

Final-source RF5/chain observations (bytes; raw output retained):

```text
fix1-covering: BI3_CHAIN_RSS 1 {"peak": 105218048, "references": 3, "dependencies": 3, "inventories": 1, "provisions": 1}
fix1-covering: BI3_CHAIN_RSS 35 {"peak": 107659264, "references": 3, "dependencies": 3, "inventories": 1, "provisions": 1}
fix1-covering: RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 39983, 'baseline_peak_rss_bytes': 108347392, 'peak_rss_bytes': 108511232, 'rss_growth_bytes': 163840}
fix1-rf5-prefix-final: RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 37408, 'baseline_peak_rss_bytes': 107642880, 'peak_rss_bytes': 107806720, 'rss_growth_bytes': 163840}
```

Self-review checked the full eight-path fix diff, root-only bounded state, unchanged ordinary metadata contracts, exact original-fingerprint matching, failed-registration rollback, cold shortage classification, ancestor raw interception, and the two test-only R76 corrections. Static preservation additionally verifies bootstrap_samples.py, trajectory_oracle.py, environment.py, resource_inventory.py, trajectory_protocol.py and trajectory_evidence.py unchanged from FIX_BASE. Strict initial trajectory provision binding, old flat/v1 behavior, RF5 independent chunk checks, source identities, and scientific math/data remain intact. No RF7 kind/hook or actual execution is introduced.

No known unresolved fix-round implementation concern remains; fresh controller scoped review is pending. The old625-test full run remains **failed with3assertions**, not relabeled GREEN. The two source expectations and the reproduced RF5 process-history failure are addressed and verified by the111-test affected gate and47-test prefix under the controller-approved validation plan. The seven-mode RSS gate and full suite were not rerun in fix1; prior candidate measurements retain their exact source identity and finite-size limits. The mandatory final RF7 full release gate and parent acceptance still precede actual results-first execution.

## Complete current FIX ROUND1 source/test manifest

All `src/rilo/**/*.py`, all `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`, statically enumerated without scientific discovery. SHA-256 digest of sorted compact JSON: `253fe3955a9a7d64564a5900fd9f860272b469f9eea33e42730e31a9fd988ba4`. All90 committed blobs were independently hashed after commit; this is the complete set, not merely changed paths.

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "5cb78378d3b2bd2a6e59bef9c93db50b970d3771c0e41862c0f3c485b4fd05d1",
  "src/rilo/artifacts.py": "00b37b5c45b5113c5b10aa32a55d0f444da7c6f97b510b0113032491ecebed10",
  "src/rilo/bootstrap_samples.py": "60f1dbd3fed7ae492bdf54cf45d5fbe8efe1f1d50a0faadf8e954cd17e57c698",
  "src/rilo/case_failures.py": "051e7d26a5b9f024bd801514f58e291199694d09fb72dd9b3c67f3f9aef0e69e",
  "src/rilo/circuits.py": "7a2d01b910112206058cf9788461858f7de4c8077e4d9ad970323df5501d7979",
  "src/rilo/configuration.py": "1ccd923948d83f21555d55b315275f8adc8f2306f6a0b0b32eb704b8a20688a4",
  "src/rilo/context.py": "89479850195820d5273b6b8b5513e6458bbf6bbad69fec49dfc307fedc0ecfd8",
  "src/rilo/environment.py": "ab6b98106fbdd4e9e34ff9ad4d6706d2aebbadd33495ae6d5a951d30e2c1cb53",
  "src/rilo/execution_policy.py": "0fc41532462b9bf1a61d43742f6fefc306c49183a215c9e401854a8b929727a3",
  "src/rilo/generators.py": "e82435c5f594e9352f40490c9138d9cb7c3dcd8c7bd58d6af15c0a9e86788738",
  "src/rilo/integrators.py": "bc8dc330917aa86e53fb80cb196411b3f717814d23e2e94e3ec97654a3d612de",
  "src/rilo/metrics.py": "96fb90c100e71d97827c9f65432ff6b2a0c3c92ee12837760d10dde02d2b3372",
  "src/rilo/profiling.py": "b493245aff386996ce8d0770f507e02431b33e6aa353ab1a0bec55daa67f9428",
  "src/rilo/protected.py": "b42071377c532ec1e84a6af2c4398cf3d93259f5b78a6c3404d275190bfc42fd",
  "src/rilo/provenance.py": "82a9f5c308e90ed02aabf4b0b20b0190e7fdee117875674b06f978a9a6095020",
  "src/rilo/report_figures.py": "249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735",
  "src/rilo/report_operations.py": "d2b385dbd1550b8484f9b8b2c379853d00f1c719a3ebeebcc683b284d456f192",
  "src/rilo/reporting.py": "27a533d87897cf8e1c4000c81267f8106e5ecb64e610cdb4e3c20896628095a4",
  "src/rilo/resource_inventory.py": "d994b56c9d2744a21c831c7bf059bef46d62eb61ac668b8de7da9c4b2f8eef69",
  "src/rilo/resource_provision.py": "481f9ff8a14169f81aa1a919918013e210947f7f3720dd8ea9309f903e61232c",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "c4c0ee3a00fc5543ccb5e4b926df553b0267eca275963ef66258ba3ce79bab0a",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "909de72a91936b6de560e51994db5de93173e1099e9d28318b2749b8c12d4983",
  "src/rilo/trajectory_execution_scope.py": "d889e48f0f7f6c3c0776dcc9f6598f0bbf217c9e4cc8893ce77e5ed3557dc0f7",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "d4c2b5edb3788beb30adb169324f07ae66d62066fbba79b157fadb5704f9c2bb",
  "src/rilo/trajectory_protocol.py": "5ae46ff46588e2bd1c434b654a5a50a466b60852e7712fc12d5b330e46ff95f7",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "7aeb9332e6cad60ad7bfb4a10ce3fb5e41dc78b5b23bda7a5a032cff08268045",
  "src/rilo/trajectory_report_read.py": "e0c5387766652411c8d3127a2b04b1d22271927872be1de4f6b83718a3b2ea48",
  "src/rilo/trajectory_reporting.py": "6607884f0aa0f45ade90211240fd57e72a9e1eb36536fadc5de84074917ef168",
  "src/rilo/trajectory_state.py": "75d497064eab4e707d06e49916446e18fc9ee6e3624753f9bca12e485e005c34",
  "src/rilo/trajectory_steps.py": "217b26fe5708f3f032a298e92d84c9b28d1e26ad64b859fac179b8526020d034",
  "src/rilo/trajectory_tasks.py": "31cbd63558642a3ee54db6b003bbf6de2e68e9756f5d42c31b1abff9112386ca",
  "src/rilo/trajectory_tuning.py": "0b62b002059b4bf103f531b9a376c62630e4e25408ea2283d491f786b313713d",
  "src/rilo/trajectory_unfinished.py": "456ff7de6a3450f4cd1a2962a5ca9af12931d050b0f9839f32f773ad404af104",
  "src/rilo/tuning.py": "97989159975a10eb63483bceb0479ffc3150b8bb21fc1f723de5deae9ba08f89",
  "src/rilo/validation.py": "32afb2d34a42e08b09321fcf02bc3facde634e751ca8555f2cc43d4f189e9305",
  "tests/__init__.py": "7f88a9c9df94e9801b7cfd3601596bcafaefdd6265d9386038bf6d918e5877eb",
  "tests/test_algebra.py": "441b63099c7defd0682399a5d961b4f0c79aadb44d294d0a828741ad065404fd",
  "tests/test_analysis.py": "5f38bae87ed0f6bd453526d38cd6509d37c47b86c668104c815b7da6ae527f6e",
  "tests/test_artifacts.py": "400688f14cfddf224a9dfaf94253838f08508cd3ed867ef6c0ae1ecc03631537",
  "tests/test_bootstrap_samples.py": "ce0d88a99e0129817a4fedff03c5f3541097ba7f7dfce5173db15992f520d6eb",
  "tests/test_circuits.py": "f200792e92cb5bb46e79f067fcb4d294d406ae664bcade30a738353d730f584c",
  "tests/test_cli.py": "cd23d26a13a06a40860fb6e0bd56a7c175058b8ccf5488392c549fb1675b5529",
  "tests/test_confirmation.py": "120737a687d8d59d6cd5a1528eeee7ca2ca23c53e47a62f58753444ac42ea2c3",
  "tests/test_controls.py": "964511d47c4523d6954844b7ee09e09578d6c2963cb21f9efc219de9cb5509ca",
  "tests/test_environment.py": "f24279248b01bd451ac8b576b5157df102e1feb830bf9ee99b8391e9215235f1",
  "tests/test_execution_policy.py": "5e156fb7bce71ae89dcc8be3504f5faadaf81d96e3fac4c63b260d09320a9c0b",
  "tests/test_freeze.py": "722f5ab1bb52e15b2dc3ec4435e0b85a2d11df311779db3eab8b1c894fdc427a",
  "tests/test_generators.py": "c6c1780ea12c5f3122a6292b08d9e397b02a1e4595463295e281790c62182ba3",
  "tests/test_gradients.py": "62ae1c33e59b71aa2aa4e66eb841dd0bb3c96f60704797c3304dfcc0e9f1163b",
  "tests/test_integrators.py": "a456ed05fd830b40f63f6592b038952efaae306052dd46a343bd76d0645e6719",
  "tests/test_metrics.py": "cee972676e54efd730c8a2bb7d0e52ad0f2737beaaf037cce4a8544001f0ba10",
  "tests/test_reporting.py": "a903ebd6368fc3a28c0560a01c1348e7b20e89f2c26cb57a10d0faf9b2ee6d9e",
  "tests/test_resource_inventory.py": "f655d846dd6482d9b23b365d2f7a1d8124734bd427282b1bdee7f529699c1786",
  "tests/test_resource_inventory_integration.py": "e2fd5fc4ca19ba99598f9e46954d08fbf8ff4808ad3d8918676eef9fa9e26658",
  "tests/test_resource_provision.py": "52070d7a9b668da1ec01d3322456c444124f70414998a4fb3d8e675e7108dc9f",
  "tests/test_results_first_execution.py": "541db3e82770b36e07442f5a5b49b072cef77e01820719f116b34a70a9ae9e23",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "4d12d9a66b71ea848ebf43cc6485b8ca732af6b41a927372d495528fafe63422",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "7106d8aee329ae83351606a9c963bfb131474092e4ecc3b69f9f54e068c19327",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "7fb1db9b04462335976c572a3ac4674959277782cb41d73b05cd85b061106baa",
  "tests/test_trajectory_report_read.py": "b06fd5a04e1ca6f25cadd67fdc61097f568cbd51fc43ac00fe76e7068bc67947",
  "tests/test_trajectory_reporting.py": "6d9fc1ea183a240fd7bfbb5818156350aa46dc1a87380f4dcd85c3e5630b26f5",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```


## FULL FIX ROUND2 — post-return FIELD and nested adoption rollback

FIX_BASE `db186a190c7782618c0e64320c8ba952af27ff06`; fix commit `1678c4b3e4fad28ec7a7e6f972f599490eb5d49b`. True original BI3 BASE remains `1e4d066949d4fafb6a410e733b665bf17d30ac88`. This round addresses the remaining original I1 finding in `bounded-inventory-task-3-open-findings-round2.md` and the same contextual-adoption failure in nested FIELD views. It does not reopen addressed I2 or change the RF5 measured helper.

The retained FIELD reader now returns its validated immutable resource view without installing roots in the caller. Direct FIELD adoption and nested unfinished-view merging share `_adopt_view`: exact resource replay, contextual conflict checks, pending-context adoption, reference retention, bootstrap obligations, and roots are one rollback unit. Existing resource-registration rollback protects scope roots/pins; the enclosing view operation restores only touched closure entries and preserves prior registrations. Snapshot state scales with explicit view members, never provision ancestors. A rejected direct FIELD manifest is removed from the closure's newly retained references so retry cannot skip validation through the prior `seen` shortcut. R77 pre-read protection/fingerprint matching and I2 direct raw-read guards remain unchanged.

Tests use the genuine FIELD fixture with two provision receipts and distinct inventory backings. Eight direct cases span cold/owned readers, with/without a prior valid inventory registration, and post-return context conflict/physical output mutation. Two nested cases adopt a real validated FIELD view and fail at context conflict or late output hash retention. They compare prior references, contexts, pending entries, namespace roots, closure resource maps, and scope resource maps; restore the deliberately damaged fixture/context, then successfully retry in the same caller and run result/barrier checks. The preexisting R77 prebinding/fingerprint test is preserved using the extracted common fixture.

### Frozen gates

All commands ran through `bi3-logs/gate_runner.py` with `.venv/bin/python -m unittest ... -v`, `PYTHONDONTWRITEBYTECODE=1`, and `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=VECLIB_MAXIMUM_THREADS=NUMEXPR_NUM_THREADS=1`. ALL 90 source/test files were frozen through every command exit; each raw JSON contains complete before/after manifests and `stable: true`. Exact command/output pairs follow.

- `fix2-red-01`: 2 tests, exit 1, 7.999575s harness elapsed; Expected RED: 8 failing subcases in the new direct test; existing prebinding test passes. Source digest `5c2b62e37d755ce4ea3217fd921254856aac535be052cf3f3e05b48060723f2f`. Raw `fix2-red-01.log` / `fix2-red-01.json`.

```sh
.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_context_and_late_retain_failure_roll_back_adoption tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority -v
```

- `fix2-red-02`: 1 tests, exit 1, 1.715097s harness elapsed; Expected RED: both nested conflict/hash subcases fail on leaked resource registrations. Source digest `4f1c11e999263c152be0bc7c6dede7a4615da823af52b53ea818857414f13716`. Raw `fix2-red-02.log` / `fix2-red-02.json`.

```sh
.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_nested_field_view_failure_rolls_back_context_and_resource_adoption -v
```

- `fix2-green-01`: 3 tests, exit 0, 16.005176s harness elapsed; PASS: all focused direct/nested rollback and prebinding tests. Source digest `a3a87639059c5330d81d530d435b7293eced67eaa0bb5194031f819b11345beb`. Raw `fix2-green-01.log` / `fix2-green-01.json`.

```sh
.venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_context_and_late_retain_failure_roll_back_adoption tests.test_trajectory_report_read.ReportReadScopeTests.test_nested_field_view_failure_rolls_back_context_and_resource_adoption tests.test_trajectory_report_read.ReportReadScopeTests.test_field_chain_prebinding_intercepts_previous_backing_without_failed_owner_authority -v
```

- `fix2-covering`: 105 tests, exit 0, 185.609385s harness elapsed; PASS: full report_read, reporting, trajectory_reporting, historical admission class, full bootstrap, and 26-batch physical-guard integration. Source digest `a3a87639059c5330d81d530d435b7293eced67eaa0bb5194031f819b11345beb`. Raw `fix2-covering.log` / `fix2-covering.json`.

```sh
.venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_reporting tests.test_trajectory_reporting tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_bootstrap_samples tests.test_resource_inventory_integration.ResourceInventoryIntegrationTests.test_more_than_twenty_saved_batches_keep_physical_guards -v
```

### Current source identity and limits

Complete current/committed static 90-file digest: `a3a87639059c5330d81d530d435b7293eced67eaa0bb5194031f819b11345beb` (SHA-256 of sorted compact JSON path→SHA-256 map). `fix2-post-commit-proof.json` confirms all committed bytes equal current bytes and both final GREEN manifests; only the three scoped source/test paths changed from FIX_BASE. All other 87 source/test files, including the entire RF5 test file and production bootstrap implementation, are byte-identical to FIX_BASE. The index is empty; controller docs/evidence remain unstaged. `git diff --check` passed before commit. Gate index: `fix2-gate-index.json`; complete standalone map: `fix2-source-manifest.json`.

The unchanged RF5 child measured 128 batches and 512 total draws with its 1,048,576-byte working bound and 5,242,880-byte RSS-growth bound: tracemalloc peak 38,754 bytes; baseline/peak RSS 107,429,888/107,626,496 bytes; growth 196,608 bytes. These are fresh-child measurements within the affected gate, not a new full-suite-memory claim.

No seven-mode RSS, loaded47 prefix, or full discovery rerun was requested for this narrow rollback fix; the affected gate includes existing resource-chain bounded-metadata/RSS and bootstrap memory/physical-guard checks. Existing full discovery625/3fail evidence and FIX1 diagnosis remain intact above. The mandatory final RF7 full release gate and fresh controller scoped fix review remain pending; this implementation report does not authorize actual operations or source release. No unresolved implementation concern was observed in these focused/affected gates.

Complete current static manifest:

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "5cb78378d3b2bd2a6e59bef9c93db50b970d3771c0e41862c0f3c485b4fd05d1",
  "src/rilo/artifacts.py": "00b37b5c45b5113c5b10aa32a55d0f444da7c6f97b510b0113032491ecebed10",
  "src/rilo/bootstrap_samples.py": "60f1dbd3fed7ae492bdf54cf45d5fbe8efe1f1d50a0faadf8e954cd17e57c698",
  "src/rilo/case_failures.py": "051e7d26a5b9f024bd801514f58e291199694d09fb72dd9b3c67f3f9aef0e69e",
  "src/rilo/circuits.py": "7a2d01b910112206058cf9788461858f7de4c8077e4d9ad970323df5501d7979",
  "src/rilo/configuration.py": "1ccd923948d83f21555d55b315275f8adc8f2306f6a0b0b32eb704b8a20688a4",
  "src/rilo/context.py": "89479850195820d5273b6b8b5513e6458bbf6bbad69fec49dfc307fedc0ecfd8",
  "src/rilo/environment.py": "ab6b98106fbdd4e9e34ff9ad4d6706d2aebbadd33495ae6d5a951d30e2c1cb53",
  "src/rilo/execution_policy.py": "0fc41532462b9bf1a61d43742f6fefc306c49183a215c9e401854a8b929727a3",
  "src/rilo/generators.py": "e82435c5f594e9352f40490c9138d9cb7c3dcd8c7bd58d6af15c0a9e86788738",
  "src/rilo/integrators.py": "bc8dc330917aa86e53fb80cb196411b3f717814d23e2e94e3ec97654a3d612de",
  "src/rilo/metrics.py": "96fb90c100e71d97827c9f65432ff6b2a0c3c92ee12837760d10dde02d2b3372",
  "src/rilo/profiling.py": "b493245aff386996ce8d0770f507e02431b33e6aa353ab1a0bec55daa67f9428",
  "src/rilo/protected.py": "b42071377c532ec1e84a6af2c4398cf3d93259f5b78a6c3404d275190bfc42fd",
  "src/rilo/provenance.py": "82a9f5c308e90ed02aabf4b0b20b0190e7fdee117875674b06f978a9a6095020",
  "src/rilo/report_figures.py": "249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735",
  "src/rilo/report_operations.py": "d2b385dbd1550b8484f9b8b2c379853d00f1c719a3ebeebcc683b284d456f192",
  "src/rilo/reporting.py": "73770459a4fa4687511eda5269e6c9b938a9720e24c05b42478b9d58b440f61e",
  "src/rilo/resource_inventory.py": "d994b56c9d2744a21c831c7bf059bef46d62eb61ac668b8de7da9c4b2f8eef69",
  "src/rilo/resource_provision.py": "481f9ff8a14169f81aa1a919918013e210947f7f3720dd8ea9309f903e61232c",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "c4c0ee3a00fc5543ccb5e4b926df553b0267eca275963ef66258ba3ce79bab0a",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "909de72a91936b6de560e51994db5de93173e1099e9d28318b2749b8c12d4983",
  "src/rilo/trajectory_execution_scope.py": "d889e48f0f7f6c3c0776dcc9f6598f0bbf217c9e4cc8893ce77e5ed3557dc0f7",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "d4c2b5edb3788beb30adb169324f07ae66d62066fbba79b157fadb5704f9c2bb",
  "src/rilo/trajectory_protocol.py": "5ae46ff46588e2bd1c434b654a5a50a466b60852e7712fc12d5b330e46ff95f7",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "dd23dca288151c50d074fb40a564147857d3bc034344e33beac6830f5e252e8e",
  "src/rilo/trajectory_report_read.py": "e0c5387766652411c8d3127a2b04b1d22271927872be1de4f6b83718a3b2ea48",
  "src/rilo/trajectory_reporting.py": "6607884f0aa0f45ade90211240fd57e72a9e1eb36536fadc5de84074917ef168",
  "src/rilo/trajectory_state.py": "75d497064eab4e707d06e49916446e18fc9ee6e3624753f9bca12e485e005c34",
  "src/rilo/trajectory_steps.py": "217b26fe5708f3f032a298e92d84c9b28d1e26ad64b859fac179b8526020d034",
  "src/rilo/trajectory_tasks.py": "31cbd63558642a3ee54db6b003bbf6de2e68e9756f5d42c31b1abff9112386ca",
  "src/rilo/trajectory_tuning.py": "0b62b002059b4bf103f531b9a376c62630e4e25408ea2283d491f786b313713d",
  "src/rilo/trajectory_unfinished.py": "456ff7de6a3450f4cd1a2962a5ca9af12931d050b0f9839f32f773ad404af104",
  "src/rilo/tuning.py": "97989159975a10eb63483bceb0479ffc3150b8bb21fc1f723de5deae9ba08f89",
  "src/rilo/validation.py": "32afb2d34a42e08b09321fcf02bc3facde634e751ca8555f2cc43d4f189e9305",
  "tests/__init__.py": "7f88a9c9df94e9801b7cfd3601596bcafaefdd6265d9386038bf6d918e5877eb",
  "tests/test_algebra.py": "441b63099c7defd0682399a5d961b4f0c79aadb44d294d0a828741ad065404fd",
  "tests/test_analysis.py": "5f38bae87ed0f6bd453526d38cd6509d37c47b86c668104c815b7da6ae527f6e",
  "tests/test_artifacts.py": "400688f14cfddf224a9dfaf94253838f08508cd3ed867ef6c0ae1ecc03631537",
  "tests/test_bootstrap_samples.py": "ce0d88a99e0129817a4fedff03c5f3541097ba7f7dfce5173db15992f520d6eb",
  "tests/test_circuits.py": "f200792e92cb5bb46e79f067fcb4d294d406ae664bcade30a738353d730f584c",
  "tests/test_cli.py": "cd23d26a13a06a40860fb6e0bd56a7c175058b8ccf5488392c549fb1675b5529",
  "tests/test_confirmation.py": "120737a687d8d59d6cd5a1528eeee7ca2ca23c53e47a62f58753444ac42ea2c3",
  "tests/test_controls.py": "964511d47c4523d6954844b7ee09e09578d6c2963cb21f9efc219de9cb5509ca",
  "tests/test_environment.py": "f24279248b01bd451ac8b576b5157df102e1feb830bf9ee99b8391e9215235f1",
  "tests/test_execution_policy.py": "5e156fb7bce71ae89dcc8be3504f5faadaf81d96e3fac4c63b260d09320a9c0b",
  "tests/test_freeze.py": "722f5ab1bb52e15b2dc3ec4435e0b85a2d11df311779db3eab8b1c894fdc427a",
  "tests/test_generators.py": "c6c1780ea12c5f3122a6292b08d9e397b02a1e4595463295e281790c62182ba3",
  "tests/test_gradients.py": "62ae1c33e59b71aa2aa4e66eb841dd0bb3c96f60704797c3304dfcc0e9f1163b",
  "tests/test_integrators.py": "a456ed05fd830b40f63f6592b038952efaae306052dd46a343bd76d0645e6719",
  "tests/test_metrics.py": "cee972676e54efd730c8a2bb7d0e52ad0f2737beaaf037cce4a8544001f0ba10",
  "tests/test_reporting.py": "a903ebd6368fc3a28c0560a01c1348e7b20e89f2c26cb57a10d0faf9b2ee6d9e",
  "tests/test_resource_inventory.py": "f655d846dd6482d9b23b365d2f7a1d8124734bd427282b1bdee7f529699c1786",
  "tests/test_resource_inventory_integration.py": "e2fd5fc4ca19ba99598f9e46954d08fbf8ff4808ad3d8918676eef9fa9e26658",
  "tests/test_resource_provision.py": "52070d7a9b668da1ec01d3322456c444124f70414998a4fb3d8e675e7108dc9f",
  "tests/test_results_first_execution.py": "541db3e82770b36e07442f5a5b49b072cef77e01820719f116b34a70a9ae9e23",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "4d12d9a66b71ea848ebf43cc6485b8ca732af6b41a927372d495528fafe63422",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "7106d8aee329ae83351606a9c963bfb131474092e4ecc3b69f9f54e068c19327",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "7fb1db9b04462335976c572a3ac4674959277782cb41d73b05cd85b061106baa",
  "tests/test_trajectory_report_read.py": "e214baa93abf13fb9905be75cac33b1588c7e91daf20597df313a72bcd7af180",
  "tests/test_trajectory_reporting.py": "6d9fc1ea183a240fd7bfbb5818156350aa46dc1a87380f4dcd85c3e5630b26f5",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```
