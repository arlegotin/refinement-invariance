# RF7B focused proof-layering builder check — FULL

## Scope and recommendation

This is an architecture feasibility check, not a task review, source acceptance, implementation or release decision. It uses the frozen `rf7b-controller-handoff-source/` copy identified by the controller as the 97-file manifest `c1236e3eae18fe115f21df32e092ab6e0fbe55958b19b470c9da900078953814`; HEAD identity `394304e8a639a5edb96da5258791b6e6bd27f2b2` and snapshot equality are controller-provided independently verified facts, not checks repeated here. I read the FULL current RF7B report, FULL resource-update companion including R91 section 4.0, authority companion sections 2/3 and relevant authority details, and actual frozen reader code. No tests, Python imports, Git commands, source/test edits, actual operations or delegation were performed. This report is the sole write.

Recommend permitting a narrow, explicit **single validation-call frame** for the closed fresh ancestry, with a validated-protocol constituent capability and a separate completed-stage/prefix obligation retained by the existing read/closure owner. Remove duplicate graph expansion by passing completed results to named joins. Do not make `_ReportReadScope`'s existing nonreusable proofs reusable. Do not store a second general-purpose semantic cache. No public wire schema or public trust/skip argument is necessary.

Removing duplicate reads inside `_validate_protocol` is useful but insufficient. The suite, pilot and inference readers independently re-enter that protocol, and resource-prefix replay independently re-enters earlier completed owners. The solution must distinguish four facts: complete protocol validation; complete constituent validation; validated running owner prefix; complete finalized owner. None implies the later facts by itself.

The full genuine lifecycle remains unproven. GREEN21 reached completed selection and development authorization, and its shutdown behavior prevents treating its total elapsed as a pure application benchmark. This recommendation neither assumes a lifecycle pass nor promises an elapsed bound.

## Concrete traversal and why local deletion alone fails

References below are relative to the frozen source's `src/rilo/`.

* `trajectory_protocol.py:187–301`: `_validate_protocol` validates authority, reads the same stages through `_finalization_references`, selection and pilot joins, then its final prior loop and parent join. Those comparisons are independently required; their repeated loaders are not. `_verify_selection` also validates every trial summary, which must survive factoring.
* `trajectory_results_first.py:343–407`: `_validate_authority_protocol` reads each predecessor, checks source/role/accounting, and checks its protocol ancestry. Its existing finalization3 shortcut at lines 397–400 already avoids re-proving a bound protocol for one comparison, but other consumers still expand the graph. Child handling rereads oracle and invokes `_qualification_science` after the three parent completion reads. `_project_role` separately loads selection. `validate_results_first_authorization` also calls `_validate_payload` after `_receipt` has already validated the authority at its initial config; current-role projection must remain, but invariant historical authority need not be rebuilt at every use.
* `trajectory_resource_updates.py:632–735`: `_read_finalization` validates protocol, replays index2, then `_validate_payload_resources` calls plain `finalized_suites`. That function registers suite resource roots with `reader`, but its suite reader has no reader argument. This does not retain all suite byte/absence obligations for a direct `scope.stage_payload` call.
* `trajectories.py:655–790`: a completed suite validates its seal, journal, manifest membership, full rows/evidence, summaries and direct work, then `_validate_completed_v2` calls public `validate_protocol`. Repeating that for every suite repeatedly expands the enclosing protocol. The `.overrun.json` absence test at line 667 is a real validity condition, not a referenced file that a later generic hash barrier can rediscover.
* `trajectory_evidence.py:58–89,829–875`: kind-specific raw validation happens before enclosing finalization. Inference3 obtains protocol and finalized suites here. `trajectory_protocol.py:1062–1116` obtains suites and protocol again for pilot2. Their private constituent entrypoints must accept the same completed protocol proof; otherwise optimizing the outer finalizer does not reach the expensive calls.
* Narrow adjacent propagation seam: `trajectory_planning.py:51–135` has `_binding`, `_validate_check`, `_validate_extension` and `_admitted_pilot_ids`. Their protocol reentry and check/extension recursion must receive the explicit protocol/adjacent-check context. This is a named required seam, not a request to review planning generally. Each SD check, extension, sample and denominator assertion remains required.
* `trajectory_resource_updates.py:163–195`: `_replay(... on_end=_retained_end)` reads each prior stage fully; that prior stage replays its own earlier prefix and repeats the process. Closed ancestry reuse should not turn arbitrary journal history into an unbounded map of completed owners.
* `trajectory_report_read.py:333–375`: ordinary dependencies, guards and typed roots already have barrier machinery, but `_validated` intentionally withholds reusable proofs for these paths. Reusing the whole report scope is therefore not equivalent to eliminating graph expansion; `_resource_reference` can additionally perform BI membership passes for each ordinary read.
* `trajectory_report_inputs.py:272–305,471–551`: generic closure walking can repeat completed-suite validation, and `_ClosureView` carries references and typed resource/bootstrap roots but no absent/location guards or completed-stage/prefix roots. A candidate closure's successful suite read cannot confer its future absence obligation by transferring only file hashes.

## Small private interface and call graph

The following are proposed private names and semantic contracts, not required public API names. Keep them in the existing relevant modules; do not introduce a framework or new persisted receipt.

```python
class _ProtocolValidationCall:
    # Created by a top-level protocol/stage/raw-kind validation or barrier.
    # Explicitly passed; never global, thread-local, or attached as a long-lived
    # result cache to a report scope or scientific execution owner.
    # Holds the declared fresh ancestry slots, active-call identity and sink.
    ...

_validate_protocol_in_call(protocol_or_ref, *, sealed, call) -> _ValidatedProtocol
_read_anchor_in_call(ref, *, expected_kind, call) -> _ValidatedAnchor
_validate_authority_for_call(ref, *, call) -> _ValidatedAuthority

_validate_role_and_ancestry(protocol, authority, anchors, *, call) -> None
_verify_selection_join(config, selection_anchor, *, call) -> None
_verify_pilot_join(config, provenance, pilot_anchor, *, require_feasible, call) -> None
_finalization_refs_from_anchors(ordered_refs, anchors, *, call) -> list

_load_completed_constituent(root, suite_key, provenance, *, protocol_proof, call)
_iter_finalized_constituents(config, provenance, ids, *, protocol_proof, call)
_validate_pilot_constituents(value, arrays, *, protocol_proof, call)
_validate_inference_constituents(value, arrays, *, protocol_proof, call)

_validate_owner_prefix(snapshot, *, protocol_proof, call) -> _ValidatedOwnerPrefix
_validate_completed_owner(ref, raw, seal, *, protocol_proof, prefix_proof, call)
    -> _CompletedStageProof

_verify_completed_stage_root(root_obligation, *, call) -> None
```

`_ValidatedProtocol`, `_ValidatedAnchor`, `_ValidatedAuthority`, `_ValidatedOwnerPrefix` and `_CompletedStageProof` are internal issued handles. A plain dict, matching fields, hash alone, or caller-created dataclass must not grant proof. Validate exact type, issuing active call identity, exact bound ref/config/mode, and registered issuance/completed status. Return ordinary independent payload copies from existing public interfaces. No handle escapes a validation call. In-progress entries reject cycles; they never satisfy a request for a completed proof.

The frame is restricted to the explicit current graph: at most nine predecessor anchor slots, the current protocol and its explicit parent/bound predecessor protocols, and the one exact authority. Populate only refs allowed by the validated ordered-prefix/parent graph. Do not include the authority's historical arbitrary evidence, pilot checks, trials, suites, resource events or provision children in that slot table. For qualification with many linked children, process a child graph at a time and discard it; do not accumulate every child's protocols in this frame.

Store compact completed control projections/handles needed by joins, not all numerical arrays, suite rows, trial histories or repeated copies of receipts. A selection join can use validated selected methods/hash/config after its complete trial audit; a pilot join uses the validated final planning/config/measurement result after its complete ordered checks. These projections are useful only because the issuing handle also owns the dependencies, not because the scalars prove their origin. If an existing API needs a full raw payload, read/return it normally; do not keep arbitrary payload histories as an optimization.

Recommended protocol flow:

```text
public validate_protocol / read_stage_receipt / direct owned stage_payload
  -> establish one private call and obligation sink
  -> closed shape/config/ref and identity checks
  -> full invariant authority/history proof once for that exact authority
  -> resolve exact fresh predecessor slots in dependency order
       -> full predecessor protocol once
       -> full predecessor raw + owner finalization once
  -> role projection and exact ancestry/source/accounting joins on those handles
  -> finalization-evidence, selection, pilot/reservation and parent joins
       consume those completed handles; do not call public full readers again
  -> all remaining protocol provenance/seal/mode checks
  -> issue completed protocol handle
  -> for a stage: validate kind constituents using that protocol handle;
       validate prefix/adoption/full finalization; issue completed stage proof
  -> retain ordinary/typed/absence obligations; finish outer barrier as applicable
```

This requires ordering private stage loading carefully. `_read_stage_receipt` currently starts with `_read_receipt`, which performs pilot/inference semantics before finalization. For the explicit route, use `_decode_receipt` to obtain the raw bytes/arrays and validate the envelope/owner shapes, acquire the exact protocol proof, then run every existing kind validator through a private proof-consuming path, and finish all finalization checks. Decoding alone never issues a success proof. Standalone raw-kind readers still perform their complete existing raw semantics; they cannot return a completed-owner capability. Standalone completed-suite readers create their own call, fully validate their protocol and retain the constituent-only meaning specified by R91.

Authority factoring must separate invariant authorization/history from the per-config projection and live checks. `_validate_payload` presently combines these. A full invariant authority handle cannot bypass `_validate_role_config`, child allocation, source equality or operation-kind checks for a different config. The same applies to `sealed=True`: an unsealed protocol handle cannot satisfy it. Live source/registry/physical admission remains its existing separate operation and cannot be satisfied by a cold handle. Historical scope plus `live=True` continues to reject.

## Streaming prefix proof, without an event cache

The protocol handle solves suite/check reentry, but `_retained_end` needs an explicit constituent/full-owner split as well. Retain existing bounded `_events`, `_advance`, stream hashing and BI chain validators. Walk a prefix forward with constant running state. Before processing an END, the walk has established all earlier completed END obligations and the current owner's START/ADOPT prefix. It can issue a narrow current-prefix witness for that position, tied to the running canonical hash, byte length, exact protocol, start hash and effective state.

Validate that END's referenced raw and separate finalization with a private completed-owner validator that consumes this witness. It must still stream-check the owner's retained index snapshot's exact bytes/hash/length against the already validated prefix position, validate its canonical namespace, the separate two-row finalization journal, reconstructed terminal E, index/operation membership, raw kind/source/config, all gates, numerical/suite constituents and ordinary dependencies. It must not call a full reader that recursively replays all earlier ENDs again. Only after those checks may the forward walk advance the completed elapsed state and use it as a predecessor fact for the next owner. Any exception aborts issuance and the outer proof.

A prefix witness is not a completed-owner proof. The current open snapshot can legitimately support checking its suites and proposed END, but only full finalization issues the completed proof. Inference's admission snapshot additionally requires exact byte-prefix comparison with the final snapshot, exact owner start, prospective cap and no later cap change. `_completed_end`'s live mandatory-pointer checks remain separate; cold witnesses never authorize live handoff or resume.

Do not retain a dictionary of all ENDs or adopted provisions. Comparing earlier immutable snapshots may require additional bounded byte passes; that is acceptable. This proposal removes semantic graph re-expansion, not every necessary I/O pass or all quadratic byte work. Existing exact `_merge_completed_prefix` byte comparisons continue to deduplicate overlapping owner durations. A scalar total, last ref or start hash does not replace them.

Pilot check/extension traversal has the analogous small adjacent-state opportunity: after a full check proves its exact prefix/SD evidence, the next extension may consume that issued adjacent-check result rather than recursively proving the entire earlier check chain. Retain one adjacent result while streaming the ordered list, with no eager check/curve/sample history. A standalone check or extension starts a fresh validation walk through its actual predecessors. No change to SD decisions, seed maps or numerical audit is implied.

## Constituent and owner proof obligations

The private suite path removes only its recursive full-protocol call. It still validates every condition in `load_completed_admission` and `_validate_completed_v2`: exact suite/config/provenance, field/version and integer types, scope-derived literal claim label, admission protocol hash/ref/purpose, full configured row denominator, receipt/finalization gates and equal effective refs, accounting/timing, manifest membership, suite bytes, row/task/curve evidence, summary index/summaries, direct work and its journal, completed suite journal and seal, and publication-overrun absence. Bind admission.protocol to the exact proof ref and config/source, not merely a semantically equal dict.

For explicit authority, preserve strict homogeneous provision2 descent to the exact initial ref and every source/config/plan-stage/N/root/alias obligation. Null authority and legacy retain exact prior dispatch/equality. A suite proof alone proves no owner adoption or successful stage.

For phase/pilot, stream every admitted suite and compare its effective resource gate with START/ADOPT states of that **exact producing owner**, using the validated immutable prefix. An unused valid successor or another owner's state rejects. Preserve pilot extension membership and complete configured phase denominator, phase projections and all evidence/accounting/status comparisons. The stream may rescan the immutable prefix for each gate to remain bounded; it must not make an adopted-ref set proportional to history.

Inference and oracle consume suites produced by the earlier phase owner, not suites produced inside their own inference/oracle owner. Their own prefix validation must fully close the retained phase END, including that phase's suite-adoption proof; their values/details/oracle join must use the exact same suite identity/bytes and denominator. Do not accidentally require a phase suite's gate to have been adopted inside the inference owner, or accept chain descent without the producing phase's complete closure. Subsequent owner prefixes and cross-role ancestors stay distinct even if their effective refs or cumulative durations happen to match.

Source proof remains ordinary proof. All provenance evidence, source manifests, authority decision/contextual snapshots and declared machine dependencies remain hash-bound under their original parsers. In particular an ordinary protocol may exceed the resource-header parser limit: preserve GREEN22's ordinary protocol path and never apply `_small_reference` to it. There is no source-manifest exemption.

## Direct owned reads, closure transfer and final barriers

Add a narrow **completed-stage root obligation** to the existing owned reader/closure mechanisms. Its immutable identity should include the exact typed raw ref, pinned seal ref, exact protocol ref, index2 ref, immutable owner-prefix ref and start identity, with a complete checked dependency fingerprint/descriptor sufficient to detect substitution. These fields schedule revalidation; they are not serialized authorization or a caller-provided success token. Verify descriptor equality against the actual completed stage before registration.

`scope.stage_payload(ref)` must register this root as part of successful full finalization even when no `EvidenceClosure.walk` is involved. Its suite constituent traversal must retain or stream-verify every dependent byte and register `absent(completed-admission-<token>.overrun.json)` and relevant location guards. Include stage `<pointer>.overrun`, missing-manifest/missing-suite conditions used to derive incomplete outcomes, and any other absence observation that affects the returned stage. A missing suite can be protected by the pinned manifest membership plus the typed denominator recheck; if the manifest itself is missing, retain that absence rather than treating it as no dependency.

Do not solve this by adding all suite/curve/sample/provision children to a new permanent cache. A typed completed-stage root can own the bounded rescan of its constituent graph. Ordinary flat references already retained by existing closure remain ordinary. Resource inventory backing remains opaque and is replayed only through its BI typed owner; bootstrap samples remain their typed bounded roots; resource and finalization journals remain streamed roots. Constituent rechecks need the private protocol/prefix handles so barriers do not recreate the multiplicative traversal.

For a top-level cold call that uses transient proof reuse, use an ephemeral obligation sink and verify its collected obligations before returning; nothing survives the call. For a caller-owned read scope, registration occurs before returning and the existing caller's final barrier rechecks it. Do not silently assume that the scope context manager invokes `barrier`: its current `__exit__` only clears state. Public return behavior must remain explicit and independently tested.

Extend `_ClosureView`/`_validated_view`/`_adopt_view` only as required to transfer completed-stage root descriptors and their absence/location/stream semantics, alongside current ordinary references, contextual records, bootstrap, inventory and provision roots. Two acceptable representations are explicit guard/stream fields or guards regenerated by complete typed stage-root validation at adoption; either must preserve exact source expectations and final-barrier behavior. A flat `(path, sha)` list alone is insufficient. Cold `EvidenceClosure()` has a separate `_resource_read`; ensure its stage roots reach its own `result()` and validated view even when `_report_read is None`.

Merge must revalidate these exact roots in the destination context, including canonical ref/config/owner matching, before granting any constituent consumption right. Expand the existing atomic touched-entry rollback to cover newly introduced stage roots, guards, streamed markers and any subordinate registrations/pins installed by this attempt. Existing `_resource_registration` only snapshots resource-root maps and resource pins; `_validated` likewise has selective rollback. Do not assume either automatically rolls back a new root type or guards. A late failure must leave no new capability, poisoned root mapping, stale typed interception or successful "seen" entry. Previously valid destination obligations must remain intact. Transferred handles themselves are invalid because their issuing call has ended; transfer only obligations and rebuild the proof.

At each final barrier, with a fresh private call frame:

1. Recheck exact ordinary refs, paths/inodes and contextual decision/source bytes under existing rules; do not refresh expected hashes from current files.
2. Recheck all absence/location guards, including a suite-overrun marker created after the original stage read or after closure merge.
3. Revalidate typed provision chains and inventories, including nested backing and aliases, with the original config/fingerprint and bounded BI APIs; preserve cold as-of semantics.
4. Rehash/replay immutable owner/admission/finalization snapshots; prove ordered completed earlier ENDs, exact current owner adoption for every produced suite, checkpoint containment/cap, terminal E/J/S identity and operation3 membership. Recheck stage/suite projections and denominator from their bound bytes.
5. Revalidate typed BootstrapSamples roots and all required numerical identity/repetition/chunk/summary obligations with the independent bounded read allowance.

The barrier's own root-validation calls must not recursively start another outer barrier. Use the explicit private verifier and one call frame; root registrations may be idempotently checked/collected within it. This is a call-graph boundary, not a boolean saying to skip validation. Cold barriers never read today's mutable owner tail, live acquisition holds/free space/RSS, mutable registry, current discovery/source, RNG or retired execution limits. Live handoff still proves the actual durable closes and current effective-resource admission independently.

## Exact contract clarification recommended

No closed persisted field set needs correction. Add this narrow interpretation after resource companion section 4.0, and reference it from the authority temporal-graph section if the controller adopts it:

> Within one explicit validation call, a reader may consume an internally issued result of complete validation of the exact same immutable protocol or predecessor anchor instead of recursively invoking its full validator again. The result is bound to its active issuing call, complete mode/config/source/ref checks and all ordinary, typed and absence obligations. It cannot be supplied by caller dictionaries, used across calls, or satisfy an in-progress proof. Fresh predecessor state is bounded by the closed ordered graph (at most nine anchors); arbitrary histories and constituents are streamed. Constituent suite/check/prefix validation may consume these completed protocol/adjacent-prefix facts, but a completed stage is established only after all constituent and exact producing-owner adoption/finalization checks. Direct cold reads, direct owned stage reads, closure adoption and final publication barriers preserve and recheck those complete obligations. Existing nonreusable markers, live checks, wire schemas and historical dispatch remain unchanged.

Also explicitly name `trajectory_planning.py` and the narrow `trajectory_report_inputs.py` view/merge/result seams as permitted propagation edits if they are outside the resumed actor's allowed file list. Omitting them would leave protocol reentry and the merged absence-proof gap. This recommendation is not permission to change planning science or redesign BI.

## Alternatives rejected

* **Delete the final prior loop or authority predecessor checks:** removes distinct source/version/evidence/ordered-role obligations. Factor loaders; preserve every predicate.
* **Only return `_validate_authority_protocol`'s loaded dicts:** fixes several repeated reads but leaves per-suite, pilot-check, inference and `_retained_end` expansion. Plain dicts also carry no completed-call provenance.
* **Use the existing report semantic cache more broadly:** nonreusable markers explicitly prevent it, and ordinary reads can add repeated typed membership passes. Removing markers would assert a proof closure that these direct reader paths do not currently retain.
* **Global/context-variable/LRU cache keyed by path/hash/config or effective provision:** survives the intended boundary, admits mutable/caller confusion, and does not retain suite absence or nested typed backing obligations. A hash of a scalar state cannot prove its adoption history.
* **Pass `trusted_protocol`, `skip_owner`, `validated=True`, or arbitrary already-validated payload kwargs:** allows an incomplete/caller-created object to grant the proof. Use issued exact-purpose handles and private routines with narrower stated postconditions.
* **Use a complete owner proof to validate the same owner's raw constituents:** circular. Acquire full protocol and validated prefix facts first, validate constituents, then issue full completion.
* **Hash only finalization3/index2 or retain only its terminal provision:** does not cover a newly created suite-overrun marker, missing denominator observations, nested inference checkpoint, inventory backing or individual suite adoption in the proper owner.
* **Eager adopted-ref/END/check/suite maps:** unbounded in history and duplicate existing typed machinery. Bounded streaming and adjacent state suffice; repeated necessary byte scans are acceptable.
* **Convert historical reads into live admission or read current journal tails:** changes the as-of contract and can invalidate genuine past evidence after later valid work. Live durable handoff remains a separate proof.

## Meaningful implementation regressions and release evidence

These are requirements for the resumed implementer, not tests executed by this check. Use genuine explicit-authority fixtures/producers and wrapping counters rather than success mocks.

1. **Call counts:** on a genuine multi-role graph, count actual full protocol/anchor expansion within one top-level call. Each admitted anchor/protocol expands once per semantic mode; increasing suite count does not multiply ancestor expansion. Selection named-ref, pilot named-ref, finalization-evidence, final prior loop and child parent joins consume their completed handles. A second independent call and every final barrier perform fresh validation. Historical evidence still undergoes its ordinary validators.
2. **Byte/science equivalence:** compare cold and owned results, ordered finalization refs, suite/phase projections, selected-method bindings, pilot decisions, inference values/details/sample identities and exact elapsed prefix accounting. Freeze protocol/config/source bytes before execution and assert unchanged bytes, fixed N, batches, precision and seeds. Preserve the >4 MiB ordinary-protocol regression.
3. **Capability rejection:** caller dict/fake handle, wrong call, closed call, wrong ref/kind/config/role, stale source, changed `sealed` demand, cycle/in-progress entry and child-parent substitution reject. Exceptions never leave a completed entry available for a caught retry.
4. **R91 adoption:** genuine suite using a same-owner adopted successor passes; a fully valid unused successor, valid foreign-owner state, another initial chain, missing/reordered stage denominator and changed suite admission/seal/gate linkage reject both cold and owned. Inference accepts its actual earlier phase-owned suites only through complete prior phase closure.
5. **Direct owned barrier:** call only `scope.stage_payload` on a genuine phase/pilot/inference, mutate a suite row/curve/summary/direct journal or create the suite `.overrun.json` marker afterward, then require `scope.barrier([])` to reject. No intervening `EvidenceClosure.walk` should be needed to install the obligation.
6. **Merged barrier and atomicity:** validate a candidate closure, merge it into another closure/scope, then mutate nested inventory backing, immutable owner prefix or inference admission checkpoint; create a suite-overrun marker after merge. All reject at the destination barrier. Inject a late validation/merge failure and prove that new stage/resource/bootstrap roots, guards/stream registrations, pins and seen entries roll back while prior destination obligations remain valid; retry must perform complete validation rather than consume residue.
7. **Historical prefix and boundedness:** retain a valid earlier stage, append later genuine owners/adoptions and prove cold read equality despite a malformed later mutable tail. Mutate the actual retained earlier snapshot and reject. Exercise many journal/provision/check constituents with bounded-read traps and existing RSS methodology; no event/alias/row/sample history table. Count semantic END validation to exclude recursive prefix-tree expansion, without asserting an arbitrary elapsed cap.
8. **Live separation:** preserved unknown-tail/rollback and actual mandatory-pointer tests reject unsafe handoff; a cold proof cannot start/resume an owner. Cold sentinels trap discovery, RNG, mutable registry/tail/current physical admission and old execution-limit queries. Preserve all legacy/null-authority exact dispatch and nonreusable markers.
9. **Actual completion:** run the genuine calibration → eta → selection → development → frontier → pilot → protected N2 phase → larger-cap inference3 → owned oracle-operation3 → independent linked child/qualification2/report-input2 lifecycle, including its required unfavorable/incomplete outcomes and remaining negatives. Then run the exact required four-module gate and affected modules at one frozen revision, retain actual outcomes/manifests and perform controller review. Call-count evidence cannot replace this lifecycle.

## Controller decision requested

Adopt the explicit per-call protocol/anchor and streaming prefix/constituent split, and require the typed completed-stage root to survive direct reads and closure transfer. Confirm the narrow adjacent propagation seams are within the resumed actor's scope. There is no unresolved user preference or need for a broad caching design. Selection callback boundary and rendering-cost questions in the RF7B report are separate controller decisions and were deliberately not adjudicated here.
