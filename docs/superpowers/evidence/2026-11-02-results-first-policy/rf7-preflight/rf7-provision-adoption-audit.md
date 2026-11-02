# RF7 in-flight provision adoption contract

**Verdict:** required RF7 capability, feasible with the narrow contracts below. BI2 remains responsible for provision2 acquisition/version/history/holds; it must not loosen the current trajectory bindings. The public optional hook, authority rule and new evidence versions below are RF7 amendments requiring controller adoption before implementation. No unresolved user preference remains. RF7 core must supply the genuine authority fixture described below; this report does not design its broader allocation/authorization pipeline.

Reviewed only frozen source through `git show 10edfd6:<path>` in the eight permitted modules, plus the adopted results-first/bounded-inventory and RF6 planning contracts. No unfinished BI2 source was read/imported. No source, tests, plans or specs changed; no tests, discovery, registry/ID operations, or scientific/report execution ran.

## Why the existing seams are insufficient

- `trajectory_execution_scope.py:123–125, 167–180` captures and observes one initial provision. `publication()` at `:195–200` revalidates that original protocol live, so merely replacing `self.provision` would still encounter the old envelope.
- `trajectory_evidence.py:509–526, 555–560` binds gate and seal to `execution.admission['resource_provision']` and requires equality with the protocol. Its journal parser accepts only start/end (`trajectory_execution_scope.py:243–260`). These exact old contracts must remain valid for historical readers.
- `trajectory_analysis.py:95–115, 133–134` obtains the 64 MiB cap from scientific config, checks geometry before allocation, and passes it to BootstrapSamples. `trajectory_evidence.py:759` requires the entire effective budget to equal that configuration. Rewriting config, changing only the runtime sample cap, or relaxing that equality globally would be incorrect.

Line references in this report are to `10edfd6`, not the changing workspace.

## 1. Explicit authority, unchanged protocol3

RF7's new `results_first_authorization_v1` payload gains required, closed field:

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

For rule-enabled roots use one `execution-results-first.jsonl`, with operation kind carried in its start event. It replaces ONLY the old per-kind owner accounting journals; keep the existing separate per-result `<pointer-stem>-finalization.jsonl` and its measured-base record. This is the small ordering change that avoids a mutable latest pointer, a second adoption journal, or ambiguous handoff between the old per-kind journals. Old/null-authority paths retain their existing journals and parser exactly. A new rule-enabled root does not migrate/reinterpret a historical per-kind execution log; unexpected mixed journals reject. Preserve one top-level owner and no overlapping starts.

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

New rule-enabled finalization uses envelope kind `trajectory_stage_finalization_v3`, schema3. Its exact payload is the current finalization2 field set **plus** `initial_resource_provision,bootstrap_memory_bytes`; existing `resource_provision` now means the effective terminal ref. `journal` continues to reference the separate completed finalization journal, never the evolving owner ledger. Use `trajectory_operation_journal_index_v2`, schema2, with the existing index1 field set and policy `'exact_resource_bound_journal_prefixes_v1'`. It binds the immutable bounded-copy snapshot of the new journal and its current origin. Teach the explicit origin allowlist about the one new journal name. Old index1/finalization2 dispatch remains exact.

Keep the separate finalization journal's exact two-row representation:

```
start: {kind:'start',configuration_hash,receipt_kind,base_elapsed_ns}
end:   {kind:'end',raw:typed_receipt_ref,measured_finalization_ns}
```

This is the existing frozen-code distinction: trajectory_evidence.py:485–490 samples the base, puts it in payload.elapsed_ns, durably records finalization start, then publishes the raw result; :514–519 takes the later observation and binds the end to raw. The old owner end at trajectory_execution_scope.py:216 has no raw. New operation_end_v2 adds that result binding to owner accounting while preserving the separate finalization start/base; no new finalization-start event is needed in the unified ledger.

Exact production order and bound:

1. Freeze further adoptions/child work when finalization begins. Let L be the sum of prior completed top-level owner durations in this root and sample base=L+current_owner_elapsed. Set payload.elapsed_ns=base. Exclusively create and fsync the separate finalization start above **before** publishing the raw result, pointers, snapshots or index. An existing finalization journal is an interrupted/retained result, never an invitation to resume.
2. Publish the raw result and its pointer; its ref becomes the common raw binding. Bounded-copy/hash the unified owner ledger to its immutable prefix snapshot, then publish index2. For this new rule-enabled root, index2.journals contains exactly one `{origin,snapshot}` entry for execution-results-first.jsonl and current_journal equals that origin. Replay requires every earlier owner closed and exactly the current owner open, with no pending child/unit. The separate finalization start is also still open; it is bound through seal.journal, not added to owner duration accounting or duplicated in index2.
3. Publish/hash all substantial metadata before the last physical/time observation. Keep resource_receipt_v2 unchanged, evaluated against execution.current_resource_provision; gate ref equals seal effective ref and seal initial ref equals protocol initial ref. Every payload-carried gate must refer to an actually adopted state in its bound owner prefix. Sample c=current_owner_elapsed after these substantial operations and derive T=L+c and F=T−base. Require F>=0. Seal segments are `{prior_operations_ns:L,current_operation_ns:c}`, finalized_elapsed_ns=T, measured_finalization_ns=F. Finalization duration is a measured subset of that one owner clock, never an additional amount summed into T.
4. Construct operation_end_v2 E from the immutable prefix's active start/hash/resource state with elapsed_ns=c and raw equal to the raw result. Construct the separate finalization end J with that same raw and measured_finalization_ns=F. Compute seal.journal.sha256 incrementally from the already pinned canonical finalization-start bytes followed by J; its path is the separate finalization journal. No mutable-tail or whole-ledger read is needed. Prepare the exact envelope bytes S for finalization3 and reject before terminal writes unless **len(E)+len(J)+len(S)<=65,536**, including both LF-terminated event encodings and the complete seal envelope. Charge all three actual growths on their devices; preterminal snapshots/index/raw bytes are already retained and observed.
5. The excluded terminal step appends/fsyncs E to the live owner ledger, appends/fsyncs J to the separate finalization journal, and durably publishes S, once each. No second owner end is appended by __exit__; after successful terminal publication the owner is closed and orchestration starts any later inference/oracle owner only afterward. Do not perform post-boundary bulk rehash/readback. Partial publication remains explicit failure: a live owner end without its complete, matching finalization3/raw/journal closure does not authorize a subsequent owner. An open live owner or finalization start likewise blocks automatic resume. Merely synthesizing E for cold verification never proves these durable live closes happened.

Cold derivation: validate the immutable index2 prefix and the separate completed two-row finalization journal. Reconstruct exactly E from the observed prefix and seal segments, require its raw and J.raw to equal seal.raw and have the operation-compatible kind, and require J.measured_finalization_ns=F. Check base==payload.elapsed_ns, T==sum(segments)==L+c and T==base+F, plus finalization-start configuration/receipt kind and all existing gate/accounting/resource bindings. Recompute seal.journal's hash from its exact two rows with a bounded reader and reject extra rows/tails. Do not append E to mutable evidence or read today's mutable owner tail. Earlier completed owner end raw refs stay in streamed closure. A following live owner independently requires the actual E and complete corresponding finalization closure; a historical observed prefix cannot be used as a resume token. This preserves the old observed-prefix guarantee while locating the substantial-finalization base explicitly and avoiding a second clock.

Cold validation uses retained immutable snapshots and historical provision observations only: no current journal tail, discovery, registry mutation, today's free/RSS, or live preparation-hold decisions. A historical valid snapshot is not changed by later adoptions. Live readers check holds; cold historical readers preserve as-of semantics. Stream all hashes/replays and retain all referenced initial/adopted provision, authority, protocol, measurement and inventory obligations through BI3's typed closure. Inventory aliases remain opaque. Owned closure/barriers must propagate and recheck those obligations; a cached scalar effective ref is not a proof.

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

- Rule-enabled newly executed parent/child inference is inference3 with finalization3 and index2; updated protected phase and other rule-enabled stages use finalization3/index2 as well. Numerical oracle remains oracle1 and operation receipt remains RF4 oracle-operation2; bind them to the exact inference3 ref and its full resource-admission closure.
- Qualification2's existing nullable `parent_inference` and child `inference` refs admit **both** exact historical inference2 and new inference3 via strict kind/version dispatch. Its raw field set and nullable/incomplete semantics need not change: adding a supported typed ref kind does not reinterpret an old inference payload. No existing qualification2 bytes exist to migrate. Preserve all-linked capture and false fixture claim eligibility.
- Update `FINALIZED_KINDS`, stage/finalization-reference dispatch, qualification loaders, report-input stage-kind tables and completed execution/inference joins to accept the new evidence, with exact initial-protocol/source/N checks and effective-resource replay. Report-input2's top-level field set and operation_references stay unchanged. Every linked inference3, admission snapshot, adopted provision and matching oracle operation reaches cold/owned closure and final barriers.
- Old inference2/finalization2/index1 and null-authority fixture paths remain exact and cannot acquire update rights through those broadened dispatch tables. Do not replace RF6's incomplete fixture qualification checks with fabricated completed inference.

This is a focused RF7 handoff requirement, not a second audit of authorization, qualification or report implementation.

## 7. Required pre-release evidence and practical limits

Required focused tests:

1. Genuine nonclaimable rule-authorized owner: hook adopts two direct successors inside one open operation; later boundaries and terminal gate use the latest ref; protocol bytes/config/N stay identical. Complete owner then open the next owner and derive exactly that state by journal replay. Parent elapsed includes hook/provision work once; children add no independent clock.
2. Hook is reached through the real public entrypoint before a NEXT unit that would not fit the old envelope. New measured provision makes that prospective unit admissible. A failed CURRENT gate never invokes the hook; prepare/adoption/fsync failure causes no next draw or success retry. Context mutation and attempted scientific/RNG/outcome access fail; no test patches owner/protocol/source guards.
3. Reject null/unknown/mixed authority rules, held/v1/foreign/fork/rollback/skipped predecessors, changed source/config/policy/N/roots, deleted aliases, truncated/changed/reordered journals, post-end adoption, and any open owner tail. Partial adoption publication never authorizes restart.
4. Bound new replay/snapshot/hash memory with many resource events in fresh subprocesses; trap whole-journal reads. Freeze a historical receipt, append later valid operations, and prove cold outcomes remain unchanged. Tamper a nested adoption/checkpoint after closure merge and reject at the final owned barrier.
5. Pure geometry/demand case exceeds64 MiB without executing huge science; genuine N2 owned inference uses a prospectively approved larger cap, unchanged RNG/batches/numerics and BootstrapSamples1, and cold/owned inference3 validates it. Reject enlarged metadata without an earlier approved event, insufficient measured headroom, changed non-memory budget fields or cap mutation after first endpoint. Do not assert that a chosen giant N is a valid scientific config unless the existing namespace validator actually permits it.
6. Exercise the RF7 genuine all-linked N2 integration with inference3/finalization3, oracle1/oracle-operation2, qualification2 and report-input2. Retain negative/incomplete children and false fixture eligibility. Run unchanged inference2/finalization2/qualification1 regressions; no historical trust bypass.

Not required: arbitrary mid-batch memory resizing, automatic recovery/resume, a promise that every future renewal fits, a new resource scheduler/reserve framework, altered batch sizes, or a giant-N experiment. Genuine resource shortages remain explicit. These contracts establish the necessary reachable capability and evidence bindings; they do not authorize source work or actual science before RF7 release.
