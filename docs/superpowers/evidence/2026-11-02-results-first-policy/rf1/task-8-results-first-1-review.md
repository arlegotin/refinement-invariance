### Spec Compliance

- ❌ Issues found. RF1's pure values, new defaults, closed nested shapes, draft templates and explicit legacy fixtures are implemented, but three rejection-order gaps leave new or mixed-version inputs entering discovery or legacy readers before rejection. Counts: **0 Critical, 3 Important, 1 Minor**.
- Reviewed candidate `373a44e2b5d56911d518098e85307b29f0d7812d..30b966f932112794f18518781fe54ff0fa29c3b5` against the RF1 brief, repo-root adopted design and supplied review constraints. Operational/statistical algorithms, final ordinary legacy-production rejection and integrated release are RF2–RF7 obligations, not missing RF1 features.

### Strengths

- `src/rilo/execution_policy.py:17`, `:22`, `:31`, `:47`: the new module is pure; serialized policy keys and types are exact, policy values are frozen, elapsed observations reject boolean/noninteger aliases, and results-first accounting introduces no replacement deadline.
- `src/rilo/trajectory_config.py:146` and `src/rilo/study.py:40`: new defaults derive distinct versioned contracts while preserving explicit literal legacy constructors. Trajectory bootstrap2000 versus field1000, four initial batches, trajectory pilot prefix14 and confirmation namespace capacity are represented without new elapsed ceilings. The diff contains each source/test file named by the RF1 brief.
- `src/rilo/trajectory_protocol.py:125`, `:147`, `:180`: new production and operational-reference routes remain closed, the fixture authorization key is mandatory, and null authorization is restricted to nonclaimable fixture validation. No ambient override or source-trust flag was added.
- `tests/test_execution_policy.py:37`, `:76`, `:102`, `:160`, `:209`; `tests/test_trajectory_config.py:135`, `:147`; `tests/test_freeze.py:310`: tests cover strict policy fields, fixture promotion, new route closure, fixedN64, prospective templates and literal legacy hashes. Existing legacy assertions are retained with explicit constructor policies.
- The additional named source seams in `__main__`, `trajectories`, `trajectory_analysis`, `runner`, `protected` and `robustness` are dispatch/guard changes. The supplied diff changes no optimizer, row/curve kernel or seed-map implementation, old source-bound config, historical store or archive. Guard completeness still needs the fixes below.

### Issues

#### Critical (Must Fix)

- None.

#### Important (Should Fix)

1. **Field replication discovers the environment before rejecting results-first execution.** `src/rilo/protected.py:110` calls `build_provenance(parent_config)` before `validate_frozen_run`; the ordinary CLI reaches it at `src/rilo/__main__.py:73`. A valid field config2 therefore reaches environment discovery even though its protocol/producer is unreleased. The new guard in `run_confirmation` does not cover this separate entrypoint. This violates RF1's explicit pre-discovery closure, and unknown field protocol versions with a valid config also reach discovery before protocol dispatch. **Fix:** perform closed protocol/config version and supported-route validation before provenance discovery in `confirm_replication`, preserving legacy synthetic behavior. Add a direct and CLI regression test that patches discovery, RNG and registry allocation to fail if reached. The new-field operations test at `tests/test_execution_policy.py:160` currently omits replication.

2. **Field protocol1 accepts new nested contracts far enough to enter legacy artifact readers.** `src/rilo/analysis.py:339` now accepts config2 through `validate_config` without requiring config1 for protocol1. A self-consistently rehashed protocol1 containing config2 reaches legacy `selection_binding` at `:355`. Independently, protocol1 with config1 and a new bootstrap budget also reaches that reader: its budget-mixing check is delayed until `:412`, after selection/pilot artifact traversal and resource algorithms. Eventual rejection does not satisfy closed version dispatch before legacy readers. **Fix:** validate protocol/config pairing and version-bound bootstrap shape immediately after top-level shape/version dispatch, before self-hashed artifact traversal or legacy algorithms. Test both directions of pairing and a rehashed legacy wrapper with a new budget using reader sentinels. `tests/test_freeze.py:330` verifies eventual rejection only, so it does not establish this boundary.

3. **Recovery protocol2 reads legacy recovery evidence before rejecting config2.** `src/rilo/trajectory_protocol.py:175` invokes `_validate_recovery_binding` before validating the config and testing its version pairing at `:178`. A protocol2 carrying a valid results-first config2 therefore reaches `read_execution_recovery`; with live validation it can traverse retained recovery closure and storage checks before the mismatch is detected (`src/rilo/trajectory_recovery.py:267`). This reverses the required closed-dispatch order and leaves a mixed-version input entering the old recovery path. **Fix:** validate the config and reject incompatible protocol/config pairs before invoking recovery binding validation. Preserve valid legacy recovery behavior. Add a v2/config2 adversarial test with the recovery reader and live storage validation patched as forbidden boundaries.

#### Minor (Nice to Have)

1. **New development draft contains a machine-specific registry path.** `configs/results-first/development.json:426` points to `/Users/artemlegotin/Documents/git_alter/refinement-invariance/data/manifests/registry.json`, while the sibling new drafts use project-relative registry paths. This makes the prospective template location-dependent and can target another checkout when copied. **Fix:** use `data/manifests/registry.json` consistently, or materialize the path explicitly from the selected project root during preparation.

### Checks and Evidence

- Read the supplied full diff in sequential sections; one oversized result truncated the analysis/configuration dispatch section, so the missing portion was recovered in smaller sections. No git diff was rederived and no evidenced suite was repeated.
- Accepted the controller's independent byte checks and pristine final evidence: focused191 + covering148 = **339 passing tests**. The implementation report includes stable missing-feature RED evidence and exact commands/environment; the reported exploratory source-hash failures are explicitly excluded from acceptance evidence. No warning or failure is reported in either final GREEN log.
- Named risk **closed-route coverage after the shared API change**: inspected only relevant entrypoint call sites in runner, protected, study, trajectory protocol/scope/profiles/tuning/oracle. `_StageExecution` calls the guarded bootstrap helper before opening its operation journal (`src/rilo/trajectory_execution_scope.py:25`); field run_phase/run_suite use guarded `_phase_admits`; field replication is the uncovered path in Important1.
- Named risk **shared closed-schema walker semantics**: inspected `_closed` and its variable-path handling (`src/rilo/trajectory_config.py:193`) because field validators now reuse it. The new field resource/bootstrap paths do not inherit trajectory variable overrides.
- Named risk **mixed-version dispatch before old readers**: completed the analysis protocol validator and trajectory protocol validator where diff hunks cut off the functions; inspected only recovery binding/purpose functions to establish the pre-pairing reader effects. The field and recovery gaps are Important2/3.
- Ran two tiny standalone Python probes under the exact locked interpreter/thread environment, with only synthetic dictionaries and mocks; both exited0 after printing caught sentinels. Probe1 changed a checked-in smoke fixture dictionary into valid field2 confirmation input and patched discovery; it printed `new field replication: AssertionError DISCOVERY_REACHED`. Synthetic protocol1 dictionaries with valid field1/new-budget and field2 configurations, with `selection_binding` patched, printed `legacy protocol/new budget: AssertionError LEGACY_SELECTION_READER_REACHED` and `legacy protocol/new config: AssertionError LEGACY_SELECTION_READER_REACHED`. Probe2 used `results_first_fixture` and a protocol2 top-level shape, patched `read_execution_recovery`, and printed `AssertionError LEGACY_RECOVERY_READER_REACHED`. No suite generation, actual discovery, registry allocation, report/audit or scientific computation occurred.

### Cannot Verify from This Diff

- ⚠️ The preserved actual field/run1/run2/source82/input8f/snapshotbf1 bytes and complete archive history are outside this task diff. The controller reports independent source/test/hash preservation checks; this review confirms the supplied diff contains no historical edits, but did not inventory actual evidence stores.
- ⚠️ The final RF2–RF7 operational graph, authorization verifier, uncapped late publication/report/audit, bounded bootstrap, pilot extensions and live legacy-production rejection remain unreleased. `configs/results-first/README.md:8` and the implementation report disclose that boundary. RF7 must replace guards only with integrated readers/producers and run its reserved full gate before actual work.
- ⚠️ The unchanged historical R1 reader repair and known H1 limitation are not re-reviewed here. No reporting-reader implementation is changed by this delta; the controller's supplied covering evidence includes those readers.

### Assessment

**Task quality: Needs fixes.** The foundation is small in executable scope and preserves the intended separation from future scientific algorithms. Its strictness tests and compatibility evidence are useful, but fail-fast version dispatch is a central RF1 contract and the three confirmed boundary gaps must be closed before approving this task.
