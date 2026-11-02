# BI2 streamed provision and live-owner integration

Status: DONE. Local commit `4c54e93f6e2fa35ad0f87a01d359e5cc9eef8186` (`feat: require streamed provision v2 for live owners`). Required covering gate **168/168 passed**, exit0, 248.899 seconds, source/test stable. Controller fresh scoped review is next; no actual execution release is claimed.

BASE: `10edfd6b0b657d57fa9e9197307bd9fe0b49fda9`, current branch `main`. Only the six assigned source modules and three assigned test modules are changed. Controller-owned planning-contract and decision-document edits remain unstaged. No push, worktree/branch switch, worker/reviewer spawn, actual project science/report/audit/discovery, registry mutation or ID allocation occurred. All execution fixtures use temporary directories and synthetic hardware observations; ordinary runtime tests may execute their existing tiny fixture numerics.

## Contract and implementation

Public signatures and successful raw observation field sets are unchanged. New producers always emit the closed `resource_provision_v2`, `resource_measurement` schema_version2 and `resource_inventory_v2` contracts. The descriptor/backing stream/measurement paths are exactly `output.with_suffix('.inventory.json')`, `output.with_suffix('.inventory.aliases.jsonl')` and `output.with_suffix('.measurement.json')`. Source/config/policy/fixed-N, memory allowance, forecast, occupied-byte and 70% free-growth equations remain unchanged.

`_read_resource_provision`, `_require_resource_provision_v2` and `_validate_resource_provision_v1` implement the requested matrix. Public cold validation accepts exact v1 or homogeneous v2. Public live validation and the private new-owner helper reject v1 before inventory I/O, independently of source identity. The explicit private v1 conformance reader preserves old live-condition behavior; no producer version flag or test-only policy bypass exists. The legacy inventory and physical helpers are reachable only from that legacy reader, not from new provision acquisition or new physical observations.

The v2 reader uses the accepted BI1 descriptor/JSONL parser, keeping all observed paths/hashes opaque. Cold reads derive historical occupancy from the historical stream. New-live reads additionally retain-check every alias, then the observer separately scans current physical occupancy without content hashing. The current checkpoint may change size/content/inode; deletion, nonregular entries, symlinks and undeclared devices still reject. A scan/workspace shortage aborts explicitly rather than returning a partial passed observation. The trajectory owner translates physical workspace shortages into its existing `TrajectoryResourceStop`.

Cold operations obtain their own 64 MiB maximum working budget with an operation allowance of current process peak plus 128 MiB. This is a read-operation workspace bound, not substituted hardware discovery or historical admission arithmetic. Producer/live observers derive W from the recorded admitted allowance and current baseline, and the BI1 constructor further restricts it using actual peak RSS. Per-device read-operation free/reserve checks remain active. Historical receipt fields are not rewritten when the read's current physical resources differ.

All v2 history traversal holds adjacent small receipts only, with UTF-32-BE/surrogatepass BLOB cycle keys in the BI1 history table. Every history/adoption insertion uses guarded `_mutate`; no direct unguarded insert, `fetchall`, per-receipt list/set or SQL sort is introduced. New-live chains preflight all version/path/hold headers before any inventory stream, then recheck each header on its actual read and the current hold at admission. Adoption uses `scandir`, indexed six-digit filename keys and contiguous numeric lookup, preserving the prior recognition rule and predecessor equality without a new count ceiling. The final chain is read once, avoiding quadratic predecessor validation. Active field adoption additionally checks current source identity.

The producer measures each device's baseline free space before creating the workspace/hold and performs the complete content scan before its own immutable publication. It fixes U0 from that scan, stages the stream, releases the database, and samples peak after inventory hashing/serialization. The accepted publisher transfers staged inode allocation to retained accounting without copying blocks and publishes stream then descriptor. Measurement and final receipt staging use the same verified owned-writer and capacity checks. Guards receive current retained counters, not stale snapshot U0; final staging and destination directory growth consume headroom without discharging the remaining retained forecast through transient bytes.

The exact descriptor-derived `.provision-pending` hold is created exclusively and fsynced by the BI1 workspace before immutable publication. Final receipt bytes are fully staged, fsynced, rehashed and resource-gated after substantial publication. The terminal sequence is no-clobber hardlink, identity check, receipt-parent sync using the repository's supported/unsupported semantics, then verified hold unlink. Successful unlink is adoption release. No required fsync, content hash or resource gate follows it. A sync/unlink failure names both final receipt and hold, leaves a visible complete receipt quarantined where applicable, retains all immutable evidence, and grants no authority. Cold reads ignore the hold; every new-live/observe/adoption path rejects it. Cleanup after release may leave an ordinary orphan but cannot turn a committed receipt into failed preparation. Foreign markers and replaced/aliased owned markers are never cleaned as though they were owned.

## Caller coverage and boundaries

New-live callers migrated explicitly: field memory admission, storage admission, final resource observation and terminal admission; prospective field forecast; trajectory owner construction; trajectory resource receipt production; live protocol validation; and the prospective trajectory reservation constructor. Historical field resource-gate, trajectory resource-receipt and reservation-status readers retain exact cold version dispatch. Protocol report validation forwards the inert private `report_read` hook and retains its existing nonreusable marker; stage report readers already mark their cold provision dependency nonreusable. BI2 provides no reusable typed-stream proof.

Ruling69 is preserved exactly: a trajectory owner still observes `self.provision`, initialized from its admitted protocol; its operation/finalization machinery is not changed to follow a mutable provision head. Existing seal/gate/protocol equality remains strict. Fresh owners may be constructed against an admitted latest v2 provision, but RF7 owns the remaining versioned operation/admission update ledger and exact initial-to-effective homogeneous provision chain/finalization rule before release. Original-field active adoption and homogeneous cold reprovision/history are implemented here.

BI3 still owns typed generic report stream closure, nested obligations/output barriers and integrated owner/report RSS proof. The existing generic traversal can still eagerly decode backing JSONL; this is not represented as bounded or reusable proof. Actual production remains closed by the existing RF7 release guards. No optimizer/kernel/row/curve mathematics, data, seeds, scientific endpoints, precision/stopping rules or source-boundary relaxation was made.

## Tests, self-review and evidence

Every gate uses locked `.venv/bin/python` and `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. Raw logs and JSON metadata live in `bi2-logs`; the retained `gate_runner.py` hashes all `src/rilo/**/*.py`, `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml` before and after each subprocess. No source/test writes occur until the active gate subprocess exits. The table and full final manifest below are generated from those retained records.

RED1 demonstrated missing v2/private-reader/publication behavior and every source-matching v1 sentinel route reaching the old inventory. The first integration attempt exposed legacy fixtures with only 1 MB synthetic free space, below this filesystem's conservative publication-directory allocation reservation, plus a nested-device mock that did not give opened descriptors matching identities. V2 success fixtures now have 10 MB synthetic free space; all 70% equations and shortage tests were updated consistently. Literal v1 fixtures retain their exact 1 MB/700000-byte arithmetic. The nested-device fixture now models path and fd identities consistently; production checks are unchanged.

The owner integration gate reproduced physical shortages escaping as an untyped owner exception and temporary SQLite bytes reducing the free-space observation used for the existing exact 64 KiB terminal boundary. The observer now releases its finished database, rechecks capacity and then samples free/RSS; this avoids speculative restoration of free space. The caller translates only `InventoryResourceError`. The cold v2 report fixture uses a different but sufficient current free observation, and still checks identical historical output with discovery forbidden; cold reads necessarily guard their own workspace.

Additional RED/GREEN covers source drift on active adoption, a prospective reservation cold-reader seam, and predecessor holds being detected before any stream read. Supplemental coverage includes 65 homogeneous numbered receipts, a non-six-digit ignored name, gaps/cycles/mixed history, unchanged plan/config/fixed-N, literal v1 ordering/duplicates/mutable payload arithmetic, source-matching early rejection, exact v2 fields, independent current occupancy, late RSS/free shortages, pre-link final staging failure, post-link directory-sync and hold-unlink failure, crash-restored holds, foreign/replaced/aliased marker retention, final staging cost against the unchanged free baseline, and cleanup failure after release.

The covering command includes BI1's fresh-child scan/stage/read RSS tests at 1,000 and 20,000 entries, including native SQLite. BI2 additionally fault-injects low initial then high post-publication RSS and falling free space. These are physical-gate tests, not a claim that BI3's end-to-end owner/report RSS requirement is complete. As in accepted BI1, this filesystem does not support the raw surrogate filename creation fixture; the wire/SQLite surrogate roundtrip is still exercised and the platform limitation is printed explicitly.

Self-review includes the full caller search for public/private provision readers, observers, immutable reads and adoption; v2 acquisition/read/physical paths never use `read_bytes`, `read_text` or whole-row canonicalization on the backing stream. Small explicit source/config/measurement descriptors still use existing immutable-reference parsing. The old eager inventory collectors remain confined to explicit legacy conformance. Source-level audit checks terminal hold ordering, per-device allocation/forecast handling, current versus historical counters and unchanged trajectory provision binding.

The first covering run finished 167 tests with two field-integration errors. One cold-reuse fixture deliberately made the live observation seam report huge RSS; the read budget had incorrectly mixed that seam with its actual independent operation baseline. Cold workspace budget derivation now uses one actual baseline consistently, retaining the distinct read-operation budget and unchanged historical outcome. The other failure was a physical read-workspace shortage during terminal field publication occurring before the previous GateError boundary; that publication now translates InventoryResourceError into GateError, while the terminal live acquisition and observation share the same existing catch boundary. Both original field regressions passed in the 30-test focused follow-up.

Self-review also found malformed v2 outer objects and missing predecessor paths being accessed before closed-schema validation. A dedicated RED exercised null/list wrappers, missing/extra fields, boolean version and malformed predecessor refs; the four expected unexpected exception types were reproduced. The v2 shape check now precedes field access and each predecessor ref is validated before its cycle key is used. The full 28-test provision module plus both field regressions passed afterward. No malformed input receives authority in either version.

## Rulings and limits

- Existing 1 MB synthetic v2 success fixtures were insufficient once actual transient/directory publication costs were enforced. Raise only those fixture free-space observations to 10 MB and update their arithmetic and shortage thresholds. Literal v1 arithmetic is unchanged. This is fixture capacity, not a production exception or cap.
- Cold v2 read operations must probe/check their own current scratch capacity. Replace the old fixture prohibition on all disk probes with a distinct, sufficient synthetic current observation, while keeping discovery forbidden and the complete historical result equal. A cold read-operation resource failure does not rewrite a historical outcome.
- Preflight all predecessor version/path/hold headers before any inventory I/O, using separately namespaced guarded disk cycle keys. This is stricter fail-early behavior and adds one bounded header pass; it does not change the wire or adoption-ID rules.
- Preserve Ruling69's strict trajectory initial binding. In-flight trajectory provision updates are not implemented or claimed; RF7 owns the exact update ledger/chain/finalization contract. BI3's typed closure and integrated owner/report RSS remain required before actual release.

No unresolved source/test implementation concern was identified in the assigned scope. This author self-review does not replace the controller's fresh scoped review. Verification is the assigned six-module covering suite, not a claim that the whole repository/RF7 release gate has run.

## Final verification and commit

Commit `4c54e93f6e2fa35ad0f87a01d359e5cc9eef8186` contains exactly the nine scoped files. `git diff --cached --check` passed before commit. Post-commit static verification matches the final gated source manifest exactly; `bi2-logs/post-commit-proof.json` records the commit, files, manifest/digest and remaining unstaged controller docs. The index is clear. The default sandbox initially rejected creation of `.git/index.lock`; the already-authorized scoped staging and local commit succeeded through the reviewed escalation. No automatic approval rejection occurred.

Final static source/test manifest: **89 files**, digest **`fc0641140a813370dbc0b3d582fcfa69efcb4c87c318f1ac593c6c09ae63c103`**. This is SHA256 of the canonical JSON map of the named source/test files' SHA256 values, with sorted keys and comma/colon separators, matching the retained gate harness.

| Gate | Tests | Exit | Elapsed seconds | Stable | Raw log |
| --- | ---: | ---: | ---: | --- | --- |

| red-01 | 158 | 1 | 158.810212 | True | `bi2-logs/red-01.log` |
| green-01 | 19 | 1 | 1.006916 | True | `bi2-logs/green-01.log` |
| green-02 | 19 | 1 | 1.765681 | True | `bi2-logs/green-02.log` |
| green-03 | 40 | 1 | 90.204991 | True | `bi2-logs/green-03.log` |
| red-02 | 25 | 1 | 2.354991 | True | `bi2-logs/red-02.log` |
| green-04 | 28 | 0 | 5.345420 | True | `bi2-logs/green-04.log` |
| red-03 | 1 | 1 | 0.755436 | True | `bi2-logs/red-03.log` |
| green-05 | 1 | 0 | 0.740012 | True | `bi2-logs/green-05.log` |
| red-04 | 1 | 1 | 0.453216 | True | `bi2-logs/red-04.log` |
| green-06 | 25 | 0 | 2.344093 | True | `bi2-logs/green-06.log` |
| green-covering | 167 | 1 | 251.052307 | True | `bi2-logs/green-covering.log` |
| red-05 | 1 | 1 | 0.416750 | True | `bi2-logs/red-05.log` |
| green-07 | 30 | 0 | 12.325100 | True | `bi2-logs/green-07.log` |
| green-final | 168 | 0 | 248.898648 | True | `bi2-logs/green-final.log` |

Exact commands (all use the environment above):

- `red-01`: `.venv/bin/python -m unittest tests.test_resource_inventory tests.test_resource_provision tests.test_results_first_execution tests.test_runner tests.test_analysis tests.test_trajectory_protocol -v`
- `green-01`: `.venv/bin/python -m unittest tests.test_resource_provision -v`
- `green-02`: `.venv/bin/python -m unittest tests.test_resource_provision -v`
- `green-03`: `.venv/bin/python -m unittest tests.test_resource_provision tests.test_results_first_execution -v`
- `red-02`: `.venv/bin/python -m unittest tests.test_resource_provision tests.test_trajectory_protocol.ProvisionV2AdmissionTests -v`
- `green-04`: `.venv/bin/python -m unittest tests.test_resource_provision tests.test_trajectory_protocol.ProvisionV2AdmissionTests tests.test_results_first_execution.ResultsFirstExecutionTests.test_memory_storage_and_unknown_tail_still_block tests.test_results_first_execution.ResultsFirstExecutionTests.test_long_work_and_terminal_publication_are_observations tests.test_results_first_execution.ResultsFirstReviewFixTests.test_long_closed_history_is_measured_before_bounded_terminal_writes -v`
- `red-03`: `.venv/bin/python -m unittest tests.test_trajectory_protocol.ProvisionV2AdmissionTests -v`
- `green-05`: `.venv/bin/python -m unittest tests.test_trajectory_protocol.ProvisionV2AdmissionTests -v`
- `red-04`: `.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_predecessor_hold_rejects_before_inventory_io -v`
- `green-06`: `.venv/bin/python -m unittest tests.test_resource_provision -v`
- `green-covering`: `.venv/bin/python -m unittest tests.test_resource_inventory tests.test_resource_provision tests.test_results_first_execution tests.test_runner tests.test_analysis tests.test_trajectory_protocol -v`
- `red-05`: `.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_v2_closed_wrappers_and_predecessor_references_reject_cleanly -v`
- `green-07`: `.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner.ResultsFirstFieldOperationsTests.test_development_operational_wrapper_dispatches_and_cold_reuses_v2 tests.test_runner.ResultsFirstFieldOperationsTests.test_slow_field_rows_and_completed_admission_use_measured_provision -v`
- `green-final`: `.venv/bin/python -m unittest tests.test_resource_inventory tests.test_resource_provision tests.test_results_first_execution tests.test_runner tests.test_analysis tests.test_trajectory_protocol -v`

Final covering RSS observations repeat the accepted BI1 fresh-child workloads; W=16 MiB, whole-process allowance=256 MiB, cache=4 MiB, hash/read buffer=1 MiB. Every absolute peak is below the supplied allowance and every large-minus-small increase is below the test's 32 MiB tolerance. These are standalone scan/stage/read observations, not the deferred BI3 owner/report proof.

| Phase | 1,000-entry peak bytes | 20,000-entry peak bytes | Increase bytes |
| --- | ---: | ---: | ---: |
| scan | 46104576 | 51380224 | 5275648 |
| stage | 46120960 | 53411840 | 7290880 |
| read | 45662208 | 53264384 | 7602176 |

## Complete committed static source/test manifest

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
  "src/rilo/reporting.py": "48ae6b1b501d135e7744fc229a88669e5df90be7d4d6c298611bd62248df8756",
  "src/rilo/resource_inventory.py": "d994b56c9d2744a21c831c7bf059bef46d62eb61ac668b8de7da9c4b2f8eef69",
  "src/rilo/resource_provision.py": "0f50a5a806da149a3a33785424378f45005038508dd9a9cb80d56004a5fae21b",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "d26ce5c6a1e0c1ebee949f2b00977579a2046bf9838be2adde557d4868886346",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "74140b0f1afe7abfedd5d19c18e948d8f4785aed257bab78b0927d673245b909",
  "src/rilo/trajectory_execution_scope.py": "d889e48f0f7f6c3c0776dcc9f6598f0bbf217c9e4cc8893ce77e5ed3557dc0f7",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "f495b7e3dffef3c17b7253041553e6a515e16000967765225aff5f2266bb082f",
  "src/rilo/trajectory_protocol.py": "5ae46ff46588e2bd1c434b654a5a50a466b60852e7712fc12d5b330e46ff95f7",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "f84afef9f31ec349c4566de49fcd0d56f51a6512ec27a6f446ee055a4a735119",
  "src/rilo/trajectory_report_read.py": "8c4082f09bac660daa21d22d0be07cd60fac39d9c036ff0614bcf11d296f92a7",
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
  "tests/test_resource_provision.py": "e0d52accf32ab063235e2ab6ce444eeb242ab1a22c55fba0c8820565e0e96154",
  "tests/test_results_first_execution.py": "541db3e82770b36e07442f5a5b49b072cef77e01820719f116b34a70a9ae9e23",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "2b2f613e48f5c84f4bc8a16bc7e92efa86ef72c21ce7132770313c8958763cde",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "7106d8aee329ae83351606a9c963bfb131474092e4ecc3b69f9f54e068c19327",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "7fb1db9b04462335976c572a3ac4674959277782cb41d73b05cd85b061106baa",
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```


## FIXROUND1 — admitted acquisition guards and cold shortage classification

Status: DONE; commit `2dd7d27aed512e9367a7ca8a98f4b03d99e2abe7` (`fix: guard live inventory acquisition and preserve read shortages`). The original report and manifest above are retained verbatim. Its original admission-workspace description and no-unresolved-concern assessment are superseded by the accepted fresh-review findings I1/I2 and this fix evidence. Fresh controller scoped re-review is next; actual production remains closed.

Fix BASE: `4c54e93f6e2fa35ad0f87a01d359e5cc9eef8186`, 89-file source digest `fc0641140a813370dbc0b3d582fcfa69efcb4c87c318f1ac593c6c09ae63c103`. Both findings were accepted as sound, with no plan conflict. Changes are confined to `src/rilo/resource_provision.py`, `src/rilo/runner.py`, `tests/test_resource_provision.py`, and `tests/test_runner.py`. The controller's two documentation edits remain unstaged; the index is clear. No actual science/report/audit/discovery/registry/ID work, worker/reviewer spawn, branch/worktree switch or push occurred.

### I1 — fixed before live/admission acquisition spill

A small metadata validator now checks the hash-bound measurement, exact memory shape and integer types, derived admitted allowance, initial peak, reserve policy, forecast/fixed-N equations, exact per-device coverage and filesystem reserve/envelope/forecast equations before creating a new-live workspace. Historical occupied bytes are still verified independently against the streamed inventory afterward; they are not substituted as current retained counters.

Public live validation and both forms of `_require_resource_provision_v2` now pass the admitted memory allowance and recorded per-device guards into the initial workspace. Those guards govern directory/SQLite creation, cycle/history insertion and inventory parsing, not only the later physical observer. Literal cold validation retains its independent read-operation budget and resource checks. V1 and current-hold rejection still precede inventory I/O.

Active adoption performs one bounded `scandir` count without spill to identify and pin the latest numbered receipt, validates its small guard metadata, then creates its disk-backed enumeration/history workspace under that latest receipt's admitted limits. The second enumeration remains disk-backed, contiguous and exact. The initial count and pinned final reference are checked for changes; no per-receipt list/set, adoption-ID rule change or count ceiling was added. Predecessor holds still reject before inventory reads.

Focused regressions exercised five real entry paths (public live validator, require-v2 cold-then-live helper, require-v2 with live=True, active adoption and field memory admission) under three shortages: original reserve unavailable, a valid historical 1 MiB admitted memory limit below today's process baseline, and a valid historical envelope smaller than initial scratch allocation despite ample current free space. Every case now rejects with InventoryResourceError before any `_mutate` call, including CREATE TABLE, and before `_read_inventory`. The same low-memory/envelope receipts still cold-validate exactly using the independent read budget. An additional two-receipt fixture proves that the latest 30 MB reserve and 14 GiB allowance govern every observed SQL mutation, rather than the initial receipt or a current-free cold reserve. Boolean memory/free fields, a missing envelope and inconsistent forecast metadata reject before `_workspace` is called.

### I2 — fixed without changing historical corruption handling

The field `_completed_admission` wrapper now passes InventoryResourceError through before its existing broad historical-integrity catch. All other corruption handling remains in place; no global error conversion, swallowing or evidence waiver was introduced.

The regression produces a genuine temporary v2 development operation and saved completed admission through the existing coherent fixture helpers. It then changes only current cold workspace resources: free space to one byte, or the actual workspace RSS measurement after its initial baseline to 256 MiB above that baseline. Both fail with InventoryResourceError, not IntegrityError. Once resources return, the complete historical admission compares equal and its saved bytes remain identical. Independently corrupted artifact hashes and unknown admission fields still raise IntegrityError; restoring the original bytes restores the same historical outcome. No checkpoint loader, admission validator or trust seam is mocked.

### RED/GREEN, covering evidence and scope

The four focused tests first failed on the reviewed source: 20 assertion/subtest failures (SQL/inventory work occurred or no admitted shortage was raised; invalid metadata reached workspace creation) and two operational shortages incorrectly wrapped as IntegrityError. The same four tests passed after the fixes. All source/tests stayed frozen through each subprocess exit; all 89 pre/post hashes match in each metadata record.

The covering command runs the five authorized affected modules. The accepted BI1 primitive is unchanged, so its standalone RSS suite was not repeated, per the controller's fix-round instruction. No additional gate ran solely for documentation. The original 168-test baseline covering record and original manifest above remain intact.

Public signatures, wire schemas, seed/data/scientific algorithms, exact v1 cold/conformance behavior and Ruling69's strict trajectory initial-provision binding remain unchanged. BI3 typed closure/integrated RSS and RF7 initial-to-effective trajectory update/finalization integration remain pending and actual release remains closed. The review's test-placement note caused no unrelated edits or duplicate assertions.

Author self-review checked all new-live workspace construction paths, early metadata/type checks, latest-head pinning across adoption enumeration, guarded history mutations, current/historical counter separation, and the narrow exception ordering. No remaining I1/I2 implementation concern was identified; controller scoped re-review is still required.

Fix-round committed static manifest: **89 files**, digest **`241991f12d0b7ab21ad6bdc83976e99294d8d00d85f42259c8d3a20f2fc4cdbd`**. `git diff --cached --check` passed before the scoped commit. `bi2-logs/fix1-post-commit-proof.json` records exact committed paths, unchanged final-gate manifest, remaining unstaged controller docs, and a SHA256/byte-length proof of the preserved original report prefix. The original post-commit proof is not overwritten.

| Gate | Tests | Exit | Elapsed seconds | Stable | Raw log |
| --- | ---: | ---: | ---: | --- | --- |
| fix1-red-01 | 4 | 1 | 6.268425 | True | `bi2-logs/fix1-red-01.log` |
| fix1-green-01 | 4 | 0 | 5.500359 | True | `bi2-logs/fix1-green-01.log` |
| fix1-green-covering | 154 | 0 | 189.533404 | True | `bi2-logs/fix1-green-covering.log` |

All commands use the locked interpreter and the same PYTHONDONTWRITEBYTECODE=1 / five single-thread environment variables listed in the original report. Exact commands:

- `fix1-red-01`: `.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_admission_guards_apply_before_inventory_or_history_spill tests.test_resource_provision.ResourceProvisionTests.test_active_adoption_uses_latest_validated_guards_before_spill tests.test_resource_provision.ResourceProvisionTests.test_admission_guard_metadata_is_validated_before_workspace_creation tests.test_runner.ResultsFirstFieldOperationsTests.test_saved_v2_admission_preserves_cold_workspace_shortage_category -v`
- `fix1-green-01`: `.venv/bin/python -m unittest tests.test_resource_provision.ResourceProvisionTests.test_admission_guards_apply_before_inventory_or_history_spill tests.test_resource_provision.ResourceProvisionTests.test_active_adoption_uses_latest_validated_guards_before_spill tests.test_resource_provision.ResourceProvisionTests.test_admission_guard_metadata_is_validated_before_workspace_creation tests.test_runner.ResultsFirstFieldOperationsTests.test_saved_v2_admission_preserves_cold_workspace_shortage_category -v`
- `fix1-green-covering`: `.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner tests.test_results_first_execution tests.test_trajectory_protocol tests.test_analysis -v`

### FIXROUND1 complete committed static source/test manifest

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
  "src/rilo/reporting.py": "48ae6b1b501d135e7744fc229a88669e5df90be7d4d6c298611bd62248df8756",
  "src/rilo/resource_inventory.py": "d994b56c9d2744a21c831c7bf059bef46d62eb61ac668b8de7da9c4b2f8eef69",
  "src/rilo/resource_provision.py": "d83250c058458ca24074946a9b2f80294e76ff999032662e6efda4f010ea6b32",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "c4c0ee3a00fc5543ccb5e4b926df553b0267eca275963ef66258ba3ce79bab0a",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "74140b0f1afe7abfedd5d19c18e948d8f4785aed257bab78b0927d673245b909",
  "src/rilo/trajectory_execution_scope.py": "d889e48f0f7f6c3c0776dcc9f6598f0bbf217c9e4cc8893ce77e5ed3557dc0f7",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "f495b7e3dffef3c17b7253041553e6a515e16000967765225aff5f2266bb082f",
  "src/rilo/trajectory_protocol.py": "5ae46ff46588e2bd1c434b654a5a50a466b60852e7712fc12d5b330e46ff95f7",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "f84afef9f31ec349c4566de49fcd0d56f51a6512ec27a6f446ee055a4a735119",
  "src/rilo/trajectory_report_read.py": "8c4082f09bac660daa21d22d0be07cd60fac39d9c036ff0614bcf11d296f92a7",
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
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```
