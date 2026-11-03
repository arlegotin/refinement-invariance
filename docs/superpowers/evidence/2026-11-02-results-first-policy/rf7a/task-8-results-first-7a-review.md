❌ Spec compliance: Issues found — ordinary cold authority validation incorrectly requests resource admission; see Important I1 at `src/rilo/trajectory_results_first.py:195`.

### Strengths

- ✅ Exact authority/amendment field sets, typed allocation membership, immutable decision-byte ordering and mixed predecessor encodings are checked without a trusted-fixture flag (`src/rilo/trajectory_results_first.py:18`, `:54`, `:128`).
- ✅ Both stopped histories must have distinct run/source identities, actual retained interruption evidence, and original-to-corrected recovery bindings; historical unknown work does not enter fresh predecessor accounting (`src/rilo/trajectory_results_first.py:88`).
- ✅ Preparation checks storage coverage, prior work, unnamed files and partial publication before discovery; immutable equal authority has an explicit idempotent path (`src/rilo/trajectory_results_first.py:219`, `:240`, `:254`).
- ✅ R86 fixture suite projections preserve the two-suite frontier and stage-word independence; production retains its four-suite frontier (`src/rilo/trajectory_results_first.py:290`; `tests/test_results_first_authorization.py:183`).
- ✅ Role configurations are deterministic projections, and protocol predecessors must match exact ordered fresh ancestry, source and role roots (`src/rilo/trajectory_results_first.py:305`, `:325`, `:340`).
- ✅ Explicit-authority owners, protected freeze and completed child admission remain closed for RF7B; child allocation cannot reuse the parent's immutable membership snapshot (`src/rilo/trajectory_execution_scope.py:41`; `src/rilo/trajectory_protocol.py:395`; `src/rilo/trajectory_results_first.py:351`).
- ✅ Producer-only legacy rejection is separate from historical parsers, while completed legacy calibration/selection/eta/inference/oracle caches retain strict readback paths (`src/rilo/execution_policy.py:93`; `src/rilo/trajectory_evidence.py:859`; `src/rilo/trajectory_oracle.py:145`; `src/rilo/trajectory_protocol.py:687`, `:815`).
- ✅ The cold archive constructs source-distinct historical evidence before publication, uses real temporary allocations and unchanged readers, and fabricates neither completed scientific owners nor a live legacy exemption (`tests/results_first_history.py:25`, `:41`, `:57`, `:76`).
- ✅ R88 retains genuine null-authority fixture interruption, no-retry, complete calibration, cache reuse, missing-attempt and unowned-retention checks (`tests/test_results_first_execution.py:153`, `:165`); removed legacy tests no longer patch trust validators to grant production admission (`tests/test_trajectory_protocol.py:609`).
- ✅ Authority closure retains contextual bytes without recursively granting authority to document examples, and the added test checks tampering at the owned publication barrier (`src/rilo/trajectory_results_first.py:387`; `tests/test_results_first_authorization.py:243`).

### Issues

#### Critical (Must Fix)

- None found in the frozen task scope.

#### Important (Should Fix)

- **I1 — Cold authority reads accidentally perform resource admission.** `src/rilo/trajectory_results_first.py:195` passes `require_v2=reader is None` to `_read_resource_provision`. A normal `validate_results_first_authorization(..., live=False)` first reaches this with no owned reader through `read_receipt` and `_read_receipt` (`src/rilo/trajectory_evidence.py:38`, `:60`). The unchanged provision reader defines `admission = live or require_v2` (`src/rilo/resource_provision.py:446`): this checks today's mutable pending-publication hold (`:346`) and creates its workspace using the historical provision's memory allowance and storage limits (`:451`, `:452`; `_workspace` at `:366`). Thus a later high process RSS, changed physical storage capacity, or pending hold can reject otherwise unchanged cold authority/protocol evidence; the owned-reader path behaves differently. This violates the cold/as-of resource contract. Set the acquisition flag from `live`, retain the existing explicit schema2 check immediately afterward, and reserve admission holds and historical execution limits for live validation. Add a regression showing direct authority/receipt/protocol cold reads remain valid under a later hold or RSS above the old allowance, while live admission rejects; cover owned and unowned paths.

#### Minor (Nice to Have)

- None established.

### Verification and scope

- ✅ Static check: read all 2,418 lines of `review-rf7a-staged-5599e0e0.diff`, covering all 17 changed files and 1,103 additions/264 deletions, against the task brief and full adopted authority companion, including R86–R89 and the resource companion's exact authority rule. Reviewed the immutable source digest `5599e0e09bb75e6902807b0cebb6c082b3861c8ea53db6b99baf991bfcbe39b7`, patch identity `43d99d698de85e4a011ca80f699ce5e953940003540340adea707381bf0ec0dc`, true BASE `d314fb46c3a077e50e03c44a7e2af05b2556b275` as the declared package, without independently running Git identity checks.
- ✅ Focused external check for I1's admission/cold dispatch risk: inspected unchanged `resource_provision.py:436`, `:340`, `:366` and the cut receipt/protocol wrapper context in the immutable candidate snapshot (`trajectory_evidence.py:38`, `:695`; `trajectory_protocol.py:186`). This confirmed the actual no-reader call path and operational consequences, not merely a suspicious argument name.
- ✅ Focused external check for provenance/discovery and allocation binding risks: inspected unchanged `provenance.py:37`, `runner.py:57`, and cut immutable candidate context for `trajectory_protocol.py:60`, `:101`, `:112` and `trajectory_evidence.py:97`. Source comparison, registry membership and immutable allocation construction have explicit checks; no additional finding established.
- ✅ Focused call-site check for cold readers accidentally entering newly guarded numerical producers: searched `pilot_sd`/`infer_endpoints` calls in the affected protocol, oracle and planning modules; the located protocol calls are producer paths, while historical pilot verification uses retained-sample audit (`trajectory_protocol.py:67`, `:565`, `:702`, `:959`).
- ⚠️ Validation pending: the full implementer report records 95 passing focused tests for this frozen candidate, but affected-01 failed with one failure and five errors across 120 tests. Approved R89/R90 test migrations, their final complete-module results and final source/index identity require the controller's separate delta review before acceptance. No affected-suite or full-discovery success is inferred from the isolated plotting pass.
- ⚠️ Not independently verified from this diff: protected historical files and original mathematical/generator bytes outside the patch, every raw test-log PASS line/manifest/flag, and final commit identity. The controller retains those identity and evidence checks; source commit was pending at review release.
- ⚠️ Deliberately outside RF7A acceptance: RF7B rule-enabled owners, inference3/finalization3/index2, parent/child completed joins and protected N2 completion; RF7C field/public completion, production N33 freeze, integrated discovery and actual release (`src/rilo/trajectory_execution_scope.py:44`; `src/rilo/trajectory_results_first.py:357`; task brief controller boundaries). These are future gates, not omitted RF7A requirements.
- ✅ Review actions: static reads/searches only; no source imports, tests, Git commands, production operations or subagents. The sole write is this requested review report.

### Assessment

**Task quality: Needs fixes.**

**Issue counts: 0 Critical, 1 Important, 0 Minor.**

**Reasoning:** The immutable authority and cold-history structure generally follows the adopted RF7A contracts and keeps unfinished lifecycle work closed. The cold resource admission error is a concrete historical-read regression that must be corrected and narrowly verified before accepting this package; pending test-only migrations also need their separate final evidence/delta gate.
