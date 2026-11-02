# BI3 fix round 2 scoped re-review

**I1 — ADDRESSED.** Direct FIELD and nested view adoption now include resource registrations, contexts, pending entries, references, bootstrap obligations, and roots in one rollback path. Independent new fix breakage: **Critical 0; Important 0; Minor 0.** The scoped verdict is **all addressed; no open Critical or Important finding**.

## Reviewed identity and evidence

I reviewed the supplied `db186a190c7782618c0e64320c8ba952af27ff06..1678c4b3e4fad28ec7a7e6f972f599490eb5d49b` package once (22,996 bytes, one commit, three files), the task brief, R71/R77 in the canonical design, the verbatim round-2 I1 finding, the previous scoped review, and the complete FIX ROUND2 report appendix. I inspected the changed functions and only their immediate unchanged call/registration boundaries needed to judge rollback and retry. This is not a fresh review of addressed I2, R76, or pre-read/fingerprint behavior.

The supplied evidence records focused 3/3 and affected 105/105 passing on the same stable 90-file source digest `a3a87639059c5330d81d530d435b7293eced67eaa0bb5194031f819b11345beb`; the root independently checked the command/output lines, history, and source manifests. I did not rerun suites or perform a new reproduction. Those finite gates support the scoped judgment; they are not a final integrated RF7 full-discovery pass.

## I1 — ADDRESSED: caller-level FIELD and nested rollback

[reporting.py:221](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/reporting.py:221) now returns the validated `bindings._validated_view()` alongside contextual references and roots. It no longer merges typed roots into the caller before the caller checks contexts. `bindings` is a separate cold `EvidenceClosure` at line 64; the enclosing report reader's typed scope therefore receives no root from that tentative FIELD walk.

[trajectory_report_inputs.py:225](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_inputs.py:225) combines the resource view with the FIELD contextual references/roles and calls `_adopt_view`. The latter saves only touched closure entries, begins an outer resource-registration transaction, replays typed resources, checks admission and FIELD contexts, retains references, adopts bootstrap obligations, and updates roots inside the same `try` block at [trajectory_report_inputs.py:413](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_inputs.py:413)–449. On any exception, it restores preexisting map values and removes only new roots. The scope's `_resource_registration()` restores typed registrations and resource pins on exception; its nested use by `_merge_resources` does not commit past the enclosing transaction ([trajectory_report_read.py:273](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_read.py:273)–289, [trajectory_report_inputs.py:451](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_inputs.py:451)–477). The touched keys cover resource root paths and the view's current descriptors; `_merge_resources` requires each current descriptor in the view before accepting a provision at line 465. Snapshot size follows explicit view members rather than predecessor children.

The direct FIELD `except` removes the manifest reference first retained by this attempt ([trajectory_report_inputs.py:231](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_inputs.py:231)–235). Thus a failed manifest cannot be accepted on retry through `file()`'s `seen` return at lines 203–204. Nested `_merge_unfinished` now calls the same `_adopt_view` after proof recheck ([trajectory_report_inputs.py:402](/Users/artemlegotin/Documents/git_alter/refinement-invariance/src/rilo/trajectory_report_inputs.py:402)–405), so contextual conflict or late `_retain` failure rolls back its typed roots as well.

The new tests use real two-provision FIELD fixtures. Eight direct combinations exercise cold/owned, prior/no-prior inventory, and context/late-hash failure; two nested cases exercise context and late-hash failure. They compare previous closure and scope maps, repair the deliberate fault, retry using the same caller, and run result/barrier checks where applicable ([tests/test_trajectory_report_read.py:72](/Users/artemlegotin/Documents/git_alter/refinement-invariance/tests/test_trajectory_report_read.py:72)–141). These assertions target the precise post-return leak in the round-1 reproduction. The retained prebinding/fingerprint test still covers the earlier R77 read-order concern; the fix does not alter that ordering.

## New fix breakage

**Critical 0; Important 0; Minor 0.** I found no independent regression in the three-path fix. The outer rollback restores prior registrations rather than clearing the caller's valid roots. The direct failure cleanup applies only after the manifest's first successful `_retain`, and nested view retry re-enters adoption. The view snapshot contains explicit references and roots, with no per-ancestor resource map or unsized backing read added by this change.

## Out-of-scope observations and remaining gates

The earlier parked H1 relative-root ordering and initial-acquisition exception classification are unchanged and nonblocking for this scoped fix. The historic 625-test discovery with three failures remains failed evidence, not a current pass. Final integrated RF7 full discovery, Task8 whole-branch review, and actual-operation release remain controller gates.

**Open scoped findings: none.**
