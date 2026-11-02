### Finding verdicts

- **I1 — Apply admitted physical guards before live acquisition spills: ADDRESSED.** `src/rilo/resource_provision.py:298-324` validates the hash-bound measurement and admitted guard metadata before workspace allocation; `:429-435` gives public live and require-v2 acquisition the recorded memory allowance and device guards. `:584-613` identifies the latest adopted receipt without spill, validates its limits, and uses those limits for disk-backed enumeration and history. Literal cold reads retain their independent budget at `:432`. The four focused GREEN tests include reserve, memory, and envelope shortages across public live, require-v2, active adoption, and field memory routes; mutations and inventory reads remain absent on these early failures.
- **I2 — Preserve read-operation shortage classification through field cold admission: ADDRESSED.** `src/rilo/runner.py:525-528` passes `InventoryResourceError` through before the historical-integrity catch. `tests/test_runner.py:571-604` exercises a saved v2 admission under actual cold free/RSS shortages, verifies unchanged receipt bytes and recovery, and confirms malformed evidence still raises `IntegrityError`.

### New breakage in the fix diff

- **None.** Focused caller check: field `_storage_admits` and `_admit_terminal_field_receipt` still convert live `ValueError` shortages at `src/rilo/runner.py:107-110,1010-1013`. The trajectory constructor's live `_require_resource_provision_v2` calls at `src/rilo/trajectory_execution_scope.py:37,124` already ran the later `observe_resources` inside that helper before `check_boundary` at `:127`; moving the same physical shortage into the helper's initial workspace does not newly bypass the `TrajectoryResourceStop` catch at `:175-177`.

### Out-of-scope observations

- Existing trajectory constructor and resource-receipt live reads can surface `InventoryResourceError` directly before the separate `TrajectoryResourceStop` boundary at `src/rilo/trajectory_execution_scope.py:175-177` and `src/rilo/trajectory_profiles.py:52-59`. Those callers and their catch boundaries are unchanged by this fix; this is nonblocking for this scoped round.

### Checks

- Read the packaged fix diff once, in bounded chunks, and checked only its two findings and caller-boundary risk. No tests rerun. The fix report names and records four focused GREEN tests and 154 covering GREEN tests; controller checks `bounded-inventory-task-2-fix1-controller-test-log-check.json` and `bounded-inventory-task-2-fix1-controller-source-history-check.json` report pristine logs, stable 89-file source/test hashes, and digest `241991f12d0b7ab21ad6bdc83976e99294d8d00d85f42259c8d3a20f2fc4cdbd`.

### Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.** Open findings: none. New breakage: Critical 0, Important 0, Minor 0.
