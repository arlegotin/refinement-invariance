# Paired Refinement Training Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Execute the user-admitted original Task12 and determine whether right_raw improves finite-budget learning risk over factor GD under prescribed rewrites.

**Architecture:** Add focused trajectory data, step, native-optimizer, persistence, driver, protected-protocol and reporting modules. Reuse immutable circuits, exact11-word RNG, canonical publication and generic suite-level statistics while preserving the completed original study. Calibrate only after all scientific/report code is committed and reviewed; freeze before protected draws.

**Tech Stack:** Existing native Python3.12.9, CPUfloat64 NumPy2.3.5/SciPy1.17.0/Matplotlib3.10.7 and unittest; no new dependencies.

**Spec:** [Paired training design](../specs/2026-11-01-paired-training-design.md), supplementing original specification§11, original implementation Task12 and blueprint§§6.1/6.7. The user instructed proceed with that existing approach; scientific runtime choices are prospective controller decisions. A fresh builder check found nothing important left before implementation.

## Global Constraints

- Use the current branch; make meaningful commits at independently verified milestones.
- Use real, square, invertible factors; the main theorem has n >= 2, with n = 1 as a control.
- Use CPU float64 as the reference; local rules receive only their factor, local gradient, and fixed method configuration.
- Use unweighted positive directions F; apply the negative sign and positive mass exactly once in represented velocities.
- Preserve total mass 1 in experiments and use one immutable old-gradient snapshot for every simultaneous trial.
- Use NumPy, SciPy, and standard-library unittest for the required path; lock the discovered native environment before scientific execution.
- Use master seed 20261031 and namespaces development=1, pilot=2, confirmatory=3, robustness=4, timing_order=5, trajectories=6, bootstrap=7.
- Preserve the old270-stratum/810-case main population/maps and all71 historical report references. Add the separate32-stratum trajectory population from the supplement; never substitute it into main_v1.
- Never drop planned failures or report a zero-rule stall as an invariance success.
- Preserve source/configuration/dependency/environment provenance and exactly-once completed-suite accounting across recovery.
- Recovery reacquires the authoritative optimizer clock once; extra physical replay/rebuild work is separately charged. H128 is the logical reference-trajectory cap, not a claim that interrupted/replayed physical calls cannot exceed it. Unknown interrupted costs stay explicitly lower-bound/incomplete and cannot alone certify resource admission.
- Keep broader optimizer, generalization, low-rank and stateful-invariance claims outside this bounded task. Learners never receive evaluator-only T, covariance, noise/risk/target-signal information.
- All runtime values, methods, clocks, tuning/precision/resource allowances are fixed in the supplement. Source/tests must be stable before actual calibration; protected source changes require append-only amendment and a fresh linked run as applicable.

## Review Focus

1. A near-identity target makes initial-error normalization unstable: Task1 tests target-signal normalization, Task6 uses it exclusively for risk AUC.
2. A native solver's trial gradients or early stop can manufacture progress at a matched budget: Task3/5 test last-accepted-state clocks, exact counters and hardH128 behavior.
3. A dense singular iterate is valid while a factor trial is inadmissible: Task2/3 test distinct domains and retained numerical/stall outcomes.
4. Curve publication before checkpoint, replay timing differences and checkpoint GC can lose/duplicate observations: Task4/5 inject each crash window and preserve immutable chains.
5. New registry/source/report behavior can invalidate old evidence or select a favorable replication: Task6/7 test strict kind/phase/source gates, full eligible-replica qualification and historical byte preservation.

## Shared interfaces and schema decisions

Array is finitefloat64 ndarray; JsonObject is finite JSON. New files remain focused. Public original Task12 names are exposed through lazy wrappers/re-exports in generators.py/integrators.py/runner.py, avoiding circular imports. No broad legacy runner refactor.

Task1 owns RegressionTask(X,Y,T,covariance,noise_std), BatchView(X,Y), and RegressionCase(task,descriptor), frozen/copied/read-only. Public generate_regression_task(config,seed_spec) returns RegressionTask; generate_regression_case returns the same task plus full seed/stratum/RNG metadata without a second draw. Case IDs are tr-s000-d0 throughtr-s031-d0; identities include complete seed/run/stage/suite, never case_id alone.

Runtime config kind is trajectory_config_v1, phase trajectories, row_schema trajectory_v1; stage development/pilot/confirmatory/frontier, with replication metadata separate. Common keys retain run_id,replication_id,suite_ids,method_configs,population,numerics,timing,resources,registry_path,artifact_root,execution_scope. Additional exact fields:seed_maps,stratum_ids,aliases,initial,batch_policy,rewrites,horizon,tuning,statistics,selection_binding,protocol_path,replication. Nested schemas are strict and defined by Task1 from the supplement; default_config(root,stage) produces full prospective templates with unallocated IDs/rates. Runtime validation rejects incomplete fields before drawing. Fixture scope permits an explicit small subset; production requires all32 strata and stage-specific method sets. Protected fixture scope is never production eligible. Self-contained fixtures may use horizon8, milestones[1,3,5], a stratum subset, pilot initial2 and fixedN2/small bootstrap budgets; production strictly retains the supplement values. Tests must not depend on mutable actual configs/registry/raw runs.

Method IDs: gd_raw,left_raw,right_raw,symmetric_raw and their four _normalized variants; dense_flow,one_metric_factor,anchor,collapse,trace_exponential,dense_gd,dense_adam,dense_lbfgs,least_squares_qr,least_squares_svd. selected_blend is an alias of right_raw. Full development/frontier sets have18 rows/task; pilot/protected have right_raw and gd_raw only. Direct references have a discriminated one-shot row; iterative rows contain both twins. Retain original7-part key with phase trajectories and mass_id0. Never insert dummy field Measurement/r metrics.

StepResult(circuit:Circuit,state:JsonObject,diagnostics:JsonObject) and propose(circuit,snap,directions,eta,state) implement pure factor proposals; state contains schema_version,accepted_updates and numerics. DenseStepResult(W:Array,state:JsonObject,diagnostics:JsonObject) is for dense GD. TrainingPoint(W,loss,G,batch_hash) allows the driver to reuse the next ordinary gradient at a rewrite. field_step(circuit,batch,method,eta0,state,numerics,*,point=None)->StepResult owns Armijo transactions; dense_gd_step has the analogous dense interface. Expected scientific termination returns unchanged accepted parameters/state plus explicit diagnostics; invalid invocation/config raises. Public propose may raise a named numerical trial rejection, caught by field_step.

NativeState and NativeStepResult are separate typed records with owned arrays, not JSON pretending to contain ndarrays. native_step(W,batch,method,state,numerics,*,remaining_gradients)->NativeStepResult preserves native Adam/Wolfe semantics. least_squares(batch,driver)->LeastSquaresResult(W,metadata). Native adapters receive only BatchView and method state/config.

SuiteStore(root,provenance,*,row_schema='field_v1') gains explicit trajectory_v1 validation dispatch; field default envelopes remain byte-compatible. The mode is bound by config/provenance and explicit trajectory manifest/suite tags; a wrong mode rejects. trajectory_artifacts owns pack/restore typed live state, terminal-row validation and immutable content-addressed curve chunks, reusing publication primitives. Checkpoint RNG integers remain JSON; scientific arrays are packed float64. Curve chunks are outside checkpoint GC and include accepted product matrices so risk can be independently reconstructed. Only referenced hash chains are authoritative; timing-different orphan replay is allowed as a different unreferenced content hash.

## Task 1: Regression population, access boundary and strict settings

**Files:** Create src/rilo/trajectory_tasks.py,trajectory_config.py; data/manifests/trajectory_population.json,trajectory_seed_maps.json; tests/test_trajectory_tasks.py,test_trajectory_config.py. Modify generators.py lazy exports and provenance.py conditional trajectory generator manifest. Preserve existing maps/files.

**Interfaces:** Produce the task/view/case types above; trajectory_population_manifest(),trajectory_seed_manifest(); generate_regression_task(config:JsonObject,seed_spec:JsonObject)->RegressionTask; generate_regression_case(...)->RegressionCase; regression_loss(W,X,Y)->float; regression_loss_grad(W,X,Y)->tuple[float,Array]; population_risk(W,task)->float; population_excess_risk(W,task)->float; target_signal(task)->float. Config APIs default_config(root:Path,stage:str)->JsonObject; validate_trajectory_config(config,*,expected_stage=None,allow_draft=False)->JsonObject; load_trajectory_config(path,...)->JsonObject.

- [x] **Step1:** Add failing gradient/immutability/generation tests. Assert len(strata)==32, b==4*n, determinants of spectral SO orientations positive, geometric means1, target/covariance conditions and scaled noise match supplement. Independently verify G=(W@X-Y)@X.T/b; centered h ladder1e-4..1e-7 has minrelativeerror<1e-8. Assert population_risk(T,task)==n*noise_std**2/2 and excessrisk(T)==0. Near-identity noisy fixtures still have target_signal>0 and finite normalization. Wrong/unknown fields, boolIDs, nonfinite data, incorrect stages/maps and incomplete runtime reject.
- [x] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectory_tasks tests.test_trajectory_config -v; expect missing interfaces.
- [x] **Step3:** Implement exact32-stratum generators and11-word stage/stream encoding, owned readonly arrays and learner-only BatchView. Keep old Case/namespace/maps unchanged. Define all strict config fields and frozen defaults from supplement, fixture-vs-production scope, stage-specific methods and alias. Conditional provenance hashes new generator/map files for trajectory configs only.
- [x] **Step4:** Run those tests plus tests.test_generators tests.test_environment tests.test_tuning; expect all pass and old population bytes unchanged.
- [x] **Step5:** Commit feat: define reproducible paired regression tasks.

## Task 2: Pure field steps, rewrite diagnostics and finite integrator controls

**Files:** Create src/rilo/trajectory_steps.py and tests/test_trajectory_steps.py; extend integrators.py lazy public exports. Reuse existing Circuit/context/rules without changing their contracts.

**Interfaces:** Consume Task1 BatchView/config; produce StepResult,DenseStepResult,TrainingPoint,propose,field_step,dense_gd_step; rewrite_with_diagnostics(circuit,point,method,S,t,numerics)->tuple[Circuit,JsonObject].

- [x] **Step1:** Write failing tests: unequal masses .3/.7 apply sign/mass once; proposed factors equal Ai-eta*mi*Fi from one snapshot. Force rejected Armijo/singular/condition trials and assert input circuit/state/RNG/snapshot bytes unchanged. Check derivative against independent finite differences, reused TrainingPoint consistency, context-vs-local information access, dense singular endpoint admissibility and factor-floor rejection. Verify rewrite W/mass and eta2/eta4 velocity convergence; trace stall is explicit and anchor/collapse match dense product step.
- [x] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectory_steps -v; expect missing interfaces.
- [x] **Step3:** Implement supplement's24-trial Armijo, convergence/numerical policies, pre-rewrite diagnostics and policy-aware finite controls. Objective-only trials never compute hidden gradients. Return explicit retained termination diagnostics and preserve pure accepted-state transactions. Keep context solver bounds and dense/factor domains distinct.
- [x] **Step4:** Run new steps tests plus tests.test_integrators tests.test_controls tests.test_rules; expect pass without legacy behavior changes.
- [x] **Step5:** Commit feat: add transactional trajectory field steps.

## Task 3: Native dense algorithms and task-level solvers

**Files:** Create src/rilo/trajectory_native.py, tests/test_trajectory_native.py. Do not force Adam/L-BFGS into Euler/Armijo.

**Interfaces:** Consume BatchView,TrainingPoint/config; produce NativeState,NativeStepResult,LeastSquaresResult,native_step and least_squares above, plus exact typed state codecs used by Task4.

- [x] **Step1:** Write failing independent two-step Adam recurrence tests for all four beta profiles, epsilon1e-8/bias correction/no decay. Assert failed proposal leaves moments/iteration unchanged. Test L-BFGS two-loop direction and strong-Wolfe inequalities, skip-curvature policy, no gradient fallback, all internal gradients counted, hard remaining-budget cutoff and accepted-state trajectory. Serialize/restore full history and assert identical next accepted W/state. QR/SVD fit noiseless full-rank data and accept a singular W; they receive X/Y only. Patching population_risk to raise cannot affect any learner output.
- [x] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectory_native -v; expect missing module.
- [x] **Step3:** Implement standard native Adam, explicit resumable m10 L-BFGS with supplement's Wolfe/budget policies and SciPy strong-Wolfe primitive, and gelsy/gelsd direct controls with rank/cutoff costs. Expose pure accepted-state results; keep trial accounting outside committed state.
- [x] **Step4:** Run tests.test_trajectory_native tests.test_trajectory_steps tests.test_trajectory_tasks; expect independent algebra/state and native-domain cases pass.
- [x] **Step5:** Commit feat: add native dense training comparators.

## Task 4: Trajectory terminal rows, bounded state and curve recovery

**Files:** Create src/rilo/trajectory_artifacts.py,trajectory_state.py and tests/test_trajectory_artifacts.py; extend artifacts.py with explicit row-schema mode and provenance.py with a trajectory-only row_schema tag (legacy provenance omits that tag).

**Interfaces:** Produce publish_curve_chunk(root,key,sequence,previous_ref,records,products)->JsonObject; validate_curve_chain(root,tail,expected_key)->JsonObject; save_twin_state(path,state,arrays),restore_twin_state(path,provenance,config); validate_trajectory_rows(rows,expected,provenance); typed state pack/unpack. Keep pure typed/model/driver-state codecs and bounded-state validation in trajectory_state.py; keep filesystem publication/restore wrappers and immutable row/reference validation in trajectory_artifacts.py, retaining the named public artifact APIs through thin composition. Provide focused immutable task-case and terminal-state publication/load helpers so rows can bind saved evaluator data/products without live generation; freeze their exact API in the task report. Preserve SuiteStore default field behavior and seven-part RowKey/SuiteKey.

- [x] **Step1:** Write failing tests for trajectory mode without dummy Measurement/r fields; complete expected terminal-key sets; direct-vs-pair discriminants; missing, extra, conflicting or invented failure observations reject. Curve chains and referenced task/terminal-state evidence reject tampering, wrong keys, cycles, gaps and missing arrays. Checkpoint holds at most one64-point pending buffer, not horizon history; exact RNG integers and every Adam/L-BFGS/factor state round-trip. Wrong schema mode/provenance rejects. Trajectory provenance explicitly carries row_schema=trajectory_v1, while default field provenance omits it and remains byte-compatible. Old field-mode envelope bytes remain unchanged.
- [x] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectory_artifacts -v; expect missing interfaces/mode.
- [x] **Step3:** Reuse existing atomic array/envelope publication, locks and final-suite recovery. Bind trajectory schema explicitly. Use content-addressed immutable curves/terminal-state arrays outside checkpoint GC, small packed live arrays, and only checkpoint-referenced chains. Preserve unreferenced timing-different replay chunks as orphans; do not adopt by glob. Failure rows have canonical null/status semantics and planned denominators.
- [x] **Step4:** Inject chunk-before-checkpoint, checkpoint replacement, suite-before-manifest and manifest replacement crashes; assert deterministic scientific recovery/no duplicates/partial observations. Run tests.test_trajectory_artifacts tests.test_artifacts, then full unittest discover because shared storage mode changed; expect all pass.
- [x] **Step5:** Commit feat: persist recoverable paired training trajectories.

## Task 5: Paired driver, clocks and complete resource receipts

**Files:** Create src/rilo/trajectory_engine.py,trajectories.py,trajectory_profiles.py, tests/test_trajectories.py; extend runner.py lazy run_twins export only.

**Interfaces:** run_twins(task:RegressionTask,config:JsonObject,store:SuiteStore)->JsonObject as originalTask12. Here config is a strict TwinRequest with keys schema_version,run_config,suite_key,case_descriptor,method_id; it is not a mutated global runtime config. The driver validates descriptor/task hashes, suite membership and method membership, leaving run_config/configuration_hash unchanged. execute_trajectory_suite(config,suite_id,store)->JsonObject; collect_trajectory_profiles(config)->JsonObject. Consume Task1–4 typed adapters and persistence; produce full paired terminal rows/receipts. Keep optimizer/clock/recovery logic in trajectory_engine.py; expose reusable accepted-model/training-event iteration for the canonical evaluator and Task6 training-only scorer, without passing evaluator closures into the learner core. Predetermined rewrite matrices are supplied as declared context. Keep request/evidence/admission orchestration in trajectories.py and RSS/resources in trajectory_profiles.py. Production admission lazily calls trajectory_protocol.admit_execution(config,provenance,purpose,suite_id), failing closed until the Task6 verifier exists; freeze exact helper/event/purpose contracts in the report.

- [ ] **Step1:** Write failing twin/clock tests: same initial W/data, no-rewrite twins scientifically identical; events4/16/48 occur once and preserve W/mass; rewritten depth2→5, unrevised2; S is shared across methods, C derived from current A. Rejection/timing/reorder/resume cannot change data/rewrite words. Risk at native budgetk uses last accepted W, and early-converged holds do not fabricate gradient counts. Primary failure never yields a complete AUC. Direct solvers have one-shot rows/no fake steps. Crash/resume preserves next accepted step and curves excluding observation timings. Include a non-bitwise-exact floating rewrite checkpoint before update: persist the explicit outstanding-update marker, reconstruct the ordinary point from that arm/milestone’s exact pre-rewrite product in pending_products or the authoritative curve chain, charge one extra physical combined/replay call without advancing the canonical budget, skip the consumed rewrite, and clear the marker with the attempted update.
- [ ] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectories -v; expect missing driver.
- [ ] **Step3:** Implement16 iterative method pairs and2 one-shot references, selected/right alias, streaming case/method execution, fixed full-batch/gradient clock, evaluator-only risk/targets, factor/dense geometry flags, full cost windows and stable source/config/registry admission. Keep bounded live checkpoints and complete canonical suites; fresh sequential representative RSS children share import policy. Profiling uses an explicitly calibration-only config with resources.profiling.enabled=true, development stage and reserved10000000 suite ID. It is never a statistical observation despite execution_scope production; normal study/rate-search/freeze/report-run admission rejects enabled profiling. Final memory/storage/runtime checks and immutable completed admission include all actual work with declared nonrecursive receipt limits.
- [ ] **Step4:** Run new driver tests and trajectory artifact/native/step tests plus legacy runner tests. Verify an isolated tiny development fixture completes exactly its planned rows, resumes without redraw, and retains all failure/censor/stall records; no actual IDs/protected draws.
- [ ] **Step5:** Commit feat: execute deterministic paired training suites.

## Task 6: Fair rate selection, frozen training inference and CLI gates

**Files:** Create trajectory_tuning.py,trajectory_analysis.py,trajectory_protocol.py,trajectory_oracle.py; tests/test_trajectory_protocol.py,test_trajectory_analysis.py. Extend __main__.py,configuration.py,analysis.py/provenance dispatch minimally. Create prospective configs/trajectories/* and configs/trajectories.json/protocol/trajectories.json drafts.

**Interfaces:** select_trajectory_rates(config,store)->JsonObject; run_trajectory_phase(config,*,protocol=None)->JsonObject; freeze_trajectory_protocol(protocol,output:Path)->JsonObject; analyze_trajectories(protocol)->JsonObject; replicate_trajectories(protocol)->JsonObject; audit_trajectory_oracle(store,config)->JsonObject. Reuse generic numeric paired_interval/choose_suite_count/bootstrap contracts, not old field aggregate/r targets.

- [ ] **Step1:** Write failing tests for exact supplement profile grid/expansion/refinement/ties and full trial costs; selection sees training-loss objective only, rejects non-development, no selected-vs-right hypothesis. Pilot14→28 depends on SD precision only. Freeze binds exact methods/rates/population/seed maps/source/dependencies/environment/cost/admission/all endpoints and rejects incomplete/unknown fields before RNG/discovery. N=max8..32 is fixed; no sign-dependent stopping or protected retuning. Both intervals/MC/degeneracy/failure branches persist before final admission; negative exits0, unresolved4, integrity3. Fresh replication changes IDs/bootstrap identity/root only and validates independent risk/product algebra.
- [ ] **Step2:** Run new protocol/analysis modules; expect missing functions.
- [ ] **Step3:** Implement profile search, primary C plus final-risk/D guardrails from saved products, precision/cost forecasts with replication reserve, sealed protocol/config matching and fixedN execution. Cache inference/admissions immutably; reader resource changes cannot corrupt completed outcomes. Add explicit trajectory kind dispatch to run/freeze/analyze/confirm-replication, preserving legacy strict rejection/default behavior. Mixed/failed/ineligible replications cannot yield unqualified positivity. Production stages enforce all32 strata and correct method sets; fixture data never promote to production.
- [ ] **Step4:** Run new tests, all trajectory tests and existing freeze/pilot/analysis/confirmation/CLI suites, then full discover. Use tiny temporary protected fixtures only; no actual suite IDs or new data during code verification.
- [ ] **Step5:** Commit feat: gate and analyze frozen trajectory studies.

## Task 7: Linked training report and historical artifact audit

**Files:** Create trajectory_reporting.py,trajectory_figures.py, tests/test_trajectory_reporting.py; extend reporting.py/CLI explicit-kind dispatch; draft reports/trajectories/findings.md and execution summary. Keep original report/renderer/source-ledger bytes untouched.

**Interfaces:** build_trajectory_report(artifact_roots:list[Path],output:Path)->JsonObject; audit_trajectory_report(report:Path)->JsonObject. Existing build_report/audit_artifacts dispatch by explicit kind; mixed or unknown kinds reject clearly.

- [ ] **Step1:** Write failing tests for a tiny valid negative and positive/failed fixture: exact primary/secondary labels, all stage statuses, all18 baseline/access/cost/alias fields, failures/censoring/geometry, independent suite denominator and four plot families. Missing/corrupt transitive curve/task/state refs reject. No live discovery/generation/retuning/bootstrap in historical audit. A scalar-derived figure replacement and output symlink/hardlink into any consumed evidence reject. Legacy report inputs/outputs remain unchanged. All linked eligible replica outcomes qualify parent jointly.
- [ ] **Step2:** Run .venv/bin/python -m unittest tests.test_trajectory_reporting -v; expect missing APIs.
- [ ] **Step3:** Assemble scalar endpoints from canonical tasks/products/curves and cached intervals, complete immutable hash closure, separate renderer identity, descriptive4-suite frontier vs protected primary/replication, all cost windows and explicit claim limits. Export risk/budget, twin-separation/eta, per-stratum effects and time/risk/cost plots. Freeze report inputs after publication; future linked reports use new indices/roots. Do not hash mutable checkpoint-GC state as completed scientific evidence.
- [ ] **Step4:** Run report tests and full discover; verify original71reference/sixoutput hashes against planning baseline and regenerate a self-contained legacy fixture. Commit all completed source/tests before actual calibration. No numerical source changes after production freeze without amendment/fresh linked computation.
- [ ] **Step5:** Commit feat: report auditable paired learning outcomes.

## Task 8: Execute the bounded admitted study and publish its outcome

**Files:** Materialize new trajectory configs/protocol/population receipts, append new admission/amendment records, new raw root runs/trajectories, report root reports/trajectories; update current README/status links without rewriting historical outcomes.

**Interfaces:** Use only completed CLI/APIs from Task6/7 and fixed supplement values; old study remains untouched. Stage code review precedes actual calibration.

- [ ] **Step1:** Refresh native hardware capability, snapshot original71reference/sixoutput/input hashes, allocate a fresh project run/replication ID and save immutable allocation receipt. Materialize2suite development6000000,4suite frontier9000000, pilot7000000 starts with fixed source/deps/environment. Run fair development selection and actual chosen-method rows; execute fresh all18-method frontier with no retuning/pooling. Save all costs/admissions and best-found tuning limits.
- [ ] **Step2:** Run14suite primary-pair pilot; expand only to28 for SD precision. Resolve a feasible N8..32 with h.02 and full confirmation+possible replication reserves, or preserve explicit resource/precision/tuning-inconclusive branch. Do not silently reduce population/horizon/baselines or relax gates.
- [ ] **Step3:** When admitted, freeze complete protocol with .venv/bin/python -m rilo freeze --protocol protocol/trajectories.json and commit sealed config/decisions before any protected seed. Then run .venv/bin/python -m rilo run --phase trajectories --config configs/trajectories.json --protocol protocol/trajectories.json and analyze --phase trajectories --protocol protocol/trajectories.json. Expect exactlyN complete primary suites and both retained interval families. Valid negative evidence completes the comparison.
- [ ] **Step4:** Any new positive primary claim requires .venv/bin/python -m rilo confirm-replication --protocol protocol/trajectories.json with fresh linked ID, unchanged settings and passed independent oracle. Keep every child outcome; no favorable-replica selection. Negative/inconclusive branches report that result without manufacturing positive replication.
- [ ] **Step5:** Create immutable explicit new report-input and run report --artifact-root runs/trajectories --output reports/trajectories, audit-artifacts --report reports/trajectories/findings.md; regenerate to a new temporary output and compare all scalar/figure/findings bytes. Expect complete evidence/claim mapping and old71refs/sixoutputs unchanged. Inspect actual plots. Record primary risk result, final-risk/cost tradeoffs, DID/separation limits and baselines without new-optimizer/generalization claims.
- [ ] **Step6:** Run appropriate final config-aware full tests, original-byte/source/provenance/status checks and final whole-branch review. Update actual stage/plan statuses and linked learning findings; persist controller rulings before scratch cleanup. Commit docs: publish bounded paired training study. Keep current main/local commits; no push/merge requested. Do not stop merely because results are negative; complete audit/report/review.

## Execution authorization and review

The original spec/Task12 paired design and user proceed supply execution authorization; the numerical supplement resolves prospective builder choices without another approval loop. Science/integration audits and fresh builder check are retained in this plan's SDD workspace. The controller self-reviews complete spec coverage, interfaces/types, five review-focus tests and task proportions before execution. Each task gets a fresh implementer and one fresh task reviewer, with scoped fix loops; final whole-branch review covers3323774..finalHEAD. No parallel implementation writers.
