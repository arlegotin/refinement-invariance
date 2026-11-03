# Results-First Resource Update Contracts

This RF7 companion fills the load-bearing provision-update gap recorded in Ruling69. BI2 preserves initial trajectory protocol/owner/seal bindings; the [bounded inventory design](2026-11-02-bounded-resource-inventory-design.md) supplies safe provision2 creation, holds and typed chain closure. These contracts were adopted in Ruling72 after controller self-review, a fresh focused builder check and scoped lifecycle recheck with its exact boundary correction. They authorize no actual execution. BI3/RF6 and RF7 source/release gates still apply.

Controller self-review retained the exact immutable authority before work, explicit optional callback ingress, no numerical/outcome context, current versus prospective physical gates, direct-successor replay, bounded journal state, existing separate finalization clock base, complete terminal-byte charge and historical version dispatch. The source review's existing trajectory acquisition exception-category observation must be covered when RF7 creates its new owner-admission route; a genuine workspace shortage remains operational, never historical corruption.

This is a trajectory contract. RF7 core still owns the complete fresh authorization/role-root/fixture schema and original-field new frozen/confirmation integration, including corresponding prospective buffer approval where required. Do not infer unsupported field authority or claim all public release work is implemented here. The new private replay/checkpoint code should live in focused `src/rilo/trajectory_resource_updates.py` with `tests/test_trajectory_resource_updates.py`; existing owner/producer/readers consume it. Module-local helpers may be chosen coherently within RF7; no new public scheduler or generic transaction framework is intended.

## 1. Explicit authority, unchanged protocol3

RF7's new `trajectory_results_first_authorization_v1` payload gains required, closed field:

```
resource_update_rule = 'same_identity_append_only_provision_and_bootstrap_memory_v1'
```

Its existing protocol3 reference binds that rule before work. Protocol3's field set and sealed bytes remain unchanged. Require the rule's exact discriminator and the complete independently validated RF7 authority/config/source/role-root/allocation binding; a string appearing in an arbitrary dictionary grants nothing. Unknown/mixed rules reject before an update is considered.

A null-authority fixture protocol3 has **no update rights** and keeps its exact initial-provision/finalization2/inference2 behavior. RF7 update conformance uses a genuine explicit nonclaimable fixture authority with temporary, valid lineage/allocation evidence and the same proof checks, never a trust flag. RF7 core owns that authority's remaining exact schema and fixture construction. This is the only neighboring authorization prerequisite; no protocol4 or historical source exception is needed.

## 2. Reachable, resource-only ingress

Pin the public ingress exactly, adding only keyword-only `resource_update=None`:

```
run_trajectory_phase(config, *, protocol=None, resource_update=None)
select_trajectory_rates(config, store, *, resource_update=None)
analyze_trajectories(protocol, *, resource_update=None)
replicate_trajectories(protocol, *, resource_update=None)
collect_trajectory_profiles(config, *, resource_update=None)
collect_trajectory_oracle(config, *, resource_update=None)
```

Private orchestration forwards the hook to the sole `_StageExecution`, including replication's owned child calls. Existing arguments/defaults and default old-path behavior remain unchanged. A non-None hook on legacy or null-authority execution rejects before work. This is an explicit, narrow API amendment; a helper accepting an execution object alone is insufficient because these entrypoints construct their owner internally.

The hook receives a deeply immutable, independently copied context (including immutable copied refs and tuple rows, with no shared mutable descendants) with exactly:

```
boundary, configuration_hash, source_tree_hash, protocol,
initial_resource_provision, resource_provision,
bootstrap_memory_bytes, memory_allowance_bytes, peak_rss_bytes,
filesystems, required_bootstrap_memory_bytes
```

Refs are immutable plain refs. `filesystems` is a tuple of rows with exactly `device, occupied_bytes, free_bytes, envelope_bytes, reserve_bytes, remaining_planned_bytes, next_growth_bytes`. The last field is the controlled producer's forecast for its next complete retained work unit/publication. `required_bootstrap_memory_bytes` is None outside inference and otherwise a positive exact integer derived from fixed input/batch geometry. The context contains no owner/store handle, vectors, endpoint estimates, signs, confidence results, RNG state, stopping decision, or elapsed-time feedback. The hook may return `None` or exactly `{resource_provision:plain_ref, bootstrap_memory_bytes:positive_int}`. No bool-as-int, mutable-head path, filename-based selection or arbitrary policy fields are accepted.

Sequence at an eligible controller boundary:

1. Check current ownership/source/config/protocol/registry identities and **current occupied-state** memory/storage/terminal headroom using the current adopted provision. If this fails, stop; do not call the hook to erase a failed boundary.
2. Before prospective NEXT-unit admission or allocation, invoke the hook, including at initial admission/pre-inference and before each complete suite/bootstrap batch/sort/merge unit whose growth is predictable. A controller can prepare a fresh candidate synchronously with BI2's unchanged public producer, current ref as `previous`, fresh measured resource evidence, full forecast and an explicit immutable output path. That time and retained storage belong to the same open owner.
3. If a candidate is returned, validate/adopt as below. Then check actual next-unit memory/retained-growth projections and terminal headroom under the newly effective or unchanged provision. No draw or allocation occurs before these checks. Callback/preparation/append errors stop the operation, with no retry labeled success.

Invoke prospectively, not only after exhaustion. The controller should provision early using known unit/publication forecasts and measured capacity. Invocation does **not** guarantee renewal under a changing filesystem, and estimates remain estimates. BI2 must guard every preparation growth step; inability to stage is an explicit resource failure. Do not invent a guessed renewal-reserve subsystem, new fraction, count limit or relaxed 30% reserve.

The owner wraps RF5's label-only boundary callback with the known sample object/unit geometry; learners still receive no owner or resource hook. Adoption is allowed only between complete units: never inside an open suite child, uncommitted bootstrap begin/chunk, partial merge, or finalization. The memory decision described below occurs before numerical allocation; storage-only updates may occur between completed bootstrap batches/merge units.

## 3. One ordered journal; initial and effective resources are distinct

For rule-enabled roots use one `execution-results-first.jsonl`, with operation kind carried in its start event. It replaces ONLY the old per-kind owner accounting journals; retain a separate owner-specific finalization journal and its measured-base record, as specified below. This is the small ordering change that avoids a mutable latest pointer, a second adoption journal, or ambiguous handoff between the old per-kind journals. Old/null-authority paths retain their existing journals and parser exactly. A new rule-enabled root does not migrate/reinterpret a historical per-kind execution log; unexpected mixed journals reject. Preserve one top-level owner and no overlapping starts.

All new rows are strict canonical JSON plus LF, closed fields, finite values and exact integers. `previous` is SHA256 of the preceding complete canonical event line, null only on the first start. Start-event SHA256 identifies the owner without allocating a scientific/registry ID.

| Event | Exact fields |
| --- | --- |
| `trajectory_operation_start_v2`, schema2 | `schema_version,kind,configuration_hash,protocol,artifact_root,operation_kind,previous,resource_provision,bootstrap_memory_bytes` |
| `trajectory_resource_adoption_v1`, schema1 | `schema_version,kind,configuration_hash,operation_start_sha256,previous,sequence,prior_provision,resource_provision,bootstrap_memory_bytes,observed_peak_rss_bytes` |
| `trajectory_operation_end_v2`, schema2 | `schema_version,kind,configuration_hash,operation_start_sha256,previous,resource_provision,bootstrap_memory_bytes,resource_adoptions,elapsed_ns,raw` |

First start's resource ref is exactly the protocol's authorized initial ref. Later starts inherit the exact last completed owner's effective ref, derived by replay; each operation starts with the config's initial bootstrap buffer choice. The protocol/config/root/source/rule remain fixed throughout this root. Within an owner, adoption sequences start at1 and are contiguous. End repeats the replayed final state and count. Its `raw` is a typed immutable receipt ref whose kind is compatible with the start's operation_kind; it must equal the corresponding finalization3.raw. Retain earlier completed end raw refs through bounded replay and exact closure; they are not disposable accounting metadata. Only end contributes elapsed time; resource events do not create clocks or overlapping duration sums.

Add private `_StageExecution.adopt_resource_provision(ref, *, bootstrap_memory_bytes=None)->None`, consumed by the hook route, and a shared bounded event replay helper. The helper retains only running hash/state, the active start and adjacent provision records, returning current state/accounting rather than an event list. Journal parsing, prefix copying, hashing and comparison must stream bounded records. During live ownership pin journal inode, byte length and prefix hash; verify expected append-only extension before every append. Flush/fsync adoption before changing in-memory effective state or starting work. An append/fsync failure, truncated line, changed prefix, nested start or open tail fails the owner; no automatic resume, even if a complete adoption line or sample chunk happens to exist.

For every candidate:

- Require fully released provision2, including all preparation-hold checks, before inventory I/O. Its immediate `previous` must equal the currently effective plain ref. Do not skip a provision, accept a fork from an earlier ref, roll back, or silently adopt a namespace's latest file.
- Validate the complete homogeneous chain with BI2. It must reach the exact protocol-authorized initial ref; matching config alone is insufficient. Preserve exact source/config/policy identities, initial planned stage and fixed-N value (including null), root monotonicity, every retained alias, declared devices and all physical gates. A resource event cannot freeze/change N or scientific endpoints.
- Candidate source equals both owner/protocol source and current live source. All prior retained evidence remains intact. No held, foreign, mixed-v1, stale-source or current-shortage provision is accepted.
- Initial admission remains immutable in `execution.admission`. Add private owner state `initial_resource_provision`, `current_resource_provision`, validated `provision`, and `bootstrap_memory_bytes`; update `memory` from the current measured provision only after durable adoption. No historic gate is retroactively made to pass.

At later independent owner entry replay the complete closed ledger, check current journal bytes/identity against every retained bound index2/admission prefix for this root and preserve ordinary unknown-tail protection, then live-validate its derived effective provision. A shorter or different prefix cannot discard already retained adoption evidence. Do not trust a caller-supplied last ref. This permits a fully closed handoff and forbids restart of an unclosed owner.

## 4. Boundaries and terminal/cold evidence

RF7 needs a private owner-admission path that performs the complete protocol/authority validation and existing live source/store/registry checks, then validates replay-derived effective resources. Do not call the original initial-resource live gate again in `publication()` or new-owner admission after valid adoption. Standalone protocol live validation remains initial-authority admission; there is no generic skip-validation flag.

New rule-enabled finalization uses envelope kind `trajectory_stage_finalization_v3`, schema3. Its exact payload is the current finalization2 field set **plus** `initial_resource_provision,bootstrap_memory_bytes`; existing `resource_provision` now means the effective terminal ref. `journal` continues to reference the separate completed finalization journal, never the evolving owner ledger. Use `trajectory_operation_journal_index_v2`, schema2, with the existing index1 field set **plus** `operation_evidence` and policy `'exact_resource_bound_journal_prefixes_v1'`. It binds the immutable bounded-copy snapshot of the new journal and its current origin. `operation_evidence` is exactly an empty list for non-oracle owners and exactly one typed owned oracle-operation3 ref for an oracle owner. Teach the explicit origin allowlist about the one new journal name. Old index1/finalization2 dispatch remains exact.

The separate finalization journal is owner-specific: `artifact_root/trajectory_evidence/resource-finalization-{operation_start_sha256}.jsonl`, exclusively created and never appended after its single completed end. Its immutable two-row hash remains stable for cold reads; it is not the old reusable per-kind journal pathname. Index2 contains the one unified owner-prefix snapshot; the separately completed finalization journal is bound directly by seal.journal, so no mutable finalization tail is read. Keep its exact two-row representation:

```
start: {kind:'start',configuration_hash,receipt_kind,base_elapsed_ns}
end:   {kind:'end',raw:typed_receipt_ref,measured_finalization_ns}
```

This is the existing frozen-code distinction: trajectory_evidence.py:485–490 samples the base, puts it in payload.elapsed_ns, durably records finalization start, then publishes the raw result; :514–519 takes the later observation and binds the end to raw. The old owner end at trajectory_execution_scope.py:216 has no raw. New operation_end_v2 adds that result binding to owner accounting while preserving the separate finalization start/base; no new finalization-start event is needed in the unified ledger.

Exact production order and bound:

1. Freeze further adoptions/child work when finalization begins. Let L be the sum of prior completed top-level owner durations in this root and sample base=L+current_owner_elapsed. Set payload.elapsed_ns=base. Exclusively create and fsync the separate finalization start above **before** publishing the raw result, pointers, snapshots or index. An existing finalization journal is an interrupted/retained result, never an invitation to resume.
2. Publish the raw result and its pointer; its ref becomes the common raw binding. For oracle owners, prepare and publish the owned operation3 described below before index2. Bounded-copy/hash the unified owner ledger to its immutable prefix snapshot, then publish index2 with its exact operation-evidence list. For this new rule-enabled root, index2.journals contains exactly one `{origin,snapshot}` entry for execution-results-first.jsonl and current_journal equals that origin. Replay requires every earlier owner closed and exactly the current owner open, with no pending child/unit. The separate finalization start is also still open; it is bound through seal.journal, not added to owner duration accounting or duplicated in index2.
3. Publish/hash all substantial metadata before the last physical/time observation. Keep trajectory_resource_receipt_v2 unchanged, evaluated against execution.current_resource_provision; gate ref equals seal effective ref and seal initial ref equals protocol initial ref. Every payload-carried gate must refer to an actually adopted state in its bound owner prefix. Sample c=current_owner_elapsed after these substantial operations and derive T=L+c and F=T−base. Require F>=0. Seal segments are `{prior_operations_ns:L,current_operation_ns:c}`, finalized_elapsed_ns=T, measured_finalization_ns=F. Finalization duration is a measured subset of that one owner clock, never an additional amount summed into T.
4. Construct operation_end_v2 E from the immutable prefix's active start/hash/resource state with elapsed_ns=c and raw equal to the raw result. Construct the separate finalization end J with that same raw and measured_finalization_ns=F. Compute seal.journal.sha256 incrementally from the already pinned canonical finalization-start bytes followed by J; its path is the separate finalization journal. No mutable-tail or whole-ledger read is needed. Prepare the exact envelope bytes S for finalization3 and reject before terminal writes unless **len(E)+len(J)+len(S)<=65,536**, including both LF-terminated event encodings and the complete seal envelope. Charge all three actual growths on their devices; preterminal snapshots/index/raw bytes are already retained and observed.
5. The excluded terminal step appends/fsyncs E to the live owner ledger, appends/fsyncs J to the separate finalization journal, and durably publishes S, once each. No second owner end is appended by __exit__; after successful terminal publication the owner is closed and orchestration starts any later inference/oracle owner only afterward. Do not perform post-boundary bulk rehash/readback. Partial publication remains explicit failure: a live owner end without its complete, matching finalization3/raw/journal closure does not authorize a subsequent owner. An open live owner or finalization start likewise blocks automatic resume. Merely synthesizing E for cold verification never proves these durable live closes happened.

Cold derivation: validate the immutable index2 prefix and the separate completed two-row finalization journal. Reconstruct exactly E from the observed prefix and seal segments, require its raw and J.raw to equal seal.raw and have the operation-compatible kind, and require J.measured_finalization_ns=F. Check base==payload.elapsed_ns, T==sum(segments)==L+c and T==base+F, plus finalization-start configuration/receipt kind and all existing gate/accounting/resource bindings. Recompute seal.journal's hash from its exact two rows with a bounded reader and reject extra rows/tails. Do not append E to mutable evidence or read today's mutable owner tail. Earlier completed owner end raw refs stay in streamed closure. A following live owner independently requires the actual E and complete corresponding finalization closure; a historical observed prefix cannot be used as a resume token. This preserves the old observed-prefix guarantee while locating the substantial-finalization base explicitly and avoiding a second clock.

Cold validation uses retained immutable snapshots and historical provision observations only: no current journal tail, discovery, registry mutation, today's free/RSS, or live preparation-hold decisions. A historical valid snapshot is not changed by later adoptions. Live readers check holds; cold historical readers preserve as-of semantics. Stream all hashes/replays and retain all referenced initial/adopted provision, authority, protocol, measurement and inventory obligations through BI3's typed closure. Inventory aliases remain opaque. Owned closure/barriers must propagate and recheck those obligations; a cached scalar effective ref is not a proof.

### 4.0 Completed-suite constituent proof and owner adoption

Ruling91 retains the closed completed-suite admission2/finalization2 schemas. Only the genuine explicit-authority route may replace their old initial-provision equality with strict homogeneous provision2 descent from the exact protocol initial ref. Suite admission, receipt, finalization and resource-gate effective refs must agree. No adoption occurs inside an open suite; live suite admission captures the owner's already adopted state before its first unit.

A standalone cold suite read proves its constituent rows/denominator/source/protocol/resource-chain facts; it does not prove a completed rule-enabled owner, authorize reuse/handoff or grant scientific eligibility. Preserve the existing literal per-suite `claim_eligible` field and its exact scope-derived meaning; that label alone is never completed-stage/qualification authority. Before live use under an owner, and in enclosing finalization3/index2, cold/owned stage/report closure and final publication barriers, stream-check every retained suite gate against an actually adopted state in that exact owner's immutable prefix. A fully valid but unused successor, foreign-owner state or chain ending at another initial provision must reject. Carry both typed provision obligations and the owner-prefix obligation; do not satisfy one by caching only the other. Reuse existing bounded replay/closure APIs, with no generic trusted/skip flag, eager event history or mutable current-tail read. Legacy/null-authority suite2 retains exact initial-ref equality, and public standalone rule-enabled suite/twins execution still rejects before owner start.

Required targeted regressions add genuine same-owner suite adoption and forged unused-successor/foreign-owner rejection before reuse and through cold/owned enclosing stage/report/final barriers. This is an RF7B completion-binding clarification, not a new suite schema or a relaxation of the full-stage proof.

### 4.0.1 Per-call protocol proof and complete stage barriers

Ruling95 adopts the [focused feasibility check](../evidence/2026-11-02-results-first-policy/rf7b-preflight/rf7b-proof-layering-builder-check.md). Within one explicit validation call, a reader may consume an internally issued result of complete validation of the exact same immutable protocol or predecessor anchor instead of recursively invoking its full validator again. The result is bound to its active issuing call, exact ref/config/source/semantic mode, completed status and complete ordinary, contextual, typed and absence obligations. Caller dictionaries, fake or stale handles, another call and in-progress entries cannot grant proof. No global/context-variable/LRU cache, generic trusted/skip parameter, cross-operation reuse or disabling existing nonreusable markers. Names in the feasibility check are illustrative private interfaces; implement only this specific call graph.

Keep compact control projections for at most the closed nine predecessor anchors and their exact bound protocols/authority, never arbitrary historical payloads. Stream suites, pilot checks/extensions, owner events, provision children and linked child graphs. A forward owner-prefix witness proves the adjacent START/ADOPT/earlier-END prefix, not completed science. Validate each END's actual raw, full constituents, exact index prefix bytes/hash/length, separate finalization, gates, reconstructed terminal event and operation membership before advancing elapsed state; do not recursively replay every earlier completed END. Pilot adjacent checks retain all actual SD/sample/membership proofs. Every incoming role/source/selection/finalization/parent edge still has its own exact comparison.

Constituent suite/check/inference readers may consume the completed protocol and adjacent prefix facts, but only full producing-owner adoption/finalization establishes completed science. Inference/oracle suites belong to their earlier completed phase owner, not to the inference/oracle owner. The same exact suite bytes/identity/denominator join both proofs. Legacy/null paths, ordinary protocols larger than resource headers, numeric/seed/SD/MC settings and all wire fields stay exact.

Direct cold reads with transient reuse complete their collected proof before returning. A direct owned `stage_payload` installs a typed completed-stage obligation even without an EvidenceClosure walk. Pin exact raw/seal/protocol/index/immutable-prefix/start identities and all ordinary, typed resource/bootstrap, streamed, absence/location and denominator conditions, including suite/stage overrun markers. Closure views/results/adoption carry these obligations; destination adoption revalidates them with original expected hashes. Extend atomic touched-entry rollback for every new root/guard/stream/pin/seen registration, preserving older valid obligations after failure. Handles themselves never transfer or escape their call.

Every final barrier uses a fresh bounded validation call, rechecking source/context bytes, negative/location guards, retained provisions/inventories/backing, immutable owner/admission/finalization prefixes, exact producing-owner adoption, samples/numerical joins and terminal/index/operation evidence. Its private root verifier does not start another outer barrier. Cold proof never reads current mutable owner tails or invokes current execution admission; current operational read-workspace safeguards remain real. Live handoff independently checks actual durable closes and current effective resources.

Required regressions cover once-per-mode actual semantic expansion independent of suite count, fresh work on a second call/barrier, fake/wrong-call/ref/config/mode/cycle handles, unchanged byte/numeric results, wrong-owner/unused-successor suites, direct-owned and merged suite-overrun/nested backing/checkpoint tamper, transactional merge failure/retry, bounded many-event/check streaming, cold/live separation and the full genuine protected N2/inference3/oracle-operation3/child/qualification/report graph. No elapsed limit or call-count result substitutes for full actual conformance completion.

### 4.1 Owned oracle publication and successful ingress completion

The historical RF4 publisher performs a completed scientific-stage read and implementation-manifest hashing after scientific finalization. Keep that oracle-operation2 publisher/reader and its exact boundary string unchanged. Rule-enabled fresh oracle owners instead publish **`trajectory_oracle_operation_v3`, schema3**, before their last observation. It has exactly the operation2 payload field set, `mode='fresh_independent_audit'`, and this exact boundary:

```
owned independent audit and scientific raw publication; excludes oracle operation receipt and pointer preparation and write, and bounded terminal owner end, finalization end and seal
```

Use the existing content-addressed `oracle-operation-{digest}.json` namespace and pointer shape, with the new typed kind. Before the final observation, hash the implementation manifest, validate the protocol and prepared numerical raw/closure, sample the operation's elapsed observation, then publish/fsync its immutable receipt and pointer. The receipt's elapsed excludes its own bounded terminal receipt/pointer preparation and write, as operation2 already does; their actual work and storage are nevertheless inside the enclosing owner's later observation. Neither operation elapsed nor finalization elapsed is added again to that overlapping owner clock. The owner finalizer binds the resulting operation3 ref in index2. All implementation hashing, raw validation and operation publication precede E/J/S preparation. No additional operation receipt or pointer is published after S.

Prepared-result validation is a narrow private owner-bound path: it requires the currently finalizing owner, exact prepared raw ref/config/protocol/source and complete numerical/sample closure. It grants no public unsealed-stage trust. To avoid semantic recursion through operation3 → oracle raw → finalization3 → index2 → operation3, index2 validation checks operation3's exact metadata against the already validated enclosing raw/protocol/owner without recursively calling the completed-stage reader. A top-level cold operation3 reader still requires the complete scientific finalization3, matching index2 membership and all ordinary raw/closure checks. An operation3 published before a failed/missing seal is unusable and cannot authorize another owner. This is an explicit new operation boundary, not a reinterpretation of operation2.

Complete cache reads occur before opening a new scientific owner, after unknown-tail, root/source/protocol and effective-resource admission checks. They cannot close a new start with a raw ref from an earlier owner's prefix. Cached oracle readback is real independent operation work: retain the exact operation2 `cached_receipt_readback` publisher/measurement and strict completed-science validation, including actual resource checks, before any later scientific owner. Its duration is separate from, and never added to, a concurrently open scientific owner; there is none. It cannot create a new scientific finalization or turn cached science into a fresh audit. A non-None callback on this cache-only path rejects before publication: renewal is an owned scientific boundary capability, not an implicit cache side effect.

The rule-enabled public profiles ingress must use the existing private calibration-retention route to publish/finalize calibration evidence under the **same** owner before returning its established collector dictionary. Its calibration wrapper reuses that route without a second owner or duplicate finalization. Legacy/null-authority collector behavior stays exact. Direct standalone suite/twins entrypoints reject rule-enabled configs before creating an owner; the same private suite/twins work remains valid nested inside an admitted phase owner.

The new ledger's operation-kind/raw-kind table is closed:

| operation_kind | Required raw kind |
| --- | --- |
| calibration | trajectory_calibration_v1 |
| eta_controls | trajectory_eta_controls_v1 |
| selection | trajectory_selection_v2 |
| phase, unselected development config | trajectory_selection_v2 |
| phase, pilot config | trajectory_pilot_v2 |
| phase, selected development/frontier/confirmatory config | trajectory_stage_v1 |
| inference | trajectory_inference_v3 |
| oracle | trajectory_oracle_v1 |

The phase variants are derived from the closed config, selection binding and RF6 producer; they are not caller-selected alternatives. Reject a kind that disagrees with that derivation. No standalone suite/raw success substitute is accepted. Producer-attempt markers need no new completion append; raw/seal supplies their completion evidence. SuiteStore close only releases the lock. The final handoff requires all mandatory raw/seal/index/operation evidence durably complete before another owner starts.

## 5. Prospective bootstrap memory, with exact old inference2 retained

The geometry already has a pre-allocation bound: `40*N + 48*batch_resamples + 32768` (`analysis.py:193`; trajectory caller also checks it). This is not a reason to change N or batch size. Before collecting/converting the inference's large working vectors or constructing its first BootstrapSamples, ask the resource hook for enough working allowance if the initial cap is insufficient. Approval is prospective and bound to a freshly measured successor provision. Record the sampled whole-process peak after validation; for an enlargement require `peak + approved_bootstrap_memory_bytes <= new_provision.memory.allowance_bytes`. This is a conservative headroom check, not a claim that cap bytes are already allocated. Ordinary measured whole-process gates and next-allocation checks still apply.

Once inference starts, freeze its chosen bootstrap cap across all three endpoints. Storage-only provision updates can continue but preserve that cap. Fixed N, fixed complete batches and bounded external merge buffers do not require arbitrary in-batch or mid-endpoint memory resizing. Later independent operations start from their own initial buffer choice and can prospectively approve another enlargement.

Add `_StageExecution.inference_resource_admission()->dict`: before any inference draw, publish a fsynced immutable snapshot of the current journal prefix and return exactly:

```
{schema_version:1,kind:'trajectory_inference_resource_admission_v1',
 journal:{path,sha256},operation_start_sha256,
 resource_provision:{path,sha256},bootstrap_memory_bytes}
```

This is a closed inline administrative record, not a new mutable pointer. Replay its journal to verify the single active owner, exact rule/initial chain, effective ref and prospective cap. Finalization3 must prove this immutable byte prefix belongs to the same owner's final journal snapshot; later storage-only events do not rewrite it.

Use **trajectory_inference_v3**, outer schema3, only for rule-enabled owned inference. Its exact raw field set is the existing inference2 field set plus `resource_admission` (and the existing finalizer-added `execution_owner,finalization_pointer`). Preserve numeric endpoint/sample schemas and math. In this new outer version, `inference.effective_bootstrap_budget` equals `bootstrap_budget(config)` in every field except `max_memory_bytes`, which must equal the replay-validated admission cap. Historical inference2 retains whole-dictionary equality to config. Config/protocol/source hashes and scientific settings are never changed to enlarge the buffer.

Keep public pure `infer_endpoints` behavior unchanged; use a private owned path/shared numeric implementation with the validated effective budget. Pass that cap to BootstrapSamples' existing constructor and RF5 geometry guards. BootstrapSamples1's identity/start/chunk/manifest schemas remain unchanged: configuration/source/protocol/endpoint/RNG binding is still scientific identity; approved memory is administrative execution evidence. Production trajectory/field batches remain2000/1000, min4, confidence/precision/materiality/seed maps and stopping algebra unchanged.

Cold inference3 first validates the admission checkpoint, then reads samples with a bounded read-operation allowance sufficient for the actual chunks. Historical approved memory is not a command to allocate that many bytes today. Read-operation shortage is not a rewritten historical failure. BI inventory-workspace W remains separately admitted under its own rules; increasing bootstrap memory does not silently enlarge SQLite buffers or grant another simultaneous memory allowance.

## 6. Exact RF6/RF7 kind handoff

RF6's not-yet-produced qualification2 contract currently names future inference2 refs only. RF7 must explicitly amend that matrix:

- Rule-enabled newly executed parent/child inference is inference3 with finalization3 and index2; updated protected phase and other rule-enabled stages use finalization3/index2 as well. Numerical oracle remains oracle1; fresh owned audit uses oracle-operation3 and historical/cache readback retains exact operation2. Bind them to the exact inference3 ref and its full resource-admission closure.
- Qualification2's existing nullable `parent_inference` and child `inference` refs admit **both** exact historical inference2 and new inference3 via strict kind/version dispatch. Its raw field set and nullable/incomplete semantics need not change: adding a supported typed ref kind does not reinterpret an old inference payload. No existing qualification2 bytes exist to migrate. Preserve all-linked capture and false fixture claim eligibility.
- Update `FINALIZED_KINDS`, stage/finalization-reference dispatch, qualification loaders, report-input stage-kind tables and completed execution/inference joins to accept the new evidence, with exact initial-protocol/source/N checks and effective-resource replay. Report-input2's top-level field set and operation_references stay unchanged. Every linked inference3, admission snapshot, adopted provision and matching oracle operation reaches cold/owned closure and final barriers.
- Old inference2/finalization2/index1 and null-authority fixture paths remain exact and cannot acquire update rights through those broadened dispatch tables. Do not replace RF6's incomplete fixture qualification checks with fabricated completed inference.

This is a focused RF7 handoff requirement, not a second audit of authorization, qualification or report implementation.

Ruling87's [child ancestry contract](2026-11-02-results-first-authority-field-contracts.md) is part of the RF7B handoff: validate the parent's six fresh anchors plus exact finalized protected stage/inference3/oracle1 as the child's ordered nine-reference ancestry. Parent protected/inference/oracle seals can contain overlapping cumulative prefixes; derive each owned duration once from its immutable operation identity. Preserve the child's separate clock and never add those parent totals again. RF7A keeps completed child admission closed until these strict new-kind joins exist.

## 7. Required pre-release evidence and practical limits

Required focused tests:

1. Genuine nonclaimable rule-authorized owner: hook adopts two direct successors inside one open operation; later boundaries and terminal gate use the latest ref; protocol bytes/config/N stay identical. Complete owner then open the next owner and derive exactly that state by journal replay. Parent elapsed includes hook/provision work once; children add no independent clock.
2. Hook is reached through the real public entrypoint before a NEXT unit that would not fit the old envelope. New measured provision makes that prospective unit admissible. A failed CURRENT gate never invokes the hook; prepare/adoption/fsync failure causes no next draw or success retry. Context mutation and attempted scientific/RNG/outcome access fail; no test patches owner/protocol/source guards.
3. Reject null/unknown/mixed authority rules, held/v1/foreign/fork/rollback/skipped predecessors, changed source/config/policy/N/roots, deleted aliases, truncated/changed/reordered journals, post-end adoption, and any open owner tail. Partial adoption publication never authorizes restart.
4. Bound new replay/snapshot/hash memory with many resource events in fresh subprocesses; trap whole-journal reads. Freeze a historical receipt, append later valid operations, and prove cold outcomes remain unchanged. Tamper a nested adoption/checkpoint after closure merge and reject at the final owned barrier.
5. Pure geometry/demand case exceeds64 MiB without executing huge science; genuine N2 owned inference uses a prospectively approved larger cap, unchanged RNG/batches/numerics and BootstrapSamples1, and cold/owned inference3 validates it. Reject enlarged metadata without an earlier approved event, insufficient measured headroom, changed non-memory budget fields or cap mutation after first endpoint. Do not assert that a chosen giant N is a valid scientific config unless the existing namespace validator actually permits it.
6. Exercise the RF7 genuine all-linked N2 integration with inference3/finalization3, oracle1/owned oracle-operation3, qualification2 and report-input2. Retain negative/incomplete children and false fixture eligibility. Run unchanged inference2/finalization2/operation2/qualification1 regressions; no historical trust bypass.
7. Assert implementation hashing/full stage readback/operation publication precede the final owner observation; oracle-operation preparation/publication failure blocks successful handoff; no overlapping elapsed is added twice. Exercise profiles' same-owner finalization, completed-cache reads without a new start, standalone rule-enabled suite/twins rejection before owner start, and every exact operation/raw-kind pairing. The operation3/index2 cold validation path must terminate without a trust flag or recursive stage reentry.

Not required: arbitrary mid-batch memory resizing, automatic recovery/resume, a promise that every future renewal fits, a new resource scheduler/reserve framework, altered batch sizes, or a giant-N experiment. Genuine resource shortages remain explicit. These contracts establish the necessary reachable capability and evidence bindings. Source implementation belongs to the corresponding reviewed RF7 task after BI3/RF6; actual science remains closed until the integrated RF7 release.

## Rulings92–94 completion clarifications

A terminal exception uses the existing finalization-pointer `.overrun` failure guard, including when seal bytes are visible but publication reports failed fsync. Direct completed reads and direct/merged owned barriers retain/recheck its absence; failure poisons the owner. Success remains exactly E/J/S. If storage also refuses the failure marker, propagate the original exception with that additional failure and surface uncertain durability for controller resolution. No software-only durable-fence guarantee is made when storage refuses every record; no success or automatic retry is reported.

Rule-enabled selection must expose a private complete-trial-start boundary before the next trial marker/allocation/numerical work, after durable completion of the prior trial. Use the existing current gate, resource-only immutable callback, durable direct-successor adoption and prospective next-unit checks with controlled full-trial geometry/declared retained forecasts. No learner-visible hook, mid-trial adoption, scientific-setting change or new reserve policy. Legacy/null-authority behavior stays exact.

RF7B also owns the narrow `trajectory_reporting.py` cost join: complete new3 phase/inference/oracle prefixes from one root must contribute each actual operation identity/duration once. Retain separate parent/child clocks and every complete lineage proof, reject forks/duration disagreement and preserve literal old/capped accounting. A maximum scalar cumulative value is not a proof. Test genuine-owner cost sums and cold/owned equality alongside old report regressions.
