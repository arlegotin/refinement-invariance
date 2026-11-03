- **I1 — finalized planning closure recursively loses its seen set** — ADDRESSED. `src/rilo/trajectory_report_inputs.py:309-333` checks the current closure's exact path/hash before constructing another candidate; the raw → seal → raw revisit therefore terminates, while candidate adoption still uses `_adopt_view`. Genuine finalized selection and pilot traversals, repeats, owned reads, and late failed adoption are exercised at `tests/test_trajectory_planning.py:94-101`, `:246-256`, and `:258-288`.
- **I2 — selection2 accepts invalid retained pair metadata and tie counters** — ADDRESSED. `src/rilo/trajectory_oracle.py:481-516` checks exact nonnegative integer summary/pair counters, pair version and false claim, closed arm costs and progress, then derives evaluation and rejection totals from retained arm work before tie selection. Rehashed pair mutations are exercised at `tests/test_trajectory_planning.py:105-140`.
- **M1 — known staged format gate remains failed** — ADDRESSED. The trailing blank line is removed by `tests/test_trajectory_planning.py:397`; `rf6-logs/candidate3-index-proof.json:5-6` records staged format exit 0 and empty output for candidate3.

### New Breakage in the Fix Diff

- **Important — repeated rooted relative typed references now fail.** `src/rilo/trajectory_report_inputs.py:310-318`: `walk(value, root)` resolves the reference for its seen-path check and `_retain`, but passes the original `value` to `read_receipt`. For a valid relative nonfinalized planning reference such as `trajectory_pilot_check_v2`, the first walk uses `candidate.file(value, root)` and can succeed; the second walk reaches the new branch and `read_receipt(value)` calls `verify_file`, which requires an absolute path (`src/rilo/trajectory_evidence.py:23-27`). This breaks idempotent report closure for the supported rooted-relative reference form. Pass the resolved typed reference to semantic validation, retaining the caller's read context.

### Out-of-Scope Observations

- None.

### Checks

- Check: static review of the exact immutable staged-233b96c1 → candidate3 three-file correction package `review-rf6-fix1-233b96c1-to-candidate3.diff:1-299`; no tests, imports, Git commands, source edits, checkout/index/HEAD changes, or subagents.
- Check: the implementer report describes the three covering focused regressions and records `green-07` exit 0 on stable source digest `e7b70c7a2d2066a65e798d4308323d5b4d2dff7014883594e3d096772f5ddb32` (`task-8-results-first-6-report.md:302-308`); `rf6-logs/green-07.json:2-11` names the exact tests and `rf6-logs/green-07.log:1-8` shows 3 tests, 290.235s, and OK. These focused results do not cover rooted relative repeat traversal.
- Check: required replacement base `green-base-03` was running and affected `green-affected-02` pending in the supplied report (`task-8-results-first-6-report.md:308`); no completed final gate or committed identity is inferred.

### Verdict

**Fix round: Findings remain open** — I1, I2, and M1 are addressed; 1 new Important breakage remains in the correction diff.
