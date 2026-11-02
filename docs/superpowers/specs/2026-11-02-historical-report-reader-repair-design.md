# Historical report reader repair design

Date: 2026-11-02. Controller-adopted approach: private per-operation typed proof reuse, under the user’s existing execute/proceed authorization. This is a report-only addendum to paired-training Task8, using its existing execution ledger; it adds no scientific attempt. Status: adopted for fresh builder check before implementation. Baseline HEAD is `225d611f602e7e6ad735425fb5b9d585ce368092`; scientific source remains `82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055`.

## Problem, evidence and success

The durable failure evidence is `runs/trajectories/recovery-run-2/metadata/publication-blocker.json`, its bound monitor/log references, and [paired-training execution notes](../../paired-training-execution.md). The same plan’s scratch ledger additionally retains the focused blocker, operator report and read-only scaling diagnosis. The first build was genuinely observed in the same phase for 605,723,091,291 ns, beyond its then-applicable 600-second allowance, and stopped with exact command/launch/phase guards at 2026-11-02T10:31:08.520307Z. PID76312/session95383 exited130. This is a lower bound, not an exact API duration; no `report-operation.json` exists and none may be manufactured. The stopped traceback reaches the fourth unfinished-snapshot validation in `_resource_tables`, inside row/curve JSON decoding. It proves the targeted path was active; it does not measure the speedup this design will achieve.

Complete validated scalar/figure assembly, independent audit and byte-identical regeneration for the same frozen input, recording actual elapsed cost and retaining all existing integrity checks and the4GiB memory limit. Input `runs/trajectories/recovery-run-2/report-input-001/report-input.json` has SHA `8f416ff52fc2f8e760c0e9e59922de8c0da43063bc4468bb0da06d6fb2b27e6c` and 39,995 references. The unfinished snapshot has SHA `bf1d31d6814e4c949e93753e350e4d30183f310a84d9726b313453f3a80a0d5f`, 576 rows, one completed suite ID6000000 and false observation eligibility. Both protected protocol and qualification snapshot are **null**. Do not interpret the blocker's generic phrase “full qualification snapshot” as a populated qualification object.

This report-reader deliverable leaves the old scientific source and evidence frozen: it performs no run, suite, allocation, resampling, retuning, protection, frontier, receipt or provenance change. Future scientific completion is separately governed by the [results-first design](2026-11-02-results-first-execution-design.md) and [plan](../plans/2026-11-02-results-first-execution.md); historical closure is not a permanent ban on prospectively admitted work. Stage N=1 cannot replace planned N=2. Old unknown accounting and current lower bounds remain. The five-round H1 namespace limitation remains parked and disclosed; this is a separate actual report-scaling repair, not its sixth loop.

## Approaches and chosen boundary

The controller adopted operation-owned typed proofs over merely deleting a duplicate stage-validation call or retaining decoded JSON alone. Deleting validation leaves other repeated work and makes correctness implicit. JSON reuse alone leaves the demonstrated repeated row/curve semantic validation. An explicit private owner can reuse completed checks and their dependencies across `_validate_index`, `collect_closure` and `_resource_tables`, while making each audit independently cold.

First optimize **frozen input loading and report assembly**. Leave `snapshot_unfinished_stage`, `build_trajectory_report_input`, mutable-origin capture and their current publication schemas unchanged. The operator will reuse the existing input, so recapture is unnecessary. Avoid a general scientific-reader cache framework. Keep current cold numerical/task/curve/terminal validators in `trajectory_artifacts.py` unchanged: a supported reusable unfinished snapshot must still validate all its rows and arrays once per operation; opaque paths revalidate on every use.

## File responsibilities

| File | Necessary responsibility |
| --- | --- |
| NEW `src/rilo/trajectory_report_read.py` | Private owner lifecycle, selectively retained verified JSON, typed proof records, explicit dependency/guard ledger, defensive exports, reuse and final barriers. No rendering, producers or statistical algebra. |
| `src/rilo/trajectory_report_inputs.py` | Private owned load/index/stage/closure paths; lossless import/export of completed closure views; unchanged public entry signatures and cold direct-call boundary. |
| `src/rilo/trajectory_unfinished.py` | A private owned unfinished validator that returns the already-validated frozen closure view, and a private owned operation-accounting reader. Existing public reads still run cold. |
| `src/rilo/trajectory_reporting.py` | One fresh owner spanning load, assembly and integrity barrier for each build/audit; owned resource-table reads. Preserve independent scalar/figure reconstruction and existing output schema. |
| `src/rilo/trajectory_protocol.py` | Narrow private validator path accepting explicit owner for repeated immutable dependencies; public validation and producer admission stay cold/source exact. |
| `src/rilo/trajectory_recovery.py` | Narrow private recovery/amendment path sharing administrative JSON validation and dependency recording, never live inventory or old-report reconstruction. |
| `src/rilo/trajectory_evidence.py` | Narrow private payload-only receipt paths and finalization dependency/guard capture; no producer or publication changes. |
| `src/rilo/artifacts.py` | Factor the existing canonical envelope parser into a private from-bytes helper; preserve `_read(path, kind)` and its cold behavior. No other generic artifact changes. |
| `src/rilo/trajectory_artifacts.py` | Private report-owned byte-reading adapters for task/terminal/curve/evidence validators, sharing existing numerical/row/model checks; public signatures remain cold. |
| `src/rilo/reporting.py` | Explicit private owner adapter in `_retained_report_closure`, binding all declared FIELD input/member/output bytes and contexts; no original report/algebra/output changes. |
| NEW `tests/test_trajectory_report_read.py` | Scoped-owner semantics, adversarial proof dependencies, counters and integration tests with small frozen fixtures. Existing report/recovery tests retain their contracts. |

No changes to the five mathematical deliverable files, maps/tuning/engine/statistics, producer APIs, execution ownership/resource accounting, locked dependencies or configuration schemas. The three additional read-only adapter files above are prospectively authorized by TRAJ-RPT-002 after the fresh builder check. `trajectories.py` and its completed-suite readers remain outside scope. If another dependency cannot be recorded, propagate nonreusability or report the precise missing interface; never broaden the source allowlist silently.

## Concrete interfaces

The following private names are proposed contracts; bodies are left to the builder. All dictionaries returned to existing mutable consumers are defensive exports. Internally retained records/views are immutable. No owner parameter is added to a public reader or producer API.

`trajectory_report_read.py`:

```python
class _ReportReadScope:
    def __enter__(self) -> '_ReportReadScope': ...
    def __exit__(self, exc_type, exc, tb) -> None: ...
    def read_input(self, path: Path) -> dict: ...
    def json(self, ref: dict, *, root: Path | None = None, retain: bool = False) -> object: ...
    def bytes(self, ref: dict, *, root: Path | None = None) -> bytes: ...
    def envelope(self, ref: dict, kind: str) -> dict: ...
    def mark_nonreusable(self, reason: str) -> None: ...
    def unfinished(self, ref: dict) -> '_UnfinishedRead': ...
    def protocol(self, ref: dict, *, sealed: bool = False) -> dict: ...
    def stage_payload(self, ref: dict, *, kind: str | None = None) -> dict: ...
    def receipt_payload(self, ref: dict, *, kind: str | None = None) -> dict: ...
    def recovery(self, ref: dict) -> dict: ...
    def operation(self, ref: dict) -> dict: ...
    def recheck(self, proof: '_ReadProof') -> None: ...
    def barrier(self, references: list[dict]) -> None: ...
```

`_ReadProof` contains owner identity, full semantic key, immutable payload projection, dependency reference set, non-content guard set and completed state. `_UnfinishedProof` additionally contains the completed `_ClosureView`. `_UnfinishedRead` is an immutable result containing a detached payload/view plus `proof: _UnfinishedProof | None`; it exposes `payload_copy()` and `closure_view()` for either case. A null proof means valid for this one cold call only and never grants reusable authority. `_ClosureView` contains normalized references, canonical roots, validated admission-record contexts and validated FIELD contexts. All pending/deferred work must have been resolved by `result()` before exporting a view. These private types are not serialized and cannot cross owner lifetimes. Keep dependency references interned inside one owner; avoid copying the same 40k-member reference dictionary into every proof.

`read_input` pins bytes and identity for the index itself before returning parsed content. It must later detect an index change, even though the public API accepts a directory rather than an expected hash. `json` uses existing duplicate-key/schema parsing behavior and verifies the bytes actually decoded; `retain=False` is the default. Setting `retain=True` requests an optimization only and never bypasses hashing. Only the owner calls/decides this for repeated administrative/index/protocol documents, not for every curve/task/row JSON in the graph.

`unfinished` is the unique path for owned semantic reuse. Its first call invokes the complete private validator and captures the closure it already constructs; subsequent calls recheck a completed reusable proof before returning its result. If any descendant is opaque/nonreusable, the result has `proof=None`, all enclosing frames become nonreusable and every subsequent call fully revalidates. A consumer cannot mutate retained authority through result exports. `protocol`, `stage_payload`, `receipt_payload`, `recovery` and `operation` return payloads because the report hot path discards their arrays. Their cold check still loads and validates every existing array; arrays are released after validation. An existing caller that actually needs arrays retains its cold reader rather than receiving a proof pretending to contain arrays.

`trajectory_report_inputs.py`:

```python
def _load_trajectory_report_inputs(roots, *, report_read: _ReportReadScope | None = None): ...
def _validate_index(index, *, report_read: _ReportReadScope | None = None): ...
def _validate_stages(stages, *, report_read: _ReportReadScope | None = None): ...
def _collect_closure(index, *, report_read: _ReportReadScope | None = None): ...

class EvidenceClosure:
    def __init__(self, *, _report_read: _ReportReadScope | None = None): ...
    def _validated_view(self) -> _ClosureView: ...
    def _merge_unfinished(self, result: _UnfinishedRead) -> None: ...
```

Public `load_trajectory_report_inputs(roots)` creates a fresh scope and barrier for its own call; it returns ordinary detached values, never the scope. Public `validate_stages` and `collect_closure` delegate to their cold private implementations without a scope. The input builder keeps using those public/cold routes. The private load retains the existing fully cold path when its owner is `None`, for comparison tests and cold internal callers; otherwise it accepts only an actual active owner created by report code, not a dictionary, boolean or callable supplied as a trust flag. `None` requests all repeated cold checks, never reduced validation.

`trajectory_unfinished.py`:

```python
def _read_unfinished_stage(ref, *, report_read: _ReportReadScope | None = None): ...
def _validate(value, *, report_read: _ReportReadScope | None = None): ...
def _read_operation_accounting(ref, *, report_read: _ReportReadScope | None = None): ...
```

The public functions preserve current signatures and invoke cold paths with `None`. With an owner, `_read_unfinished_stage` returns the ingredients for a proof only after the existing semantic `_validate` succeeds, including its exact closure comparison. The internal result can be a private struct; the public result remains the current dictionary. `_validate` routes protocol dependencies and its `EvidenceClosure` through the supplied owner while preserving `validate_trajectory_rows` and sharing the existing evidence-validation body through the private byte-reader adapter described below.

`trajectory_protocol.py`, `trajectory_recovery.py`, `trajectory_evidence.py` use private equivalents with `report_read=None`:

```python
def _validate_protocol(protocol, *, sealed=False, live=False, report_read=None): ...
def _read_execution_recovery(ref, *, report_read=None): ...
def _read_stage_payload(ref, kind=None, *, report_read=None): ...
def _read_receipt_payload(ref, kind=None, *, report_read=None): ...
def _finalization_references(refs, *, report_read=None): ...
```

Public wrappers keep their existing signatures and cold behavior. Internal protocol selection/provenance/recovery-binding helpers thread the explicit owner only where needed to reach these private readers. The shared validation body is not copied into a second weaker validator. An owned `live=True` request rejects; producer and direct public calls never construct or receive an owner. Protocol calls with inline dictionaries must bind their full canonical content, mode and dependencies, not just a claimed seal or configuration hash.

`trajectory_reporting.py`:

```python
def _assemble_trajectory_report(roots, *, report_read: _ReportReadScope | None = None): ...
def _resource_tables(references, stages=None, *, report_read=None): ...
```

Public `assemble_trajectory_report` creates its own scope and barrier. `build_trajectory_report` and `audit_trajectory_report` create separate fresh scopes around their private assembly call. The private `None` assembly path retains today's cold loader/resource-reader composition for small-fixture equivalence tests; it adds no public cache or trust switch. Report timing starts before scope creation and includes all barriers and rendering. Audit keeps the owner alive until independent scalar/figure checks complete and rechecks dependencies before success. Regeneration is a third fresh build. No owner survives a public return, error or cancellation.

## Proof identity and dependency completeness

The semantic key includes canonical path, expected hash, actual and expected kind/schema, artifact root/namespace, complete validation arguments, provenance/expected membership and validation mode. Same path/hash with a different inherited root or typed context is not automatically reusable. Retain existing handling of conflicting declarations and relative-path ownership; do not claim generic order independence or implement a new H1 resolution algorithm.

A decoded JSON object is not a typed proof. A file being visited is not a typed proof. In-progress work cannot satisfy another validation request. A cycle reaching an in-progress identical semantic key fails explicitly. Proofs become reusable only after every cold validation and closure comparison succeeds. Owner closure invalidates all proof objects.

Every proof must retain **all inputs used to decide validity**, including reads implicit in today's helper bodies. Record them explicitly, do not assume the outer generic graph has already visited them:

| Typed proof | Required dependencies/guards beyond its own bytes |
| --- | --- |
| Unfinished | Protocol proof dependencies; marker/journal archives; every terminal-row file and all row task/curve/terminal arrays; optional opaque observation; exact frozen closure and its typed context bindings. |
| Protocol | Source/dependency/environment evidence, allocation/admission, selection/trials, prior stage seals/journals/arrays, finalizations, parent/mode when applicable; recovery proof dependencies for v2. |
| Receipt/stage | Raw envelope and arrays, durability validation, producer-attempt evidence, required finalization seal, finalization journal and exact transaction checks; `.overrun` marker absence and path/namespace guards. |
| Recovery | Original admission, actual decision records, amendment, old audit/input/manifest, source evidence/manifests, allocation and binding; frozen inventory content/arithmetic only, never live inventory origins. |
| Operation accounting | Protocol/stage proof dependencies plus each archived owner journal and its ownership/accounting checks. Origin strings remain descriptive. |

The builder may use a small private dependency-frame stack **inside the explicitly passed owner** to union child proof dependencies into their caller. It must not use thread locals, context variables, monkeypatches or an ambient recorder. Cold receipt helpers may extract the exact implicit references from their already validated envelope/seal; the schema-specific extraction is reviewed alongside the existing cold checks. If the ledger cannot account for a validity input, that reader cannot reuse a proof.

## Lossless closure reuse

The typed unfinished branch of owned `EvidenceClosure.walk` requests `report_read.unfinished(ref)`, retains the snapshot reference and merges the result's full validated view, whether it has a reusable proof or is valid for this cold call only. It does not merely add the artifact root or skip `read_unfinished_stage` after seeing a file. The merged view must contain all references, roots and validated admission/FIELD contexts from the original walk, with the same conflict checks and pending-context resolution rules. Exact outer index membership comparison remains.

An untyped reference keeps current ordinary traversal unless a completed proof with matching semantic context is already available. Do not make new untrusted `kind` recognition authoritative. `EvidenceClosure` without an owner follows existing behavior. Both typed-before-flat-list and flat-list-before-typed orders must preserve existing supported graphs, including actual canonical historical nesting, without asserting that parked ambiguous wrappers are repaired.

## Mutation detection, publication and memory

Each cold validation keeps every existing hash/source/protocol/row/journal/array check. Every supported reusable path binds the exact bytes consumed; opaque paths retain their existing cold guarantees and cannot confer reusable authority. Before reusing a proof, rehash all dependencies and recheck required/forbidden path guards; reuse skips parsing and semantics only when the same inputs remain valid. Child proofs may intern dependency records but must not skip hash work because a parent was seen. Hash the bytes actually parsed and detect replacement/change during that read; mtime/size/inode alone cannot authorize content. Failure never refreshes an expected hash.

Before any scientific output write, run a fresh full dependency barrier including the pinned input and implicit dependencies, then `protect_output` with the unchanged full references/roots/write paths. The barrier performs cold filesystem/hash/guard checks of all captured explicit and supported implicit dependencies independently of cache hits; it does not accept a completed proof as a substitute for those checks. Keep symlink and hard-link protections. After rendering and before success/manifest certification, recheck dependencies again so a change during rendering cannot earn a successful operation receipt. The operation timer covers both barriers. Audit independently verifies manifest/output references, assembles scalars, compares canonical bytes and findings, regenerates all figures, compares their bytes, then performs its final dependency barrier before success. Any output written before a late mutation failure remains uncertified; no passing receipt is emitted.

Do not retain arrays, curve chains or every raw JSON in the 40k-file closure. Retain only small proof projections plus the current/old unfinished payloads and repeatedly used administrative documents. The JSON retention store has a documented bound and eviction behavior; an eviction causes safe reparse, never reuse of incomplete authority. A reasonable builder choice is a 64 MiB bound measured over retained decoded Python objects (shared identities counted once), separate from small interned dependency metadata; avoid a raw-byte bound falsely advertised as a resident-memory guarantee. Actual process peak must remain below the unchanged 4 GiB limit. Defensive copies should be transient and released; do not duplicate entire evidence graphs per use.

## Semantic invariance and actual release

For the same frozen input, scientific scalar/findings/summary/figure bytes must be unchanged by the owned versus cold read route. Timing receipts and renderer identity appropriately differ; no successful corrected pre-repair output exists to compare, so demonstrate cold-versus-owned equivalence on small representative fixtures, then byte-identical actual regeneration under the reviewed repair. Preserve protected_protocol=null, qualification_snapshot=null, incomplete development with one completed ID but false observation eligibility, both unresolved primary tuning profiles, missing frontier and historical unknown costs.

The controller commits this spec, its [implementation plan](../plans/2026-11-02-historical-report-reader-repair.md), parent-plan insertion and prospective administrative report-only source amendment in `protocol/trajectory-reporting-amendments.jsonl`. The TRAJ-RPT namespace is separate from scientific TRAJ-001–007 and never enters the prospective admission parser. Record001 authorizes the exact source scope before implementation with renderer identity unset; record002 expands only the private byte-reader adapter allowlist as resolved by the builder check; append record003 with the reviewed renderer manifest and test/review evidence before historical publication. Do not mutate record001 or the science source82 manifests. A fresh builder check precedes implementation. One source deliverable owns focused RED evidence, implementation, covering/full verification, preservation evidence and meaningful commits; a fresh source reviewer assesses the complete delta. This does not reuse the parked H1 review seat or reopen its scope.

Only after that review does a separate actual operator read the same input into a **new** output directory, preserving every failed-attempt file. The operator uses the existing locked environment, one worker, unchanged memory/storage limits, with elapsed time measured rather than capped; verifies all seven regenerated output files and inspects all four actual plots. Follow with final config-aware checks, preservation and Task8 then whole-branch review.

Preservation now has two distinct source identities: frozen scientific source82 and the reviewed new renderer source. Do not rewrite old manifests or run the old exact-live-source82 assertion as though an intentional renderer amendment were science corruption. A config-aware verifier must preserve the old source evidence byte-for-byte while checking the current source against the new reviewed renderer manifest and the source diff against the amendment allowlist. Keep 85 historical items plus old summary, 17,355 stopped hashes plus append-only registry and 17,476 frozen inventory entries preserved. The post-stop storage baseline is 1,592,675,569 of 8,589,934,592 bytes; new allowed report/administrative artifacts count toward the same ceiling.

## Builder-check resolution: exact byte readers and conservative reuse

The fresh check found two related gaps: opaque helper reads could not be bound to the bytes actually validated, and completed-suite helpers observe derived manifests, membership, admission/finalization/journal files and overrun absence that the original owner could not record. The controller resolves these before implementation as follows.

1. Add only `artifacts.py`, `trajectory_artifacts.py` and `reporting.py` to the private read-adapter scope through prospective TRAJ-RPT-002. Factor `artifacts._read`'s current canonical/duplicate-key/envelope validation into a private `_read_from_bytes(raw, kind, *, path=None)` shared by cold `_read` and owned envelope reads. An owned read verifies the exact raw bytes supplied to this parser and pins path identity during the read. Keep cold `_read` and every public producer/reader signature compatible.
2. In `trajectory_artifacts.py`, expose private owner-threaded variants of `_load`, task/terminal/chunk readers, curve-chain validation and trajectory-evidence validation. Share the existing validation bodies and numerical comparisons; do not copy weaker checks or change the mathematics. `_load_arrays` already hashes the bytes passed to NumPy; register each expected array dependency and path guard explicitly, run the same loader, and release arrays. No generic arrays-loader edit is required.
3. Thread the explicit owner through every byte consumer on a reusable route: input/evidence/JSONL/deferred/context reads; unfinished envelopes/rows/markers/journals/observation; receipt/array/finalization/producer-attempt reads; admission verification, `_admission_closure` and nested `_admission_records` immutable snapshot comparisons; protocol selection/trials/provenance/prior stages; recovery amendment/audit/input/manifest/source/allocation/binding. The owned FIELD helper must use the declared expected reference for every JSON/JSONL/envelope/member/output it consumes. Preserve each existing parser's behavior; owner `bytes`/`json`/`envelope` routes distinguish parser mode in their identity.
4. Any route invoking opaque `finalized_suites` or `load_completed_admission`, including sealed/pilot/parent protocols, protected qualification or `stage_snapshot`, remains fully cold and **nonreusable**. Call `mark_nonreusable(reason)` before entering it; propagate this through every enclosing frame and unfinished result, even if some child proofs are independently reusable. Do not insert the enclosing result into completed-proof storage. The next call repeats its complete cold validation. This preserves existing cold guarantees for these helpers without claiming new atomic byte-binding or implicit-guard coverage there. Supported proof barriers still recheck captured dependencies; no barrier pretends to substitute for opaque cold validation.
5. Performance acceptance concerns the actual descriptive input with null protected protocol and qualification. Protected/opaque graphs retain compatibility and correctness under their existing cold contract; they have no once-per-operation performance promise. Add a transitive nonreusable-ancestor test proving repeated cold calls and no accidental `_UnfinishedProof` admission, alongside the supported fast-path counters and mutation tests.
6. Lossless closure-view merge reuses existing admission/FIELD path+hash context/conflict and pending-resolution machinery, retaining all references/roots and finalizing before export. The builder found this locally feasible; no new H1 algorithm or claim is introduced.

These are controller implementation decisions within the existing execute/proceed instruction. No user preference or new scientific authorization is required. Struct layout and local factoring remain builder choices.
