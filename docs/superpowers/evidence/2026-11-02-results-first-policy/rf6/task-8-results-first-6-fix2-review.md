- **I3 — repeated rooted-relative typed planning references fail** — ADDRESSED. `src/rilo/trajectory_report_inputs.py:310-322` resolves the path once, passes that absolute typed reference to both `_retain` and semantic validation, and keeps the caller's `root` and owned read scope for finalization traversal. `src/rilo/trajectory_evidence.py:23-27` therefore receives an absolute path on the repeat. `tests/test_trajectory_planning.py:291-311` exercises cold and owned first/repeated relative walks, equivalent absolute walks, wrong kind/hash/root rejection, and retained-reference/resource-state preservation for genuine pilot-check and link-set evidence.

### New Breakage in the Fix Diff

- None. `src/rilo/trajectory_report_inputs.py:317-322` retains the same-hash guard and uses the existing owned receipt/finalization readers; the absolute reference supplies the required path while preserving declared kind and hash. The changed test calls at `tests/test_trajectory_planning.py:268,291-311,391` cover both supported nonfinalized receipt forms without changing their producers or validators.

### Out-of-Scope Observations

- None.

### Checks

- Check: static review of the supplied immutable candidate3-e7 → candidate4-d03 two-file delta `review-rf6-fix2-candidate3-to-candidate4.diff:1-158` and the named receipt, finalization, closure-adoption, and owned-reader helper paths; no tests, imports, Git commands, source/index/HEAD edits, or subagents.
- Check: the correction report `task-8-results-first-6-report.md:412-420` names focused `green-08` and its 3 covering tests; `rf6-logs/green-08.log:1-8` records all 3 passing in 54.007s, and `rf6-logs/green-08.json` records exit 0 and stable complete92 source/test maps at d03afefad53c0bcba661ca8448f36b8ca8eefd81673826cccbeba779b5842c12. The test assertions and changed source in the supplied delta match those claims.
- Check: `rf6-logs/red-09.log` records the four expected pre-fix rooted-relative repeat errors, cold and owned. The correction report records candidate3 `green-base-03` as 80/80 passing on the prior identity, while final candidate4 `green-affected-02` was running at review time; this static verdict does not establish its exit or a committed/current identity.

### Verdict

**Fix round: All findings addressed, no new Critical/Important breakage** — I3 addressed; 0 new issues in the scoped correction delta. Final affected-gate exit and committed/current identity remain controller acceptance checks.
