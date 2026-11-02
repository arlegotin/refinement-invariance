# Bounded Resource Inventory Design

This addendum closes the resource collector upstream of RF5's bounded bootstrap. It supplements the adopted results-first design and remains in the same parent Task8 ledger. RF5 source `5f5e1bb` and its fixed-N/confidence correction `7e91162` are accepted and recorded in milestone `c58dd24`. The controller completed design/plan self-review, accepted RF5 after its clean correction review, and obtained a fresh builder feasibility check. The preparation-hold correction below resolves its one material gap. The three source/review tasks remain serial; actual execution stays closed through RF7. There is no additional human approval flow or second broad branch review.

## Outcome and scope

All new live owners use `resource_provision_v2` with homogeneous v2 predecessors. Acquisition, hashing, serialization, cold validation, live retention/physical observation, history and adoption enumeration have bounded working memory independent of retained file/alias/directory count. Reports consume an exact typed inventory stream without expanding aliases into generic scientific closure. Existing v1 historical/cold/explicit conformance readers remain exact and outside this guarantee; no actual results-first v1 provision exists. Do not add an incremental v1 parser, permit mixed chains, or waive any real old input.

For fixed explicit roots/devices, source/config descriptors and report root obligations, working memory is bounded by an admitted workspace budget W, including Python and SQLite state. File/alias/directory metadata spills to disk. Explicit root count and caller administrative data remain explicit inputs; whole-process RSS includes them and all scientific/caller buffers. The guarantee does not claim an atomic filesystem-wide snapshot or a constant amount of disk work.

## Global constraints

- Work on current `main`; one source implementer at a time; no push, merge or worktree switch. Parent Task8 owns final review; no duplicate broad review.
- Existing locked Python >=3.12, stdlib sqlite3, CPU float64 and unittest; no new dependency or accelerator.
- All source/test gates run on frozen source throughout RED/GREEN; no simultaneous edits, tests, discovery, science, reports, audits, registry changes or ID allocations by another worker.
- Actual results-first execution remains closed through these tasks and until RF7 integrated release/source freeze.
- Preserve all32strata, fixedN, precision, confidence, materiality, seed maps, optimizer/kernel/row/curve math, scientific endpoints and historical bytes. No new runtime/count/project ceiling or test-only policy bypass.
- Memory allowance remains min(floor(.5 * measured physical), floor(.7 * trustworthy available)), with the existing explicit available-memory fallback. Per-device permitted growth remains floor(.7 * measured free), preserving the original30%headroom.
- Count each retained inode's st_size once per device and retain every alias path. Preserve nested distinct-device roots, undeclared-crossing rejection, symlink/nonregular/deletion protection, and append-only source/config/policy/N identity.
- Bootstrap sample chunks and retained sort scratch remain ordinary retained physical storage. Observed inventory aliases are opaque measurements, not scientific dependency references. RF5's sample closure remains independently exact.

## Wire contracts

All listed objects are closed; reject missing/extra keys, unknown discriminators, boolean integers, duplicate JSON keys and nonfinite constants. Strict duplicate-key rejection is existing `configuration.read_json` behavior, including baseline `f39e82f`; preserve unrelated historical parsers unchanged.

`resource_provision_v2` has exactly the existing provision fields:

```
schema_version, kind, configuration_hash, source_tree_hash, source_manifest,
execution_policy, policy_hash, storage_roots, inventory, measurement, memory,
filesystems, planned_bytes, reserve_policy, previous
```

Set `schema_version=2`, `kind='resource_provision_v2'`. `previous` is null or a plain immutable reference to v2 only. `inventory` and `measurement` remain plain `{path,sha256}` references. Preserve the existing closed shapes/equations for memory, filesystems, planned_bytes, policy, source manifest and immutable references. Measurement has exactly `{schema_version,discovery,inventory,filesystems,memory,peak_rss_bytes}` with `schema_version=2`; peak is sampled after inventory/hash/serialization work, immediately before terminal descriptor/measurement/provision publication. A capacity/RSS gate after substantial publication and before committing the final provision receipt is required; this measurement is an explicit as-of observation, not a recursive measurement of its own bytes.

The descriptor `resource_inventory_v2` has exactly:

```
{schema_version:2, kind:'resource_inventory_v2', storage_roots:[...],
 encoding:'canonical_jsonl_alias_v1', records:{path,sha256},
 alias_count:nonnegative_integer, file_count:nonnegative_integer}
```

`storage_roots` equals the enclosing provision's canonical roots. Publish `output.with_suffix('.inventory.json')` as descriptor, `output.with_suffix('.inventory.aliases.jsonl')` as backing stream, and `output.with_suffix('.measurement.json')` as measurement. The stream has one canonical JSON object plus LF per alias, no blank lines/tail, strictly increasing Python-string path order:

```
{path:absolute_canonical_string, device:nonnegative_integer,
 inode:nonnegative_integer, bytes:nonnegative_integer,
 observed_sha256:lowercase_sha256}
```

The exact v2 row encoding is `json.dumps(row, sort_keys=True, separators=(",",":"), ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"`. Its ASCII bytes are also valid UTF-8; escaped surrogate code points roundtrip through strict JSON decoding and filesystem surrogateescape. Do not use ensure_ascii=False. Validate canonical row bytes as well as parsed schema/order. All aliases of `(device,inode)` agree on bytes/hash. Recompute counts, uniqueness, device/root coverage and occupied bytes while reading; never trust descriptor totals. `observed_sha256` does not create a dependency on the observed path. Historical payloads may legitimately mutate; cold reads check retained inventory bytes/semantics, not current payload equality. Live reads require every recorded alias to remain a regular nonsymlink path and independently measure current occupied bytes.

## Module boundaries and exact interfaces

Create `src/rilo/resource_inventory.py` for traversal, private SQLite work state, streaming inventory I/O and transient guards. It must not import resource_provision, report modules or scientific controllers. Reuse existing path/hash validation semantics through narrow local helpers; avoid import cycles. Define `InventoryResourceError(ValueError)` for physical workspace shortages; format/integrity failures remain ValueError/IntegrityError as existing caller boundaries require.

Internal Python dictionaries below are not new wire schemas. A device guard has exactly `root:Path`, `free_bytes:int`, `reserve_bytes:int`, `envelope_bytes:int|None`, `retained_baseline_bytes:int`, `planned_growth_bytes:int`. `envelope_bytes=None` is allowed only for an initial as-yet-unmeasured acquisition; it never relaxes measured free/reserve checks.

```
class _InventoryWorkspace:
    def __init__(self, root:Path, *, memory_bytes:int,
                 allowance_bytes:int, guards:dict[int,dict],
                 publication_hold:Path|None=None): ...
    def __enter__(self) -> '_InventoryWorkspace': ...
    def __exit__(self, exc_type, exc, tb) -> None: ...
    def check(self, *, retained_bytes:dict[int,int], next_growth_bytes:int=0) -> None: ...
    def release_database(self) -> None: ...
    def release_publication_hold(self) -> None: ...

def _scan_inventory(roots:list[Path], *, workspace:_InventoryWorkspace,
                    content_hashes:bool) -> dict: ...
def _iter_aliases(workspace:_InventoryWorkspace) -> Iterator[dict]: ...
def _stage_inventory(*, workspace:_InventoryWorkspace, summary:dict) -> dict: ...
def _publish_inventory(output:Path, roots:list[Path], *,
                       workspace:_InventoryWorkspace, staged:dict) -> dict: ...
def _read_inventory(ref:dict, *, roots:list[Path], workspace:_InventoryWorkspace,
                    retain_paths:bool=False) -> dict: ...
def _stream_hash(path:Path, *, buffer_bytes:int) -> str: ...
```

Scan/read summary is exactly `{occupied_bytes:dict[int,int],alias_count:int,file_count:int}`; no rows are returned. `_scan_inventory` resets only its scan tables, retaining workspace history/cycle tables. `content_hashes=False` is the physical-only path: `_iter_aliases`/publication are unavailable on that scan, preventing fabricated content hashes. `_read_inventory` loads only the small descriptor, streams its backing file into exact validation, and returns summary. This summary always describes the historical inventory bytes. With `retain_paths=True`, additionally verify every recorded alias currently remains a regular nonsymlink path under current race checks, without requiring the historical inode/size/content to remain unchanged. BI2 measures current occupancy separately through `_scan_inventory(content_hashes=False)`; never mix current values into historical arithmetic. `_stage_inventory` creates only a private staging file and returns exactly `{path:Path,sha256:str,bytes:int,occupied_bytes:dict[int,int],alias_count:int,file_count:int}`. `release_database` closes and removes only the owned SQLite file, retaining staging ownership. `_publish_inventory` consumes that staged descriptor, returns a plain descriptor reference and publishes its backing stream first. Its caller controls provision publication; it never publishes a provision or creates an adoption record.

In `resource_provision.py`, preserve public signatures and raw observation field sets:

```
prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None) -> dict
validate_resource_provision(ref, *, config, live=False) -> dict
observe_resources(provision) -> dict
active_resource_provision(config) -> dict
```

Add internal interfaces:

```
_read_resource_provision(ref:dict, *, config:dict, live:bool=False,
                         require_v2:bool=False, report_read=None) -> dict
_require_resource_provision_v2(ref:dict, *, config:dict, live:bool=False) -> dict
_validate_resource_provision_v1(ref:dict, *, config:dict, live:bool=False) -> dict
```

For v2, the outer reader binds its inventory descriptor path to `Path(ref["path"]).with_suffix(".inventory.json")` before inventory I/O. Derive the deterministic preparation hold as `descriptor.with_name("." + descriptor.name + ".provision-pending")`; any entry at that path blocks new-live authority. The public validator calls the internal reader with `require_v2=live`. `_require_resource_provision_v2` always checks the outer version before dereferencing inventory or predecessor inventory. `observe_resources` accepts only a validated v2-shaped provision; it rechecks its descriptor and current physical state. `active_resource_provision` is the new-live adoption route and accepts v2 only. Explicit v1 conformance invokes the private versioned legacy validator; it is not reachable from new owner admission. Cold dispatch still accepts exact v1 receipts and preserves their outcomes.

Every new-live cold-then-observe helper uses `_require_resource_provision_v2`, including field `_memory_admission`, `_final_resources_results_first`, adoption enumeration, forecast/freezing creation and new trajectory owner admission. Cold historical protocol/reservation/resource-receipt readers retain exact version dispatch. The v2 producer rejects a v1 predecessor before inventory I/O. Every new-live reader, observer and adoption path checks the latest and every v2 predecessor hold before its inventory I/O, and rechecks the current hold at admission. Cold historical and explicit legacy-conformance readers ignore these mutable holds. Stream predecessor chains with adjacent records and disk-backed cycle detection; enumerate adoption entries with scandir, deriving contiguous numeric order without a list or per-provision set. Preserve the existing six-digit recognized-name rules; this task does not invent a new adoption-ID format or ceiling.

## Physical traversal and SQLite work state

Use one open scandir iterator at a time with pending directories in SQLite, not `rglob`, sorted paths, os.walk directory lists or recursive Python stacks. Canonicalize roots as today. Check and prune each explicitly declared nested mount in its ancestor traversal, then scan it as its own root. Reject undeclared crossings on directories as well as files. Deduplicate inode bytes globally; retain all alias paths. Hash each inode in bounded blocks, verify before/open/after identity/size/mtime/ctime, and reject inconsistent alias observations or replacement. Do not follow symlinks.

Use disk tables/indexes for aliases, inodes, pending directories and history/cycle keys. Encode nonnegative integer keys losslessly as canonical decimal TEXT or BLOB, not signed SQLite INTEGER; sum sizes in Python integers. Store path ordering keys as big-endian UTF-32 BLOB using surrogatepass, preserving Python string order and filesystem surrogate escapes without locale-dependent collation. Convert paths back losslessly; canonical JSON's escaping handles surrogate code points. Indexed cursor iteration only; no fetchall, GROUP_CONCAT or unindexed SQL sort. No SQLite data file is serialized as evidence.

Choose `page_size=4096` before schema creation, `mmap_size=0`, a bounded page cache within W/4, `journal_mode=OFF`, `synchronous=OFF` for this disposable private database only. Disable authoritative recovery/adoption of a work database. Any SQLite/I/O/error invalidates the invocation; it must never authorize a partial stream/provision or reuse the work database. All immutable published files still use flush/fsync and atomic no-clobber publication. This removes journal/WAL lifecycle ambiguity without relaxing evidence durability. SQL must not need temporary sort tables; inspect query plans in focused tests. Keep SQLite temp state bounded and within the owned workspace if a platform operation creates it; an unexpected side file fails ownership validation rather than being silently ignored. No process-global temp-directory override.

Default W is `min(67108864, (allowance_bytes - starting_peak_rss_bytes)//2)`; nonpositive W is a physical shortage. W is a working-buffer choice, not a total-run cap. Split W explicitly among SQLite cache, parser/cursor records, hash/serialization buffers and Python overhead; hash blocks are at most1MiB and at mostW/16. Derive SQLite `max_page_count` from currently admissible per-device growth and re-evaluate before bounded mutations. Never choose a fixed maximum file count/page count/runtime. Test actual RSS; cache settings alone are not proof. For cold reads use the read operation's bounded workspace allowance and resource checks, without discovery or substituting today's measurements into historical arithmetic. A read-operation shortage does not relabel the historical provision as failed.

## Transient lifecycle and capacity

The workspace is an exclusively created private directory on a declared device, under a canonical root on the output device for provisioning, otherwise the first canonical root. Create missing output parent directories before scanning; do not spill across devices to reach the publication destination. Track its directory inode and the fixed set of files this owner creates. Only the currently owned workspace and its optionally supplied exact verified preparation-hold file are omitted from retained records; include their actual allocation/directory cost in capacity checks. A hold is exclusively created as an empty regular file on the output/workspace device and fsynced with its parent before immutable publication. Track its inode, require one link and reject replacement/aliases. No filename-based exemption applies to another invocation’s marker. Changed identity, unexpected entries, symlinks or hardlinks to work files invalidate ownership. An older leftover directory is ordinary retained storage. Never auto-delete/reuse orphan work or retained bootstrap scratch. Cleanup closes the database and removes only the current owner's verified temporary files; published artifacts are never cleanup targets. Ordinary context cleanup never removes an unreleased hold. Foreign, failed or crash-left holds/workspaces remain ordinary retained storage and are never automatically recovered or deleted.

Before initial spill, measure each declared device's free bytes, reserve `free - floor(.7*free)`, and reject planned growth above floor(.7*free). For existing provisions use their recorded reserve/envelope. During scanning, known retained occupancy is a lower bound until traversal finishes; check free/reserve before every growth unit, then require the full retained+transient envelope check once complete. Do not report a passed boundary on partial occupancy. The disk queue and SQL database themselves count, including allocated blocks where larger than logical size.

For a device, with retained U, baseline U0, planned P and reserve R, remaining retained forecast is `max(0,P-max(0,U-U0))`. Current transient bytes T **never** reduce this remainder. Require U+T within any established envelope and measured free >= R + remaining retained forecast + reserved next transient growth. No cross-device borrowing. Checks use counters, direct disk_usage and RSS; never recursively call observe_resources. Abort explicitly on shortage/disk-full; no adoption or fabricated completion. Budget page growth from the physical remaining capacity and check the actual growth after each bounded mutation. Metadata publication consumes real forecast/headroom; repeated inventory streams are retained, not free bookkeeping.

Initial snapshot data precedes its own publication. Bind baseline_free to the real per-device free observation taken before creating this workspace; bind baseline_retained to the completed retained-data scan. These are sequential as-of observations, not an atomic snapshot. All later transient staging/hold and publication consume capacity against that original reserve; current free checks detect unrelated consumption. Do not reconstruct free bytes by adding st_size/st_blocks to a later measurement. Finish scan and stream staging, remove no-longer-needed private SQL work, then publish immutable stream/descriptor/measurement/provision in that order. Transfer known staged-inode cost to retained cost without double-counting blocks; same-device atomic publication must not duplicate payload blocks. Preserve `growth=floor(.7*baseline_free)` and `envelope=baseline_retained+growth`.

Stage and hash the final provision receipt, determine and charge its exact terminal bytes, finish every substantial cleanup/content check, and gate actual free/RSS after stream/descriptor/measurement publication. The terminal sequence is no-clobber publication of fully checked/fsynced receipt bytes, then receipt-parent directory fsync under the repository’s supported/unsupported semantics, then `release_publication_hold()`. The release method verifies the exact owned regular inode and unlinks it only after receipt durability succeeds. **Successful hold unlink is live-adoption release; final receipt visibility alone is insufficient.** No post-release rehash, resource gate or required fsync remains. Durability of hold removal is deliberately not promised: a crash restoring a hold conservatively blocks admission. No unsupported or failed fsync is mislabeled successful.

Failure before final link leaves no final receipt. Failure after link but before receipt durability/release may leave a complete visible receipt and its hold: raise an explicit publication/durability error naming both paths, grant no live authority, retain immutable artifacts and perform no rollback or automatic recovery. A failed hold unlink also leaves admission blocked. Known staged/final hardlinks count as one inode; cleanup never targets the immutable destination. After release only return and bounded owner cleanup remain; cleanup failure leaves an ordinary retained orphan without revoking the released receipt. Do not claim recursively exact self-inventory, zero terminal cost or own-final-write peak in the as-of measurement.

## Exact streamed report closure

Add `resource_inventories:tuple=()` to private `_ClosureView`, plus `_resource_inventories` maps in EvidenceClosure and _ReportReadScope keyed by `(descriptor_path,descriptor_sha256)`. Entries are small immutable descriptor refs and their read workspace allowance. Add `_ReportReadScope.resource_inventory(ref, *, memory_bytes=67108864) -> dict` and `EvidenceClosure.resource_inventory(ref) -> None`. Both use the exact resource_inventory_v2 reader; report registration cannot trust descriptor counts or hashes without streaming verification.

Keep descriptor refs in flat closure and retain the backing stream as a typed obligation, analogous to RF5 sample children; do not add per-alias references/bytes or broad protected storage roots. Complete backing hash/schema/count/dedup validation runs at cold closure result and each owned publication/audit barrier. Propagate obligations through nested unfinished/merged views. Mark proofs nonreusable unless their exact stream obligations are rechecked. Pin descriptor and backing file identities; protect both against output path/inode aliasing. The opaque observed payload paths are not report dependencies, and mutable observed payload content is not a historical hash failure.

A descriptor-only hook is insufficient when one provision root has a growing predecessor chain. Add a narrowly typed provision-chain root obligation keyed by absolute root path/hash and digest of its exact validated config. `_ReportReadScope.resource_provision(ref, *, config, memory_bytes=67108864) -> dict` and `EvidenceClosure.resource_provision(ref, *, config) -> None` retain only the explicit root provision and current descriptor in flat closure; predecessor provisions, measurements, descriptors and backing streams are verified typed children. Add `_ClosureView.resource_provisions:tuple=()` and root-only `_resource_provisions` maps in both scope and closure; standalone descriptor obligations remain separate.

Cold result and every owned barrier replay the entire chain through the strict cold reader with a bounded workspace, checking all child hashes/semantics. Store and compare a constant-state aggregate over deterministic child reference path/hash and the verified full immutable file identity, including device/inode and the existing size/mtime/ctime guards. No per-ancestor raw bytes, generic reference/identity set or growing child map is permitted. Stream child inodes for prewrite output protection, propagate root obligations through every nested/merged view, and preserve conservative nonreusability. Commit typed proof/owner state only after complete successful validation; failed tentative/prebinding recognition cannot poison subsequent ownership. A narrow internal child visitor/iterator may extend the private provision reader without changing public schemas. Ruling71 records this composition correction.

Introduce exact prebinding of descriptor obligations from already hash-verified typed provision/descriptor declarations before any generic flat-reference loop can load a backing stream. If a flat input explicitly lists a backing stream, recognize it only through that owner-bound mapping, stream-verify it and require final exact closure equality; no filename/extension-based trust or arbitrary stream exemption. `_raw`, `_evidence_value`, reference hashing and cold verify_file calls must not read the backing file in one allocation. Thread report_read through the private provision reader and the relevant protocol/resource-receipt readers. Old untyped flat closures keep their exact behavior. No public report input version changes are required: the new inventory descriptor defines the new typed child semantics, while root references stay plain and the old v1 inventory interpretation is unchanged.

FIELD input/config metadata must also be protected before it is decoded: a forged declared run-role may itself name a predecessor backing while a valid config is available elsewhere. Ruling77 permits reusing the existing hash-bound protection-only chain walk and bounded child lookup for rejection at this early read boundary. Keep only explicit root refs and each complete immutable-child identity fingerprint. Protection with `config=None` grants no closure/admission/cache authority; subsequent strict exact-config validation must match the same fingerprint before installing typed ownership. Failed enclosing owners preserve rollback and previously valid registrations. This adds no W/16 size ceiling to ordinary legacy FIELD metadata and no per-ancestor map or generic trust flag.

## Validation and release

Three serial deliverables: (1) standalone private inventory/workspace with stream roundtrip and RSS tests, (2) complete provision2 producer/readers plus live-owner rejection/integration, (3) typed closure and end-to-end owner/report RSS barriers. Each has focused RED/GREEN, self-review, meaningful commit and one scoped fresh review before the next task. RF7's normal integrated source gate/review remains the final actual-release prerequisite; do not duplicate its full branch review.

Fixtures must cover aliases/device crossings/races, huge alias groups/wide and deep directories, stream/descriptor semantic tamper even after rehashing, v1 early rejection, unchanged v1 cold results, predecessor cycles/adoption gaps, transient reservation errors, publication failure/orphans and nested report obligations/output aliases. Fresh subprocess RSS tests compare fixed root/budget runs with widely separated file counts; fixture creation occurs outside the measured child, native SQLite memory is included, and absolute allowance plus growth tolerance is asserted. More than20 synthetic bootstrap batches through actual owner boundaries must retain physical checks and RF5 scientific closure without actual science/discovery/registry use. Test matrix and commands are in the [implementation plan](../plans/2026-11-02-bounded-resource-inventory.md).

Self-review: all audit requirements map to the three tasks; mixed-chain parsing removed; private names/types and version transitions are explicit; transient durability is separated from evidence durability; no unresolved user preference or actual capability claim. The fresh builder confirmed feasibility after the exact preparation-hold correction. Its SQLite growth/page-limit and typed-closure implementation choices are pinned in the retained builder report; no material policy question remains.
