# BI3 task-scoped source review

**Spec Compliance: Issues found.**

**Task Quality: Needs fixes.**

Exact finding counts: **Critical 0; Important 2; Minor 0.** The two Important findings concern predecessor backing-stream interception. They do not allege changed scientific arithmetic or a successful unauthorized publication.

## Reviewed identity and scope

This is a static review of the frozen, uncommitted nine-path BI3 source/test candidate whose complete 90-file source/test digest is `99cc3f8e4722cb17297206d89a607c2e28a583f53f44167546ea40dc9a1ba5bd`. True source-task BASE is `1e4d066949d4fafb6a410e733b665bf17d30ac88`; current HEAD `049e6aa2dece488a7f06e700c19f4433a519f5a6` is coordination documentation. No eventual source commit has been reviewed or accepted here.

I read the review brief first, the complete task brief, the canonical bounded-resource-inventory design including the R71 chain correction, and the complete provisional implementer report. I inspected the package stat and all hunks for reporting.py, resource_provision.py, trajectory_evidence.py, trajectory_profiles.py, trajectory_report_inputs.py, trajectory_report_read.py, and the three changed/new test files. The first combined tool response was truncated; subsequent bounded reads recovered the omitted material. I did not generate another diff or inspect git history.

This was static only. I ran no tests, discovery, actual science, report production, audits, registry operations or ID allocation; I changed no source, test, index, HEAD or branch. Only this review report was written. Root-supplied verification of the completed focused/covering logs, complete manifests, preservation checks and historical identity is evidence supplied to this review, not checks rerun by this reviewer.

## Important findings

### I1 — FIELD flat verification precedes provision-chain ownership

**Locations:** `src/rilo/reporting.py:62–65`, `src/rilo/reporting.py:112`, `src/rilo/reporting.py:138–141`; related recognizer `src/rilo/trajectory_report_inputs.py:142–171`.

`_retained_report_closure()` calls `_prebind_resources(manifest['references'])` and immediately verifies every flat reference. That prebinding recognizes standalone `resource_inventory_v2` descriptors and `trajectory_protocol_v3` declarations; it does not establish a FIELD `resource_provision_v2` chain from its matching FIELD configuration. FIELD configurations are collected only later, and the provision root is registered still later in the per-declaration semantic loop.

Consequently, take a FIELD report with a valid homogeneous two-provision history, distinct old/current backing streams, the current provision root and current descriptor in its flat closure, and the matching FIELD config in its declared input graph. Insert the predecessor's backing reference before its owner in the flat list. At the first verification loop the predecessor backing is absent from the standalone/current descriptor map and there is no registered chain root. `_resource_reference()` returns false. The cold route reaches `_verify_reference()` → `file_hash()` → `Path.read_bytes()`; the owned route reaches `report_read.bytes()` → `_raw()` → `stream.read()` without a size. Subsequent rejection cannot undo that allocation. Whether later semantic traversal rejects or notices the extra flattened reference does not satisfy the required pre-read interception.

**Impact:** a forged flat FIELD input can materialize an inventory stream proportional to alias count despite an exact resource owner being available in the input graph. This misses the task's backing-before-owner contract and the R71 extension to predecessor children. It is an unbounded read before validation failure, not merely missing test coverage.

**Narrow fix:** derive and validate the matching FIELD config/provision root in a tentative, bounded prebinding phase before the generic flat-reference verification loop. Replay exact chain validation for identified children and reject their extra flat appearance without generic byte reads. Preserve rollback on failed owner recognition and do not grant authority from a filename, a provision-shaped object, or a config-hash match alone.

**Post-gate regression to run:** build a valid FIELD-owned two-link provision2 history with different backing paths; include only its explicit root/current descriptor in the valid flat baseline; then insert the previous descriptor's `records` reference before the owner. Run both cold and owned FIELD closure under the existing whole-stream-read trap. Require an integrity/schema rejection with no unsized backing read and no installed authority from a failed enclosing owner. The new FIELD test at `tests/test_trajectory_report_read.py:122` checks a standalone descriptor/current backing, so it does not exercise this case.

### I2 — direct pinning bypasses the ancestor backing guard

**Locations:** `src/rilo/trajectory_report_read.py:110–120`, with the unchanged direct caller `src/rilo/trajectory_report_read.py:143–153`; contrast the new membership interception at `src/rilo/trajectory_report_read.py:282`.

The new `_raw()` guard checks only `records.path` values stored in `_resource_inventories`. Under the intended root-only chain representation, that map contains standalone descriptors and the current descriptor, not each predecessor descriptor. `bytes()` handles the omitted ancestors through `_resource_reference()`, but `pin()` calls `_raw()` directly. `read_input()` uses `pin()` as well.

After successfully registering a two-provision root whose old and current backing paths differ, `reader.pin(previous_backing_path)` therefore reaches the unsized `stream.read()` in `_raw()`. The backing is already a known typed child of a fully validated chain. It can also become an ordinary dependency through `_record()` if the read succeeds. A subsequent JSON-input parse error or barrier check occurs after the large allocation.

**Impact:** known predecessor backing streams retain a generic whole-file read route, contrary to the explicit `_raw`/reference-hashing interception requirement. The new direct raw-reentry test only invokes `bytes()` for a current/standalone descriptor, so it does not cover this route. The existing length-35 chain fixture copies one descriptor's backing reference into every chain link; it does not distinguish current from predecessor backing paths for this guard.

**Narrow fix:** make the common raw/pin boundary reject or route every known backing child, including ancestor children found by the bounded typed-chain metadata lookup, before opening it for an unsized read. Keep lookup state constant in chain length; do not populate a growing ancestor map. Preserve ordinary pin/hash/path behavior for unrelated inputs.

**Post-gate regression to run:** prepare/reprovision two genuine v2 receipts with distinct backing paths, register the latest via `reader.resource_provision(latest, config=config)`, and call `reader.pin(old_records['path'])` (also `read_input()` if desired) under `forbid_inventory_materialization()`. Require an `IntegrityError` before the trap sees `read(-1)` and assert the old backing was not added to `_dependencies`/`_paths`. This is a static control-flow finding; no reproduction was run during the full gate.

## Strengths and covered requirements

- The R71 adapter uses the existing strict cold chain validator, disk-backed cycle state, adjacent-chain checks and a constant-state digest of exact references plus full immutable identities. It retains explicit roots/current descriptors rather than per-ancestor generic values or per-alias dependencies.
- Standalone inventory registration validates complete backing bytes and semantics. Cold `result()` and owned barriers replay typed obligations; nested views carry expected fingerprints and config identity. Byte-identical replacement and hardlink-output tests test a material integrity boundary.
- Registration follows successful typed validation. The direct failed-root-pin repair restores earlier inventory registrations and removes newly installed pins; the owned validator frames roll back their new resource registrations after an enclosing validation error. Tests cover invalid protocols, bad merge fingerprints, and prior-versus-new inventory state.
- Output protection visits typed child inodes against a bounded target set, including historical measurements and descriptor/backing files. It does not promote observed payload aliases or storage roots into scientific dependencies. Mutable observed payload content remains accepted historically.
- The seven fresh-process RSS modes exercise prepare, reprovision, cold reading, FIELD and trajectory physical boundaries, and cold/owned report closure with 1,000 versus 20,000 entries. The nonrecording capacity seam avoids the earlier mock-retention artifact while real capacity checks execute. Absolute RSS and growth assertions are retained.
- The 26 saved-batch test retains chunks, hardlink aliases and sort scratch, independently totals unique inode sizes, exercises genuine shortage stopping through the owner boundary, and checks RF5 sample tampering independently of inventory observations.
- Public provision/reference/report wire shapes remain unchanged. The new hook validates exact owner type and boolean flags, maintains cold legacy dispatch, and preserves the strict initial protocol/gate/seal provision equality. No RF6/RF7 future schema or execution-release behavior is implemented.
- Failure evidence is reported honestly: intermediate GREEN-labeled failures and the ancillary RED harness error are not presented as successful gates. No unexpected output was identified from the static test additions; supplied completed-log evidence distinguishes allowed RSS diagnostics and the existing surrogate-filesystem diagnostic.

## Requested file/interface coverage

The declared inventory hooks, root maps and `_ClosureView.resource_inventories` are present. The R71 provision hooks/maps and `_ClosureView.resource_provisions` are also present. Receipt-reader propagation reaches `_read_stage_v2()` through the private `_validate_resource_receipt(..., report_read=...)` wrapper while retaining the public receipt signature.

`src/rilo/trajectory_protocol.py` has no BI3 hunk. The focused unchanged-contract check confirms `_validate_protocol()` already forwards `report_read` into `_read_resource_provision()` at lines 189–193 and marks the result nonreusable. Because BI3 activates that exact hook, a textual change to this file is not required to supply the requested behavior. Its null/legacy/version dispatch and initial binding were not relaxed by this diff.

`tests/test_bootstrap_samples.py` has no BI3 hunk. The source patch leaves RF5 implementation and its existing tests intact, the supplied covering evidence includes that module, and the new integration test adds a saved-sample tamper assertion after typed inventory closure/barrier validation. I found no missing behavior solely from this plan/file-location discrepancy. The final-source full-gate result still remains a separate required check.

## Focused outside-hunk / outside-diff checks

1. **Protocol forwarding risk:** inspected the unchanged protocol validation dispatch/forwarding around `trajectory_protocol.py:164–245` and related report-read arguments. Confirmed the preexisting exact hook is consumed by BI3; no protocol-file change is necessary for that contract.
2. **Whole-file verification risk for I1:** inspected `trajectory_evidence.verify_file`, `reporting._verify_reference`, and `provenance.file_hash`. Confirmed cold generic verification ultimately uses `Path.read_bytes()`; this is why ordering before generic verification matters.
3. **Direct raw caller risk for I2:** inspected the cut-off report-read methods `pin`, `read_input`, `json`, `_validated` callers and their pin/byte boundaries. Confirmed `pin()` reaches `_raw()` directly and does not call `_resource_reference()` first.
4. **FIELD ownership/order risk for I1:** inspected the cut-off remainder of `_retained_report_closure()` and the named `retained_field_report_fixture` construction. Confirmed FIELD config-role processing and typed provision registration occur after its first reference-verification loop; the new fixture exercise adds only standalone descriptor coverage.
5. **Chain recognition semantics:** inspected the small unchanged `_read_reference`, `_v2_outer`, and `_v2_header` definitions adjacent to the adapter. Confirmed strict root/header checks are available and that a provision's inventory descriptor is bound to its deterministic path. The two findings do not rely on weakening those checks.

No unrelated file crawl, broad branch review, or reimplementation review of accepted BI1/BI2/RF5 was performed.

## CannotVerify and retained limits

- **Pending full gate:** full discovery was explicitly running for this review. I cannot certify its final exit, final-source complete test count, final RSS measurements, or post-gate source/test stability. Supplied 165-test covering evidence is on the pre-final-fix digest; the supplied 41-test focused GREEN7 is on the reviewed digest. They are not substituted for final full discovery.
- **Final committed identity:** no source commit exists in the reviewed snapshot. Root must byte-compare both the reviewed source patch and complete candidate patch against BASE..eventual-source-commit and verify the identical 90-file manifest before attaching any revised approval to that commit.
- **Finding reproductions:** both Important findings above are static. Their exact post-gate inputs/assertions are supplied; no focused reproduction was permitted during the sole compute owner's full gate.
- **Finite memory evidence:** 1,000/20,000-entry and 1/35-chain fixtures support their measured bounds under fixed roots and workspace. They do not prove arbitrary-input/runtime bounds or an atomic filesystem snapshot, and they do not cover the two interception cases above.
- **Downstream release:** actual results-first execution, RF6/RF7 completion, future mutable resource-head adoption, and parent Task8 whole-branch acceptance remain outside this review and held.

The existing trajectory initial-acquisition `InventoryResourceError` versus `TrajectoryResourceStop` classification observation and parked H1 inherited-relative-root ordering remain unchanged outside-diff observations for controller/final triage; neither is counted as a BI3 finding here.

**Final task verdict: Needs fixes — 0 Critical, 2 Important, 0 Minor.** Do not close BI3 or begin downstream source/execution work until the full gate exits and these findings are adjudicated and resolved against an exact reviewed source identity.
