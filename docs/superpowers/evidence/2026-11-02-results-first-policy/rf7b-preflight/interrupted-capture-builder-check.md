# RF7B I2 interrupted-capture builder check — FULL

## Recommendation and limits

The existing strict representations cannot fully express the interrupted rule-enabled owner in I2. Recommend one new, explicitly non-scientific kind, `trajectory_stopped_owned_attempt_v1`, implemented in the already relevant `trajectory_resource_updates.py`. Admit it through narrowly versioned dispatch in report stage `attempts` and qualification2 `attempt_evidence`. Preserve the qualification2/report-input2 container fields, nullable scientific references, all-linked semantics, existing successful readers and all old attempt/journal grammars.

This is a read-only architecture feasibility check of I2, not a code re-review or implementation. All source observations below use `.superpowers/sdd/2026-11-01-paired-training/rf7b-review-source-8f46/`, identified by the controller/review as frozen source identity `8f46a545a61d078097b8276df7151d55dc599bc6a6cfc45b8eff11944c21e8cb`. I read the full initial review for context, restricted the work to I2, and read the relevant incomplete-evidence requirements in the resource, authority and RF6 planning companions. I did not run Git, project imports/tests/numerics or actual operations, edit source/index/HEAD, delegate or conduct another review. This report is the only write.

The new record proves a bound, retained stopped attempt and an honest accounting lower bound. It never proves completion, eligible observations, resource success or a right to resume. The controller must explicitly adopt the new kind and supported-ref matrix; this is not an implementation-only reinterpretation of old schemas.

## Grounded feasibility result

Paths and line numbers below refer to frozen `src/rilo/`.

1. `trajectory_report_inputs.py:728–762` binds every explicit-authority protocol and calls `_closed_ledger` without regard to incomplete status. `_closed_ledger` in `trajectory_resource_updates.py:250–277` properly rejects an open owner and requires complete prior closures, mandatory pointers, no retained-prefix rollback and actual END for every finalization journal. These are live handoff requirements. Reporting a stopped attempt needs a different entrypoint, not a relaxed option on this gate.
2. `trajectory_protocol.py:1242–1299` eagerly reads every supplied oracle operation as complete, reads visible inference/oracle pointers as complete science, and uses `_qualification_science`. The finalizer at `trajectory_resource_updates.py:599–670` durably writes finalization start, raw/pointer, operation3, snapshot and index before E/J/S. Visible raw/operation pointers therefore need not represent completion. `_replicate_owned` catches the execution failure and then gathers those pointers anyway. The resulting capture can fail instead of representing the linked child.
3. `trajectory_unfinished.py:209–270` closes `trajectory_operation_accounting_v1` over its existing exact fields and delegates to `_journal_accounting`. That parser (`trajectory_execution_scope.py:291–308`) only admits legacy start/end rows with configuration hash and optional elapsed. START2/ADOPT1/END2 do not satisfy it. Extending that grammar in place would reinterpret historical operation snapshots and is forbidden.
4. `trajectory_unfinished.py:11–198` closes `trajectory_unfinished_stage_v1` over `stage-start.json`, suite journals/terminal rows and its legacy accounting. It cannot encode the unified owner start, adopted resource chain, separate finalization start, partially published E/J/S, or an orphan owned operation. `_initialize_locked_owner` (`trajectory_resource_updates.py:361–391`) does not create that stage-start marker on the new route. Creating one after interruption would not be genuine pre-work evidence.
5. `trajectory_evidence.py:386` onward makes producer-attempt1 exactly a configuration/kind/pointer marker, with accounting unresolved until final seal. It exists for calibration/eta/oracle, not every phase/inference owner. It carries no resource prefix or partial-publication facts. Qualification2 currently admits only exact parent/child `oracle-attempt.json` paths in its attempt list (`trajectory_protocol.py:1320–1327`).
6. Simply including orphan JSON refs under a new dict is insufficient. `EvidenceClosure.file` (`trajectory_report_inputs.py:210–278`) recognizes explicit-owner raw envelopes and operation3 JSON and invokes completed readers. `_resource_tables` (`trajectory_reporting.py:154–229`) likewise treats raw envelopes in `FINALIZED_KINDS` as completed stages. The stopped record needs a precise archive/role boundary so orphan bytes cannot fall into either generic completed-science route.
7. The current cost consumer handles only old unfinished/operation snapshots and completed owned prefixes. It deliberately rejects overlapping legacy unfinished/operation evidence and new owned prefixes. A new stopped kind needs its own narrow cost dispatch using exact prefix identity; otherwise the attempt can be retained while its unknown current work disappears from reporting.

The companions require all linked failed/incomplete children, preserved unknown/lower-bound cost, immutable cold captures and rejection of live resume. Resource section 4 explicitly says a visible owner END without matching finalization is incomplete; section 4.1 says orphan operation3 is unusable as completed science. RF6 qualification nullable refs express unfinished outcomes, but do not supply the missing evidence representation themselves. No existing container needs replacement to add the narrowly typed evidence.

## Proposed exact new record

Use the existing immutable envelope publisher/codec with schema1 and kind `trajectory_stopped_owned_attempt_v1`. A concrete minimal closed payload is:

```text
schema_version, kind, protocol, artifact_root,
operation_start_sha256, operation_kind,
journal, publication,
known_elapsed_ns, accounting_status, accounting_complete,
claim_eligible, observation_eligible, resource_ceiling_certified
```

Required values:

* `protocol` is the exact plain immutable protocol reference. Fully validate its explicit authority, config, role, source, initial resource chain, protected plan/N and ancestry using the existing cold protocol path. Derive config/provenance from that proof; duplicating them in this record is unnecessary.
* `artifact_root` is the exact canonical protocol root. `operation_start_sha256` is derived from the captured canonical START2 line, not an externally supplied operation ID. `operation_kind` equals that START and passes the existing closed operation/raw-kind/role table.
* `journal` has exactly `{origin_location, archive}`. The origin is exactly `artifact_root/execution-results-first.jsonl`. `archive` is a plain immutable ref to an exact bounded-streamed copy of the observed ledger bytes. The archive hash is the origin-byte hash; no mutable origin ref is traversed by a cold reader.
* `publication` has exactly these nine slots: `producer_attempt`, `finalization_journal`, `result_pointer`, `raw`, `oracle_operation_pointer`, `oracle_operation`, `operation_index`, `seal`, `failure_marker`. Each slot has exactly `{origin_location, archive}`, with both null when inapplicable or an as-yet-unidentified content-addressed artifact is absent; otherwise origin is the exact derived canonical path and archive is either its exact byte ref or null for observed absence. No arbitrary path/role list is admitted. Applicability, required paths and allowed presence combinations are derived from the operation and replay/publication state, not caller labels.
* `known_elapsed_ns` is an exact nonnegative integer independently derived below. `accounting_status='lower_bound'`; `accounting_complete`, `claim_eligible`, `observation_eligible`, `resource_ceiling_certified` are all exactly false. A free-form failure reason may remain in the report stage's existing `reason`; it need not become trusted machine state here.

All archive paths are immutable, content-addressed descendants of one explicit capture directory, with bytes written and fsynced before publishing the record. Use opaque `.bin` leaves for publication artifacts and the unified ledger archive; the typed stopped reader knows which archive to stream as a ledger or parse as a given envelope. This prevents the general JSON/JSONL walker and cost scan from accidentally promoting partial raw/operation bytes. The suffix is not proof: only successful validation of the stopped record grants these exact roles. Unowned arbitrary files keep their ordinary validation behavior.

An intact archived inference raw's inline resource admission retains its exact immutable checkpoint through the raw's explicit dependencies, including its prefix/cap checks. Before raw publication, the journal proves only recorded resource/cap state: do not infer that numerical admission/allocation happened from an anonymous prefix file or add a separately guessed checkpoint identity. Such an interrupted owner has unknown work. The new record is an owner/accounting and partial-publication snapshot, not a replacement inventory of every unpublished intermediate numerical artifact.

No persisted event list, provision-history list or second ledger is added. Earlier completed raw refs, effective resource state, cap, elapsed sums and current owner state are derived by streaming the archive. Existing source/config/provision/bootstrap evidence remains under its ordinary or typed owner. The report's ordinary frozen reference list can include all derived dependencies; a duplicate `closure` field in the stopped payload is unnecessary.

## Replay and publication proof

Introduce a dedicated private capture/read pair, for example:

```python
_capture_stopped_owned_attempt(output_root, *, protocol_ref) -> typed_ref
_read_stopped_owned_attempt(ref, *, reader=None, validation=None) -> payload
```

The capture helper may also return a private classification of a root as unstarted, complete or stopped to its caller. Do not make `allow_incomplete=True` an option on `_closed_ledger`, a completed stage reader or an oracle-operation reader.

Capture obtains the existing root lease for the observation/copy interval without opening a scientific owner, START, resource callback, RNG, live physical admission or new registry identity. It verifies before/after origin identities and hashes, snapshots the ledger and canonical publication locations, and performs bounded omission checks in the existing protocol root namespaces. Release the lease only after the captured bytes and their internally consistent observations are fixed. Current-tail/namespace observation belongs only to capture. Readers consume immutable archives and original immutable authority/dependencies, never enumerate current roots.

Replay preserves the existing strict canonical bounded-line grammar and `_advance` predicates. Fully validate every owner before the selected stopped owner, including complete finalization/index/raw/operation closure and exact prefix joins. Reject a prior incomplete owner followed by another START, a reordered/skipped/forked chain, changed config/source/plan/N, foreign protocol or mixed legacy journal. The selected stopped owner must be the final owner in the captured ledger. There may be one valid open START with zero or more ADOPTs, or a final canonical END whose corresponding terminal publication is incomplete/fenced. There can be no work after that failed owner.

Validate every adopted provision through BI's exact cold homogeneous-chain proof, with the same initial ref, source/config/plan/N and canonical sequence rules. Complete adoption bytes in the captured ledger prove a recorded historical state; the new stopped record does not claim that an fsync failure authorized later work or allow those bytes to resume ownership. No scalar effective ref replaces replay.

The publication state machine is tied to the actual finalizer order:

| Captured observation | Permitted meaning |
| --- | --- |
| Valid open START/ADOPTs; no separate finalization start | Work stopped before finalization; duration of current owner unknown. |
| Canonical finalization start, no raw/pointer yet | Finalization preparation interrupted; base binds config/raw-kind/current owner but does not close its clock. |
| Valid raw and/or its pointer; no terminal seal | Prepared raw retained, never completed science. Raw may exist before its pointer because publication is ordered. |
| Valid orphan operation3 and/or its pointer | Retained oracle operation preparation, never a fresh completed independent audit. Operation may exist before its pointer. |
| Index2/prefix exists but owner END absent | Prepared index, no durable completed owner. |
| Owner END exists; finalization journal only has start | E completed, J/S incomplete. Current END duration is a recorded lower-bound contribution; no stage success. |
| Owner END and matching finalization end exist; seal absent | E/J completed, S incomplete. No stage success. |
| Matching seal exists with the canonical failure marker | Reported terminal failure; remain stopped despite visible seal bytes. Validate the present seal's content and all joins, never its success eligibility. |

All present complete artifacts must pass their applicable exact structural/identity/hash checks. Enforce raw/pointer/END/J/seal equality where present; start config/kind/base; exact current owner snapshot; operation3 config/protocol/source/implementation/raw binding; index2 current origin, observed prefix and operation membership; inference checkpoint exact containment/cap; the existing canonical namespaces and byte bounds. A complete seal's clock/resource/terminal content must still validate if it is archived as a fenced failure. Factoring content checks from the existing completed reader is acceptable; returning a successful completed-stage proof from this stopped path is not.

For a raw without completion, the reader uses existing raw constituent semantics and explicit original-root dependency resolution where applicable, without requesting a completed stage. Any extracted immutable scientific dependencies retain their ordinary hash/source checks; any complete BootstrapSamples or provision evidence retains its typed reader. An incomplete bootstrap workspace without a published complete sample manifest is contextual failure evidence and cannot be passed off as a complete sample root. Archived operation3 uses the existing nonrecursive metadata predicates against its bound raw/protocol; it does not call the public completed-operation reader. A narrow byte-decoding/content-check factor is sufficient; do not introduce a general path substitution framework or a caller-trusted prepared payload.

Content-addressed raw/index/operation files may precede their pointers. At capture, bounded scans of their existing canonical namespaces must identify artifacts bound to the current owner/config/base/prefix, check all matching candidates, retain the uniquely matching artifact, and reject ambiguity/contradictions. Do not infer absence solely from a missing pointer, or scan arbitrary project trees. Subsequent cold validation verifies the frozen candidate and state joins. As with RF6's all-links capture, a cold record cannot cryptographically prove that a capture-time filesystem enumeration omitted nothing; completeness is a producer observation obligation, not a live cold-reader query.

An absent deterministic slot records the capture-time absence of its canonical path. Cold readers validate the archived negative observation and allowed state combination; they must not attach a permanent `absent(original_path)` guard, because later external files must not rewrite an earlier historical capture. The capture boundary rechecks those absences before publication. Later owned barriers recheck the stopped snapshot/archives and their typed dependencies, not today's origins.

## Incomplete versus corruption

Do not implement `try full_read; except IntegrityError: return None`. Inspect the frozen publication state first. Only the explicit, internally consistent prefix states above justify nullable scientific refs. A present fully published but invalid seal/raw/operation, altered prior completion, bad canonical complete row, wrong source/config/owner, hash mismatch, deleted referenced immutable dependency or invalid adopted chain is corruption and must raise. An oracle operation that cannot be assigned uniquely to an exact parent/child is an error, not an ignored extra.

There are two important limits to state explicitly in the ruling:

1. **Torn bytes are not automatically a valid incomplete record.** The proposed minimal reader accepts valid canonical ledger prefixes and the partial E/J/S publication combinations above. It does not reinterpret a truncated/noncanonical complete START/ADOPT/END line as a successful event or silently drop a suffix. Preserve any torn bytes diagnostically, but normal qualification/report capture must reject unexplained malformed bytes unless the controller separately specifies a narrowly verifiable fragment representation. Where a terminal fragment is provably the exact proper prefix of already bound expected E/J/S bytes, a later narrow fragment rule could retain it without granting that event; arbitrary malformed tails cannot be distinguished from corruption by an exception catch. I2's genuine open-owner and post-raw/operation/pre-seal failures do not require a general fragment parser.
2. **Visible complete E/J/S plus no retained failure fence is observationally complete.** If a publication failure and subsequent fence failure leave exactly successful-looking bytes, a later independent reader cannot infer the lost exception. The resource companion already acknowledges this durability limit. Do not invent a reconstructed error record or claim the new snapshot solves that case. The actual propagated error remains controller evidence; normal machine classification requires retained evidence.

These limits preserve the distinction between a recognized incomplete publication and malformed or unprovable history. They are not reasons to weaken `_closed_ledger`: it continues rejecting every stopped state for live handoff, including a clean terminal END with incomplete J/S.

## Accounting and qualification joins

Compute `known_elapsed_ns` by streaming canonical END durations once per actual owner identity. Earlier ENDs require full completed closure. If the selected stopped owner has an intact, valid END and a recognized incomplete/fenced terminal publication, its recorded duration may contribute once as lower-bound observed work, while `accounting_complete` remains false. If it has no END, contribute zero for that current owner; retain the unknown boundary explicitly via the stopped kind. Do not use raw `elapsed_ns`/finalization base as a substitute END, add nested suite clocks or operation3 elapsed to an enclosing owner, or synthesize a closing END for the interrupted owner.

The report cost consumer must compare the stopped archive's actual completed prefix with all finalized owned prefixes from that root, byte for byte including END identity/duration. Deduplicate compatible overlap by prefix relation, not `max(known_elapsed_ns)`, not receipt hash alone, and not sums of cumulative totals. The unfinished suffix makes aggregate scope lower-bound and resource ceiling uncertified even if all earlier owners were successful. A stopped record shared across several report stage entries counts once. Parent and child roots remain separate clocks.

Qualification2 retains its existing fields and child row shape. Add exact kind dispatch in `attempt_evidence`: old plain oracle-attempt refs keep their exact old path/parser contract; a typed new stopped ref must validate against exactly one parent/linked-child protocol/root/source and the captured owner. Reject duplicate stopped identities, foreign roots and conflicting snapshots for the same captured owner. No arbitrary `attempt_evidence` object is accepted.

Use this capture order per identity:

1. Validate link/protocol and classify/freeze the actual root state under the capture boundary.
2. Select only fully completed inference/oracle refs and fully completed matching oracle-operation refs for scientific slots.
3. Retain the stopped attempt record for the current interrupted owner, including any raw/orphan operation observations. Set only the unavailable completed slots to null; preserve an earlier fully completed inference when a later oracle owner failed.
4. Run unchanged `_qualification_science` on those completed-or-null refs, retaining its derived error vocabulary and consensus behavior. An interrupted child is still present in the immutable link set and child row. A stopped record cannot make an outcome favorable.

Stop eager global `read_oracle_operation` calls before root classification. Supplied operation references must each be consumed exactly once as either a fully completed operation joined to declared science, or a recognized orphan whose exact bytes/reference are retained in that same identity's stopped record. A corrupted or unrelated operation rejects. Only complete operations enter report-input2 `operation_references` or qualification `oracle_operation` fields. If the report builder accepts original supplied orphan refs for capture, it must normalize them explicitly into stopped attempts before constructing the final closed index; it must not leave them in the complete-operations list or silently discard them.

The report index must require every qualification stopped attempt to appear in the appropriate stage `attempts`, with its exact owning protocol declared. Derive stage placement from the closed operation/raw-kind mapping and child identity: a child phase belongs to replication; inference and oracle owners belong to their corresponding stages with child protocol declared. Earlier END raw refs must remain declared in report stage receipts and their protocols, as existing index2 joins require. An orphan raw is absent from completed receipt/finalization lists and exists only within the stopped record's capture.

Preserve current report status meanings: interrupted publication is `incomplete` with an explicit reason, even if the initiating exception was operational failure. Existing `failed` status requires a retained finalized failure receipt and can remain exact. Do not loosen `failed` to accept missing success evidence merely to accommodate I2. Unstarted linked children remain nullable without fabricating a stopped record or pre-work START; their presence still makes replication non-`not_run` under existing rules.

## Narrow implementation seams and barriers

The minimum authorized seams are:

* `trajectory_resource_updates.py`: closed stopped kind, bounded snapshot/replay classifier, publication-state predicates, exact-prefix cost projection and non-scientific reader. Reuse existing replay/BI/owner content checks; leave live `_closed_ledger` strict.
* `trajectory_protocol.py`: qualification capture classifies before completed-reader dispatch; mixed attempt-evidence dispatch and exact identity joins; `_replicate_owned` forwards observed operations without treating their visibility as completion.
* `trajectory_report_inputs.py`: attempts dispatch, builder classification/capture instead of unconditional live closure, declaration/qualification joins, and a narrow typed stopped-context interception before generic traversal of its archive roles. Freeze only retained observations, not mutable origin refs.
* `trajectory_report_read.py`: an explicit stopped-attempt reader/root entrypoint so direct owned reads retain streamed archives, ordinary source/identity dependencies, BI/bootstrap obligations and final-barrier revalidation. Transfer it through the existing closure-view/atomic-adoption mechanism if a typed root is needed; no reusable success flag or broad cache.
* **`trajectory_reporting.py`**: narrowly recognize the stopped kind in `_resource_tables` and merge its exact owned-prefix accounting with complete owner prefixes, preserving unknown status. This is the necessary extra consumer if it is outside the original actor's allowed file list; adding capture alone cannot fix rendered lower-bound accounting.
* `trajectory_evidence.py` and/or `trajectory_oracle_operations.py` only if needed to factor existing raw/metadata content validation from reading at its original path. This must be a purpose-specific archive-content seam and must not change public completed reader success conditions.

`trajectory_unfinished.py` and the legacy `_journal_accounting` need no grammar or schema changes. Do not reuse their constants for the new kind. No new persisted qualification/report version is necessary once the controller explicitly adds the typed attempt-ref alternative.

Direct cold and owned stopped reads must validate the full protocol/authority, all earlier completed owners, current journal state, exact publication observations, typed resource chains/inventories and any retained sample dependencies. Owned and merged barriers must recheck archive bytes and typed roots. Transfer original immutable expectations rather than refreshing hashes. Failed validation/adoption must remove newly registered stopped roots, ordinary pins, stream modes, nested typed roots and call-local handles while preserving prior valid entries. Opaque archive handling is scoped to an independently validated stopped record; raw JSON supplied alone still invokes the normal completed-science reader and fails without a seal.

## Required focused evidence for the implementer

These checks were not run here. Use genuine temporary explicit-authority execution and real failure injection; no fabricated completed owner or success-validator mock.

1. Interrupt an actual linked child phase after START and after a genuine ADOPT. Create a **new** qualification2/report-input2 afterward. Cold and owned reads retain that child, stopped evidence and honest lower-bound cost; subsequent live owner entry rejects.
2. Fail an oracle after raw publication and after operation3 publication, before index/seal completion. Capture a new all-linked snapshot/report. Preserve prior complete inference, set oracle/operation scientific slots to null, retain orphan bytes in the stopped kind and derive `oracle_not_retained`. Supply the orphan ref through the existing explicit operation list and prove it is accounted for, not ignored.
3. Exercise E-written/J-missing, E/J-written/S-missing and visible S plus valid overrun fence. Verify no completed reader accepts them, stopped capture uses the correct current owner, and lower-bound accounting includes a genuine recorded END at most once. Preserve the explicit durability limit for missing fence evidence.
4. Reject corrupted complete rows, malformed old grammar, foreign/source/N/config changes, unused/foreign provision substitutions, invalid prior completed ENDs, mismatched raw/pointers/J/seal/operation/index and ambiguous orphan candidates. Do not turn arbitrary `IntegrityError` into a null outcome. Keep torn-byte limitations explicit.
5. After capture, change or delete the original mutable ledger/pointers, append later files or add links; cold historical stopped/report results remain unchanged. Mutate an archived byte, nested inventory backing or retained checkpoint instead; direct owned and merged final barriers reject.
6. Prove no accidental promotion: walking a stopped record succeeds, but walking its original orphan raw/operation as completed evidence still fails. Original orphan JSON does not appear as a completed raw in the report's generic reference scan. Old oracle attempts, old operation_accounting1/unfinished1, legacy/null-authority schemas and existing successful finalization3/index2/operation3 behavior remain exact.
7. Test shared stopped attempts across stage entries and overlapping successful parent/root prefixes; sum each actual owner once, keep children independent, preserve unknown current work, and never add operation3/suite/finalization clocks twice. Exercise cold/owned report resource tables as well as input validation.
8. Test capture concurrency and omission: cannot snapshot an actively changing owner; origin replacement/change during copy rejects; missing pointers do not hide existing raw/index/operation artifacts; every linked child is retained; missing stopped attempt from a rehashed report/qualification join rejects where the captured record establishes its presence.
9. Exercise transactional direct/merged failure and retry, plus bounded long journal/provision history using existing resource methodology. No eager event/alias history or whole-ledger buffer. Run the newly affected modules and actual complete lifecycle gates at the final frozen revision; the earlier report's survival is not evidence for a new post-interruption capture.

## Proposed controller ruling

Authorize exactly one new non-scientific stopped-owned-attempt kind and its strict supported-ref alternative in the existing attempt lists, with the above canonical prefix/partial-publication and accounting semantics. Preserve full successful closure and all live resume rejection. Authorize the narrow `trajectory_reporting.py` accounting consumer and archive-content factoring only as required. Canonical partial-publication states satisfy I2; arbitrary malformed/torn evidence remains corruption/unresolved diagnostic evidence unless separately and explicitly specified. No broader cache, trusted-fixture route, generic incomplete-success flag, live cold-reader query or new owner recovery mechanism is warranted.
