# BI3 open findings — pending fix round1

Verbatim fresh static review findings below. Source candidate90digest99cc3f8e, trueBASE1e4d066; FIX_BASE is495d225e3df138b37c5cc65f1348ca9efa662a01, source99cc3f8e. Full discovery exited625/exit1; root verified both source/fullpatches identical to the reviewed staged snapshot and all90committed/current source blobs. Fix round1 now authorized by controller dispatch; downstream remains held.


### I1 — FIELD flat verification precedes provision-chain ownership

**Locations:** `src/rilo/reporting.py:62–65`, `src/rilo/reporting.py:112`, `src/rilo/reporting.py:138–141`; related recognizer `src/rilo/trajectory_report_inputs.py:142–171`.

`_retained_report_closure()` calls `_prebind_resources(manifest['references'])` and immediately verifies every flat reference. That prebinding recognizes standalone `resource_inventory_v2` descriptors and `trajectory_protocol_v3` declarations; it does not establish a FIELD `resource_provision_v2` chain from its matching FIELD configuration. FIELD configurations are collected only later, and the provision root is registered still later in the per-declaration semantic loop.

Consequently, take a FIELD report with a valid homogeneous two-provision history, distinct old/current backing streams, the current provision root and current descriptor in its flat closure, and the matching FIELD config in its declared input graph. Insert the predecessor's backing reference before its owner in the flat list. At the first verification loop the predecessor backing is absent from the standalone/current descriptor map and there is no registered chain root. `_resource_reference()` returns false. The cold route reaches `_verify_reference()` → `file_hash()` → `Path.read_bytes()`; the owned route reaches `report_read.bytes()` → `_raw()` → `stream.read()` without a size. Subsequent rejection cannot undo that allocation. Whether later semantic traversal rejects or notices the extra flattened reference does not satisfy the required pre-read interception.

**Impact:** a forged flat FIELD input can materialize an inventory stream proportional to alias count despite an exact resource owner being available in the input graph. This misses the task's backing-before-owner contract and the R71 extension to predecessor children. It is an unbounded read before validation failure, not merely missing test coverage.

**Narrow fix:** derive and validate the matching FIELD config/provision root in a tentative, bounded prebinding phase before the generic flat-reference verification loop. Replay exact chain validation for identified children and reject their extra flat appearance without generic byte reads. Preserve rollback on failed owner recognition and do not grant authority from a filename, a provision-shaped object, or a config-hash match alone.

**Post-gate regression to run:** build a valid FIELD-owned two-link provision2 history with different backing paths; include only its explicit root/current descriptor in the valid flat baseline; then insert the previous descriptor's `records` reference before the owner. Run both cold and owned FIELD closure under the existing whole-stream-read trap. Require an integrity/schema rejection with no unsized backing read and no installed authority from a failed enclosing owner. The new FIELD test at `tests/test_trajectory_report_read.py:122` checks a standalone descriptor/current backing, so it does not exercise this case.

### I2 — direct pinning bypasses the ancestor backing guard

**Locations:** `src/rilo/trajectory_report_read.py:110–120`, with the unchanged direct caller `src/rilo/trajectory_report_read.py:143–153`; contrast the new membership interception at `src/rilo/trajectory_report_read.py:282`.

The new `_raw()` guard checks only `records.path` values stored in `_resource_inventories`. Under the intended root-only chain representation, that map contains standalone descriptors and the current descriptor, not each predecessor descriptor. `bytes()` handles the omitted ancestors through `_resource_reference()`, but `pin()` calls `_raw()` directly. `read_input()` uses `pin()` as well.

After successfully registering a two-provision root whose old and current backing paths differ, `reader.pin(previous_backing_path)` therefore reaches the unsized `stream.read()` in `_raw()`. The backing is already a known typed child of a fully validated chain. It can also become an ordinary dependency through `_record()` if the read succeeds. A subsequent JSON-input parse error or barrier check occurs after the large allocation.

**Impact:** known predecessor backing streams retain a generic whole-file read route, contrary to the explicit `_raw`/reference-hashing interception requirement. The new direct raw-reentry test only invokes `bytes()` for a current/standalone descriptor, so it does not cover this route. The existing length-35 chain fixture copies one descriptor's backing reference into every chain link; it does not distinguish current from predecessor backing paths for this guard.

**Narrow fix:** make the common raw/pin boundary reject or route every known backing child, including ancestor children found by the bounded typed-chain metadata lookup, before opening it for an unsized read. Keep lookup state constant in chain length; do not populate a growing ancestor map. Preserve ordinary pin/hash/path behavior for unrelated inputs.

**Post-gate regression to run:** prepare/reprovision two genuine v2 receipts with distinct backing paths, register the latest via `reader.resource_provision(latest, config=config)`, and call `reader.pin(old_records['path'])` (also `read_input()` if desired) under `forbid_inventory_materialization()`. Require an `IntegrityError` before the trap sees `read(-1)` and assert the old backing was not added to `_dependencies`/`_paths`. This is a static control-flow finding; no reproduction was run during the full gate.

