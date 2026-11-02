# Historical Report Reader Repair Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (the already selected workflow) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. This is a linked Task8 addendum: continue the existing paired-training ledger and review sequence; do not create a duplicate execution pipeline.

**Goal:** Render and independently audit the same frozen corrected input to completion with independently checked integrity and recorded elapsed costs by eliminating repeated semantic validation inside each operation.

**Architecture:** A private explicitly passed owner retains typed validation proofs and selectively decoded JSON only for one report/audit operation. Every reuse verifies the proof's complete dependency hashes/guards; each audit is independently cold and reconstructs scalars and figures. Public producer and direct-reader APIs remain cold.

**Tech Stack:** Existing Python >=3.12, locked `.venv`, unittest, NumPy2.3.5/SciPy1.17.0/Matplotlib3.10.7; no installation or dependency changes.

**Spec:** [Historical report reader repair design](../specs/2026-11-02-historical-report-reader-repair-design.md), supplementing [paired training Task8](2026-11-01-paired-training.md). Durable actual failure evidence: `runs/trajectories/recovery-run-2/metadata/publication-blocker.json`. Operator handoff and review artifacts remain in `.superpowers/sdd/2026-11-01-paired-training/`.

## Global Constraints

- Within this report-reader deliverable, scientific source82 and all actual scientific data stay frozen; no allocation, science retry, retuning, resampling, added stage, new persisted scientific schema or eligibility change. Future admitted scientific completion follows the [results-first design](../specs/2026-11-02-results-first-execution-design.md) and [plan](2026-11-02-results-first-execution.md).
- Reuse input SHA `8f416ff52fc2f8e760c0e9e59922de8c0da43063bc4468bb0da06d6fb2b27e6c`; do not recapture it. Both protected protocol and qualification snapshot are null.
- Snapshot SHA `bf1d31d6814e4c949e93753e350e4d30183f310a84d9726b313453f3a80a0d5f` retains576 rows and completed ID6000000, with observation eligibility false. One suite never substitutes for the planned two-suite comparison.
- Complete report assembly, independent audit and regeneration without elapsed-time cutoffs; memory<=4GiB; shared storage<=8,589,934,592 bytes; one compute worker. API timing includes validation, barriers and rendering.
- No global/ambient cache, caller trust flag, proof across operations, live historical inventory, omitted hash/semantic checks or changed producer admission.
- Five mathematical files, maps/tuning/engine/statistics, execution owner/resource behavior, configuration and dependency schemas are outside the source allowlist.
- Work on the already authorized current main, local commits only. Keep failed publication files and logs. H1 remains parked and disclosed.

## Review Focus

1. A cached proof with an unchanged top-level JSON but mutated child array/journal/seal must reject at reuse and final barrier (TaskR1 mutation test).
2. A same-path/hash typed reference under a different root/kind/mode/context cannot reuse authority or erase closure conflicts (TaskR1 context/merge test).
3. Closed-scope, in-progress/cyclic and caller-mutated payloads must never become reusable proofs (TaskR1 lifetime test).
4. Historical output after later unreferenced files or newer live-origin journals must remain identical; producer cold admission remains strict (TaskR1 purity test).
5. A newly present overrun marker or evidence/output inode alias must fail despite already validated bytes (TaskR1 guard/alias test).

---

## Administrative authorization and source provenance

`protocol/trajectory-reporting-amendments.jsonl` is an independent administrative journal; it is not input to scientific TRAJ admission. TRAJ-RPT-001 binds baseline225d611, archived scientific source82, the frozen input/snapshot, observed failed build, exact source allowlist and then-applicable limits before source work. Those administrative records remain immutable historical evidence; the current results-first policy removes elapsed-time ceilings prospectively. Its future renderer identity is deliberately unset. TRAJ-RPT-002 prospectively adds only the three private byte-reader adapter files identified by the fresh builder check, with conservative nonreusability for opaque suite/protected paths. After fresh source review, append TRAJ-RPT-003 binding the reviewed renderer source manifest and test/review evidence before any historical rerender. These historical report-only records did not change scientific admission, eligibility, data, receipts or their then-applicable resource limits. Future policy amendments remain append-only.

The existing Task8 ledger owns R1/R2. Source review is scoped to R1; the already-required actual Task8 and final whole-branch reviews follow R2, with no duplicate broad review.

## Prerequisite: Controller adoption and fresh builder check

- [ ] Commit the actual spec, parent-plan insertion and report-only amendment, preserving original source manifests and failed-attempt metadata.
- [ ] Dispatch the already authorized fresh builder check against those documents; settle complete implicit dependency recording and lossless closure-view merge before implementation. Do not run actual report/science in this seat.
- [ ] Hand the implementer the adopted documents, current baseline, exact allowlist and single-worker coordination. Do not create a worktree; current-main work is already authorized.

### Task 1: One reviewed report-reader source deliverable (R1)

**Files:**

- Narrow private adapters in `src/rilo/artifacts.py`, `src/rilo/trajectory_artifacts.py` and `src/rilo/reporting.py`, exactly as resolved in the spec: shared from-bytes envelope parser, owned task/terminal/curve readers, and owned retained-FIELD closure. No producer/mathematical changes.
- Create `src/rilo/trajectory_report_read.py` and `tests/test_trajectory_report_read.py`.
- Modify `src/rilo/trajectory_report_inputs.py`, `src/rilo/trajectory_unfinished.py`, `src/rilo/trajectory_reporting.py`.
- Narrow integration only in `src/rilo/trajectory_protocol.py`, `src/rilo/trajectory_recovery.py`, `src/rilo/trajectory_evidence.py` for explicit private owned readers and dependency/guard capture.
- Existing tests: `tests/test_trajectory_reporting.py`, `tests/test_trajectory_execution_recovery.py`, `tests/test_trajectory_protocol.py`; add focused cases only where existing fixture reuse makes the behavior clearer. No mathematical or producer behavior edits; private read-only adapters share the existing bodies.
- Report handoff: `.superpowers/sdd/2026-11-01-paired-training/task-8-report-reader-repair-report.md` (controller may choose final name).

**Interfaces:**

Consumes existing cold readers and the adopted design's `_ReportReadScope`, `_ReadProof`, `_UnfinishedProof`, `_UnfinishedRead` and `_ClosureView` contracts. Produces private `_load_trajectory_report_inputs(..., report_read=...)`, `_assemble_trajectory_report(..., report_read=...)`, owned unfinished/accounting/protocol/recovery/payload readers and `EvidenceClosure._merge_unfinished`. Existing public signatures, index/report schemas and numerical functions stay compatible. Use the exact method/signature block in the design, rather than inventing parallel context types in each file.

- [ ] **Write behavior RED tests on current source.** In a small real frozen unfinished fixture, patch/wrap the existing semantic `_validate` or `validate_trajectory_evidence` body to count full validations during one public report assembly. Assert one full unfinished validation per unique snapshot per operation, not four. Add a shared historical-prefix fixture with current/old typed snapshots and repeated old input/manifest links; count actual decoder/validator calls, not private cache implementation steps. Setup may create tiny deterministic fixture evidence; do not use actual run2 as a fixture or repeat production science. Keep per-operation counters outside fixture setup.
- [ ] **Run RED and retain the exact assertion.** Use the command below with the named test method selectors. Expected failure must be repeated semantic validation count (existing source gives at least four for current snapshot), not a missing import/new-method failure. Record that the genuine runtime blocker is the production performance evidence; synthetic counters establish the mechanism without flaky timing thresholds.
- [ ] **Add cold-versus-owned semantic and lifecycle tests.** Assert equivalent canonical table/reference/root bytes; two public operations each perform their own cold validation; direct public readers remain cold; no discovery/RNG/bootstrap/producer call from historical paths; null qualification and false observation eligibility remain. Mutating a returned payload cannot affect a later proof use. Closed owner reuse and in-progress cycles reject.
- [ ] **Implement the owner and narrow private adapters.** Follow the design's explicit signatures and dependency table. Keep one semantic validation body; thread the scope explicitly, record implicit dependencies/negative guards, release arrays, distinguish decoded JSON from completed typed authority, and bound retained JSON memory. Public calls with no owner remain cold. Every opaque completed-suite/protected path marks all ancestor frames and unfinished results nonreusable; no cached authority is granted. Cover nested admission snapshots and FIELD/deferred byte reads, not only top-level payloads. No monkeypatch/thread-local/contextvar recorder.
- [ ] **Integrate owned closure/assembly.** Replace repeated unfinished semantic work with checked proof use and full closure-view merge; retain stage ownership/status checks at each use, exact frozen membership comparison and all FIELD/admission conflict rules. Use one fresh owner per build/audit/assembly and keep all barriers inside existing timers. Leave snapshot/input capture unchanged.
- [ ] **Add/run the five Review Focus adversarial cases.** Mutate a child array/journal/seal after the first valid proof, add an overrun marker, replace a file or input mid-read, and attempt symlink/hard-link outputs; all must reject without successful publication/audit. Include same path/hash with incompatible root/kind/mode and supported typed-versus-flat-list orders. Assert full references/roots/typed contexts survive reuse. Add a later unreferenced file/live-origin change case that remains historically byte-identical. Restore fixture mutations between cases.
- [ ] **Run focused GREEN and record counters.** Run new tests plus the affected report/recovery/protocol cases. Expected: all pass; the full unfinished semantic body runs once per unique snapshot within one operation and runs again in a fresh audit; retained dependency hashes still execute on reuse. A failed hash must not be “fixed” by refreshing its expectation.
- [ ] **Commit the self-contained source/test change.** Stage only the agreed allowlist and relevant tests, inspect `git diff --check` and the source diff, then use a meaningful local message such as `fix: reuse validated historical evidence within each report operation`. Do not commit actual raw stores or remove the failed publication artifacts. If coherent implementation parts warrant intermediate commits, keep them reviewable; this is still one source deliverable and one fresh review gate.
- [ ] **Run stable covering and full gates once.** Freeze the implementation source set/hash first, run the commands below serially in the one compute window, and verify the source hash did not change during them. Record commands, elapsed, exit status and actual test counts; do not assume previous461 remains the count after added tests. Repeat only for a source change or unresolved failure.
- [ ] **Record preservation and renderer provenance.** Verify frozen input/snapshot and scientific provenance bytes unchanged, allowlisted source delta only, mathematical/producer files unchanged, and current actual/draft config validity. Record a new renderer-source manifest without rewriting source82 evidence. Full original historical/stopped/inventory/storage preservation follows the controller's config-aware verifier; do not mistakenly compare the new renderer live files to the old76-file source82 manifest as a success condition.
- [ ] **Commit the implementation report and hand off to a fresh source reviewer.** Include RED/GREEN/counter evidence, covering/full/preservation outputs, source manifests, exact changed files, memory-retention policy, implicit dependency/guard enumeration and known H1 exclusion. No actual report retry in the source seat. The controller routes any review findings under this new scoped deliverable; it is not a parked-H1 repair round.

Name the new test class `ReportReadScopeTests`. These are the concrete required behavior tests; fixture bookkeeping and assertions may be split further for clarity:

| Test method | Required assertion |
| --- | --- |
| `test_unfinished_validation_once_per_assembly` | The real full unfinished semantic body executes once for a single snapshot during assembly; the pre-repair source fails because it executes at least four times. |
| `test_shared_historical_prefix_does_not_repeat_semantics` | Repeated old input/manifest links and current/old typed snapshot occurrences do not multiply each unique snapshot's full semantics within one operation; complete references/roots remain equal. |
| `test_owned_tables_equal_cold_tables` | On the same small frozen fixture, canonical results of private cold assembly (`report_read=None`) equal those of owned assembly, including all references/roots and null or actual qualification state. |
| `test_operations_and_public_readers_are_independently_cold` | Fresh build/audit/direct reads validate independently; closed-scope and in-progress cycle reuse reject; mutating a returned payload cannot change a later result. |
| `test_opaque_child_prevents_ancestor_proof_reuse` | An unfinished ancestor depending on an opaque protected/suite path has `proof=None` and repeats full cold validation; no descendant authority is promoted to its parent. |
| `test_child_mutation_invalidates_completed_proof` | An unchanged parent with modified task/curve/terminal array, archive journal or seal rejects on reuse/barrier and a fresh operation. |
| `test_kind_mode_namespace_and_closure_context_are_bound` | Incompatible expected kind/root/mode/context rejects; supported typed/flat ordering preserves complete closure and existing conflicts. |
| `test_mid_read_and_render_mutations_cannot_publish_success` | Input/evidence replacement during read and evidence mutation during render fail without a passing operation/audit result. |
| `test_overrun_and_output_alias_guards_survive_reuse` | Newly present overrun marker, missing seal, symlink and hard-link output alias still reject after the initial proof. |
| `test_later_unreferenced_files_do_not_change_history` | New unreferenced files and live-origin changes cannot change frozen scalar/figure bytes or introduce producer/RNG/discovery calls. |

Run all test commands from the repository root with the existing `.venv`, serially:

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest tests.test_trajectory_report_read -v
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -p 'test_traject*.py' -v
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest discover -s tests -v
```

Covering/full means actual passing output on the frozen repair source, not a list of intended commands. Existing source82 tests/science are not rerun as production experiments. The fresh reviewer verifies behavior and evidence; it does not consume the compute window with a duplicate broad rerun without a specific concern.

### Task 2: Separate actual operator resumes historical publication (R2)

**Files:** New operator metadata/logs/output directories only, under `runs/trajectories/recovery-run-2/`; update Task8 report/handoffs. Do not edit source/tests or existing frozen input/snapshot/failed output paths.

**Interfaces:** Consumes reviewed R1 source/manifest and SAME frozen `report-input-001`; calls existing public `build_trajectory_report([input_root], new_output)`, `audit_trajectory_report(new_output)` and `build_trajectory_report([input_root], new_regeneration_output)`. Produces genuine operation receipts, bound audit, seven-file regeneration check, plot inspection and preservation/config verification.

- [ ] **Obtain controller release after fresh source review.** Verify the expected renderer source manifest, input/snapshot hashes and amendment allowlist. Select unused output/regeneration directory names, e.g. `publication-002` and `regeneration-002`; never overwrite `publication` or the failed logs. Use the same locked single-thread environment and one worker.
- [ ] **Run the reviewed public historical build to completion under memory/storage supervision.** No snapshot/input builder call. Preserve exact process identity, phase, genuine monotonic observation and logs. Measure genuine elapsed and enforce4GiB without invented receipts or reconstructed exact duration. Resolve any integrity or resource blocker, preserve failed-attempt evidence, and continue under the prospective results-first policy; elapsed time alone cannot terminate the build.
- [ ] **Run the independent cold audit.** Require `passed=true`, a genuine complete operation receipt with observed elapsed, exact input/manifest binding, no resampling and full reference closure. A failed audit holds release.
- [ ] **Regenerate into a second new directory and compare all seven scientific files byte-for-byte.** Files: `tables/scalars.json`, `findings.md`, `execution-summary.md`, and `figures/{risk_budget,twin_eta,stratum_effects,time_risk_cost}.png`. Regeneration is itself a fresh complete build with independently measured cost. Timing and renderer metadata are not scientific byte-equivalence targets.
- [ ] **Inspect all four actual generated PNGs.** Record genuine observations, including empty/not-run complete-suite panels and retained eta controls. Verify scalar status remains incomplete and no N=1 substitution/pooled old rows/protected claim appears.
- [ ] **Run final config-aware verification and preservation.** Verify current/draft configs, unchanged input/snapshot/scientific source82 evidence, reviewed renderer source, historical85+summary/stopped17355+append-only registry/frozen17476 inventory, unchanged mathematical/producer code, memory and combined8GiB storage. Use current reviewed source for the final full test gate if not already satisfied by a stable identical-source R1 gate under the required config-aware environment; do not repeat an identical full suite without a changed condition or explicit gate requirement.
- [ ] **Commit small honest operator evidence and complete review routing.** Update Task8 report with actual build/audit durations, regeneration hashes, plot observations, exact source distinction and preserved scientific limitations; no large stores forced into git. Controller obtains Task8 review followed by broad whole-branch review and retains the parked H1 disclosure. Only actual passing evidence can close the report blocker or Task8.

## Plan self-review

The one source deliverable owns the cache boundary, all adapters, proof-dependency semantics, adversarial tests and source review; the actual operator is a separate task with no source authority. Every Review Focus item maps to R1 tests. All scopes close at public boundaries, including direct assembly; all actual output work uses the existing input and fresh directories. New schema/science/mathematical edits and H1 repairs remain excluded. The two implementation questions in the design are explicit fresh-builder-check gates, not reasons to ask the user another authorization question.
