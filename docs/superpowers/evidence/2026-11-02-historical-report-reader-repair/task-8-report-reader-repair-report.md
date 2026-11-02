# Task8 R1 historical report-reader source deliverable

Current handoff: review fix round1 is complete on source `47b5297` / renderer `d5569c2077b9081a1736c390693058ebbfb6ba949d2ecd1224ac9e5ef20656c6`; see the appended round1 section. The original delivery narrative and source24a gates below are preserved historical, pre-fix evidence.

Durable evidence home: `docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/`. The 25 committed handoff artifacts live here; byte-identical ignored working copies remain in `.superpowers/sdd/2026-11-01-paired-training/` until workflow cleanup. Historical command, script and log path values are preserved unchanged.

Status: DONE for source deliverable R1. Final focused, covering, full and preservation gates passed on the frozen renderer source. Fresh controller-routed source review and actual release remain separate subsequent steps. No actual report, audit, recapture, allocation, science, source82 rewrite or release record 003 was performed.

## Implementation and boundaries

`_ReportReadScope` owns decoded administrative JSON and completed typed proof authority for one call. Each public assembly/load/build/audit opens a fresh owner; the private `None` loader/assembly remain fully cold comparison routes. Direct public unfinished, protocol, recovery, receipt, task, terminal and curve readers remain cold. Builds and audits retain the owner through rendering and final integrity checks, with all barriers inside their existing timers.

The owner pins the exact bytes supplied to the existing parsers, detects changed file identity during reads and across reuse, binds complete reference declarations/expected kind/mode, and rejects incomplete cycles, closed owners and foreign proofs. File-key and inline protocol proofs are distinct; inline content is bound in full. Relative artifact dependencies are resolved in the validator's explicit root. Dependency keys are interned per owner; immutable proof sets share these keys. Proof payload projections use immutable canonical bytes; detached dictionaries cannot mutate retained authority.

The same canonical envelope body is shared by `artifacts._read` and `_read_from_bytes`. Private task/terminal/curve/evidence adapters retain numerical validation and load every existing array on a cold semantic pass. `_load_arrays` itself remains unchanged and still hashes the exact buffer supplied to NumPy; the owned adapter records and checks expected array hashes and path identity on both sides of that loader. Cold curve/evidence validators retain public helper dispatch, preserving the established injection boundary used by the defensive cycle test.

Owned unfinished validation retains the existing exact frozen closure comparison, shape/membership/row checks and false eligibility requirements. Its completed `_ClosureView` includes normalized references, roots, canonical admission projections and FIELD role/root contexts. Merging checks the same cross-context conflicts and clears pending entries only when corresponding verified context exists. Stage status and ownership are checked on every use, and the outer frozen index membership comparison remains exact. The deferred-order algorithm is unchanged; its owned byte reads use the same expected references. No H1 namespace/discovery repair is claimed.

Every opaque protected/sealed/pilot/parent protocol route, protected qualification read and completed-suite snapshot/table path is marked nonreusable before the opaque call. The owner propagates that mark to all enclosing frames; an enclosing unfinished read has `proof=None` and repeats full validation next time. Reusable child proofs cannot promote a nonreusable parent. These opaque routes retain their old cold guarantees and have no once-per-operation timing promise.

## Captured dependencies and guards

- Unfinished proofs: snapshot envelope, protocol and its transitive proof dependencies, archived marker/journals/observation bytes, terminal row envelopes, every task/curve/terminal envelope and array, and the complete finalized closure/context view.
- Protocol proofs: full protocol content and mode, provenance/dependency/environment document, allocation/admission raw arrays/envelopes, all immutable decision records and nested historical snapshot comparisons, selection/trials, prior receipt dependencies, finalization evidence, and v2 recovery binding. Live owned validation rejects.
- Stage/receipt proofs: exact raw envelope, durability/array validation, producer attempt and pointer ownership, required derived finalization seal, exact seal-bound journal transactions, forbidden `.overrun` marker, and path/inode/namespace checks. Missing, replaced or corrupted seals cannot be refreshed into new expectations.
- Recovery proofs: original prospective admission, exact actual record strings, amendment, old input/audit/manifest, source documents/manifests, allocation and allocation-binding bytes. Frozen inventory is validated as content/arithmetic; mutable origin paths are not adopted as dependencies.
- Operation accounting: protocol/stage dependencies, source evidence when required, every archived journal and owner/config/accounting validation. Origins remain descriptive strings.
- FIELD/admission/deferred reads: each declared JSON/JSONL/envelope/member/output uses its declared expected reference through the explicitly passed owner. Existing parser behavior and contextual projection are preserved.
- Every dependency recheck rehashes bytes and checks pinned file identity; proof hits do not waive hashing. Pinned input/derived-file location guards, exact validator path-resolution observations and absence guards are rechecked at proof use and final barriers. Resolution-only guards do not freeze content, existence, mtime or inode: an absent/recreated descriptive root and ordinary pointer-content changes remain valid; redirection to another resolved namespace rejects. Output protection retains canonical roots and full references, including symlink/hard-link checks before writes and after rendering.

The JSON LRU is limited to 64 MiB measured recursively over retained decoded Python objects and key metadata, counting shared identities once within each measured object. An overlarge document is not retained; eviction merely causes a safe reparse. Curves, tasks, rows and arrays are not retained in that LRU. Proof payload projections and interned dependency metadata are separate from this decoded-JSON budget. This is a retention policy, not an unmeasured claim about actual run2 peak memory or actual reporting speed.

## TDD and integration evidence

The first implementer supplied a genuine behavioral RED on the original source: `test_unfinished_validation_once_per_assembly` failed `AssertionError: 4 != 1` in 0.113s. That evidence and the original blocked handoff are retained verbatim in `task-8-report-reader-initial-handoff.md`. No production changes preceded that RED; this implementation continued from it.

The new `ReportReadScopeTests` contains the ten required named behavior tests, a bounded/defensive JSON retention test, and three parser/resolution regression tests (14 total). It uses temporary, real tiny evidence graphs, never actual run2 as a fixture. Observed assertions include:

- One full unfinished `_validate` call for the single-snapshot public assembly.
- Two total full unfinished validations for the shared current/old recovery graph, one for each unique snapshot; the actual recovery validator executes once. Cold and owned canonical tables/references/roots are equal.
- Build validates once, its fresh audit validates again, and two direct reads validate twice more. Opaque sealed ancestry produces no unfinished proof and repeats full validation on both calls.
- Corruption of task/terminal/curve arrays, terminal row or archived journal fails proof reuse, final barrier and a fresh cold read. Seal/overrun changes below an unfinished parent invalidate both child and parent authority.
- Expected kind, sealed mode, reference shape, namespace and imported FIELD/admission contexts retain their checks. Typed/flat orders preserve full supported closures. Closed/foreign/in-progress reuse fails; exported payload mutation is harmless.
- Input replacement during an open read and changed input-directory resolution fail. Evidence mutation during rendering cannot publish a manifest/passing report receipt; a fresh audit similarly rejects.
- Post-proof symlink/hard-link output aliases reject. Later unreferenced files and live-origin journal changes leave all seven scientific output hashes and reference lists unchanged while producer/discovery/RNG/bootstrap entry points are forbidden.

Self-review found a plain-reference schema gap: after a valid protocol proof, an added unexpected field was accepted by the owned JSON reader. The new assertion failed `AssertionError: ValueError not raised` in 0.125s (`task-8-report-reader-schema-red.log`). Strict plain-reference shape checks and full-declaration proof keys repair it; the final focused suite includes the regression.

Initial affected integration passed 90 tests in 175.473s (`task-8-report-reader-integration.log`). The first stable covering attempt on source `7c99c46` / hash `ae21d270…` ran 226 tests in 221.234s and failed exactly `test_forged_content_addressed_chain_gaps_cycles_and_missing_arrays_reject`: `IntegrityError not raised`. Its public `load_curve_chunk` patch was bypassed by the cold private helper dispatch. The source remained unchanged during this failed gate; full did not run. The complete failed log, manifest and summary are retained as `*-attempt1.*`. Commit `71be919` restores cold public helper dispatch; that existing regression plus all 11 new tests passed 12/12 in 6.636s (`task-8-report-reader-cold-dispatch-green.log`). No test was weakened or numerical check changed.

The pre-correction source `71be919` then passed covering 226/full 472 with unchanged source hash `f2b260…`; these complete logs/manifests are retained as `*-attempt2.*`, not represented as final evidence. Continuing the focused dependency review found two precise remaining boundary gaps: `json.loads(bytes)` accepted UTF-8 BOM/UTF-16 documents rejected by the cold UTF-8 text reader, and semantic root/attempt-pointer `Path.resolve()` observations were not bound when no file content at those locations was consumed. Three genuine behavior tests failed with four expected missing-exception assertions in 0.202s (`task-8-report-reader-parser-guards-red.log`).

Commit `5b33228` uses UTF-8 decoding before the existing strict JSON parser and routes those exact namespace observations through the explicit owner guard ledger. It covers relative-reference roots, unfinished/operation/receipt owner roots, recovery protocol/prior-stage roots, producer-attempt pointers and FIELD roots. Validators use the resolution returned by the owner, avoiding a second unbound filesystem observation. The guard binds only resolution, preserving cold acceptance of an absent/recreated descriptive root and ordinary pointer-content changes. The complete 14 reader tests plus 12 existing FIELD/admission tests passed 26/26 in 9.433s (`task-8-report-reader-parser-guards-green.log`). The dependency review then settled before the final source freeze.

## Final gates and preservation

`task-8-report-reader-gates.py` runs the required focused, covering and full commands with the locked `.venv`, `PYTHONDONTWRITEBYTECODE=1` and all five specified numerical thread variables set to 1. Before and after each command it checks the full 78-file renderer manifest. `task-8-report-reader-gates.json` records exact commands/environment/counts/elapsed/exit and source stability; individual logs retain complete unittest output.

Final source candidate is `5b33228`, renderer manifest hash `24a773671fee547e03229ee7603dfc9d79c874a6c2deb5a4ecfd590531ff4807`. `task-8-renderer-source-manifest.json` is separate from the archived science82 manifest. The scratch `task-8-report-reader-preservation.py` adapts only the obsolete live-source equality in the old final verifier: it validates archived science82 against its existing amendment binding and all 76 original git blobs, compares live source with the new renderer manifest and union 001/002 allowlist, and checks unchanged nonallowlisted files and unchanged producer/unrelated AST bodies inside adapter files. It retains the original historical/stopped/registry/inventory/config/storage checks, adds primitive frozen input/snapshot/reference hashes, and leaves all actual metadata unchanged.


All three final logs are pristine: no failures, errors, warnings or tracebacks. The source manifest matched before and after every gate. The tests were serial in the single compute window; no actual report/audit was used as a gate.

| Gate | Tests | unittest seconds | Wall seconds | Exit |
| --- | ---: | ---: | ---: | ---: |
| focused | 14 | 6.597 | 7.219 | 0 |
| covering | 229 | 243.346 | 244.026 | 0 |
| full | 475 | 355.843 | 356.634 | 0 |

Exact commands (also recorded structurally in the gate summary):

```sh
env MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m unittest tests.test_trajectory_report_read -v
env MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -p 'test_traject*.py' -v
env MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -v
```

The read-only preservation command, run after the full gate, was:

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python .superpowers/sdd/2026-11-01-paired-training/task-8-report-reader-preservation.py
```

It exited 0 in 11.734s. Complete output is `task-8-report-reader-preservation.log` and structured evidence is `task-8-report-reader-preservation.json`. Results:

- All 85 historical items and the old execution summary, 17,355 stopped paths, append-only registry allocation, and all 17,476 frozen inventory entries are preserved.
- The archival science manifest remains SHA `dc9440be0d1bf12438db37abd72d63545e22364d08c722a78b218b2193609f68`, bound by the existing amendment. Its 76 entries exactly match original git commit `f63438eae583f3c07492cf5202f57297434a25ab`, yielding science identity `82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055`.
- Current renderer identity is the separate 78-file manifest `24a773671fee547e03229ee7603dfc9d79c874a6c2deb5a4ecfd590531ff4807`. The delta from BASE `12c0e0fba54a5df2819bbae5d5a8e36d944b22f3` is exactly the 11 allowlisted source/test files below. All other source/test/config/dependency files match BASE; 128 producer/unrelated definitions in the adapter files retain identical AST bodies. This preserves the five mathematical files, maps, tuning, engine, statistics and execution/resource-owner modules.
- Actual input SHA `8f416ff52fc2f8e760c0e9e59922de8c0da43063bc4468bb0da06d6fb2b27e6c`, snapshot SHA `bf1d31d6814e4c949e93753e350e4d30183f310a84d9726b313453f3a80a0d5f`, and all 39,995 input reference hashes match. The snapshot retains 576 rows, completed suite ID 6000000, false observation eligibility, and null protected protocol/qualification. No scientific denominator or eligibility was promoted.
- All four actual recovery configurations validate strictly; all seven current/draft configurations validate under their existing draft rules. None was edited.
- Observed retained bytes are 813,951,035 prior + 778,725,038 corrected = 1,592,676,073 of 8,589,934,592. This is 504 bytes above the narrative post-stop baseline because the existing 504-byte `preservation-after-report-stop.log` was published after that older measurement; it is itself preserved and is still the newest actual file. No new actual report or metadata file was written in this source seat.
- The old `metadata/final-verify.py`, all failed publication evidence/logs, actual tracked metadata/configs/stores, and existing source82 evidence remain unchanged. `git diff --check` passes.

No unresolved R1 issue was found in the completed self-review. Actual run2 speed and process peak memory are intentionally unmeasured here and must be established by the separate reviewed operator run. The known Important H1 issue remains parked under its existing canonical-reference/schema-owned-root contract.

## Files and commits

Source/test changes are exactly: `src/rilo/artifacts.py`, `src/rilo/reporting.py`, `src/rilo/trajectory_artifacts.py`, `src/rilo/trajectory_evidence.py`, `src/rilo/trajectory_protocol.py`, `src/rilo/trajectory_recovery.py`, `src/rilo/trajectory_report_inputs.py`, new `src/rilo/trajectory_report_read.py`, `src/rilo/trajectory_reporting.py`, `src/rilo/trajectory_unfinished.py`, and new `tests/test_trajectory_report_read.py`.

- `7c99c46`: `fix: reuse validated historical evidence within each report operation`.
- `71be919`: `fix: preserve cold artifact reader dispatch in shared validators`.

- `5b33228`: `fix: bind historical path resolutions and preserve JSON decoding rules`.

This report, the retained RED and earlier gate outcomes, the final manifest, gate runner/logs/summary and preservation verifier/log/summary are committed together as the source-review handoff evidence. The report commit changes no renderer source bytes. Existing source82 evidence, producer admission, scientific schemas, configurations, dependencies, mathematics and execution/resource ownership are outside the change. H1 remains parked and disclosed. Actual report/audit/regeneration timing and memory acceptance remain the controller's separately held operator task after a fresh source review and administrative release record 003.


## Review fix round1 — R1-I1

Status: DONE for this fix round; fresh controller-routed scoped re-review remains pending. FIX_BASE is `a8a0b3d5086ad3739a7909cc269ec80b607992a3`; source fix commit is `47b52974a59297ad0907d8ab0dbf35538513bae0`. The original full reviewer verdict/reproduction and inherited-H1 comparison are retained verbatim in `task-8-report-reader-source-review.md`. Its Important R1-I1 finding supersedes the original delivery's self-review conclusion above. Earlier source24a results remain pre-fix evidence, not current verification.

The tentative `_deferred_order` pass now uses the existing cold `_absolute_reference`, `verify_file` and `_evidence_value` helpers. Planning may examine a citation that a subsequently verified FIELD/admission owner excludes; those speculative bytes and path-resolution observations no longer enter the operation ledger or active proof frames. The authoritative `file`/`result` traversal still performs expected-hash, parser, namespace and contextual/semantic validation through the explicit owner. No dependency/guard is removed or rolled back; independently authoritative reads remain recorded. Proof rechecks and final barriers are unchanged. The existing deferred ordering algorithm and inherited H1 behavior are unchanged; no framework or scientific change was introduced.

Two actual-shaped regression tests were added. FIELD uses a canonical existing/hash-matching contextual citation, a JSONL wrapper and a schema-owned retained graph. Its cold/owned closures and roots match before and after the citation changes; the excluded citation cannot block the final barrier. A separate authoritative read of that same citation still makes its later mutation reject, and mutation of a retained FIELD output also rejects. Admission uses actual raw/canonical TRAJ decision records and archived document resolutions reached through a deferred wrapper under a real frozen unfinished snapshot. Changing only the existing contextual original documents preserves closure/roots, immutable proof view, final barrier and reuse with one unfinished semantic validation. Mutating the retained archived document invalidates reuse, barrier and the direct cold reader.

Genuine RED ran before the source fix: two tests in 0.338 seconds, exit 1, with exactly two expected `IntegrityError: immutable evidence hash/path mismatch` errors. FIELD failed at the post-mutation barrier; admission failed at unfinished-proof reuse. Both had already passed closure/root equality and exclusion assertions. Raw output, including unittest formatting, is preserved byte-for-byte in `task-8-report-reader-round1-red.log`.

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_field_contextual_mutation_does_not_enter_authoritative_barrier tests.test_trajectory_report_read.ReportReadScopeTests.test_admission_contextual_mutation_preserves_unfinished_proof -v
```

Focused affected GREEN passed 44 tests in 66.185 seconds, exit 0: all 16 reader tests, all 12 existing deferred FIELD/admission tests, and all 16 reporting integration tests. Complete output is `task-8-report-reader-round1-green.log`.

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest tests.test_trajectory_report_read tests.test_trajectory_execution_recovery.HistoricalAdmissionClosureTests tests.test_trajectory_reporting -v
```

The source then settled and was committed before the new serial gates. `task-8-renderer-source-manifest-round1.json` contains all 78 current source/test files; its canonical hash is `d5569c2077b9081a1736c390693058ebbfb6ba949d2ecd1224ac9e5ef20656c6`. `task-8-report-reader-round1-gates.py` preserves the earlier gate commands/environment and writes separate round1 outcomes. The manifest matched before and after every gate. Full discovery followed successful covering serially; no source edits occurred. All passing logs are free of failures/errors/warnings/tracebacks.

| Gate | Tests | unittest seconds | Wall seconds | Exit |
| --- | ---: | ---: | ---: | ---: |
| focused | 16 | 7.673 | 8.452 | 0 |
| covering | 231 | 217.829 | 218.645 | 0 |
| full | 477 | 342.482 | 343.112 | 0 |

Exact commands/environment and elapsed/exit/source-stability results are recorded structurally in `task-8-report-reader-round1-gates.json`; raw logs are `task-8-report-reader-round1-{focused,covering,full}.log`.

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python .superpowers/sdd/2026-11-01-paired-training/task-8-report-reader-round1-gates.py
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python .superpowers/sdd/2026-11-01-paired-training/task-8-report-reader-round1-preservation.py
```

These round1 gates and preservation results are historical as-of the unchanged source candidate before the results-first documentation revision. The original85 preservation passed before the controller released user-authorized blueprint edits; that evidence is neither rerun nor rewritten after those edits. The subsequent user policy supersedes prospective wall-clock caps, with implementation routed separately by the controller.

The config-aware read-only preservation verifier differs from the preceding verifier only in round1 manifest/summary/output filenames. It passed with exit 0 in 9.701 seconds after the full gate. Complete evidence is `task-8-report-reader-round1-preservation.{py,json,log}`. The 85 historical items/old summary, 17,355 stopped paths, append-only registry identity, 17,476 inventory entries, all 39,995 frozen input references, input8f416f and snapshotbf1d31 primitive hashes are preserved. The snapshot remains 576 rows, suite6000000, false observation eligibility, null protected protocol/qualification. All four actual configurations and seven draft/current configurations validate under their existing modes. No actual files or configurations were changed by this source seat.

Archived science remains all 76 original git blobs bound to science82 and the existing dc9440 manifest; the new 78-file renderer identity is separate. The true source baseline remains `12c0e0fba54a5df2819bbae5d5a8e36d944b22f3`; the union amendment allowlist still bounds the 11-file original R1 delta, and this fix adds changes only to `trajectory_report_inputs.py` and its new reader test module. Nonallowlisted source/test/config/dependency files and 128 producer/unrelated AST bodies remain unchanged. Storage remains 813,951,035 + 778,725,038 = 1,592,676,073 bytes; the prior report explains the already-existing 504-byte historical log difference. The old actual verifier/failed publication logs remain intact.

All round1 evidence lives durably beside this report, with byte-identical ignored scratch copies. Original manifests/logs/outcomes are retained without alteration, and historical paths inside commands/logs are not rewritten. No actual report/audit, recapture, allocation, science or source82 rewrite was performed. No new unresolved R1 issue was found in this fix's self-review; H1 remains disclosed and unchanged. Actual publication and prospective execution policy remain controller-owned; original timing-policy statements above are historical and do not override the user's subsequent policy instruction.
