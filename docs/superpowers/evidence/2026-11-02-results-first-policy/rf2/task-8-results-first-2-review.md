### Spec Compliance

- ❌ Issues found: RF2 substantially implements measured provisioning and results-first field operational completion, but its new selection reader does not establish the required complete denominator, and nested filesystem inventory can omit physical storage from capacity accounting. Critical: 0; Important: 2; Minor: 0.
- Reviewed scope: true BASE `70e29b8c2430c3610d732e9c1eeab670bbdc4623` to HEAD `fbaf1876f637e379dc49b246ca2986eee141ff00`, the supplied one-commit, 14-file diff package, the same task brief, binding review constraints, complete implementer report, and adopted `docs/superpowers/specs/2026-11-02-results-first-execution-design.md`. The task-specific handoff narrows the plan's generic file list: leaving protected/pilot/bootstrap guards closed is required, so the absence of changes to `protected.py`, `tests/test_analysis.py`, and `tests/test_confirmation.py` is not a missing implementation finding.
- ⚠️ Cannot verify from this diff: actual hardware feasibility. `tests/test_resource_provision.py:29` deliberately supplies synthetic observations; actual capacity must be measured prospectively after reviewed source release, not inferred from these tests.
- ⚠️ Cannot verify from this diff: complete trajectory/report/statistical/protected/public-release integration. These remain RF3–RF7 responsibilities under the task handoff and adopted spec's release sequencing; the controller should retain the RF7 integrated release gate. No deferred implementation is treated as RF2 completion evidence.
- ⚠️ Cannot independently verify from source hunks: byte preservation of the original evidence, source82, input8f/snapshotbf1, original/live blueprint distinction, and registry history. The controller separately supplied successful preservation/hash checks; I did not repeat them or open actual stores. Existing H1 and RF1 registry-path Minor remain controller-owned carry-forward items; this diff does not change their underlying registry validator, and this review does not close or regrade them.

### Strengths

- `src/rilo/resource_provision.py:62` derives an allowance from measured physical/available memory with an explicit unavailable-observation fallback and no new 4GiB ceiling. `src/rilo/resource_provision.py:124` distinguishes provisional pre-pilot work from a complete protected forecast; `src/rilo/resource_provision.py:205` validates immutable predecessor/config/policy bindings instead of trusting an in-memory predecessor.
- `src/rilo/runner.py` supplies separate schema2 producer/readback functions for raw operation journals, completed admissions, and resource gates. The diff's `_read_field_operation_journal` validates the exact two segment names and their sum, and `_admit_terminal_field_receipt` preserves the 64KiB physical terminal reserve without a fictitious elapsed allowance. Completed-admission reuse retains the archived decision rather than substituting current RSS/time.
- `src/rilo/profiling.py:58` removes the child timeout only for results-first; `src/rilo/environment.py:83` similarly makes explicit-policy administrative probes uncapped. Legacy timeout branches remain present.
- `tests/test_tuning.py:260` requires complete refinements through q128, more than 10,000 evaluations, a 20,000-second clock, finite SLSQP maxiter200, and visible failed solves. The added development/frontier/stress wrapper tests exercise actual private operational assembly with temporary allocated/provisioned inputs and verify cold reuse without redraws.
- The report accurately distinguishes the 178-test pre-hardening gate from the final 60-test strict-type affected gate. The controller independently checked individual passing lines, pristine output, and final-source hashes for the reported 102/79/178/6/60 evidence; no evidenced suite was rerun here.

### Issues

#### Critical (Must Fix) — 0

- None found in this task scope.

#### Important (Should Fix) — 2

1. `src/rilo/tuning.py:307`, `src/rilo/tuning.py:318`, `src/rilo/tuning.py:324`: the strict results-first completion reader accepts an impossible search denominator. It requires only increasing evaluation counters, a claimed lattice cardinality, a matching count of solver-outcome dictionaries, and eight fixed-score entries. It never reconciles the counters with the mandatory lattice scores, validates the eight fixed comparator records, or establishes required start coverage. A metadata-only fixture with complete q8/q16/q32 history, one start per family, eight empty fixed-score dictionaries, and **11 total evaluations** passes `validate_results_first_selection`; the mandatory fixed/lattice scores alone require **8 + 2 × (45 + 153 + 561) = 1,526**. Since the new admission reader delegates its completion proof to this function, rehashed incomplete/corrupt selection evidence can be accepted as complete. Validate the fixed comparator identities/records, the minimum and retained evaluation accounting for every complete refinement, and required unique local-start coverage; add this metadata-only regression. If existing retained fields cannot prove a required part, extend the producer and reader together rather than treating a declared count as proof.

2. `src/rilo/resource_provision.py:80`, `src/rilo/resource_provision.py:184`, `src/rilo/resource_provision.py:242`: canonicalization drops every nested root, including a nested root on a different device, while filesystem observations are built and validated only from the surviving roots' devices. `_inventory` still traverses and records files on the nested device, but their occupied bytes are never included in any filesystem envelope or live shortage check. A temporary fixture with synthetic device metadata for `artifact_root/mounted`, explicitly supplied roots `[artifact_root, artifact_root/mounted]`, and a seven-byte retained file produces a cold-valid receipt with seven inventoried bytes, **zero accounted occupied bytes**, one filesystem, and `storage_satisfied=True`. Destination estimates on the omitted device can likewise escape the per-device loop. Preserve nested roots when they cross device boundaries and require every inventoried/forecast device to have exactly one measured filesystem record; reject unsupported crossings explicitly. Add a nested-device regression alongside the existing sibling-device test.

#### Minor (Nice to Have) — 0

- None added. Existing controller carry-forward issues are not duplicated as findings for this delta.

### Assessment

**Task quality:** Needs fixes.

**Reasoning:** The policy dispatch, legacy preservation, cold completed reuse, honest lower-bound timing, and adversarial slow-clock tests are substantial and appropriate. The two independently reproduced reader/capacity gaps defeat explicit completion and real-resource requirements, so RF2 should not be accepted until they are fixed.

**Checks performed:** Read the supplied full diff once in consecutive chunks. The tuning hunk cuts off the solver/completion body and the calibration hunk cuts off its validation body; I read only those relevant cut sections (`tuning.py:230–277`, `runner.py:158–205`). One focused unchanged-code check addressed the concrete risk that the generic provision API might reject trajectory configs: `configuration.py:56–61` explicitly dispatches trajectory v1/v2, so that concern was dismissed. No broad repository crawl or git diff regeneration occurred.

**Focused metadata reproductions:** One locked, single-thread interpreter command (`PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python -`, exit 0, wall 0.4s) invoked the selection validator on hand-authored metadata and prepared/read one temporary provision with synthetic discovery, free space, RSS, and nested-device `Path.stat` observations. Its exact output was:

```text
DENOMINATOR: accepted 11 evaluations for at least 1526 mandatory fixed/lattice scores, with eight empty fixed-score records
NESTED DEVICE: inventory bytes= 7 accounted occupied bytes= 0 filesystems= 1 storage satisfied= True
```

**Review isolation:** No scientific suite/RNG draw, hardware discovery, actual science/report/audit, allocation/registry operation, source/index/HEAD edit, or subagent dispatch. Only this requested review report was written. Broad whole-branch review remains later.
