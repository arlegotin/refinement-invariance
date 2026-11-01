# Execution decisions and review boundaries

This optional technical record preserves all 16 chronological lines containing
`Ruling:` in the controller’s execution log, together with readable decisions,
reasons and explicit costs if a judgment is wrong. Costs not stated literally in
the log are derived from its stated tradeoff. This is coordination provenance,
not new scientific evidence or a change to the protocol. The original log is
local and ignored by git; every ruling is copied verbatim below so this record
remains usable in a clone.

The source snapshot was
`.superpowers/sdd/2026-11-01-refinement-learning/progress.md`,
SHA-256 `22dd2ad04e7c75a60a49cfeb2ac7ee603d6c27b812170c7effcec52fc742cf10`.
Line numbers identify that snapshot. Later completion entries do not change the
original order of these decisions. Scientific decisions and amendments remain
in [decisions.jsonl](../../protocol/decisions.jsonl) and
[amendments.jsonl](../../protocol/amendments.jsonl).

## Source and evidence boundaries

| Identity | SHA-256 |
|---|---|
| Historical development/frontier/stress science source | `ced296c672dc47653da55e4e75fc2b5d7a1c08c637b20b6fc945fe389ea16d35` |
| After fixture amendment, before renderer correction | `eeafb53ebab514fc69a8f6dfa5f37d63a45ffb39597579cc3b4599ffc65118da` |
| After renderer correction, before publication classification | `f86ff05b56ae7568ac156aacf9945c79a3de4e2179760251926565b336f454d8` |
| Current science-source manifest, including classifier regression tests | `d39d91204c82a01ebe357bcdd645237ba0f7a1aff85a9f021d7342059905a1ca` |
| Original renderer | `e097dfb79690efe39b1a1737aeb3b54a557fd9fb159d72fbae61fe54fe3516bc` |
| Current renderer, unchanged by classification correction | `249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735` |
| Classifier before final correction | `9435f523e9bf5ffd853d06a5bd4ee44fdf1cb0bb1b8dc0c69c0acb0c58c397bf` |
| Classifier after final correction | `54636cf41d3a58336008535b4453d9d44ae54aa259f380bc72ef9088b429176d` |
| Unchanged research scalar table | `c64ca126c528c3e2da58fd791a7762bc672c0e1fe20e30982d2e7ea2ca5b7e7c` |
| Unchanged tracked/development no-candidate decision | `9967175318a383719d10069d16949cb335570df7c6250c1838ab8ce980321c77` |
| Actual registry, unchanged by post-study amendments | `601ca0660d7a161ee2a1ae230b78c40fae60c690a6f0a2149a169793fe11646e` |
| Current actual report manifest, unchanged by classification correction | `6dfd5327c9f8d06d6f061c123843d83059fba88a0f065fe90d4859276d3d2d94` |

The renderer amendment changed only the condition PNG among scientific report
outputs. The classification amendment changed none of the six actual
no-candidate report outputs. Neither amendment changed retained measurements,
configuration, registry or no-candidate decision bytes. Current reporting/audit
uses historical evidence; live generation/resume still requires exact recorded
scientific identity, or fresh linked IDs/configuration and appropriate prospective
calibration/freeze. Documentation is outside the authoritative science-source
manifest. The current final gate passed 246 tests in 122.711 seconds and the
actual audit passed with 71 references, three runs and the unchanged scalar hash.
The earlier 244-test gate belongs to the fixture/renderer identity above.

## Chronological rulings

### 1. Current branch

**Decision:** Use the current main checkout, as the user explicitly requested.

**Reason:** Milestone commits make changes reviewable and reversible while honoring the requested checkout.

**Cost if wrong:** A mistaken edit can affect the shared checkout and require a targeted revert; an isolated branch would have reduced that exposure.

<details>
<summary>Original ruling, source line 53</summary>

```text
- Ruling: work in the current main checkout — explicit user request overrides isolation default — errors are reversible through milestone commits.
```

</details>

### 2. Implementation and review models

**Decision:** Use gpt-6.1-sol at high effort for multi-file implementation and medium/high effort for scoped review; use a fresh gpt-6-astra reviewer for the final branch review.

**Reason:** Numerical requirements written in prose require judgment beyond mechanical transcription.

**Cost if wrong:** Higher context and reasoning cost may fail to reduce rework; independent review still remains necessary.

<details>
<summary>Original ruling, source line 54</summary>

```text
- Ruling: use model gpt-6.1-sol at high effort for multi-file implementers and medium/high for scoped reviewers; most capable final reviewer gpt-6-astra — prose-based numerical tasks require judgment, not transcription — cost exceeds mechanical tier but reduces rework.
```

</details>

### 3. Native interpreter and dependencies

**Decision:** Select an available native interpreter and record any dependency deviations. The discovered system default was Python 3.14.6 arm64; the actual reference environment used native CPython 3.12.9 with NumPy 2.3.5 and SciPy 1.17.0.

**Reason:** The proposed baseline was checked against availability; independent golden checks preserve the intended numerical semantics.

**Cost if wrong:** An incompatible interpreter or dependency selection could alter numerics or installation reproducibility and require a separately recorded environment and revalidation.

<details>
<summary>Original ruling, source line 55</summary>

```text
- Ruling: choose interpreter/dependencies from native availability and record deviations — system default is Python 3.14.6 arm64, baseline 3.12 is a proposal — golden tests preserve semantics.
```

</details>

### 4. Freeze after the code gate

**Decision:** Complete the Task 11 code commit before the final production freeze; treat earlier development previews as exploratory.

**Reason:** A stable scientific source identity prevents later reporting/code work from silently invalidating a frozen run.

**Cost if wrong:** Freezing too early could require fresh calibration and a linked freeze; delaying it adds a review gate before scientific execution.

<details>
<summary>Original ruling, source line 56</summary>

```text
- Ruling: final production freeze occurs after Task 11 code commit — avoids scientific source-hash drift — development previews are exploratory only.
```

</details>

### 5. Conditional trajectories

**Decision:** Keep Task 12 conditional on actual scientific outcomes, rather than automatically running broad training.

**Reason:** The specification makes training contingent on a meaningful application question. The eventual STUDY-003 decision did not admit trajectories after the search returned an existing rule.

**Cost if wrong:** A useful trajectory question may remain unanswered and need a separate prospective protocol; the present study provides no training or application benefit claim.

<details>
<summary>Original ruling, source line 57</summary>

```text
- Ruling: Task 12 remains conditional; decide from actual scientific outcomes — spec excludes automatic broad training — may conclude with no training stage.
```

</details>

### 6. Stable environment identity

**Decision:** Exclude timestamps and free-resource observations from stable environment equality, but retain them as artifact observations. Keep architecture, interpreter, dependencies, backend, layout, threads and stable hardware identity in provenance.

**Reason:** Volatile observations would otherwise reject every valid resume while obscuring the actual runtime contract.

**Cost if wrong:** A relevant runtime change mistakenly treated as volatile could escape identity checks; dynamic timing/resources must still be recorded and checked for admission.

<details>
<summary>Original ruling, source line 78</summary>

```text
- Ruling: stable environment identity excludes volatile timestamp/free-resource observations, which remain fully retained artifact data — prevents false provenance drift on every resume while checking actual runtime architecture/dependencies/backend/threads — dynamic timing/resource differences must still be recorded. Applies Task7+9.
```

</details>

### 7. Focused helper modules

**Decision:** Permit used helper modules under src/rilo while preserving the planned public interfaces.

**Reason:** Configuration, provenance, timing and diagnostics are separate responsibilities within the runner integration task.

**Cost if wrong:** An unnecessary helper adds an import boundary and maintenance cost; extracting modules must correspond to used responsibilities.

<details>
<summary>Original ruling, source line 80</summary>

```text
- Ruling: later integration may add focused helper modules within src/rilo while preserving planned public APIs — spec requires focused files and runner task combines configuration/provenance/timing/diagnostics — costs one extra import boundary if unnecessary; implement only used responsibilities and state rationale.
```

</details>

### 8. Git revision versus scientific identity

**Decision:** Record live git revision and volatile observations outside stable SuiteStore equality, or retain a frozen anchor. Keep the scientific source-tree hash authoritative.

**Reason:** Protocol-only commits should not invalidate otherwise identical scientific provenance.

**Cost if wrong:** A source change omitted from the authoritative manifest could be mistaken for a harmless revision change; source/configuration/dependency equality must remain strict.

<details>
<summary>Original ruling, source line 85</summary>

```text
- Ruling: live git revision/volatile observations are recorded outside stable SuiteStore provenance (or as preserved frozen anchor), because entire provenance equality would otherwise reject allowed protocol-only commits — scientific source hash remains authoritative — preserves spec freeze semantics. Applies Tasks7/9/11.
```

</details>

### 9. Nonrecursive cost accounting

**Decision:** Exclude publication of cost evidence itself from the historical cost boundary; include that work in fresh final gating and preserve completed admission failures.

**Reason:** Including a cost record in its own measurement would recurse indefinitely; retained failures must not disappear on resume.

**Cost if wrong:** Historical totals remain lower bounds where interruption or bookkeeping cannot be recovered. Misreading them as exhaustive costs would overstate feasibility; overlapping durations must not be summed.

<details>
<summary>Original ruling, source line 95</summary>

```text
- Ruling: historical accounting excludes cost-evidence publication itself with explicit boundary; fresh final gating includes it and completed admission failures persist — avoids infinite recursive self-accounting while preventing failure erasure — historical costs remain stated lower bounds where interruption/bookkeeping cannot be recovered.
```

</details>

### 10. Staged Task 11 review

**Decision:** Review Task 11 at its existing Step 4 code commit before expensive calibration/freeze, then resume the same implementer for Steps 5–7 and data/report review.

**Reason:** This catches report and integration defects before they could force repeated protected studies.

**Cost if wrong:** One additional focused review consumes time/context; an incomplete code gate could still require a fresh linked scientific run rather than overwriting old evidence.

<details>
<summary>Original ruling, source line 98</summary>

```text
- Ruling: Task11 may be internally staged at its existing Step4 sourcecommit for a code review before expensive production calibration/freeze, then same implementer resumes Steps5–7 with data/report review — avoids rerunning protected studies for avoidable report-code defects — adds one focused review, no user pause or scope change.
```

</details>

### 11. Prospective suite ranges

**Decision:** Reserve suite starts 1,000,000 for development, 2,000,000 for pilot, 3,000,000 for confirmation and 4,000,000 for stress, with prospective lengths and unchanged run/replication allocation. The later prospective frontier starts at 5,000,000. Keep preview suite 900001 isolated.

**Reason:** Small fixture suite indices can share phase/run identifiers; high reserved ranges avoid accidental case reuse without changing the seed algorithm or distribution.

**Cost if wrong:** An overlapping or retrospectively reassigned range could compromise independence and require fresh linked IDs; reserved IDs alone do not replace registry and namespace validation.

<details>
<summary>Original ruling, source line 105</summary>

```text
- Ruling: actual study suite-ID ranges dev1000000/pilot2000000/confirm3000000/stress4000000, lengthsprospectiveN; normalprojectregistryrun/repallocationunchanged — unit/tempfixtures mayuse samephase/runIDs but smallsuiteIDs, so highreservedranges preventprotectedcase reuse — no distribution/seed-algorithm change, IDs frozenprospectively. Earlypreview900001 remainsisolated.
```

</details>

### 12. Task 11 architecture model

**Decision:** Use gpt-6-astra at high effort for Task 11 reporting, study-driver and artifact-audit synthesis; retain a separate fresh final reviewer.

**Reason:** The task integrates completed contracts across multiple modules and calls for architecture-level judgment.

**Cost if wrong:** The higher per-context cost may not reduce integration turns; model capability does not substitute for verification.

<details>
<summary>Original ruling, source line 112</summary>

```text
- Ruling: Task11 reporting/study driver/artifactaudit is architecture+synthesis work over completed multi-module contracts; dispatch mostcapable gpt-6-astra high forimplementer, perSDDarchitecturetier. Finalwholebranchreview remainsfreshmostcapableagent. Costhigherpercontext butaimsfewerintegrationturns.
```

</details>

### 13. Predeclared no-candidate branch

**Decision:** After completed development admission confirms exact candidate/comparator coefficient and normalization equality, omit redundant pilot, seal, confirmation and replication. Retain the full prospective matched frontier, relevant stress, canonical selection/admission hashes, tracked no-candidate decision and truthful stage table.

**Reason:** Specification §7/E3 omits the identical-rule superiority question, and §11/G4 accepts a recorded no-candidate result. Plan steps for pilot/sealing are inapplicable on this branch; SD precision settings remain unchanged and unexecuted.

**Cost if wrong:** No pilot numerical-noise estimate is obtained. Exact rule equivalence and descriptive frontier/stress support this branch, but cannot establish precision achievement, protected superiority or a new optimizer benefit.

<details>
<summary>Original ruling, source line 126</summary>

```text
- Ruling: after completed development admission confirms exact candidate/comparator equality, enter predeclared no-candidate branch WITHOUT redundant pilot/freeze/confirmation/replication. Binding spec E3 omits the identical-rule superiority test and §11 G4 explicitly accepts recorded no-candidate as an alternative to development+pilot+feasible freeze. Thus plan11 Steps5–6 prospective pilot/seal commands are inapplicable on this branch, not failed/completed executions. SD criterion remains unchanged/unexecuted; no precision/superiority/optimizer claim. Cost if wrong: no pilot numerical-noise estimate, addressed by exact coefficient equivalence and full descriptive frontier/stress; decision explicitly reviewable. Source/config settings remain fixed. Completed selection/admission hashes + no-candidate decision in canonical inventory, tracked protocol decision, and truthful stage table required. Keep full prospective 2-suite matched frontier and relevant stress; optional trajectories decided from final scientific evidence.
```

</details>

### 14. Post-study fixture and presentation amendment

**Decision:** Isolate durability tests from the mutable actual registry and correct condition-plot autoscaling and legend readability. Preserve all scientific rows/scalars and genuine unbounded descriptive N=2 intervals. Append methodological records and keep the historical measurement identity separate.

**Reason:** The post-data 243-test run exposed two fixture assumptions after correct run allocation advanced the registry. Repeated interval artists after log scaling polluted axis limits; observed conditions were at least one. These defects justified fixture/renderer changes, without changing the allocator, real registry, scientific configuration or inference.

**Cost if wrong:** Presentation labels may need renewed review; scalar equality, fresh tests and audit/regeneration are required. Historical measurements must remain bound to ced296c6…16d35, with current renderer/test identities recorded separately.

<details>
<summary>Original ruling, source line 135</summary>

```text
- Ruling: post-data verification permits a documented presentation/test-only amendment. Fresh full243tests119.446s failed2; focused2tests reproduced0.004s. Rootcause tests/test_artifacts.py245–277 copy mutable project registry (now next_run_id1) while hardcoding firstallocation0; production allocation1 is correct. Isolate fixtures without changing/resetting actualregistry or allocator. Root viewed condition.png: logx reaches~1e-14 though observedconditions>=1, compressingdata; renderer must diagnose/fix axis/autoscale and readablelegend, retain genuine unbounded unadjustedN2 intervals and all rawscalars. Only testfixture/rendering source edits authorized; append trackedmethodologicalamendment, preserve historical scientificrun sourceced296c672dc47653da55e4e75fc2b5d7a1c08c637b20b6fc945fe389ea16d35/configs/data/decisionbytes, record new renderer/test-source hash separately. No productionprotocol was sealed; no newcases/selection/inference generated. Historicalreportaudits explicitly support separate renderer source. Cost if wrong: presentation-only labels may need review; scalarhash must stay identical. Freshfulltests+reportaudit/regeneration required afterfix.
```

</details>

### 15. Final-review scope exclusions

**Decision:** Accept the final reviewer’s declined-to-judge boundaries only after individually checking that none underpins a pursued claim. The thirteen adjudications appear below.

**Reason:** The deliverable is the stated obstruction, finite diagnostics and explicitly limited empirical report; excluded guarantees cannot be silently inferred from it.

**Cost if wrong:** Any excluded guarantee later pursued needs its own protocol, implementation and evidence; accepting these boundaries must not become an unsupported claim.

<details>
<summary>Original ruling, source line 146</summary>

```text
- Ruling: accept finalreview’s declined-to-judge scope boundaries, individually audited below; none undermines a pursued claim. Cost if wrong: those excluded guarantees need a separate protocol/implementation, not silent assumptions.
```

</details>

Each final-review exclusion was adjudicated separately:

| Boundary | Decision and reason | Cost if wrong or later pursued |
|---|---|---|
| A better blend found by another search | Accepted: selection is explicitly best-found and uncertified; no global optimum is claimed. | A new search could outperform it and needs a prospective comparison; present selection is not a continuum certificate. |
| Production pilot/confirmation performance | Accepted: those stages were unexecuted and are never presented as production evidence. | Their precision, coverage and runtime remain unmeasured and require a new admitted protocol. |
| Training/application usefulness | Accepted: Task 12 was not admitted and no practical-learning benefit is claimed. | A useful application effect could remain undiscovered; future training requires a separately declared question. |
| Reliable precision from two descriptive suites | Accepted: N=2, unadjusted and potentially unbounded intervals are disclosed; no target-h fulfillment is claimed. | Condition responses and small differences remain uncertain; reliable precision needs additional prospective independent suites. |
| Validation-free speed rankings | Accepted: validation, information and setup windows differ and are explicit; no application speedup is claimed. | Changing these boundaries could change rankings; an application comparison needs a common declared cost model. |
| Hard operating-system resource ceilings | Accepted: measured admission and retained overruns implement a policy, not preemptive memory or real-time guarantees. | A process may exceed a measured budget before detection; hard ceilings need separate enforcement. |
| Descriptive labels on resource-overrun exploratory/stress runs | Accepted: receipts retain resource limits and descriptive status grants no superiority eligibility. | Readers could mistake completion for admission; any pursued stronger claim needs valid resource evidence. |
| An explicitly invoked no-candidate confirmation protocol | Accepted: the generic executor may retain descriptive fixed-N rows without superiority; the approved actual workflow omitted that comparison. | Such rows add no differentiated-rule evidence and incur compute cost; they cannot be relabeled as a protected positive result. |
| Manually mismatched snapshots or re-enabled NumPy writes | Accepted: these violate trusted-caller preconditions; the supported engine constructs consistent copied snapshots. | A caller bypassing the contract can invalidate results; hostile/mutable caller defense needs a separate boundary. |
| Unpopulated protected templates | Accepted: unused drafts are explicit and fail closed before protected draws. | Drafts cannot support execution or inference until prospectively completed, validated and sealed. |
| Relocation or other-platform reproducibility | Accepted: absolute paths, native wheel lock and retained local raw bytes constrain reproduction and are disclosed. | Relocation or another platform needs explicit path/environment work and revalidation; a clone alone lacks bulky raw artifacts. |
| External novelty, literature, legal or formal certification | Accepted: inherited inspection/access limits remain explicit; no external novelty, legal or proof-assistant guarantee is claimed. | Unseen prior work or formal gaps remain possible; those assurances need independent specialist evidence. |
| Hostile coherent rehash of the entire chain | Accepted: checksums and provenance check integrity, not external authentication or attacker resistance. | An attacker able to rewrite every artifact and hash could forge consistency; external authentication requires a different trust model. |

### 16. Final publication-classification amendment

**Decision:** Permit one additional tracked classifier/test correction after the final reviewer verified mixed-replication overstatement. Require every eligible linked child to support a parent’s replicated-improvement label; preserve numerical claims and individual outcomes.

**Reason:** One favorable child could previously hide another linked sensitive, failed or negative outcome. The actual no-candidate study never entered that branch. Append classifier/full-source hashes and verify unchanged six-output/scalar evidence with fresh full tests and actual audit.

**Cost if wrong:** Classification may require further adjudication if evidence is mixed. Old measurement configurations still require their exact historical source or fresh linked IDs; this correction authorizes no measurements, bootstrap draws or silent reinterpretation.

<details>
<summary>Original ruling, source line 160</summary>

```text
- Ruling: finalreview’s verified publication-qualification defect permits one additional tracked report-classification/test amendment beyond prior renderer scope. Actual no-candidate outputs/data/intervals are unchanged; no new measurements or bootstrap draws. Bind new fullsource/classifier SHA, preserve historicalsourceced, and verify all6actualoutputs/scalarc64 unchanged with freshfulltests+actualaudit. Cost if wrong: report classification may need further adjudication and old measurement configs still require exactoldsource/freshlinkedIDs; no silent data reinterpretation is allowed.
```

</details>
