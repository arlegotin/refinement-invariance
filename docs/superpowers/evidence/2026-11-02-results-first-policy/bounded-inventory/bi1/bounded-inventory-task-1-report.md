# BI1 standalone bounded resource inventory — implementation report

Status: DONE; focused implementation and self-review complete. Controller scoped review remains the next gate; no actual execution release is claimed.

BASE: `259256370bae153030f5a3416c9b3512c6ab1e92`; current branch `main`; local commit `f31e3348d6d321bc57be334650aab0388419628a` (`feat: add bounded resource inventory workspace`). Commit contains ONLY `src/rilo/resource_inventory.py` and `tests/test_resource_inventory.py`. Controller-owned design/plan/decision changes remain unstaged. No push, branch/worktree switch, subagent/reviewer, project science/report/audit/discovery, registry mutation or ID allocation occurred.

Final static source manifest: **89 files**, digest **`ab66d643ebebde45cb2ecec32a5ac437699e94d08d0c3ca5f2c925f89673785f`**. The complete manifest appears below and in `bi1-logs/green-final-reviewed.json`. Manifest inputs are exactly `src/rilo/**/*.py`, `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`; SHA256 of canonical JSON (sorted keys, comma/colon separators) gives the digest. A post-commit static comparison also equals the final gated manifest.

## Implementation and exact contracts

Implemented the exact `_InventoryWorkspace`, `_scan_inventory`, `_iter_aliases`, `_stage_inventory`, `_publish_inventory`, `_read_inventory`, `_stream_hash`, and `InventoryResourceError` interfaces, including optional `publication_hold` and `release_publication_hold`. Scan/read summaries have exactly occupied_bytes/alias_count/file_count. Staging has exactly path/sha256/bytes/occupied_bytes/alias_count/file_count. Descriptor/row/reference schemas remain closed, with strict integer, key, discriminator, hash, canonical row byte and ordering validation.

The constructor's `root` is the canonical existing parent of an exclusively created private directory. `workspace.path`, `database_path`, and `connection` expose private owner state. `connection` has an indexed BLOB-key `history` table retained across scan-table resets; bounded private mutations use `_mutate`. No DB is recovered or reused. Working memory is min(requested memory_bytes, 64 MiB, half the allowance minus starting peak). The page cache is at most W/4; hash blocks and encoded row/descriptor reads are at most W/16, with hash blocks also capped at 1 MiB. Remaining W covers decoded records/cursors/Python and SQLite overhead; actual whole-child RSS is separately tested and checked against allowance.

Pending directories, aliases and unsigned inode/device identities reside in SQLite WITHOUT ROWID primary-key tables. Decimal TEXT identities avoid signed overflow; UTF-32-BE/surrogatepass BLOB keys preserve Python path ordering. Traversal keeps one scandir open, opens its directory with O_DIRECTORY/O_NOFOLLOW, verifies the fd/path identity, prunes declared nested mounts from ancestor traversal and scans each declared root. Physical scans never fabricate hashes or support alias serialization. The cursor join/order and queue queries have no SQLite temporary sort in EXPLAIN QUERY PLAN. PRAGMAs are page_size4096, mmap0, journal OFF, synchronous OFF, bounded cache; temporary memory sorting is not used by these statements.

Every bounded mutation derives max_page_count from actual remaining capacity and existing DB allocation, checks SQLite's returned ceiling, performs the mutation and checks actual allocation/free/RSS afterward. SQLITE_FULL/errors invalidate the invocation. Capacity checks include actual owned file/directory allocation, a conservative directory allocation unit for the hold entry, each device's reserve/envelope, and the retained forecast remainder independently of transient growth. They use direct counters/disk_usage/RSS, never recursive resource observation. Initial unmeasured-envelope transient growth is additionally limited by the recorded pre-workspace free-minus-reserve budget. `_InventoryWorkspace.check(retained_bytes=...)` uses the supplied retained occupancy; private publication operations update the workspace's internal retained counter when staged blocks become published. BI2 must supply current retained counts when calling check itself, rather than treating prior snapshot counts as including later metadata.

The workspace verifies its directory inode/change stamp and each fixed owned inode/link count during active traversal; it explicitly enumerates only its fixed owned entries when creating files and at completed scan/read boundaries, outside the active traversal iterator. Foreign entries, replacements, symlinks and aliases invalidate ownership. Cleanup targets only verified current owned work files/directory; a foreign/failed cleanup remains an ordinary orphan. Old work directories/markers and bootstrap-named scratch are retained inventory. An unreleased hold is never ordinary cleanup's target.

Staged streams are fsynced and rehashed in bounded blocks before same-device no-clobber link publication. Source links transfer allocation from transient to retained accounting without copying payload blocks. Backing stream publishes before descriptor; this module creates no provision/adoption receipt. Failed later publication preserves immutable earlier files and hold. Existing destinations conflict even if they contain equal bytes; no prior invocation is adopted. Directory-fsync supported/unsupported booleans from the existing artifacts helper are retained in `workspace.durability`; unsupported is not labeled supported. Successful hold unlink is a separate caller-controlled terminal release, with no subsequent required fsync/resource gate. BI2 owns final receipt publication/durability before release.

Controller-confirmed Ruling66 is implemented: `_read_inventory(..., retain_paths=True)` returns the historical summary, verifies current regular nonsymlink aliases with open/read identity checks, and allows legitimate current payload/inode replacement. BI2 independently obtains current occupancy using a physical scan. Cold reads never substitute current payload hashes/sizes into historical arithmetic or charge the historical occupied counters as a fresh live retained scan.

## TDD and frozen verification record

Every command ran with `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1` using the locked `.venv/bin/python`. Each JSON record contains exact command, environment, child exit, elapsed wall seconds, full pre/post manifests and digest. Every gate has `stable=true`; no source/test writes occurred while a gate or its child was active. Draft fixes were staged under /tmp when a prior gate was running. Raw output, including failed/intermediate runs and all RSS results, remains in `bi1-logs`; `gate_runner.py` preserves the harness.

| Gate | Tests | Exit | Elapsed seconds | Source/test stable | Raw log |
| --- | ---: | ---: | ---: | --- | --- |
| red-01 | 9 | 1 | 0.078629 | True | `bi1-logs/red-01.log` |
| green-01 | 9 | 1 | 59.761474 | True | `bi1-logs/green-01.log` |
| red-02 | 11 | 1 | 58.953143 | True | `bi1-logs/red-02.log` |
| green-02 | 5 | 0 | 1.800586 | True | `bi1-logs/green-02.log` |
| red-03 | 3 | 1 | 1.768814 | True | `bi1-logs/red-03.log` |
| green-03 | 13 | 0 | 54.071331 | True | `bi1-logs/green-03.log` |
| red-04 | 2 | 1 | 0.360989 | True | `bi1-logs/red-04.log` |
| red-05 | 1 | 1 | 0.171254 | True | `bi1-logs/red-05.log` |
| green-04 | 5 | 0 | 0.224996 | True | `bi1-logs/green-04.log` |
| green-final | 15 | 0 | 55.592621 | True | `bi1-logs/green-final.log` |
| green-legacy-boundary | 13 | 0 | 1.522593 | True | `bi1-logs/green-legacy-boundary.log` |
| green-final-reviewed | 15 | 0 | 56.061640 | True | `bi1-logs/green-final-reviewed.log` |

Exact commands (same environment above):

- `red-01`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`
- `green-01`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`
- `red-02`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`
- `green-02`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_single_directory_iterator_and_indexed_sql tests.test_resource_inventory.ResourceInventoryTests.test_spill_cannot_borrow_other_device_capacity tests.test_resource_inventory.ResourceInventoryTests.test_stream_roundtrip_preserves_every_alias_and_unique_bytes tests.test_resource_inventory.ResourceInventoryTests.test_many_aliases_unsigned_identity_and_unicode_order tests.test_resource_inventory.ResourceInventoryTests.test_read_budget_io_failure_and_invalidated_workspace -v`
- `red-03`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_closed_internal_summaries_reject_boolean_counts tests.test_resource_inventory.ResourceInventoryTests.test_bounded_reads_and_replacement_after_read tests.test_resource_inventory.ResourceInventoryTests.test_many_aliases_unsigned_identity_and_unicode_order -v`
- `green-03`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`
- `red-04`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_bounded_reads_and_replacement_after_read tests.test_resource_inventory.ResourceInventoryTests.test_sqlite_growth_limit_and_hold_release_fail_closed -v`
- `red-05`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_directory_replacement_is_not_followed -v`
- `green-04`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_bounded_reads_and_replacement_after_read tests.test_resource_inventory.ResourceInventoryTests.test_directory_replacement_is_not_followed tests.test_resource_inventory.ResourceInventoryTests.test_declared_nested_device_and_undeclared_directory_crossing tests.test_resource_inventory.ResourceInventoryTests.test_single_directory_iterator_and_indexed_sql tests.test_resource_inventory.ResourceInventoryTests.test_sqlite_growth_limit_and_hold_release_fail_closed -v`
- `green-final`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`
- `green-legacy-boundary`: `.venv/bin/python -m unittest tests.test_resource_provision -v`
- `green-final-reviewed`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`

The first RED had nine intended missing-interface assertion failures, not an import/environment exception. The initial implementation run exposed an unsupported raw surrogate filesystem fixture, deletion error typing, and the initial transient baseline bound. The next RED explicitly demonstrated nested scandir use and historical counters leaking into the live guard for an unsigned synthetic device. Focused fixes passed. Later REDs demonstrated boolean internal-count acceptance, an externally oversized hash block, and directory replacement reaching pathname-based traversal. Each received a focused GREEN and subsequent full module GREEN. The last full repetition followed a fixture correction making the alternate device explicitly ample; the 13 legacy resource-provision tests had already passed on the unchanged final implementation and were not repeated for a test-only correction.

Final module gate: **15/15 passed**. Existing resource-provision boundary gate: **13/13 passed**. `git diff --cached --check` passed before commit, and the staged file list was exactly the two authorized files.

## Coverage and measured RSS

Tests cover three-byte inode/two aliases, duplicates/overlapping/empty roots, thousands of hardlink aliases, >2**63 identity values, Python-order Unicode/escaped/newline paths, escaped surrogate wire paths, nested declared devices, undeclared directory crossings, physical spill with ample free space on another synthetic device, initial/ongoing/envelope/forecast shortages, SQLite page exhaustion, owned and orphan work/holds, unexpected/aliased/symlink work, retained bootstrap scratch, hold release failure and terminal no-fsync behavior, scan-state reset preserving history, physical-only serialization rejection, strict internal/wire schemas, duplicate JSON keys/nonfinite numbers/boolean integers/extra fields, stream duplicate/order/count/hash/inode-size/LF tampering, bounded reads, pre-open and post-read replacement, directory replacement, staged fsync failure, link failure, immutable conflict, and preservation of already published evidence.

On this filesystem, creating a raw surrogate-escaped filename produced `PermissionError(1, Operation not permitted)`. This is explicitly printed as `SURROGATE_FILESYSTEM_UNAVAILABLE`; the test continues all other alias/order assertions and additionally injects the surrogate path into the exact canonical historical stream, validates it through SQLite and roundtrips it. No test is silently skipped.

The parent created 1,000 and 20,000 wide-tree aliases/files plus a 24-level deep tree outside measured children. One in four wide entries hardlinks the three-byte deep file; other entries contain one byte. Independent expected summaries are 1001 aliases/751 files/753 occupied bytes and 20001 aliases/15001 files/15003 occupied bytes. Fresh children separately measure scan, scan-plus-staging/hash/publication, and cold read. The stage peak includes its required preceding scan; it is not claimed to isolate staging alone. W=16,777,216 bytes, cache=4,194,304 bytes, hash/read buffer=1,048,576 bytes, supplied whole-process allowance=268,435,456 bytes. No science or hardware-discovery claim follows from fixture results.

| Phase | Small child peak bytes | Large child peak bytes | Large minus small bytes |
| --- | ---: | ---: | ---: |
| scan | 45187072 | 50790400 | 5603328 |
| stage | 45383680 | 51888128 | 6504448 |
| read | 45301760 | 52707328 | 7405568 |

All absolute peaks are below the supplied 256 MiB allowance, and all growth differences are below the asserted 32 MiB tolerance. These include native SQLite and interpreter/imported NumPy RSS; W is an admitted working buffer, not the total-process claim. Row/buffer bounds and SQL plan checks supplement rather than replace these measurements.

## Self-review, integration limits and concerns

Self-review checked every declared interface/schema against the canonical design, every growing collection against the explicit-root/device versus filesystem-state boundary, identity/ordering encodings, traversal and parser allocation limits, per-device arithmetic, mutation ceilings, private ownership/cleanup, publication transfer/durability, and historical/current separation. It found and fixed the additional hash-block and directory-open boundaries through RED/GREEN. No unresolved implementation concern was identified within BI1's standalone scope. The raw surrogate creation feature absence is the explicit platform coverage limitation described above. An inventory is a sequential as-of observation, not an atomic filesystem snapshot; directory concurrency that invalidates observed identities fails the invocation.

BI2 still owns homogeneous provision2/live-owner integration, predecessor/adoption history and final provision/hold terminal ordering; BI3 owns typed report closure. Their scoped reviews and the existing RF7 whole-branch release remain required. No earlier source, producer, owner or report reader was migrated here, and no actual project operation was authorized or performed. This author self-review is not a replacement for the controller's requested fresh scoped review.

## Complete final static source manifest

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "184ce73de7cd82d1f0aae86297d0a08c3ba8b9e4e8d526df16eaf92cf05dc0ee",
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
  "src/rilo/resource_inventory.py": "d77343ad311bda5740f91c57ff2cab1ee37c18f2098c2092276047b76b34b85a",
  "src/rilo/resource_provision.py": "29f32eeb5274471be6e5c4ea5643e19aa934a15367e12852c80000833c0ea5da",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "5aefea0fcc632ff38a44e009f96b20f0436df8c79bc6a02145765121e1bbb1c2",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "74140b0f1afe7abfedd5d19c18e948d8f4785aed257bab78b0927d673245b909",
  "src/rilo/trajectory_execution_scope.py": "a98dd4a6b5f240fdc7213057d04f216c40ef9f8ab9820d4e5eb1f7e4f7e8394e",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "058482127ffd6be43b8a73dd4543e78a5ccc94021fb4b60547b7280fa9c3775f",
  "src/rilo/trajectory_protocol.py": "7efe36f3b0c9345e55a31dd44e01b4d0e717480a507fc7809dcfc38713b8b414",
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
  "tests/test_resource_inventory.py": "6d2d86734ef12af0e5364133942a7dbf7d79a1249c7ee7210893a61491f4099e",
  "tests/test_resource_provision.py": "a6f19fd616d426475e015ea76ff67f53e149003930d8e522717cc83d9f999fec",
  "tests/test_results_first_execution.py": "64a059b0f4a7df3e0667039dcd16836dcf9735aeb20430662e7b8e6a06e5fa05",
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
  "tests/test_trajectory_protocol.py": "29dfe409462fad4d81cde08b6e441c5d5297739d88c11fbc5fcf12b5dc09d8f1",
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```

## FIXROUND1 — scoped review corrections

Status: DONE for the two Important review findings; fresh controller scoped re-review is pending. This section supersedes the original author self-review's no-unresolved-concern statement for the defects identified by the fresh reviewer. All original report text, original manifest, initial `final-source-manifest.json`, and prior raw logs are retained unchanged. SHA256 of the exact original report prefix before this append: `d5cd6a5182af2581d36ec4390c37b7b6329e5aec78fa15ca24b889167941a7db`.

Fix BASE: `f31e3348d6d321bc57be334650aab0388419628a`. Fix commit: **`5a5b79c733915072e67b2acf0e8b7eb725a7f17b`** (`fix: guard inventory staging and publication growth`). Commit changes only `src/rilo/resource_inventory.py` and `tests/test_resource_inventory.py`: 137 insertions, 3 deletions. Controller RF6/preflight/design/ledger changes remain outside the commit. No API/schema change, historical-byte/source waiver, cleanup bypass, earlier-source migration, additional reviewer/subagent, actual project operation, discovery, registry mutation or ID allocation occurred.

Reviewed the full retained `bounded-inventory-task-1-review.md` and `bounded-inventory-task-1-open-findings-round1.md`, confirmed both findings against exact code, and applied the receiving-code-review and existing TDD/verification workflow. The fixes are limited to I1/I2; no unrelated self-review delta or new breakage was found.

### I1 — preserve foreign bytes at both staging write boundaries

Added `_owned_writer`, a private context manager used by both alias-stream and descriptor staging. It opens with O_WRONLY|O_NOFOLLOW and without O_TRUNC, checks the held descriptor's regular-file type, exact owned device/inode, single link and empty state, rechecks the owned pathname, then writes through the held fd via fdopen. fdopen wraps the fd and does not reopen/truncate the pathname. A later path replacement cannot redirect those writes. The fd is closed on every path, and ownership is reverified afterward. Existing public operation wrappers invalidate any failed invocation; ordinary cleanup still does not remove foreign entries or unreleased holds.

`test_staging_writes_preserve_foreign_targets` injects replacement at the write-open boundary for BOTH aliases.jsonl and descriptor.json and for BOTH symlink and hardlink substitution. The test explicitly requires the attack hook to run, failure/invalidation, and a foreign four-byte sentinel remaining exactly `b'keep'`. RED reproduced four failures: alias staging truncated the sentinel to zero bytes, while descriptor staging replaced it with descriptor content. After the fix all four adversarial cases pass. No production write to either staging path uses Path.open('wb').

### I2 — reserve before every link and account measured directory growth

Immediately before every immutable publication link, `_publish_file` validates the canonical destination directory/device and records its allocation. It computes a conservative measured reservation `max(4096, directory.st_blksize, statvfs.f_frsize, statvfs.f_bsize)` and passes it as next_growth_bytes to the existing physical guard BEFORE os.link. That reservation must fit both current free/reserve/remaining-forecast headroom and any established envelope. No capacity on another device is borrowed. The reservation is headroom, not fabricated consumption.

After a successful link, the destination directory identity is rechecked. Its positive observed allocation delta `max(0, max(after.st_size, after.st_blocks*512) - max(before.st_size, before.st_blocks*512))` is added to retained accounting alongside exactly one staged inode allocation. The existing transient-to-retained transfer and post-growth free/RSS gate remain active. Hardlink publication does not duplicate payload blocks; only actual observed metadata growth is charged as retained growth. The supported/unsupported directory-fsync and hold ordering are unchanged.

`test_publication_reserves_directory_growth_before_each_link` gives each of the two publication destinations zero or one-byte-less-than-required headroom, and requires rejection BEFORE the target os.link is reached or the target appears. The descriptor cases preserve the already published alias stream. RED showed all four boundary cases were not protected. `test_publication_transfers_one_inode_and_accounts_directory_growth` then exercises successful publication with a synthetic positive directory-allocation delta: both source/destination links share the same inode, temporary nlink is2 and final nlink is1, staged path is removed, both actual payload allocations plus the measured directory deltas appear exactly once in the retained counter. RED also demonstrated the old missing metadata charge. Both tests pass after the fix. The synthetic directory-growth fixture is not a claim that this filesystem happened to allocate that amount during the test.

### FIXROUND1 frozen commands and evidence

All commands use the locked interpreter with `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. Each corresponding JSON record contains exact command/environment, child exit, elapsed wall seconds, complete pre/post source/test manifests and digest. All five records have stable=true. No source/test edits occurred during any RED/GREEN command or subprocess. The original harness `bi1-logs/gate_runner.py` was reused without modification.

| Gate | Tests | Exit | Elapsed wrapper seconds | Source/test stable | Raw log |
| --- | ---: | ---: | ---: | --- | --- |
| fix1-i1-red | 1 | 1 | 0.152282 | True | `bi1-logs/fix1-i1-red.log` |
| fix1-i1-green | 1 | 0 | 0.156099 | True | `bi1-logs/fix1-i1-green.log` |
| fix1-i2-red | 2 | 1 | 0.175232 | True | `bi1-logs/fix1-i2-red.log` |
| fix1-i2-green | 2 | 0 | 0.164686 | True | `bi1-logs/fix1-i2-green.log` |
| fix1-cover-green | 18 | 0 | 54.774820 | True | `bi1-logs/fix1-cover-green.log` |

Exact child commands (environment above):

- `fix1-i1-red`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_staging_writes_preserve_foreign_targets -v`
- `fix1-i1-green`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_staging_writes_preserve_foreign_targets -v`
- `fix1-i2-red`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_publication_reserves_directory_growth_before_each_link tests.test_resource_inventory.ResourceInventoryTests.test_publication_transfers_one_inode_and_accounts_directory_growth -v`
- `fix1-i2-green`: `.venv/bin/python -m unittest tests.test_resource_inventory.ResourceInventoryTests.test_publication_reserves_directory_growth_before_each_link tests.test_resource_inventory.ResourceInventoryTests.test_publication_transfers_one_inode_and_accounts_directory_growth -v`
- `fix1-cover-green`: `.venv/bin/python -m unittest tests.test_resource_inventory -v`

The two focused RED groups contain4 and5 failing adversarial subcases respectively; none was an import or environment failure. Focused GREENs are1/1 and2/2. Covering `tests.test_resource_inventory` is **18/18 passed**, 54.695 unittest seconds. No legacy resource-provision or broad gate was repeated because no shared earlier source changed. Scoped `git diff --check` and staged `git diff --cached --check` passed; the staged list was exactly the two authorized files.

The covering gate repeats the required actual fresh-child RSS checks with W16MiB, cache4MiB, hash/read buffer1MiB and supplied allowance256MiB:

| Phase | Small child peak bytes | Large child peak bytes | Large minus small bytes |
| --- | ---: | ---: | ---: |
| scan | 46235648 | 51216384 | 4980736 |
| stage | 45875200 | 52379648 | 6504448 |
| read | 45694976 | 53051392 | 7356416 |

All peaks remain below256MiB and all count-growth differences below32MiB. The prior explicit raw-surrogate filesystem feature limitation remains unchanged; escaped surrogate stream/SQLite coverage still passes. No other concern remains identified within this scoped fix; the fresh controller re-review is still required before BI2.

### Distinct FIXROUND1 source manifest

Fix source count: **89**. Fix source digest: **`0b22f1c2527fb3dc0a5c7523aecd8adb3b6c7932174c0ab54bbe1ab35874df53`**. A post-commit comparison of the complete current source/test set equals the covering gate's after manifest. The independent file `bi1-logs/fix1-source-manifest.json` records this fix commit/digest/full manifest; the original initial manifest remains intact. Digest computation/input set is identical to the original report.

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "184ce73de7cd82d1f0aae86297d0a08c3ba8b9e4e8d526df16eaf92cf05dc0ee",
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
  "src/rilo/resource_provision.py": "29f32eeb5274471be6e5c4ea5643e19aa934a15367e12852c80000833c0ea5da",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "5aefea0fcc632ff38a44e009f96b20f0436df8c79bc6a02145765121e1bbb1c2",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "74140b0f1afe7abfedd5d19c18e948d8f4785aed257bab78b0927d673245b909",
  "src/rilo/trajectory_execution_scope.py": "a98dd4a6b5f240fdc7213057d04f216c40ef9f8ab9820d4e5eb1f7e4f7e8394e",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "058482127ffd6be43b8a73dd4543e78a5ccc94021fb4b60547b7280fa9c3775f",
  "src/rilo/trajectory_protocol.py": "7efe36f3b0c9345e55a31dd44e01b4d0e717480a507fc7809dcfc38713b8b414",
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
  "tests/test_resource_provision.py": "a6f19fd616d426475e015ea76ff67f53e149003930d8e522717cc83d9f999fec",
  "tests/test_results_first_execution.py": "64a059b0f4a7df3e0667039dcd16836dcf9735aeb20430662e7b8e6a06e5fa05",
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
  "tests/test_trajectory_protocol.py": "29dfe409462fad4d81cde08b6e441c5d5297739d88c11fbc5fcf12b5dc09d8f1",
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```
