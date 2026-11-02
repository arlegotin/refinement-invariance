# Spec Compliance

- ❌ Issues found. RF3 substantially implements the operational results-first route, but its new stage finalizer exceeds the declared bounded terminal publication boundary, and its independent stage reader does not enforce the producer's receipt-root/owner-root identity. These violate the physical-safeguard and strict store/provision-binding requirements. Details I1 and I2 below.
- Scope reviewed: BASE `7ca3e6b06c8466669316852248e2da13ba4d748d` → HEAD `f859547fb79eeaa52a50bec1b2e2649cd54afc9a`; the supplied complete 1,988-line diff was read once in consecutive chunks. Nine source files and two test files. Rulings 56 and 57 were treated as binding interface decisions, not defects.
- Counts: **0 Critical, 2 Important, 2 Minor** new findings. Existing H1 and RF1 registry-path Minor remain controller-owned carryovers; neither is reclassified here.
- ⚠️ Cannot verify from this diff: RF5 statistical completion, RF6 real pilot/reservation acceptance, RF7 actual authorization/release and cross-stage protected/replication integration. Their guards remain closed; this review does not approve that future graph. In particular, `src/rilo/trajectory_protocol.py:67` rejects results-first pilot verification, and the reservation-v2 code cannot yet produce an accepted result.
- ⚠️ Cannot independently establish actual hardware adequacy, full scientific results, or historical artifact preservation from source changes. The controller supplied its completed preservation checks and exact 83-file source-manifest equality (`ed32f0327a0a3795d1dfd71a766e6c121db78d7f80935bc2eb1eaf26361a4ada`); those checks were not repeated. No actual science, report, audit, allocation, or actual-project discovery was performed.

# Strengths

- `src/rilo/trajectory_execution_scope.py:25` separates results-first operational ownership from the unfinished statistical helper and legacy runtime allowance. `src/rilo/trajectory_profiles.py:202` removes both the parent timeout and child runtime slice while retaining child memory checks. The long fixture-suite and 38-child calibration regressions exercise numerical work and distinguish parent totals from child breakdowns (`tests/test_results_first_execution.py:107`, `:153`).
- `src/rilo/resource_provision.py:276` implements the authorized metadata-only current inventory while initial/reprovision acquisition remains payload-hashing. Cheap gradient/control boundaries have an explicit regression against expensive source/capacity traversal (`tests/test_results_first_execution.py:274`).
- `src/rilo/trajectory_profiles.py:71` cold-recomputes new resource-receipt outcomes from retained observations and validated provisions. Exact allowance/version dispatch and suite journal event/denominator checks reject mixed-policy and malformed completed wrappers (`src/rilo/trajectories.py:633`, `:682`, `:708`).
- `src/rilo/trajectory_report_inputs.py:155` independently validates the exact canonical completed-admission/finalization file and retains companion suite evidence; new proof contexts are conservatively nonreusable. The copied-file regressions cover both direct and owned completed-suite closure (`tests/test_results_first_execution.py:139`).
- `src/rilo/trajectory_evidence.py:454` checks nested payload configuration, numerical version and fixture nonclaimability before new stage finalization. The fixture calibration seam preserves its low-ID namespace and explicitly rejects legacy fixture profiling/promotion.

# Issues

## Critical (Must Fix)

- None found in this task scope.

## Important (Should Fix)

### I1 — Unbounded parent-journal snapshot writes occur inside the 64 KiB terminal boundary

- **Location:** `src/rilo/trajectory_evidence.py:493`, `:496`, `:501`, `:513`.
- After the last `execution.check_boundary('finalization')`, `_finalize_stage_v2` copies every complete `execution-*.jsonl` history into new immutable snapshots, hashes those copies, appends the finalization journal end, and writes the final seal. Only the seal itself is checked against 65,536 bytes. The copied histories grow with repeated completed operations, so the excluded work and retained-byte increase are not bounded by the advertised terminal reserve.
- **Focused evidence:** A temporary provisioned fixture with 400 valid, closed prior journal pairs successfully finalized a stage with `terminal_reserve_bytes=65536`. Instrumenting only `_atomic_write` after the last resource boundary measured **93,004 bytes** of writes: an 89,200-byte prior journal snapshot, a 231-byte current journal snapshot, and a 3,573-byte seal. This excludes the additional journal-end append. The result remained `resource_passed=True`.
- **Why it matters:** An owner can pass its last physical check with the reserved 64 KiB available, then consume more than that before publishing a passing seal. The later outer boundary can detect a shortage only after that seal exists; the independent historical reader trusts the earlier resource observation. Snapshot construction is also arbitrarily large work excluded from the sealed elapsed observation, contrary to the requirement to perform substantial publication before the bounded terminal boundary.
- **Fix:** Publish/hash the substantial immutable snapshot material before the final physical/time observation, or use immutable bounded journal chunks plus a bounded final prefix marker. Account for all bytes that remain after the final check, not only the seal envelope. Add a regression with a long but fully closed parent journal and tight measured headroom.

### I2 — New stage readers accept a receipt relocated outside its owner/provisioned root

- **Location:** `src/rilo/trajectory_evidence.py:520`, `:529`, `:595`; producer comparison at `:473`.
- `_finalize_stage_v2` requires the publication root to equal `execution.root`. The independent reader derives `root` from the raw receipt's path, but validates the owner/config root only against each other. `_read_stage_v2` never requires that receipt-derived root to equal `owner['artifact_root']` / `config['artifact_root']`. Its snapshot and finalization-journal checks consequently use the relocated root while its protocol/resource checks still authorize the original root.
- **Focused evidence:** In a temporary fixture, create one valid results-first `trajectory_stage_v1`, copy its numerical payload into a sibling **unprovisioned** directory using a new content-addressed receipt, and copy/rebind its finalization journal, operation snapshots and seal there. Leave owner/config/protocol/provision identities unchanged. `read_stage_receipt(new_ref)` accepted it with **`resource_passed=True`**; `EvidenceClosure().walk(new_ref)` / `.result()` also accepted its nine references. This is a complete rehashed wrapper, not merely the copied-seal case already tested.
- **Why it matters:** A new-kind wrapper can borrow an original directory's owner and physical observation to certify bytes stored outside the bound inventory. It defeats the exact store/provision identity that both producer and reader must enforce and escapes the recent canonical-seal-path checks.
- **Fix:** In the common new-stage reader, require the resolved receipt-derived root, owner root, owner config artifact root, and any top-level artifact root to agree before accepting snapshots/resources. Add direct and owned-closure regressions for relocation of the full raw/seal/journal graph.

## Minor (Nice to Have)

### M1 — Completed-v2 cumulative elapsed metadata can contradict the completed observation

- **Location:** `src/rilo/trajectories.py:729` (`_validate_completed_v2`).
- The reader checks `measured_cumulative_elapsed_ns` only as a nonnegative integer. It does not relate it to the earlier completed-receipt elapsed observation or the resource-gate observations. A temporary fixture's final seal was rehashed after changing this value from **4,216,131,958 to 0**; `load_completed_admission` accepted it while the same seal retained **4,280,498,792** measured suite nanoseconds and a positive raw-receipt elapsed time.
- This is a descriptive accounting-integrity gap rather than an elapsed admission bypass: results-first eligibility no longer depends on time, and the consumed finalized suite duration still comes from the journal. Define and validate the ordering of the existing observation points, or remove the redundant unbound scalar from the new schema. Do not require equality with the later suite end, since the current producer samples cumulative time earlier.

### M2 — Two explicitly listed test-file extensions are absent

- **Location:** `.superpowers/sdd/2026-11-01-paired-training/task-8-results-first-3-brief.md:55`; replacement coverage begins at `tests/test_results_first_execution.py:36`.
- The brief explicitly lists extensions to `tests/test_trajectory_execution_recovery.py` and `tests/test_trajectories.py`; neither has a hunk in the supplied diff. The implementation consolidates new behavior tests in `test_results_first_execution.py` and extends only `test_trajectory_protocol.py`.
- This is a literal deliverable mismatch, not evidence that the existing suites failed or that equivalent coverage must be duplicated. Record the controller's acceptance of this test-location consolidation in the task contract/report, or supply the specifically intended missing regressions if those files were meant to cover distinct cases.

# Verification and focused context checks

- Read the full brief, binding constraints, implementer report, reviewer template and supplied diff. No `git diff` regeneration, broad repository crawl, duplicate review, or subagent dispatch.
- The controller independently inspected the reported passing evidence: component 12, required combined 123, affected 90, candidate closure 46 and final closure 46. The report correctly labels the 123/90 runs as preceding the named final closure deltas; final 46 covers the committed last delta. No evidenced suite was rerun, and no warning/noise finding was supplied by the controller's pristine-output check.
- Two focused Python commands used the same locked `.venv/bin/python`, bytecode disabled and all five BLAS/OpenMP thread limits set to 1. Both exited 0, produced only the diagnostic lines cited above and used self-contained temporary provisioned fixtures. The first checked cumulative timing tampering and long-journal terminal bytes (5.328 s); the second checked full graph relocation (0.821 s). They did not patch trust/release/source validation or modify project evidence, source, tests, registry or IDs. Physical measurements remained the existing fixture's explicitly synthetic observations.
- Cut-off context reads: the `_read_stage_receipt` preamble was needed to determine whether common owner checks already enforced root equality; the remaining owner/context-manager/journal-parser methods were needed to establish whether a later resource check preceded or followed seal publication. Those checks explain I1/I2.
- Named unchanged-code risk checks: (a) common provision acquisition/validation might permit an artifact directory outside inventoried roots — rejected by the existing explicit artifact-root ancestry checks in `resource_provision.py`; no finding; (b) generic receipt loading might already enforce owner-root identity — `_read_receipt` checks the evidence directory/envelope but does not enforce that equality, confirming I2; (c) inspected only the existing synthetic discovery/forecast helpers to ensure focused fixtures used their declared small forecasts and no actual hardware/science context.

# Assessment

**Task quality: Needs fixes.**

The operational/legacy separation and meaningful fixture regressions are strong, but the finalization producer's bounded-byte guarantee and the independent reader's owner-root guarantee do not yet hold. Fix I1/I2 and verify their focused regressions before accepting RF3; the deferred scientific and actual-release graph remains outside this approval.
