# Task 8 report-reader repair: blocked implementation handoff

Status: BLOCKED. No production source was changed and no source or report commits were created. The required complete proof/dependency/guard capture crosses the protocol, recovery, admission, FIELD, receipt, terminal/curve/task and array readers. I cannot establish that every implicit byte read and guard is captured and correctly merged with the required typed contexts with confidence in this implementation seat. A partial cache would violate the adopted design. The controller should assign the complete scoped implementation to an implementer able to carry that cross-file proof through; the fixture below is available as a starting point.

## RED evidence

Added `tests/test_trajectory_report_read.py`, containing a small, real frozen unfinished-stage fixture. It counts calls to the real `rilo.trajectory_unfinished._validate` after fixture setup during one public assembly; no run2 files are used. A first run exposed an incorrect fixture assertion (`KeyError: 'observation_eligible'`), which was corrected before the actual RED run.

Command:

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -m unittest tests.test_trajectory_report_read.ReportReadScopeTests.test_unfinished_validation_once_per_assembly -v
```

Output (exit 1):

```text
test_unfinished_validation_once_per_assembly (tests.test_trajectory_report_read.ReportReadScopeTests.test_unfinished_validation_once_per_assembly) ... FAIL

======================================================================
FAIL: test_unfinished_validation_once_per_assembly (tests.test_trajectory_report_read.ReportReadScopeTests.test_unfinished_validation_once_per_assembly)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "/Users/artemlegotin/Documents/git_alter/refinement-invariance/tests/test_trajectory_report_read.py", line 44, in test_unfinished_validation_once_per_assembly
    self.assertEqual(len(calls), 1)
AssertionError: 4 != 1

----------------------------------------------------------------------
Ran 1 test in 0.113s

FAILED (failures=1)
```

This is the expected repeated semantic validation failure. It is a mechanism counter, not a timing measurement. The durable production timeout remains the actual performance evidence.

## Remaining work and preservation

All implementation, remaining adversarial tests, GREEN, stable covering/full gates, source manifest, preservation/config verification, and commits remain outstanding. The sole test file is intentionally failing and uncommitted. No actual report, audit, input capture, allocation, scientific operation, run IDs, configuration, or actual data was changed. Frozen science source82 is archival and is not asserted as the new live renderer source. H1 remains parked; no repair is claimed. No production speed or memory claim is made.
