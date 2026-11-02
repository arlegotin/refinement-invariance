# Results-First Execution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove prospective elapsed-time termination/admission caps and complete the original paired learning-risk experiment with auditable inference.

**Architecture:** Add strict versioned execution/completion contracts while preserving every historical capped schema. Separate operational admission/finalization, finite search and precision-driven statistical completion; integrate each new producer with its reader/oracle before live release. This is an addendum to the existing paired-training Task8 ledger, which retains ownership of execution and final whole-branch review.

**Tech Stack:** Existing locked native Python/NumPy/SciPy/Matplotlib, CPU float64, unittest; no new dependencies.

**Spec:** [Results-first execution design](../specs/2026-11-02-results-first-execution-design.md), supplementing [paired training](../specs/2026-11-01-paired-training-design.md) and [parent Task8](2026-11-01-paired-training.md).

## Global Constraints

- Work on current `main`; meaningful local commits, no push/merge/worktree switch. Parent whole-branch review base remains `3323774`; no duplicate broad review.
- Preserve original field evidence, run1/run2, archived source82, frozen input8f/snapshotbf1 and their registry history byte-for-byte. Append fresh allocations/decisions; never rewrite old records.
- CPU float64, existing locked environment, one scientific compute worker, no new dependencies/accelerator.
- Preserve all32strata,2development suites,4fresh all18method frontier suites, primary twins, H128, native gradient accounting, milestones4/16/48, numerical tolerances and optimizer/row/curve mathematics.
- Preserve exact11-word PCG64 construction/maps, training-only tuning, evaluator isolation, full denominators, independent protected data and fixedN inference.
- Preserve confidence.95, h=.02, materiality.01, SD relative half-width.4 and MC target h/10. No protected outcome top-ups, favorable interval selection, protected retuning or repeat-until-positive replications.
- Use measured physical memory/storage safeguards and prospectively recorded safe provisioning. Preserve old4GiB/8GiB facts only in legacy policies; new policy does not invent a fixed resource envelope unrelated to real capacity.
- New trajectory configv2/protocolv3 and field config/protocol schema2 use strict `results_first_execution_v1`. No infinity/huge-deadline workaround, unknown-field loophole, legacy promotion, source trust bypass or old-failure relabeling.
- New live constructors/templates/CLI default to results-first. Old explicit schemas remain for historical reads and synthetic conformance; no new actual work under capped policies. Never mutate source-bound old actual configs to change defaults.
- Source/test review and freeze precede actual report/science. No tests draw actual suite data or use mutable actual registries/configs as fixtures. Do not rerun completed original field science.

## Review Focus

1. A slow last pair, calibration child, final seal or audit must remain complete under new policy; fake clocks beyond every old limit must change timing only (Tasks2–4).
2. A rehashed new-kind wrapper around capped old config/source/receipt must reject before discovery/RNG; old inputs retain exact outcomes and new roots cannot pool run2observations (Tasks1/7).
3. More than20bootstrap batches must reduce the retained MC standard error through `1/sqrt(B)`, with complete contiguous chunks, exact pooled percentiles and bounded memory even in audit (Task5).
4. Pilot expansion beyond28 and fixedNabove32 must follow SD-only immutable prefix evidence; source/config remain fixed, no range overlap or outcome-based protected top-up (Task6).
5. Removing time gates must not hide real memory/storage failure, unknown interrupted tails, missing primary rows or unfavorable linked replication results (Tasks2/3/6/7).

---

## Controller prerequisite and handoffs

- [x] Controller self-reviewed coverage, interfaces, Review Focus and task size, corrected dependency/signature/legacy-fixture issues, and obtained a fresh builder check with no material questions; adopt these documents with the prospective policy amendment before implementation.
- [ ] Have the fresh builder assess feasibility of the controller-chosen30%disk-headroom/.7free-growth default before source release. Bind the chosen rule in config/provision receipts; any evidence-driven change is a prospective controller decision, not an unresolved user preference or another user permission loop.
- [ ] Keep one source implementer at a time. Each task below has a focused deliverable/review; later tasks consume its named interfaces. Individual tasks may make narrow integration edits in shared modules but must not silently change earlier contracts.
- [ ] Keep the new live execution route closed until Task7 passes. Historical-reader repair is already complete and is a dependency, not a new repair project.

### Task 1: Pure policy and closed version foundations

**Files:** Create `src/rilo/execution_policy.py`, `tests/test_execution_policy.py`. Modify `src/rilo/trajectory_config.py`, `src/rilo/configuration.py`, `src/rilo/study.py`, `src/rilo/provenance.py`, strict shape-dispatch portions of `src/rilo/trajectory_protocol.py`/`src/rilo/analysis.py`. Add prospective templates under `configs/trajectories/results-first/` and `configs/results-first/`; leave identity-bound old actual configs untouched. Extend `tests/test_trajectory_config.py`, `tests/test_study.py`, `tests/test_freeze.py`; explicitly migrate direct legacy-constructor callers/shared fixture builders in `tests/test_trajectories.py`, `tests/test_trajectory_protocol.py`, `tests/test_trajectory_execution_recovery.py`, `tests/test_trajectory_steps.py`, `tests/test_trajectory_native.py`, `tests/test_study.py`, `tests/test_trajectory_config.py` where they assert legacy contracts.

**Interfaces:** Produce the design's `ExecutionPolicy`, `results_first_policy()`, `validate_execution_policy(value)`, `policy_for_config(config)`, `elapsed_gate(policy, *, elapsed_ns, legacy_limit_ns=None)`. Extend `default_config(root,stage,*,policy='results_first')` and `prospective_settings(*,policy='results_first')`. Validators dispatch exact trajectory2/3 and field2 shapes while historical versions keep literal templates. Use the design's explicit closed bootstrap/pilot/tuning/resources key table, including field1000versus trajectory2000batch work units and fieldtwo-consecutive-refinements completion policy; scientific algorithms are supplied later. V3 `results_first_authorization` is mandatory as a key and may be null only for fixture scope with claimfalse; production requires a strict reference and Task7's full verifier.

- [x] Write `ExecutionPolicyTests.test_new_policy_rejects_unknown_and_legacy_promotion`: assert exact discriminators/keys, no walltime keys/infinite values, fixed scientific settings and no fixture promotion; rehashed old payload under newkind rejects without discovery/RNG. Add historical literal-default roundtrips and `test_null_authorized_v3_fixture_is_constructible_but_not_production`: pure fixture validation succeeds, scope promotion/null production rejects and new producer entrypoints remain closed.
- [x] Run `.venv/bin/python -m unittest tests.test_execution_policy tests.test_trajectory_config tests.test_study tests.test_freeze tests.test_trajectories tests.test_trajectory_protocol tests.test_trajectory_execution_recovery tests.test_trajectory_steps tests.test_trajectory_native -v`; retain meaningful RED for missing/new contract or prohibited promotion.
- [x] Implement pure policy and version-aware constructors/validators with explicit legacy templates. New live producer dispatch stays closed until Task7, with no placeholder production authorization or trust bypass. Construct/validate nonclaimable v3fixtures through their explicit null-authority rule. Update the named shared legacy builders to request `policy='legacy_capped'` without weakening old assertions; new-policy tests use the new default.
- [x] Run the same focused command to GREEN; check new templates load as drafts without allocation/draws and the old config hash roundtrips unchanged.
- [x] Self-review/commit focused foundation (`feat: define versioned results-first execution policy`); obtain scoped review before Task2.

### Task 2: Original-field operational gates and real resource provision

**Files:** Create `src/rilo/resource_provision.py`, `tests/test_resource_provision.py`. Modify operational portions of `src/rilo/runner.py`, `src/rilo/profiling.py`, `src/rilo/environment.py`, `src/rilo/protected.py`, `src/rilo/robustness.py`, `src/rilo/study.py`, `src/rilo/tuning.py`, `src/rilo/analysis.py`; readers for the changed field admission objects stay alongside their producers. Extend `tests/test_runner.py`, `tests/test_tuning.py`, `tests/test_analysis.py`, `tests/test_confirmation.py`, `tests/test_robustness.py`.

**Interfaces:** Consume Task1 policy. Produce `prepare_resource_provision(config, *, discovery, storage_roots, planned_bytes, output, previous=None) -> dict` and `validate_resource_provision(ref, *, config, live=False) -> dict`; exact design provisioning semantics apply. Existing field public runner signatures remain; new field completed admission carries policy/provision binding and measured elapsed, with legacy exact runtime readback retained. `collect_profiles(config)` passes no timeout for results-first. New field selection doubles the existing q8lattice until two consecutive complete-refinement best-so-far improvements are strictly belowtau_tune; no new maxq/evaluation stop. Preserve finite per-start SLSQPmaxiter200, failures, tolerance and best-found/global-optimum limitation.

- [x] Write `ResourceProvisionTests.test_measured_capacity_and_reprovision_preserve_plan` and new field slow-clock tests: field admission/resource checks and completed tuning beyond14400s/1800s remain valid under new policy; actual RSS/storage shortage still prevents work. Provision change cannot change endpoints/N/source or delete history; omitted/double-counted inventory rejects. Hardware probe has no new-policy fixed timeout. Complete-bootstrap-past120s assertions belong to Task5 after its helper exists.
- [x] Write `test_field_refinements_beyond_q32_reach_tau_resolution`: a tiny deterministic objective/solver fixture has non-small improvements throughq32, then requiresq64andq128(or later) to obtain two successive improvements<tau_tune; assert all complete refinements and monotone best-so-far history are retained, with no maxq/evaluation termination. Genuine solver failures remain visible; legacy count-budget tests retain their old expectations.
- [x] Run `.venv/bin/python -m unittest tests.test_resource_provision tests.test_runner tests.test_tuning tests.test_analysis tests.test_confirmation tests.test_robustness -v`; confirm RED is elapsed gating/provision contract rather than unrelated environment failure.
- [x] Implement measured-capacity provisioning and policy dispatch across field profiling/rows/completed admission/pilot feasibility/frozen forecasting. Legacy capped paths/readers remain exact. Remove elapsed and maxq/evaluation conditions from new field refinement, complete on its two-small-improvement criterion, and retain finite per-start algorithms/numerical failures. Remove calibration elapsed gates. New endpoint precision helper arrives in Task5, so do not invent a temporary bootstrap implementation or open the new live route prematurely.
- [x] Run the focused command to GREEN, including archived completed-admission reuse unaffected by current reader time/RSS. Inspect call sites for leftover timeout or deducted-time branches reachable under new policy.
- [x] Self-review/commit (`feat: admit field work by measured physical resources`); obtain scoped review.

### Task 3: Trajectory ownership, calibration and finalization

**Files:** Modify the schema2 fixture-calibration validator in `src/rilo/trajectory_config.py` (Ruling57), and `src/rilo/trajectory_execution_scope.py`, `src/rilo/trajectory_profiles.py`, `src/rilo/trajectories.py`, `src/rilo/trajectory_evidence.py`, and admission/reservation branches of `src/rilo/trajectory_protocol.py`. Integrate new receipt kinds in `src/rilo/trajectory_report_inputs.py`/`src/rilo/trajectory_report_read.py`. Retain and run the existing `tests/test_trajectory_execution_recovery.py` and `tests/test_trajectories.py` assertions; extend `tests/test_trajectory_protocol.py` and add `tests/test_results_first_execution.py` for the coherent new-policy cases (Ruling58).

**Interfaces:** Consume Tasks1–2. `_StageExecution` public-private ownership methods retain signatures; new-policy `check_boundary(kind)` enforces source/identity and physical resource provision only. New stage/suite finalization and reservation variants bind policy/provision and observed segments. `read_stage_receipt`, completed-admission readers and closure dispatch accept both explicit versions; old schemas/arithmetic unchanged.

- [x] Write `ResultsFirstExecutionTests.test_long_work_and_terminal_publication_are_observations`: fake clocks exceed180/600/7200/14400s and1sfinalization reserve without suppressing complete work; no fictitious1s added/no time `.overrun`. Calibration child has no timeout/runtime slice. Verify total owners count child breakdowns once.
- [x] Add `test_memory_storage_and_unknown_tail_still_block`: genuine physical limits, unclosed journals, wrong source/store/protocol and missing finalization seals cannot become completed observations. Existing legacy cap/finalization tests retain their historical expectations.
- [x] Run `.venv/bin/python -m unittest tests.test_results_first_execution tests.test_trajectory_execution_recovery tests.test_trajectory_protocol tests.test_trajectories -v` for RED; implement owner/child/resource/finalization changes and reader/closure integration together. Record excluded terminal publication explicitly.
- [x] Run the same command to GREEN. Inspect all new-policy boundary routes including standalone producers, direct solvers, cached admissions and publication. No `remaining_ns`-based condition may survive on a new-policy route.
- [x] Self-review/commit (`feat: complete trajectory work without elapsed gates`); obtain scoped review before publication changes.

### Task 4: Uncapped historical report and oracle operations

**Files:** Modify pure operation-policy normalization in `src/rilo/execution_policy.py` and `src/rilo/trajectory_reporting.py`, `src/rilo/reporting.py`, report CLI dispatch in `src/rilo/__main__.py`, independent-oracle operation admission in `src/rilo/trajectory_protocol.py`; integrate operation references in `src/rilo/trajectory_report_inputs.py`/`src/rilo/trajectory_report_read.py`. Migrate the legacy recovery fixture report/audit calls in `tests/test_trajectory_execution_recovery.py` to explicit legacy compatibility, leaving its parser unchanged. Extend `tests/test_trajectory_reporting.py`, `tests/test_trajectory_report_read.py`, `tests/test_reporting.py`, `tests/test_cli.py`.

**Interfaces:** Extend `build_trajectory_report(artifact_roots,output,*,operation_policy=None)` and `audit_trajectory_report(report,*,operation_policy=None)` with results-first default, thread through generic report helpers. New operation kinds v2 bind policy/elapsed/publication boundary independently of historical science. Preserve old report-input/scalar science semantics and v1/v2recovery audit interpretation.

- [x] Write `test_new_operation_over_600_seconds_preserves_old_science`: SAME frozen synthetic old input builds/audits/regenerates to NEW directories past600s, old capped scientific outcomes/bytes remain. Old explicit operation fixture retains600s behavior. Independent scientific oracle does not fail solely due to elapsed time.
- [x] Run `.venv/bin/python -m unittest tests.test_trajectory_reporting tests.test_trajectory_report_read tests.test_reporting tests.test_cli -v` for RED.
- [x] Implement operation policy/receipts and strict dispatch, retaining no-science/no-RNG historical reads, exact closure barriers and output alias guards. Do not alter actual input8f or call the actual report in this source task.
- [x] Run the same focused command to GREEN, including tamper/rehashed omission/symlink/hardlink tests and scalar/figure regeneration fixture equality.
- [x] Self-review/commit (`feat: publish historical reports with measured elapsed costs`); obtain scoped review.


Rulings59/60: persist the oracle operation separately and bind it through explicit report-input-v2 `operation_references`; retain old input/qualification/recovery contracts. The exact interface handoff is recorded in the spec and controller decisions. New protected/all-linked operation qualification is RF6/RF7 integration, not an RF4 completion claim.

### Task 5: Precision completion with bounded bootstrap evidence

**Files:** Create `src/rilo/bootstrap_samples.py`, `tests/test_bootstrap_samples.py`; modify `src/rilo/analysis.py`, `src/rilo/trajectory_analysis.py`, `src/rilo/trajectory_oracle.py`, inference receipt/readback integration in `src/rilo/trajectory_evidence.py`/`src/rilo/trajectory_protocol.py`, and typed sample-reference closure in `src/rilo/trajectory_report_inputs.py`/`src/rilo/trajectory_report_read.py`. Extend `tests/test_analysis.py`, `tests/test_trajectory_analysis.py`, `tests/test_trajectory_protocol.py`.

**Interfaces:** Produce `BootstrapSamples(root,*,identity,memory_bytes)`, `.append_batch(values,*,repetition_start)`, `.iter_batches()`, `.percentiles(probabilities)`, `.seal()`, `read_bootstrap_samples(ref,*,memory_bytes)` and `bootstrap_interval_results_first(...)` exactly as in the design. Private batch-journal methods are `begin_batch(identity,repetition_start,*,count:int)`, `commit_batch(token,chunk_ref)`, `read_committed_batches(identity)`. Helper sequence is durablebegin with `count=batch_resamples`, generate exactly that count, publish immutablechunk, commit after verifying count/range. Legacy capped bootstrap remains unchanged; new trajectory/original-field callers pass required `batch_resamples` explicitly from config (2000/1000respectively), with min4.

- [ ] Write `BootstrapSamplesTests.test_more_than_twenty_batches_complete_on_mc_only`: a deterministic saved-batch fixture needs>20batches/>40000draws, continues exact repetition IDs, and satisfies both `s/sqrt(B)<h/10`; explicit endpoint sequences verify the sqrt divisor and sign reversal equivalence. Use tiny fixture batch sizes for mechanics, and assert trajectory2000/field1000/min4production contracts separately. Add `test_field_bootstrap_completes_after_120_seconds`: fake elapsed exceeds120s while the new helper continues and finishes on precision, with unchanged field batch size/RNG schedule.
- [ ] Add `test_chunked_pooled_percentiles_and_audit_are_bounded`: compare linear percentiles and endpoint MC to independent in-memory NumPy on a small literal fixture, force multiple external-merge passes, enforce buffer/RSS allowance, and audit without RNG. Missing/reordered/duplicate/tampered chunks, mismatched predeclaredcount, wrong dtype/source/identity and unclosed batch journals reject; no speculative orphan adoption.
- [ ] Run `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol -v` for RED. Implement bounded immutable chunks, merge/rank selection, precision continuation, journal and versioned inference readers/oracle together. Check full-batch uint32 capacity before RNG; retain actual physical resource stops.
- [ ] Run the same command to GREEN; demonstrate no full-sample concatenation/unbounded per-batch metadata in production or audit. Confirm population degeneracy and fixedN imprecision remain distinct from computational MC resolution.
- [ ] Self-review/commit (`feat: finish bootstrap precision with bounded retained batches`); obtain scoped review.

### Task 6: Finite selection, SD-only pilot and protected completion

**Files:** Create `src/rilo/trajectory_planning.py`, `tests/test_trajectory_planning.py`; modify `src/rilo/trajectory_tuning.py`, `src/rilo/trajectory_config.py`, `src/rilo/trajectory_analysis.py`, `src/rilo/trajectory_protocol.py`, `src/rilo/trajectory_oracle.py`, and typed extension/selection closure in `src/rilo/trajectory_evidence.py`/`src/rilo/trajectory_report_inputs.py`. Extend `tests/test_trajectory_protocol.py`, `tests/test_trajectory_analysis.py`, `tests/test_trajectory_config.py`.

**Interfaces:** Produce `next_pilot_prefix(used_suites,*,precision_satisfied,suite_range)`, `authorize_pilot_extension(config,prior_check,output)`, `admitted_pilot_ids(config,extensions)` from the design. Existing selection/phase/freeze/analyze/replicate public signatures remain. New selection semantics distinguish grammar completion/domain diagnostic; new pilot receipt/protocol binds all extension/check references and actual admitted prefix without base-config mutation.

- [ ] Write `test_complete_finite_grammar_and_edge_qualification`: deepest reachable fixed grammar evaluates<=15unique settings with every planned pair; last setting may exceed old180s; edge is qualified finite-domain completion, not global optimum; all-null primary and missing competitor remain failures. Preserve training-only isolation and ties.
- [ ] Write `TrajectoryPlanningTests.test_third_prefix_and_large_frozen_n_are_sd_only`:14→28→56 requires complete prior SD evidence; same spread with shifted/sign-reversed values yields identical expansion; N33 can freeze; old32cap remains legacy only. Immutable config hash, contiguous extension chain, explicit ranges and capacity rejection hold; no protected outcome top-up.
- [ ] Write `test_every_linked_replica_qualifies_parent`: negative/mixed/failed children cannot be omitted to obtain positivity; exact source/rates/N independent identity and full primary denominator remain required.
- [ ] Run `.venv/bin/python -m unittest tests.test_trajectory_planning tests.test_trajectory_config tests.test_trajectory_protocol tests.test_trajectory_analysis -v` for RED. Implement search completion/pilot extension/frozenN/reservations and their independent validators/oracles together, consuming Task5bootstrap and Task2provision. No hardwired28/32or time-feasible branch in new policy.
- [ ] Run the same command to GREEN; self-review/commit (`feat: complete finite selection and precision-based study planning`); obtain scoped review.

### Task 7: Fresh identity admission, integrated release and source freeze

**Files:** Create `src/rilo/trajectory_results_first.py`, `tests/test_results_first_authorization.py`; modify `src/rilo/trajectory_protocol.py`, `src/rilo/trajectory_execution_scope.py`, `src/rilo/trajectory_evidence.py`, `src/rilo/provenance.py`, `src/rilo/__main__.py`, supported-kind dispatch in `src/rilo/trajectory_report_inputs.py`/`src/rilo/trajectory_report_read.py`/`src/rilo/reporting.py`; finalize prospective templates and `docs/paired-training-execution.md`. Extend relevant CLI/protocol/recovery/report tests. Actual append-only amendment/allocation are controller/operator work after source review.

**Interfaces:** Produce `prepare_results_first_authorization(config,*,allocation,historical_inputs,amendment,prior_storage_roots)` and `validate_results_first_authorization(ref,*,config,live=False,report_read=None)` exactly as specified. New protocolv3 binds fresh authorization; oldv2 recovery parser remains unchanged. All public CLI run/freeze/analyze/confirm-replication/report commands dispatch explicitly; normal new construction cannot accidentally select legacy.

- [ ] Write `ResultsFirstAuthorizationTests.test_fresh_run_has_lineage_not_old_observations`: reject old rates/suites/source/policy as new evidence; preserve historical unknown costs without charging a fictional remainder; require fresh allocated identity/root and complete historical/storage references. Changed-source/policy same-run resume rejects; complete same-context cache reuse is allowed.
- [ ] Write `test_all_public_routes_are_version_exact_before_draws`: unknown/mixed kind/config/protocol, fixture promotion, capped new actual work, unsealed confirmation and bad source reject before discovery/RNG; successful new miniature pipeline reaches inference/report/oracle with real memory/storage guards.
- [ ] Run `.venv/bin/python -m unittest tests.test_results_first_authorization tests.test_results_first_execution tests.test_cli tests.test_trajectory_protocol tests.test_trajectory_execution_recovery tests.test_trajectory_reporting -v` for RED; implement admission/dispatch and docs/templates, then run it to GREEN.
- [ ] Audit every old elapsed seam listed in the architecture audit, including original field paths,1sfinalization, report/oracle600s and child timeouts. Demonstrate reachability is historical only or absent for new policy. Run `.venv/bin/python -m unittest discover -v` once with stable source; record exact command/count/exit/source hash, preservation hashes and config validity. Repeat only after changes or unresolved failures.
- [ ] Commit integration/source report (`feat: admit fresh results-first scientific execution`); obtain fresh scoped source review of the integrated policy graph. Controller resolves findings, freezes full source/dependencies/environment manifests and commits prospective amendment before actual work. No source edits after this freeze without a source-bound linked amendment/fresh computation as applicable.

### Task 8: Actual operator completes historical publication and fresh science

**Files:** New operation outputs, fresh `runs/trajectories/...` roots, new versioned configs/protocols/receipts, append-only registry/decision/provision records, new report inputs/outputs; parent Task8 ledger/controller decisions/status links. No changes to old raw evidence/source82/input8f/snapshotbf1. This task occupies the existing single actual-operator seat.

**Interfaces:** Use the reviewed public APIs/CLI from Tasks1–7. Constructor/authorization/allocation/provision inputs bind full actual paths/hashes; no hardcoded guessed new run_id. Existing parent Task8 owns final review and milestone publication.

- [ ] Reverify source freeze and preservation manifest; append the new report-operation authorization. Build/audit/regenerate the SAME historical input8f in NEW output directories with results-first operation policy. Compare regenerated scientific scalar/figure/findings bytes and inspect all four actual figure families; retain old failed report artifacts and unknown-tail disclosures. Do not recapture input or run science to repair historical publication.
- [ ] Allocate a fresh run/replication0 and disjoint roots; record fresh resource provision, source/deps/environment/allocation and historical lineage authorization. Run dedicated calibration/eta controls and full fair training-only selection on2fresh development suites. Complete all profiles/pairs; retain finite-domain diagnostics.
- [ ] Materialize selected configs and complete both chosen-method development suites across all32strata/all18methods. Execute4fresh all18method frontier suites, descriptive only; no old run2suite pooling or new frontier tuning.
- [ ] Run initial14primary-pair pilot and deterministic SD-only extensions until the criterion resolves or a genuine scientific/capacity obstruction is documented. Provision real safe resources for frozenN and possible sameNreplication without changing N/endpoints. Freeze exactN/source/settings and commit protocol/decision before protected draws.
- [ ] Execute exactlyNprotected suites, retained primary/final-risk/DID intervals and independent risk/product/sample oracle. Finish all planned rows; never drop failures or extendN based on results. A completed negative/imprecise result advances to publication.
- [ ] If claiming positive primary evidence, execute one independently seeded sameNreplication with unchanged settings and independent oracle/intervals. Retain every linked outcome; no repeat-until-agreement. Mixed/failure results qualify the report honestly.
- [ ] Freeze a NEW results-first report input, build/audit/regenerate/compare/inspect outputs, and publish the learning-risk result plus final-risk/cost/DID/finite-domain limitations. Record honest measured elapsed and genuine resource/numerical issues. Continue through publication even if the result is negative.
- [ ] Perform appropriate final config/source/byte/registry checks and the existing parent Task8 review plus one parent whole-branch review from3323774. Update parent checklist/decisions and current status links; commit the actual study/publication milestone. Do not mark Task8 complete at a source-only repair, historical-only report or invented elapsed stop.

## Execution records and completion condition

Each source task records focused test commands, actual exits/counts, changed files, schema/reader coverage and scoped review disposition in the existing SDD workspace. Controller promotes durable evidence as needed. New work consumes the same parent ledger; historical recovery entries remain records of what happened, not prospective caps.

The addendum is complete when new-policy execution is implemented and reviewed, historical publication is completed without changing its evidence, and the admissible fresh paired experiment reaches completed inference/reporting with the required replication qualification. Genuine mathematical or physical impossibility is surfaced with its exact evidence and resolution needs; it is not silently relabeled a successful experiment or replaced by another arbitrary limit.
