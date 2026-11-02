# RF1 — pure results-first policy and closed version foundations

Base: `373a44e2b5d56911d518098e85307b29f0d7812d`, current `main`. Scope: the adopted Task8 RF1 brief and `docs/superpowers/specs/2026-11-02-results-first-execution-design.md`. No subagents/reviewers, actual allocation, actual scientific draw/producer/report/audit, actual registry change, historical store/document change, dependency change or mathematical-kernel/seed-map edit was performed. Test fixtures remain temporary and self-contained. Existing synthetic conformance exercises its original discovery and temporary ID allocation as before; the new policy/protocol adversarial tests mock discovery and prohibit RNG at the closed boundary.

## Implemented

- A filesystem/discovery/RNG-free `execution_policy.py`: frozen `ExecutionPolicy`, exact fresh serialized policy, strict discriminator/type parsing, explicit legacy identification, nonnegative integer elapsed observations and legacy exact-limit comparison. Results-first observations beyond old limits pass the pure helper without substituting a deadline.
- Trajectory config2 defaults and exact closed tuning/bootstrap/pilot/resources deltas. Bootstrap remains trajectory2000, four initial batches,64MiB,h/10; fixedN validates against the1000000-suite confirmation namespace. Pilot base lists14 IDs and declares its half-open range. Fixture identity/H8/milestones[1,3,5]/fixedN2/pilot2 survive; fixture range and smaller positive work units are explicit, with no production promotion.
- Original field config2/resources/selection shapes, original-field1000 bootstrap work units and two-consecutive-refinements policy. New field drafts can own null IDs; confirmation can retain null selected methods/suites only under explicit draft loading. `prospective_settings()` defaults to schema2. Explicit legacy settings and legacy frontier construction preserve their old contracts.
- Trajectory protocol3 has the mandatory `results_first_authorization` key and accepts the explicit null-authorized, claim-false fixture shape. Version/config pairing, self-hash and immutable provenance evidence remain checked. Operational refs, production construction, authority verification and live v3 validation remain explicitly closed; capped config/protocol/recovery payloads cannot be promoted by rehashing/discriminator changes.
- Field protocol2 dispatch requires the new top policy/config and exact bootstrap shape, then rejects before legacy artifact readers. Version-bound original-field pilot/protocol bootstrap readers reject cross-version budget mixing. A new field pilot validates its new nested shapes and rejects before the legacy selection reader.
- Provenance includes the unchanged trajectory row/generator path set for config2 and validates new configs before discovery. Unknown explicit CLI/config/protocol kinds reject instead of falling through to field parsing.
- Five new trajectory draft templates (development,pilot,confirmatory,frontier,calibration), original-field development/confirmation drafts, prospective field settings and a short template README. No source-bound old config was edited. No field pilot template is fabricated before its later selection/provision interfaces exist.
- Shared capped fixtures/direct callers explicitly request `policy='legacy_capped'`; their assertions remain unchanged. New-policy tests continue using the new default.

## Exact staging boundary and guard seams

The controller explicitly confirmed that RF7 owns rejection of capped production at the final ordinary live/CLI boundary. RF1 preserves the existing legacy controller and temporary production-scope conformance behavior. This does not release or authorize actual capped work. No ambient override, test-only trust flag or schema loophole was added.

Additional source files beyond the original named config/protocol/policy units contain only these dispatch/early-rejection seams:

- `src/rilo/__main__.py:main`: explicit known-kind dispatch including v3/config2, reject unknown explicit kinds.
- `src/rilo/trajectory_analysis.py:bootstrap_budget`: reject unreleased new config before indexing legacy budget fields; all numeric kernels remain unchanged.
- `src/rilo/trajectories.py:admit_execution`: reject unreleased new config before discovery.
- `src/rilo/runner.py:_phase_admits`: reject unreleased new config before registry admission/discovery.
- `src/rilo/protected.py:run_confirmation`: reject unreleased new config before discovery.
- `src/rilo/robustness.py:run_robustness`: reject unreleased new config before registry/discovery.

Named-file guard seams are `study.run_frontier`, `analysis.bootstrap_interval`/`calibrate_pilot`/`_validate_protocol`, `configuration.validate_config`'s new pilot branch, and `trajectory_protocol.prepare_trajectory_protocol`/`_validate_protocol`. Trajectory stage ownership calls the guarded budget helper before creating its operation journal. Legacy bootstrap/calibration validation and numeric execution order are retained. All these guards must be replaced by the integrated owning implementations before RF7 release; passing `elapsed_gate` alone does not implement uncapped operations.

Limitations are intentional: no operational resource-provision parser/admission/finalization, no finite-search completion algorithm, no chunked bootstrap, no pilot extension/fixedN operational planning, no new report/audit receipts, no production results-first authority parser, no field2 pilot artifact reader, no field2 protected freeze/execution. Pure field2 development/confirmation config parsing and explicit draft loading work; field2 protocol/operational execution remains closed. New v3 fixtures can be constructed/validated without production authorization verification and cannot execute or carry operational evidence in RF1. Existing historical-reader R1 repair and known H1 limitation are untouched.

## TDD and verification

Every command below used the existing `.venv` and this exact prefix:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
```

Requested focused command (prefix above):

```sh
.venv/bin/python -m unittest tests.test_execution_policy tests.test_trajectory_config tests.test_study tests.test_freeze tests.test_trajectories tests.test_trajectory_protocol tests.test_trajectory_execution_recovery tests.test_trajectory_steps tests.test_trajectory_native -v
```

Stable RED: `/tmp/rf1-red-stable.log`, exit1, `Ran181 tests in196.196s; FAILED(failures=3,errors=2)`. All176 preexisting tests passed. New failures were config default1!=2, missing new bootstrap contract, field settings1!=2; new errors were missing `rilo.execution_policy` and the old pilot shape rejecting `suite_range`/`expansion_factor`. These are expected missing-foundation failures.

An earlier exploratory run `/tmp/rf1-red.log` was **discarded as acceptance evidence**:181 tests/199.051s,4failures/3errors. A brief overlapping source edit/restoration caused two additional live-source-hash failures (`test_direct_crash_before_work_publication_retains_physical_excess_in_suite`; `test_cli_seals_authorized_protocol_in_place_and_never_replaces_a_seal`). The complete command was repeated on stable original sources to produce the RED evidence above. All subsequent test runs kept source/test content fixed for their entire duration.

Targeted additional RED:

```sh
.venv/bin/python -m unittest tests.test_execution_policy.ExecutionPolicyTests.test_new_field_operations_reject_before_discovery_rng_or_registry -v
```

`/tmp/rf1-field-guard-red.log`, exit1,1test/0.384s,1failure: the old pilot helper returned instead of raising for a new budget with too few suites. A new-policy entry guard closes that path before RNG.

```sh
.venv/bin/python -m unittest tests.test_execution_policy.ExecutionPolicyTests.test_elapsed_is_observed_without_a_new_policy_termination tests.test_study.StudyTests.test_new_field_templates_load_only_as_unallocated_drafts -v
```

`/tmp/rf1-extra-red.log`, exit1,2tests/0.001s,1failure/1error: manually constructed boolean-valued policy accepted by Python integer equality; `load_config` lacked explicit draft support. Both are now handled explicitly.

```sh
.venv/bin/python -m unittest tests.test_execution_policy.ExecutionPolicyTests.test_field_pilot_versions_reject_budget_mixing_before_legacy_selection_reads tests.test_freeze.FreezeTests.test_legacy_protocol_rejects_a_results_first_bootstrap_budget -v
```

`/tmp/rf1-cross-version-red.log`, exit1,2tests/0.781s,2failures: generic new-budget recognition could enter a legacy pilot selection reader and let a rehashed old protocol carry a new budget. Config/protocol-version-bound nested parsing now rejects those mixtures before legacy reads.

Intermediate checks: `/tmp/rf1-fast.log`16tests/1.931s had3errors caused by the shared fixture constructor not yet migrated (fixed without weakening assertions); `/tmp/rf1-foundations.log`34tests/27.588s OK; `/tmp/rf1-fast-green.log`20tests/2.003s had1error because the new confirmation draft retains null suite/method placeholders; `/tmp/rf1-fast-green2.log`20tests/2.012s OK after draft-only handling. These intermediate checks precede the final evidence below.

Final focused GREEN: `/tmp/rf1-green-focused.log`, exit0, `Ran191 tests in196.906s; OK`. All191 test lines are `ok`; no error/failure/warning output was emitted.

Additional covering command (same environment prefix):

```sh
.venv/bin/python -m unittest tests.test_analysis tests.test_cli tests.test_confirmation tests.test_resume tests.test_robustness tests.test_runner tests.test_reporting tests.test_trajectory_analysis tests.test_trajectory_reporting tests.test_trajectory_report_read -v
```

Additional covering result: `/tmp/rf1-green-covering.log`, exit0, `Ran 148 tests in 154.890s; OK`. All148 test lines are `ok`, with no error/failure/warning output. Combined disjoint final evidence:339 tests passed. This is a disjoint extension of the focused gate, covering shared original-field config/provenance, CLI, legacy inference and historical report readers; it is not the reserved RF7 full release gate.

`git diff --check`: no whitespace errors at self-review. No full discovery or actual evidence closure/report/science was run. Integrated stable full verification belongs to RF7, per the brief/controller.

## Legacy compatibility evidence

Captured from BASE before implementation at root `/tmp/legacy-roundtrip`, then asserted as literal hashes by the new legacy-constructor test:

| Constructor | Exact canonical SHA256 |
| --- | --- |
| trajectorydevelopment | `d354c150098086328afaaf5560d073890a664838ad6520f8e52db82e4d9bd35d` |
| trajectorypilot | `62145aeefbe69491620980ce0d35404d1d88ac423f7862bfc0eb0d9db1040a36` |
| trajectoryconfirmatory | `5809245971bbbbefbbe5818e454bec08212632be856adb9733802009fadda880` |
| trajectoryfrontier | `d8f519107853b77a61b7c8f86904d6f314977447505aa7d5933bb941cb663943` |
| original-fieldprospective settings | `18a07490486cfb31bf7e89a4bd77778a517da2c2f3a438b9be0106976720214c` |

These tests use literals and temporary inputs, not actual source-bound run configs/registries. Existing original-field smoke configs are fixture inputs only. New provenance tests use a synthetic environment record. The original archived blueprint/live revised blueprint split is preserved; no old exact-live85 preservation script was rerun. No historical file/archive/config edit appears in the source diff. The five math modules (`trajectory_engine.py`, `trajectory_steps.py`, `trajectory_native.py`, `trajectory_state.py`, `trajectory_tasks.py`) and both seed-map manifests remain unchanged (`git diff --quiet --` those exact paths: exit0).

## Files and self-review

Changed source/tests/templates (`31` files):

- `configs/results-first/README.md`
- `configs/results-first/confirmatory.json`
- `configs/results-first/development.json`
- `configs/results-first/study.json`
- `configs/trajectories/results-first/calibration.json`
- `configs/trajectories/results-first/confirmatory.json`
- `configs/trajectories/results-first/development.json`
- `configs/trajectories/results-first/frontier.json`
- `configs/trajectories/results-first/pilot.json`
- `src/rilo/__main__.py`
- `src/rilo/analysis.py`
- `src/rilo/configuration.py`
- `src/rilo/execution_policy.py`
- `src/rilo/protected.py`
- `src/rilo/provenance.py`
- `src/rilo/robustness.py`
- `src/rilo/runner.py`
- `src/rilo/study.py`
- `src/rilo/trajectories.py`
- `src/rilo/trajectory_analysis.py`
- `src/rilo/trajectory_config.py`
- `src/rilo/trajectory_protocol.py`
- `tests/test_execution_policy.py`
- `tests/test_freeze.py`
- `tests/test_study.py`
- `tests/test_trajectories.py`
- `tests/test_trajectory_config.py`
- `tests/test_trajectory_execution_recovery.py`
- `tests/test_trajectory_native.py`
- `tests/test_trajectory_protocol.py`
- `tests/test_trajectory_steps.py`

Commit: `30b966f932112794f18518781fe54ff0fa29c3b5` — `feat: define versioned results-first execution policy`.31 files changed,3936 insertions(+),80 deletions(-). The disposable `.sdd` report/logs are not force-tracked.

Self-review: kept literal legacy constructors separate from new default transformation; verified closed-key/type behavior, cross-version budget binding, draft-only null identities, no production fixture promotion, no source trust bypass and no scientific algorithm changes. Existing large config/protocol/analysis files remain large; RF1 only extends their explicit dispatch. No unresolved consequential schema question remains within RF1. Controller owns fresh scoped review and RF2 onward.

## Retained final verification output

Full logs are retained beside this report in `results-first-1-logs/` (disposable `.sdd`, not force-tracked); original `/tmp` paths above remain valid at handoff. The final code/test/template bytes were stable throughout both GREEN commands and match the committed tree.

`rf1-red-stable.log`:

```text

----------------------------------------------------------------------
Ran 181 tests in 196.196s

FAILED (failures=3, errors=2)
```

`rf1-green-focused.log`:

```text

----------------------------------------------------------------------
Ran 191 tests in 196.906s

OK
```

`rf1-green-covering.log`:

```text

----------------------------------------------------------------------
Ran 148 tests in 154.890s

OK
```

Final self-review checks: `git diff --cached --check` passed before commit; `git diff --check` passed; exact protected source/seed/config/data/docs/runs/protocol paths had no tracked diff; only the31 intended source/test/new-draft files entered the commit. No source content changed after the final test gates. Final `git status --short` after commit emitted no entries (clean); `git log -1` confirmed the commit above.

## ROUND1/5 — three Important rejection-order findings

Fix base: `30b966f932112794f18518781fe54ff0fa29c3b5`. Read the exact open-findings brief and complete scoped review before implementing. The earlier 191-focused/148-covering evidence above belongs to the **pre-fix** commit and is not presented as final verification of this ROUND1 source state.

Verified all three reported orderings directly in the current source, then wrote three small behavioral regressions (12 subcases) before changing production code:

1. New field protocol2/config2, unknown field protocol9 and boolean version aliases exercise both direct `protected.confirm_replication` and ordinary CLI replication. Discovery, generator/inference RNG, registry admission and allocation are forbidden boundaries.
2. Rehashed field protocol1/config2, protocol2/config1, protocol1/new bootstrap budget and protocol2/legacy bootstrap budget exercise the full validator with legacy selection/stage/resource/artifact readers forbidden. Configuration hashes and outer freeze hashes are refreshed, so rejection is semantic version binding rather than stale hashes.
3. Rehashed trajectory recovery protocol2/config2 exercises historical and live validation, forbidding the recovery reader, live-storage validation and inventory as well as discovery/RNG.

The source fix is only closed dispatch/order:

- `analysis._validate_protocol_contract` owns exact top-level version dispatch, config-version pairing and version-bound closed bootstrap shapes. `_validate_protocol` calls it before self-hash/artifact/resource traversal. Existing late RNG/endpoint/scientific checks remain; the moved shape/budget checks retain their legacy constraints.
- `protected.confirm_replication` shares that static contract preflight and the new-route guard before `build_provenance`. Valid legacy execution still performs its original provenance and full frozen-run verification before registry admission/allocation; the static preflight does not traverse legacy artifacts or waive trust checks.
- `trajectory_protocol._validate_protocol` validates the config and protocol/config pairing before `_validate_recovery_binding`, so mixed config2 cannot enter capped recovery or live storage inventory.

No operational/statistical algorithm, default, template, kernel, seed map, old source-bound config or evidence store was changed. No production route is released. The Minor machine-specific draft registry path remains deferred to RF7/final triage, as instructed. No subagent/reviewer was dispatched. Root's untracked `docs/superpowers/evidence/2026-11-02-results-first-policy/rf1/` files are outside this fix and remain untouched.

Exact environment prefix for every test command in this appendix:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1
```

RED and focused GREEN used the identical command:

```sh
.venv/bin/python -m unittest tests.test_execution_policy.ExecutionPolicyTests.test_field_replication_dispatch_rejects_new_and_unknown_versions_before_discovery tests.test_freeze.FreezeTests.test_protocol_config_and_bootstrap_versions_reject_before_legacy_readers tests.test_trajectory_protocol.ResultsFirstDispatchOrderingTests -v
```

RED `/tmp/rf1-round1-red.log`: exit1, `Ran 3 tests in 1.604s`, `FAILED (failures=10)`. Six direct/CLI cases reached the discovery sentinel; protocol1/config2 and protocol1/new-budget reached the legacy selection sentinel; historical/live recovery cases reached the legacy recovery reader. The reverse field pairing and protocol2/legacy budget already rejected and remained covered.

Focused GREEN `/tmp/rf1-round1-green.log`: exit0, all3 tests passed in1.508s. Exact tail:

```text
----------------------------------------------------------------------
Ran 3 tests in 1.508s

OK
```

Required covering modules plus literal legacy trajectory constructor hashes:

```sh
.venv/bin/python -m unittest tests.test_execution_policy tests.test_freeze tests.test_confirmation tests.test_cli tests.test_trajectory_protocol tests.test_trajectory_execution_recovery tests.test_trajectory_config -v
```

Covering result: `/tmp/rf1-round1-cover.log`, exit0, all 137 tests passed in 190.032s (all 137 test lines end `... ok`). This is the final-current fix verification; it includes the three new regressions and existing legacy replication/recovery plus literal-default hashes. Source/test content remains fixed during the complete command. No full discovery/integrated suite or actual project operation was requested or performed; integrated full verification remains RF7.

Changed files for this fix: `src/rilo/analysis.py`, `src/rilo/protected.py`, `src/rilo/trajectory_protocol.py`, `tests/test_execution_policy.py`, `tests/test_freeze.py`, `tests/test_trajectory_protocol.py`. Self-review confirmed the shared preflight cannot authorize new execution, does not perform legacy artifact traversal, and retains full frozen-run/source checks for valid legacy replication. Commit: `6c91af9e3b87e1652a6baf5e2c05feae8c8356aa` — `fix: reject mixed protocol contracts before legacy readers` (6 files, 113 insertions, 18 deletions). Final code/test verification is the 137-test covering gate above; no source/test edit occurred during any ROUND1 test run or after the final gate.

ROUND1 full RED/GREEN/cover/hash logs are retained in `results-first-1-logs/` beside this disposable report (not force-tracked). Exact final covering tail:

```text

----------------------------------------------------------------------
Ran 137 tests in 190.032s

OK
```

Legacy hash verification also ran an isolated locked-interpreter stdin script after the covering gate (same environment prefix, exit0, observed tool wall0.629s). It called `default_config(Path('/tmp/legacy-roundtrip'), stage, policy='legacy_capped')`, validated each draft and asserted its digest against the literal table above; it separately asserted the old `prospective_settings(policy='legacy_capped')` digest. This is pure construction/validation, with no allocation, discovery or draws. Output:

```text
development d354c150098086328afaaf5560d073890a664838ad6520f8e52db82e4d9bd35d
pilot 62145aeefbe69491620980ce0d35404d1d88ac423f7862bfc0eb0d9db1040a36
confirmatory 5809245971bbbbefbbe5818e454bec08212632be856adb9733802009fadda880
frontier d8f519107853b77a61b7c8f86904d6f314977447505aa7d5933bb941cb663943
original-field-settings 18a07490486cfb31bf7e89a4bd77778a517da2c2f3a438b9be0106976720214c
```

Final scope checks: `git diff --check` exit0. `git diff --quiet -- configs data docs runs protocol src/rilo/trajectory_engine.py src/rilo/trajectory_steps.py src/rilo/trajectory_native.py src/rilo/trajectory_state.py src/rilo/trajectory_tasks.py` exit0. The only tracked changes are the six listed files; root's untracked evidence directory is not staged or edited. New execution remains closed pending later-task integration; valid legacy bootstrap/config/protocol constraints and default hashes are unchanged. The deferred Minor registry-path portability item is not claimed fixed.

ROUND1 post-commit status: `git diff --check` exit0; no tracked working-tree changes. The sole `git status --short` entry is root's pre-existing untracked `docs/superpowers/evidence/2026-11-02-results-first-policy/rf1/`. No `.sdd` file was staged or force-tracked.
