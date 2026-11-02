**I1 — Bind Student-t confidence and the actual saved denominator to scientific configuration** — ADDRESSED. The typed reader now requires exact endpoint and value keys, integer `planned_n` equal to configured fixed N, full-length saved vectors, and Student-t `n`/confidence equal to configured authority before loading samples (`src/rilo/trajectory_evidence.py:759–764`; `src/rilo/trajectory_oracle.py:265–295`). The standalone schema2 audit independently binds present intervals to planned N and .95, and recomputes at .95 (`src/rilo/trajectory_oracle.py:309,350`). The same preflight verifies full-length missing-endpoint vectors and agreement between saved missing values and endpoint missing status (`src/rilo/trajectory_oracle.py:279–295`).

### New Breakage in the Fix Diff

None (0 Critical, 0 Important, 0 Minor). The new missing-value classification matches the producer at `src/rilo/trajectory_analysis.py:100`, while the existing schema2 audit still validates complete endpoint and bootstrap semantics afterward (`src/rilo/trajectory_oracle.py:318–368`).

### Checks

- Reviewed the complete 279-line packaged fix diff once in two bounded chunks; no fresh git diff or broader branch review.
- Inspected the producer's fixed-N and missing-value behavior (`src/rilo/trajectory_analysis.py:84–103`) against the new preflight.
- Inspected the focused log: 4 tests, `OK`, 2.648s; and covering log: 60 tests, `OK`, 49.356s (`rf5-logs/fix1-focused-green.log`; `rf5-logs/fix1-covering-green.log`). The controller log check reports pristine logs, stable source/test files, and no repeated suites (`task-8-results-first-5-fix1-controller-test-log-check.json`). The controller source/history check reports all 87 committed source/test blobs matched and historical preservation passed within its stated scope (`task-8-results-first-5-fix1-controller-source-history-check.json`). No suite was rerun.

### Out-of-Scope Observations

The previously recorded common-inventory boundedness follow-up and RF6/RF7 protected and qualification integration remain release dependencies. They are outside this fix diff and do not alter this verdict.

### Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.** Open findings: none. This scoped verdict does not authorize actual science or release.
