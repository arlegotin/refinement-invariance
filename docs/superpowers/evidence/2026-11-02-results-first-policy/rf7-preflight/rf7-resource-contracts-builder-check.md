# RF7 resource contracts — focused feasibility check

Verdict: feasible architecture, with two material lifecycle clarifications required before adoption/source work. No user preference or new framework is needed. This is proposal feasibility, not source acceptance or a finding that future RF7 code is missing.

Read the complete resource-update proposal and controller self-review, the RF6/RF7 planning contracts, and the bounded-inventory design including Ruling71's typed provision-chain composition. Concrete source observations below use only `git show 1e4d066:<named path>`. No current BI3 source was inspected, no imports/tests/science/discovery/registry/ID operations were executed, and only this report was written.

## 1. Required correction: oracle operation publication has a later lifecycle

The proposal's exact terminal closure is E (owner end), J (finalization end), S (finalization3), with their combined bytes bounded before any terminal write. This works for the scientific stage itself. It does not yet place mandatory RF4 oracle-operation2 production.

Pinned evidence:

- `trajectory_protocol.py:730–765`: `_retain_oracle` starts its operation clock, begins the producer attempt, performs the audit, finalizes the scientific oracle, and only then calls `publish_oracle_operation` in fresh mode. The cache branch at :738–744 likewise publishes an operation after substantial readback.
- `trajectory_oracle_operations.py:84–100`: publication validates protocol, hashes the implementation source manifest, calls `_validate`, samples a later elapsed clock, then writes the immutable operation receipt and mutable operation pointer. `_validate` at :57 requires a completed `read_stage_receipt`. The manifest is not just a small cached scalar (:17–20).
- `trajectory_evidence.py:326–345`: the producer-attempt marker itself needs no completion append. Its existing completion evidence is the final raw receipt/seal. There is therefore no hidden producer-attempt end to invent, but the RF4 operation work is real.

Leaving this sequence after S violates the proposed prohibition on post-boundary bulk readback, omits retained receipt/pointer growth from E+J+S, and leaves the owner duration short of required preparation. Merely forwarding `execution` or charging operation.elapsed_ns as another whole duration would not solve it; the latter overlaps audit time already charged to the owner.

Minimal contract adjustment: explicitly specify the RF7 owned oracle-operation publication seam and its boundary before implementation. To preserve the proposed three-object terminal step, move implementation-manifest preparation, protocol/raw verification, and RF4 operation preparation/publication into the open owner before its last physical/time observation; use a narrow private preterminal validator of the prepared scientific result/closure rather than invoking the existing completed-stage public reader. Retain strict completed-stage validation for cold operation readers, and retain the historical public publisher unchanged. Pin how the new owned RF4 boundary treats scientific raw publication versus its subsequent bounded seal; this cannot silently inherit the current publisher's completed-seal ordering. The operation reference need not be inserted into its own oracle raw payload, avoiding a hash cycle; qualification/report binding can retain the independently published operation once both closures complete. Any prepublished operation whose scientific seal never completes remains unusable, and live handoff must check the required complete operation closure.

If RF4's exact existing boundary string necessarily includes the completed scientific seal, the above reorder needs an explicit new-mode boundary amendment; it must not be claimed compatible by implication. In that case the controller must instead explicitly include the operation receipt/pointer and their actual timing in the terminal contract. The present proposal does neither. This is the only substantive unresolved timing/accounting choice; no new reserve fraction, scheduler, or scientific setting is implicated.

Add focused failure/order coverage: no implementation hashing/full receipt readback after the final owner observation; all required operation bytes physically charged; operation preparation/publication failure never permits a new owner; fresh audit and cached readback modes remain distinct; the operation duration is never added again to the overlapping owner duration.

## 2. Required correction: pin successful owner completion for the actual ingress routes

The six added keyword-only arguments fit the frozen public signatures. Selection and phase already forward into one private owner; inference/oracle and replication need their proposed RF7 owner orchestration. RF6's future fixture selection/pilot mode is compatible, and its null-authority fixtures correctly remain outside update rights. No guard patch or fabricated completed inference is needed.

However, `collect_trajectory_profiles` is currently a collector, not a finalizing producer: `trajectory_profiles.py:164–168` opens an owner and returns `_collect_trajectory_profiles_in_execution`; :226–231 returns a profile dictionary. The separate `collect_trajectory_calibration` wrapper in `trajectory_evidence.py:348–363` invokes `_retain_calibration`, whose :391 call actually finalizes. A rule-enabled profiles call cannot append the required end2.raw or satisfy the proposed closed handoff by copying its current wrapper unchanged.

Minimal adjustment: state that the rule-enabled public profiles route finalizes its calibration evidence through the existing private retention path under the same owner, before returning its established collector result. Do not create another calibration owner. Keep legacy/null-authority collector behavior exact. Ensure the calibration wrapper can use that same private route without double finalization.

Also pin the exact operation-kind/receipt-kind compatibility table for the new journal, including inference/oracle and phase-to-selection. State that complete cache reads happen before opening a new scientific owner (with unknown-tail/live admission protection where required); an already-completed raw receipt cannot close a newly appended start belonging to a different finalization prefix. Pinned phase and collector cache branches currently occur inside owners (`trajectory_protocol.py:531–532`, `trajectory_profiles.py:179–185`, `trajectory_evidence.py:358–361`). Cached oracle-operation publication is actual new work and follows correction 1, not a free cache bypass.

The existing standalone suite/twins owner routes are outside the six amended ingresses and do not publish a stage raw/finalization3 (`trajectories.py:783–794`). Either give them an explicit compatible completion route or reject them before a rule-enabled owner start; do not accidentally leave an unclosable new-format owner by globally switching every `_StageExecution`. This does not alter historical paths or private suites nested under a phase owner.

## Contracts otherwise feasible

- The fixed authorization discriminator, exact protocol3 reference and independently validated authority provide prospective update rights without rewriting protocol3. Genuine nonclaimable authority fixtures and original-field authorization/frozen-buffer integration are adjacent RF7 prerequisites, not claims made by this companion.
- Deeply copied immutable metadata, current-gate → hook → next-unit gate, and direct-successor adoption are implementable through the existing private controller boundaries. No outcome/RNG context or learner owner access is necessary. The current-admission v2 workspace-shortage exception must remain operational as already required in the proposal.
- Start2/adoption1/end2 hash chaining has no intrinsic cycle. A current immutable prefix excludes its own end; the end binds the raw result; inference's earlier checkpoint excludes that end. Prior owner raw closures point backward. Stream these relationships with bounded state/typed obligations rather than recursively expanding every historical raw/provision into generic retained maps.
- The unified ledger replaces only owner accounting journals. Root/source/protocol identity, durable append before state change, no open-tail resume, and direct-predecessor chain checks are sufficient to derive the next owner's effective provision without mutable latest authority.
- The owner-specific finalization pathname fixes the mutable per-kind reuse problem. Its exact two rows retain the original base observation. One index2 entry binds the owner-prefix snapshot, while seal.journal independently binds the two-row journal. The equations `T=L+c=base+F`, `F>=0`, and E/J/raw equality are mutually consistent. The normal E+J+S bound includes the formerly uncharged owner end; `__exit__` must not append or run another successful close after it. SuiteStore close only releases its lock in the frozen source (`artifacts.py:393–403`), so it supplies no additional retained completion record.
- Cold reconstruction can validate E without reading the mutable live tail. Live admission separately requires actual durable closure, so a partial E/J/S publication cannot authorize another owner. Earlier immutable prefix and admission obligations prevent rollback while preserving historical as-of results.
- Prospective inference cap approval and a pre-allocation checkpoint fit the existing owned numeric path. Freeze the cap across endpoints; bootstrap sample identity and numeric schemas remain unchanged. Inference3's one memory-budget exception can coexist with exact inference2 whole-budget equality. Cold reading uses its own admitted workspace rather than allocating the historical cap.
- The RF6/RF7 matrix explicitly permits inference2/inference3, preserves null/incomplete qualification semantics, and requires all-linked operation/resource/sample closure. BI3's root-only typed provision-chain obligations are the appropriate bounded composition; no inspection or presumed acceptance of unfinished BI3 code is needed.

The report identifies contract corrections only. It does not authorize source work, actual execution, a broad branch review, or relaxation of RF6/RF7 release gates.

## Scoped correction recheck

Re-read the revised resource-update proposal, especially sections 4, 4.1 and 6. Both original lifecycle findings are addressed. One exact boundary-literal correction remains; no further lifecycle redesign is required.

The new owned oracle-operation3 version makes the changed ordering explicit while preserving operation2. Manifest hashing, prepared-raw validation, operation publication and index2 publication now precede the owner's final physical/time observation. Index2's exact `operation_evidence` membership binds the required operation into live handoff and cold closure. The narrow metadata comparison against the already validated enclosing raw/protocol/owner breaks recursive stage reentry without treating an unsealed operation as completed evidence. The operation's publication work is charged inside the owner's later observation, and its descriptive elapsed is not added again. Failure before full scientific closure remains unusable. This resolves finding 1's substantive ordering, storage and accounting issue.

Profiles now finalize calibration under their existing owner; the calibration wrapper avoids duplicate finalization. Complete cache reads precede new scientific starts, reject a non-None callback, and cannot close a new owner with an old raw receipt. Cached operation2 work remains separately measured, with no concurrently open scientific owner. The config-derived closed operation/raw-kind table and early rejection of standalone rule-enabled suite/twins close finding 2. Historical paths and the RF6 incomplete-fixture scope remain intact.

The remaining introduced contradiction is the exact operation3 `boundary` string. It currently says `owned independent audit, scientific raw and oracle operation publication; excludes bounded terminal owner end, finalization end and seal`, but the following paragraph correctly samples operation elapsed before publishing its own receipt/pointer and explicitly excludes their preparation/write. Therefore that elapsed observation cannot claim to include oracle operation publication. The enclosing owner covers that publication; the operation receipt's own elapsed does not.

Minimal correction: replace only the new operation3 boundary literal with:

```
owned independent audit and scientific raw publication; excludes oracle operation receipt and pointer preparation and write, and bounded terminal owner end, finalization end and seal
```

Keep the specified sampling/publication order, exact operation3 fields, later owner observation, and historical operation2 literal unchanged. With that textual correction, the two reviewed lifecycle contracts are feasible with no material open question. This scoped recheck introduced no source reads beyond the earlier pinned observations, no tests/imports/execution, and no source authorization.
