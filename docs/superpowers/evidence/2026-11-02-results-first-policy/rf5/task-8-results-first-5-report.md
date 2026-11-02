# RF5 — bounded retained bootstrap precision completion

Status: DONE for RF5 implementation; controller fresh scoped review remains required before release.
BASE: `f39e82f6e05a09a9641ed4cf49a292983408e04d`.
Current HEAD: `5f5e1bb1188cd72a846f4a3f8ab4a2517b89ee94`. Source/test edits are the RF5 writer's only changes; controller-owned spec/decision edits are excluded from the source commit.

## Scope and adopted contracts

Read the task brief, adopted `docs/superpowers/specs/2026-11-02-results-first-execution-design.md` bootstrap section, and reviewed RF4 interface handoff. Execution is current main, one writer/compute owner, no subagents, actual project science/report/audit/discovery/registry/ID allocation, worktree, push or merge. All experiments use temporary synthetic values and valid fixture configs/provisioned owners. The public/actual results-first guard, pilot/freeze and linked qualification release remain RF6/RF7 responsibilities. No optimizer, gradient, row, seed-map, RNG-word or confidence/precision/materiality changes.

Controller rulings62/63 authorize retained sort scratch and a strictly typed streamed sample closure. Later controller ruling on common inventory explicitly limits RF5's bounded claim and requires a dedicated independently reviewed inventory follow-up before actual RF7 release. Existing physical owner checks remain active throughout.

## APIs and algorithms

- `BootstrapSamples(root, *, identity, memory_bytes)`, `append_batch(values, *, repetition_start)`, `iter_batches()`, `percentiles(probabilities)`, `seal()`, `read_bootstrap_samples(ref, *, memory_bytes)`.
- Private unit journal APIs: `begin_batch(identity, repetition_start, *, count)`, `commit_batch(token, chunk_ref)`, `read_committed_batches(identity)`. The latter is a streaming ordered iterator, never a growing list.
- `bootstrap_interval_results_first(differences, *, rng_spec, h, samples, batch_resamples, min_batches=4, boundary=None)` implements durable begin BEFORE RNG, exact full-batch UInt32 capacity checking, immutable publication, then verified commit. One scaled two-endpoint Welford accumulator yields sample SD/sqrt(B), with no stored endpoint list. Only MC precision controls continuation.
- `field_bootstrap_interval(..., budget, samples=None, boundary=None)` explicitly dispatches legacy versus results-first field numeric inference; the original `bootstrap_interval` capped implementation and legacy sink are unchanged. `analyze_suites(..., bootstrap_boundary=None)` contains the explicit field consumer dispatch behind the existing frozen-protocol guards.
- `infer_endpoints(..., samples_root, source_tree_hash, protocol_hash, boundary)` dispatches new numeric config to typed chunks and returns no embedded sample arrays; schema1 follows the original code. `bootstrap_budget` validates the closed new config and returns its explicit precision budget. New-config input/index/sort workspace is checked before numeric coercion.
- `retain_results_first_inference(protocol, *, values, details, execution, resource_passed=True)` requires a genuine admitted owner and publishes `trajectory_inference_v2` using the reviewed RF3 finalization. The valid temporary development fixedN2 owner test exercises this producer; no invented protected selection or trust flag is used.
- `validate_inference_samples` binds config/source/protocol/endpoint/RNG/target/N/batch size. New receipt readers dispatch explicitly, and `_cached_inference` chooses the matching v1/v2 kind. New inference summary flags must agree with the numeric payload and physical success flag.
- `audit_bootstrap_samples` independently recomputes saved batch quantiles, two-pass scaled endpoint moments and exact pooled order statistics. Ordered-float integer bisection/count scans snap bounds to actual observed neighbors; it shares only the evidence codec, not producer sorting/merging or moment accumulators. No RNG, source discovery, or statistical redraw. `audit_resamples` strictly dispatches schema2 and validates completion/claim flags and earliest MC completion from retained data.

The pooled producer uses NumPy-compatible linear interpolation of the two adjacent exact pooled ranks. Initial sorted runs are bounded by each batch, followed by deterministic fan-in2 external merges. Original float64 draw-order files are immutable. Sort run reuse verifies existing bytes without creating duplicate pooled scratch or deleting retained scratch. Streamed journal checks use O(1) metadata regardless of batches; manifest seals a rolling commit hash chain and terminal counts.

## Closed schemas

Bootstrap identity keys exactly: `configuration_hash, source_tree_hash, protocol_hash, endpoint, rng_spec` (the RNG spec uses the existing exact seven-key seed-input map).

Manifest `bootstrap_samples_v1`: `schema_version, kind, identity, batches, count, chain, outer_start, percentiles, scratch_policy`; scratch policy is `retain_all_sort_scratch_v1`. Typed root ref: `path, sha256, kind`.

Begin: `schema_version, identity_hash, batch, repetition_start, count, previous`.
Commit: `schema_version, begin, chunk`.
Chunk: `path, sha256, dtype, shape, count, repetition_start, repetition_stop, identity_hash`; dtype is exactly `float64_le`, one-dimensional shape/count, contiguous half-open repetition range. Per-record JSON is limited to16KiB and hash IO uses8KiB blocks. File names are canonical indexed names, with streaming directory checks rejecting missing/duplicate/reordered/uncommitted/extra evidence. A sealed operation is read-only. Constructors never adopt existing unclosed roots or orphan files.

Numeric bootstrap schema2 fields: `schema_version, lower, upper, confidence, interval_type, n, degenerate, resampling_unit, resamples, batches, samples, endpoint_mc_se, endpoint_mc_target, mc_precision_satisfied, mc_estimator, status, resource_reason, rng_spec, repetition_range`. No samples or batch endpoints embedded in JSON.

Inference schema2 fields: `schema_version, planned_n, complete, endpoints, effective_bootstrap_budget, primary_positive, material, precision_satisfied, guardrails_resolved, claim_status, final_risk_regression, reduced_rewrite_penalty_support, elapsed_ns`. Each of exactly primary/final_risk/D has `student_t, bootstrap, status`. Budget: `completion_policy, batch_resamples, min_batches, max_memory_bytes`. Receipt `trajectory_inference_v2` requires `_INFERENCE_V2_FIELDS` plus the paired `execution_owner, finalization_pointer` fields after finalization, never a capped v1 payload.

## Typed closure and barrier guarantees

`EvidenceClosure` retains one small manifest ref per endpoint and its protected sample root. Each cold `result()` streams all begin/commit/chunk hash/count/order/identity checks. `_ReportReadScope` registers typed roots, marks dependent proofs nonreusable, and revalidates them at every publication/audit barrier. `_ClosureView.bootstrap_roots` preserves obligations through nested/merged views. No batch child is routed through the owner's growing bytes/JSON/dependency maps. Prewrite protection streams all verified child and retained scratch file inodes against the bounded output-target set; tests cover hardlinks, mid-read chunk mutation, journal mutation after merging a nested view, and cold/owned paths. Existing flat historical closure behavior remains exact.

## Memory and storage evidence and limits

`memory_bytes` is an initial working allowance, not an assertion that NumPy/SciPy/interpreter fit inside it. Numeric preflight accounts for input/index/draw scratch and48bytes per batch draw plus32KiB fixed overhead. The standalone store applies the same sort/audit-scratch batch allowance before durable begin, and readers refuse oversized batch work. Merge opens at most two input streams and one output stream with8KiB buffers; metadata and rank state do not grow with B or draws. Hashing and journal reads are bounded. Exact-rank audit trades additional sequential scans for bounded memory; it can be slower than sorting and has no elapsed gate.

Physical RSS includes the already-imported interpreter baseline; fixture measurements are included in the raw logs below. The memory test warms code, records process peak RSS baseline, then traces allocations and RSS growth for a128-batch/512-draw saved-data audit with1MiB working allowance. This is local fixture evidence, not an actual-study hardware/provision claim. The literal small-quantile fixture forces multiple merge passes; production-size schedule test runs26 batches/52,000 draws and their sign-reversed equivalent.

Sorted scratch is retained and counted by existing physical inventory. With T total draws and B batches, sorted payload storage is at most approximately `8*T*(1+ceil(log2(B)))` bytes, in addition to8*T draw-order bytes and O(B) small journal/descriptor records. Provision/controller forecasts must account for this extra disk. No cleanup exemption or inventory-path skip exists.

**Load-bearing upstream gap:** unchanged common `ResourceProvision._inventory`, `_physical_inventory`, and related inventory validation still retain metadata proportional to physical file count. RF5 does NOT claim their end-to-end memory boundedness. The controller requires a separate bounded-inventory implementation/review before actual RF7 release; every existing owner physical capacity check remains active. Working-allowance enlargement must be prospective and provision/controller-bound, never a reduction in scientific N/strata/h.

## Legacy compatibility and remaining integration

Legacy capped numerical bootstrap, saved-array schema, v1 receipt and historical sample audit remain unchanged; old explicit fixtures pass their old paths. RF3's old test expecting the pure new `bootstrap_budget` accessor to reject was migrated to assert its closed precision budget; its public phase/freeze/null-provision assertions are retained. The new field numeric consumer preserves1000 resamples/min4 and trajectory preserves2000/min4. Helper work units are explicit; no default silently changes field seeds. Every repetition still calls `child_rng('bootstrap', **rng_spec, repetition_id=...)` once and resamples the whole ordered suite vector using the old scaled-mean kernel.

RF6 must integrate pilot prefix expansion/frozenN/rate selection; RF7 must wire the already-owned new inference producer into protected controller execution, original-field frozen/confirmation readback, and the new all-linked qualification graph before removing actual guards. The existing RF3 `_StageExecution` pilot/confirmatory closure, `require_execution_supported`, field frozen-protocol guard, and old `qualification_snapshot_v1` remain unchanged. New sample refs do not enter oracle-operation slots.

No bootstrap MC resolution claim resolves population degeneracy, sampling uncertainty, fixed-batch quantile bias, or fixedN interval imprecision. A physical resource stop propagates explicitly and leaves unknown started work that cannot be automatically replayed. No count/time cap, favorable interval selection, protected top-up, outcome-based tuning or replication retry was introduced.

## Verification ledger

All commands used the locked `.venv/bin/python`, and environment:
`PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`.

Each command ran with ALL source and tests frozen from launch through subprocess exit, including RED. Long commands were polled; planned source changes were staged under `/tmp` or the ignored task workspace until the command ended. Logs are preserved and not force-tracked. Initial and intermediate candidates below are honest observations, not final acceptance evidence.

### red

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol -v`

Raw log: [rf5-logs/red.log](rf5-logs/red.log). Exit=1; elapsed=58.024888333s; unittest=69 tests/57.151s. Result: `FAILED (errors=6)`.

### candidate1

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis.ResultsFirstBootstrapTests tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests -v`

Raw log: [rf5-logs/candidate1.log](rf5-logs/candidate1.log). Exit=1; elapsed=0.630468500s; unittest=6 tests/0.029s. Result: `FAILED (errors=16)`.

### candidate2-closure-red

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis.ResultsFirstBootstrapTests tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests -v`

Raw log: [rf5-logs/candidate2-closure-red.log](rf5-logs/candidate2-closure-red.log). Exit=1; elapsed=3.634288292s; unittest=8 tests/2.975s. Result: `FAILED (failures=3, errors=1)`.

### candidate3

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis.ResultsFirstBootstrapTests tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests -v`

Raw log: [rf5-logs/candidate3.log](rf5-logs/candidate3.log). Exit=1; elapsed=7.350361542s; unittest=8 tests/6.682s. Result: `FAILED (errors=2)`.

### candidate4

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis.ResultsFirstBootstrapTests tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests -v`

Raw log: [rf5-logs/candidate4.log](rf5-logs/candidate4.log). Exit=0; elapsed=35.330925167s; unittest=9 tests/34.668s. Result: `OK`.

### candidate5-schema-red

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests -v`

Raw log: [rf5-logs/candidate5-schema-red.log](rf5-logs/candidate5-schema-red.log). Exit=1; elapsed=8.498662334s; unittest=10 tests/7.868s. Result: `FAILED (failures=3, errors=1)`.

Memory observation: `RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 34390, 'baseline_peak_rss_bytes': 108249088, 'peak_rss_bytes': 108363776, 'rss_growth_bytes': 114688}`

### green-candidate1

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol -v`

Raw log: [rf5-logs/green-candidate1.log](rf5-logs/green-candidate1.log). Exit=0; elapsed=68.315117500s; unittest=76 tests/67.705s. Result: `OK`.

Memory observation: `RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 39807, 'baseline_peak_rss_bytes': 108298240, 'peak_rss_bytes': 108412928, 'rss_growth_bytes': 114688}`

### scratch-reuse-red

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples.BootstrapSamplesTests.test_sealed_sorted_runs_are_reused_without_scratch_rewrite_or_deletion -v`

Raw log: [rf5-logs/scratch-reuse-red.log](rf5-logs/scratch-reuse-red.log). Exit=1; elapsed=0.600657291s; unittest=1 tests/0.025s. Result: `FAILED (failures=1)`.

### scratch-reuse-green

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples.BootstrapSamplesTests.test_sealed_sorted_runs_are_reused_without_scratch_rewrite_or_deletion -v`

Raw log: [rf5-logs/scratch-reuse-green.log](rf5-logs/scratch-reuse-green.log). Exit=0; elapsed=0.603453875s; unittest=1 tests/0.026s. Result: `OK`.

### consumer-validation

Command: `.venv/bin/python -m unittest tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests -v`

Raw log: [rf5-logs/consumer-validation.log](rf5-logs/consumer-validation.log). Exit=1; elapsed=3.940573250s; unittest=4 tests/3.322s. Result: `FAILED (errors=2)`.

### protocol-owner-red

Command: `.venv/bin/python -m unittest tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_retained_writer_rejects_foreign_protocol_before_rng -v`

Raw log: [rf5-logs/protocol-owner-red.log](rf5-logs/protocol-owner-red.log). Exit=1; elapsed=0.835540875s; unittest=1 tests/0.215s. Result: `FAILED (failures=1)`.

### final-affected-gate

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol tests.test_execution_policy tests.test_resource_provision tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_reporting -v`

Raw log: [rf5-logs/final-affected-gate.log](rf5-logs/final-affected-gate.log). Exit=1; elapsed=163.968909583s; unittest=162 tests/163.257s. Result: `FAILED (failures=1)`.

Memory observation: `RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 38432, 'baseline_peak_rss_bytes': 109510656, 'peak_rss_bytes': 109658112, 'rss_growth_bytes': 147456}`

### final-affected-green

Command: `.venv/bin/python -m unittest tests.test_execution_policy tests.test_resource_provision tests.test_results_first_execution tests.test_trajectory_report_read tests.test_trajectory_reporting -v`

Raw log: [rf5-logs/final-affected-green.log](rf5-logs/final-affected-green.log). Exit=0; elapsed=97.521615833s; unittest=85 tests/96.831s. Result: `OK`.

### protocol-owner-final-green

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol tests.test_results_first_execution tests.test_trajectory_report_read -v`

Raw log: [rf5-logs/protocol-owner-final-green.log](rf5-logs/protocol-owner-final-green.log). Exit=0; elapsed=103.144782833s; unittest=119 tests/102.457s. Result: `OK`.

Memory observation: `RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 40822, 'baseline_peak_rss_bytes': 108576768, 'peak_rss_bytes': 108740608, 'rss_growth_bytes': 163840}`

### selfreview-red

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples.BootstrapSamplesTests.test_store_budget_includes_sort_and_audit_scratch_before_begin tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_new_receipt_summary_flags_must_match_numeric_payload -v`

Raw log: [rf5-logs/selfreview-red.log](rf5-logs/selfreview-red.log). Exit=1; elapsed=2.766523334s; unittest=2 tests/2.112s. Result: `FAILED (failures=4)`.

### final-required-green

Command: `.venv/bin/python -m unittest tests.test_bootstrap_samples tests.test_analysis tests.test_trajectory_analysis tests.test_trajectory_protocol -v`

Raw log: [rf5-logs/final-required-green.log](rf5-logs/final-required-green.log). Exit=0; elapsed=72.163389209s; unittest=79 tests/71.507s. Result: `OK`.

Memory observation: `RF5_MEMORY {'batches': 128, 'draws': 512, 'buffer_bytes': 1048576, 'tracemalloc_peak': 39160, 'baseline_peak_rss_bytes': 107790336, 'peak_rss_bytes': 107888640, 'rss_growth_bytes': 98304}`

## Candidate findings and self-review

- Initial RED failed only for absent sample/helper/new consumer APIs (69tests/errors6), while legacy tests passed.
- Candidate1 exposed macOS `/var` alias paths in new tests; fixtures now supply canonical `Path.resolve()` roots while source symlink protections stay strict.
- Candidate2 captured missing typed closure/receipt validation and an overbroad test that prohibited NumPy's bounded internal quantile concatenate. That test now limits concatenate size, still rejecting pooled concatenation.
- Candidate3 exposed an overly broad text edit in deferred traversal and a fixture sample root outside its scientific root; both corrected without changing trust rules.
- Candidate5 RED exposed missing derived claim/completion/integer checks. Numeric audit now derives them and rejects altered payloads. Nested-view mutation was already rejected but its exception assertion was broadened to the existing ValueError/IntegrityError reader conventions.
- Scratch reuse RED showed duplicate temporary merge output on reread; GREEN verifies existing runs without scratch writes/deletion.
- Consumer validation correctly rejected a fabricated protected context lacking selection; the tests now use valid development fixture fixedN2 contexts, as does the provisioned writer fixture. No guard or selection evidence is forged.
- The first nine-module gate had162tests with only the obsolete RF3 budget-accessor guard expectation failing; public/freeze guards stayed closed and all other affected tests passed.
- Self-review RED reproduced standalone working-allowance under-accounting and receipt summary-flag inconsistency. The fix reserves sort/audit scratch before begin, explicitly releases per-pass rank temporaries, and validates derived receipt summary flags. Common inventory growth is documented and assigned to the controller's required follow-up rather than waived.
- Static self-review checked per-batch metadata, scratch fan-in, dtype/shape/count/range/hash chains, mutation barriers, output hardlinks, preserved legacy branches, source/identity binding, UInt32-before-RNG, min4/sign-invariantMC stopping, and actual release guards. Fresh scoped review remains controller-owned; the author did not spawn a reviewer.

## Completion evidence

Commit: `5f5e1bb1188cd72a846f4a3f8ab4a2517b89ee94` — `feat: finish bootstrap precision with bounded retained batches` (13 source/test files). `git diff --check` passed. Controller-owned decision/spec/plan edits remain unstaged and untouched by this commit; ignored report/logs are preserved without force tracking.

Final required command passed79tests/71.507s before the last two authority checks. Additional five-module affected command passed85tests/96.831s. After the final protocol-owner RED, the required four modules plus RF3 execution and report-read tests passed119tests/102.457s on the committed source (exit0, elapsed103.144782833s). This last run includes the new80-test required-module set. Prior broad candidates are explicitly labeled in the ledger, including the162-test gate with one obsolete expectation; they are not represented as final passing evidence.

The protocol-owner RED reached the patched RNG sentinel when supplied a foreign seal. The final writer now compares the supplied protocol to the exact admitted owner's immutable protocol before creating sample directories/RNG; cold inference2 finalization also compares its protocol_hash against the finalized authorization seal_hash.

## Exact RF6/RF7 handoff points

- `trajectory_analysis.pilot_sd` still uses legacy `pilot.max_suites`, capped budget keys and its fixedN cap; RF6 must replace its new-policy route while preserving legacy. `verify_pilot_plan`, new protected preparation/freeze and `_StageExecution` for pilot/confirmatory remain explicitly closed. These closures were not relaxed.
- `analyze_trajectories` retains its legacy uncached execution branch; RF7 must explicitly route a new protected protocol into `retain_results_first_inference` under its admitted owner, instead of simply removing an outer guard. `_cached_inference` already dispatches inference1/inference2 readers; the public protected graph remains unavailable pending the new freeze/qualification graph.
- Field `analyze_suites` now contains numeric policy dispatch and an owner-boundary callback, but its new frozen-protocol/confirmation artifact graph remains closed. RF7 must supply versioned protected/confirmation readback and bind saved sample manifests there; the old `protected.retained_confirmation` contract is unchanged.
- New report-input inference2 stage recognition/typed sample closure is present. Existing protected snapshot/all-linked qualification remains version1 and cannot authorize actual new results-first claims; RF6/RF7 must add the dedicated new version and keep operation refs in their RF4 slots.
- The common inventory collector follow-up is a mandatory pre-release dependency. It is not a deferred cosmetic issue or a claim that the full provisioned operation is already O(1) in physical file count.

## Full source manifest

The static source set is the same set used by scientific provenance, with no discovery: every `src/rilo/**/*.py`, every `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`. The complete manifest below is also saved as `task-8-results-first-5-source-manifest.json`. All87 entries were checked byte-for-byte against `git show HEAD:<path>` after the source commit; every committed hash matches. No source/test changed after the final119-test gate.

Files: 87. Canonical source digest: `8c122e66d029a79562ca61f527933645ed3a6463565d2e53677d8611adcb7d3d`.

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "184ce73de7cd82d1f0aae86297d0a08c3ba8b9e4e8d526df16eaf92cf05dc0ee",
  "src/rilo/artifacts.py": "00b37b5c45b5113c5b10aa32a55d0f444da7c6f97b510b0113032491ecebed10",
  "src/rilo/bootstrap_samples.py": "60f1dbd3fed7ae492bdf54cf45d5fbe8efe1f1d50a0faadf8e954cd17e57c698",
  "src/rilo/case_failures.py": "051e7d26a5b9f024bd801514f58e291199694d09fb72dd9b3c67f3f9aef0e69e",
  "src/rilo/circuits.py": "7a2d01b910112206058cf9788461858f7de4c8077e4d9ad970323df5501d7979",
  "src/rilo/configuration.py": "1ccd923948d83f21555d55b315275f8adc8f2306f6a0b0b32eb704b8a20688a4",
  "src/rilo/context.py": "89479850195820d5273b6b8b5513e6458bbf6bbad69fec49dfc307fedc0ecfd8",
  "src/rilo/environment.py": "ab6b98106fbdd4e9e34ff9ad4d6706d2aebbadd33495ae6d5a951d30e2c1cb53",
  "src/rilo/execution_policy.py": "0fc41532462b9bf1a61d43742f6fefc306c49183a215c9e401854a8b929727a3",
  "src/rilo/generators.py": "e82435c5f594e9352f40490c9138d9cb7c3dcd8c7bd58d6af15c0a9e86788738",
  "src/rilo/integrators.py": "bc8dc330917aa86e53fb80cb196411b3f717814d23e2e94e3ec97654a3d612de",
  "src/rilo/metrics.py": "96fb90c100e71d97827c9f65432ff6b2a0c3c92ee12837760d10dde02d2b3372",
  "src/rilo/profiling.py": "b493245aff386996ce8d0770f507e02431b33e6aa353ab1a0bec55daa67f9428",
  "src/rilo/protected.py": "b42071377c532ec1e84a6af2c4398cf3d93259f5b78a6c3404d275190bfc42fd",
  "src/rilo/provenance.py": "82a9f5c308e90ed02aabf4b0b20b0190e7fdee117875674b06f978a9a6095020",
  "src/rilo/report_figures.py": "249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735",
  "src/rilo/report_operations.py": "d2b385dbd1550b8484f9b8b2c379853d00f1c719a3ebeebcc683b284d456f192",
  "src/rilo/reporting.py": "48ae6b1b501d135e7744fc229a88669e5df90be7d4d6c298611bd62248df8756",
  "src/rilo/resource_provision.py": "29f32eeb5274471be6e5c4ea5643e19aa934a15367e12852c80000833c0ea5da",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "5aefea0fcc632ff38a44e009f96b20f0436df8c79bc6a02145765121e1bbb1c2",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "363ba2d43c6063a374fe007c65a03c45835862d75db0e714d5b0d1b6785e3961",
  "src/rilo/trajectory_execution_scope.py": "a98dd4a6b5f240fdc7213057d04f216c40ef9f8ab9820d4e5eb1f7e4f7e8394e",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "e646af31deac5790bd5324531333cc1578ea727909d3e4603ae035670dcec9a2",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "058482127ffd6be43b8a73dd4543e78a5ccc94021fb4b60547b7280fa9c3775f",
  "src/rilo/trajectory_protocol.py": "7efe36f3b0c9345e55a31dd44e01b4d0e717480a507fc7809dcfc38713b8b414",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "f84afef9f31ec349c4566de49fcd0d56f51a6512ec27a6f446ee055a4a735119",
  "src/rilo/trajectory_report_read.py": "8c4082f09bac660daa21d22d0be07cd60fac39d9c036ff0614bcf11d296f92a7",
  "src/rilo/trajectory_reporting.py": "6607884f0aa0f45ade90211240fd57e72a9e1eb36536fadc5de84074917ef168",
  "src/rilo/trajectory_state.py": "75d497064eab4e707d06e49916446e18fc9ee6e3624753f9bca12e485e005c34",
  "src/rilo/trajectory_steps.py": "217b26fe5708f3f032a298e92d84c9b28d1e26ad64b859fac179b8526020d034",
  "src/rilo/trajectory_tasks.py": "31cbd63558642a3ee54db6b003bbf6de2e68e9756f5d42c31b1abff9112386ca",
  "src/rilo/trajectory_tuning.py": "0b62b002059b4bf103f531b9a376c62630e4e25408ea2283d491f786b313713d",
  "src/rilo/trajectory_unfinished.py": "456ff7de6a3450f4cd1a2962a5ca9af12931d050b0f9839f32f773ad404af104",
  "src/rilo/tuning.py": "97989159975a10eb63483bceb0479ffc3150b8bb21fc1f723de5deae9ba08f89",
  "src/rilo/validation.py": "32afb2d34a42e08b09321fcf02bc3facde634e751ca8555f2cc43d4f189e9305",
  "tests/__init__.py": "7f88a9c9df94e9801b7cfd3601596bcafaefdd6265d9386038bf6d918e5877eb",
  "tests/test_algebra.py": "441b63099c7defd0682399a5d961b4f0c79aadb44d294d0a828741ad065404fd",
  "tests/test_analysis.py": "5f38bae87ed0f6bd453526d38cd6509d37c47b86c668104c815b7da6ae527f6e",
  "tests/test_artifacts.py": "400688f14cfddf224a9dfaf94253838f08508cd3ed867ef6c0ae1ecc03631537",
  "tests/test_bootstrap_samples.py": "d7711346e546b9f1a9049da62bfcb11574cee1d6b4438e37da1b817b0902056f",
  "tests/test_circuits.py": "f200792e92cb5bb46e79f067fcb4d294d406ae664bcade30a738353d730f584c",
  "tests/test_cli.py": "cd23d26a13a06a40860fb6e0bd56a7c175058b8ccf5488392c549fb1675b5529",
  "tests/test_confirmation.py": "120737a687d8d59d6cd5a1528eeee7ca2ca23c53e47a62f58753444ac42ea2c3",
  "tests/test_controls.py": "964511d47c4523d6954844b7ee09e09578d6c2963cb21f9efc219de9cb5509ca",
  "tests/test_environment.py": "8f0365640d8a079725e87749a4ca2c632b7ede80fa5afb89cb56bdaec56b7513",
  "tests/test_execution_policy.py": "5e156fb7bce71ae89dcc8be3504f5faadaf81d96e3fac4c63b260d09320a9c0b",
  "tests/test_freeze.py": "722f5ab1bb52e15b2dc3ec4435e0b85a2d11df311779db3eab8b1c894fdc427a",
  "tests/test_generators.py": "c6c1780ea12c5f3122a6292b08d9e397b02a1e4595463295e281790c62182ba3",
  "tests/test_gradients.py": "62ae1c33e59b71aa2aa4e66eb841dd0bb3c96f60704797c3304dfcc0e9f1163b",
  "tests/test_integrators.py": "a456ed05fd830b40f63f6592b038952efaae306052dd46a343bd76d0645e6719",
  "tests/test_metrics.py": "cee972676e54efd730c8a2bb7d0e52ad0f2737beaaf037cce4a8544001f0ba10",
  "tests/test_reporting.py": "a903ebd6368fc3a28c0560a01c1348e7b20e89f2c26cb57a10d0faf9b2ee6d9e",
  "tests/test_resource_provision.py": "a6f19fd616d426475e015ea76ff67f53e149003930d8e522717cc83d9f999fec",
  "tests/test_results_first_execution.py": "64a059b0f4a7df3e0667039dcd16836dcf9735aeb20430662e7b8e6a06e5fa05",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "2b2f613e48f5c84f4bc8a16bc7e92efa86ef72c21ce7132770313c8958763cde",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "b6b8bdeba89d6d4c18b5b6318f23962545b17a926df754bef49d67eabbd69fa8",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "8eb7676d6cd0dc54fe50ded40cc21a37d759577ce4e787ae148e9b3d55bb8d1e",
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```


# FIX ROUND1 — I1 scientific authority binding

Status: DONE for the requested I1 fix; fresh controller-scoped re-review remains required. Read the full `task-8-results-first-5-review.md` and verbatim `task-8-results-first-5-open-findings-round1.md`. The finding was reproduced and confirmed without a plan conflict.

Fix base: `5f5e1bb1188cd72a846f4a3f8ab4a2517b89ee94`.
Fix commit: `7e91162f4aa480cb738f83f7476f7a18529c3fe4` — `fix: bind retained inference to fixed-N confidence`.
Only four files changed: `src/rilo/trajectory_oracle.py`, `src/rilo/trajectory_evidence.py`, `tests/test_trajectory_analysis.py`, `tests/test_trajectory_protocol.py`. No source/test changes occurred after the covering gate. Controller-owned decision/spec/plan edits and the durable RF5 evidence directory remain unstaged. No actual project operations, discovery, registry/ID work, subagents, push, merge, source-trust flags, or release-guard changes.

## Exact correction

The schema2 reader now requires exact endpoint and saved-value keys (`primary`, `final_risk`, `D`), an integer declared N equal to configured fixed N, every saved vector's length equal to configured fixed N (including missing/failed endpoints), and each present Student-t interval's integer n and confidence equal to scientific configuration. These checks precede saved-sample loading and statistical recomputation.

The standalone schema2 audit separately applies its own .95 confidence and declared planned-N contract. It recomputes Student-t intervals at the fixed .95 value instead of accepting the saved interval's confidence as authority. Even when the optional original values argument is absent, the saved Student-t n/confidence must match plannedN/.95. When values are supplied, their endpoint keys, dimensionality, planned positions, and missing status are validated before conversion. A missing endpoint cannot conceal a fully finite vector, and a completed endpoint cannot silently contain a missing/failed value. The missing/failed scalar classification matches the existing numeric producer; vectors remain full length.

`_validate_results_first_endpoint_inputs` is a bounded-state reader preflight shared by the typed reader (configured authority) and standalone audit (.95/plannedN authority). No resampling, quantile, Student-t kernel, seed-map, chunk format, journal, continuation rule or legacy schema/algorithm changed. No sample storage implementation changed, so its unchanged module was not rerun; the covering two modules include real owner/receipt/readback integration.

## Regression evidence

Four focused regressions use valid temporary results-first fixture contexts and genuine retained chunks. The typed-reader cases first create a real owner-bound inference2 receipt, copy its decoded payload, mutate only intervals/values/keys, republish an immutable rehashed inference2 receipt, and invoke the actual `read_receipt(..., 'trajectory_inference_v2')` numerical reader. Both reported mutations are covered: recomputed confidence .5 with configuration/bootstrap .95, and three saved values/recomputed n3 while configuration/planned/bootstrap N remains2. Independent standalone audit cases also exercise both mutations with and without the optional values argument.

Additional cases cover extra/missing endpoint or values keys, shorter/longer missing-endpoint vectors, finite vectors labeled missing, and a completed endpoint supplied missing values. Valid full-length missing endpoints continue to pass. No trust guard is patched; the typed mutation reader runs under an RNG sentinel.

All test commands used the locked `.venv/bin/python` with:
`PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`.
Each command kept ALL source/tests frozen through process exit. The wrapper separately hashed all87 scientific source/test paths before and after each command; metadata records equal hashes. GREEN focused and covering commands have the same canonical source digest `6af930821de16c43e98c854777f2975862e0c16deadb2d781202a03e8655a7c8`, which also matches every committed source byte.

### fix1-red

Exact command: `.venv/bin/python -m unittest tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests.test_schema2_audit_binds_student_t_confidence_and_saved_denominator tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests.test_schema2_audit_checks_missing_endpoint_vectors_against_fixed_n tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_typed_reader_rejects_rehashed_confidence_and_denominator_changes tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_typed_reader_binds_missing_endpoint_vectors -v`

Raw log: [rf5-logs/fix1-red.log](rf5-logs/fix1-red.log); full metadata: [rf5-logs/fix1-red.log.meta.json](rf5-logs/fix1-red.log.meta.json). Exit=1; wrapper elapsed=5.554529333s; unittest=4 tests/4.982s; result=`FAILED (failures=16, errors=3)`. All87 source/test files unchanged during command: `True`. Source digest: `603ba1f184910cadae7e6288df50eb2458cf8b1aeddad3b71565840b2922b947`.

### fix1-focused-green

Exact command: `.venv/bin/python -m unittest tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests.test_schema2_audit_binds_student_t_confidence_and_saved_denominator tests.test_trajectory_analysis.ResultsFirstTrajectoryAnalysisTests.test_schema2_audit_checks_missing_endpoint_vectors_against_fixed_n tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_typed_reader_rejects_rehashed_confidence_and_denominator_changes tests.test_trajectory_protocol.ResultsFirstInferenceReceiptTests.test_typed_reader_binds_missing_endpoint_vectors -v`

Raw log: [rf5-logs/fix1-focused-green.log](rf5-logs/fix1-focused-green.log); full metadata: [rf5-logs/fix1-focused-green.log.meta.json](rf5-logs/fix1-focused-green.log.meta.json). Exit=0; wrapper elapsed=3.197296125s; unittest=4 tests/2.648s; result=`OK`. All87 source/test files unchanged during command: `True`. Source digest: `6af930821de16c43e98c854777f2975862e0c16deadb2d781202a03e8655a7c8`.

### fix1-covering-green

Exact command: `.venv/bin/python -m unittest tests.test_trajectory_analysis tests.test_trajectory_protocol -v`

Raw log: [rf5-logs/fix1-covering-green.log](rf5-logs/fix1-covering-green.log); full metadata: [rf5-logs/fix1-covering-green.log.meta.json](rf5-logs/fix1-covering-green.log.meta.json). Exit=0; wrapper elapsed=50.001099042s; unittest=60 tests/49.356s; result=`OK`. All87 source/test files unchanged during command: `True`. Source digest: `6af930821de16c43e98c854777f2975862e0c16deadb2d781202a03e8655a7c8`.

RED recorded16 acceptance failures and3 unhandled key errors across4 tests; these were the expected missing validation behavior, not acceptance evidence. Focused GREEN passed4 tests; covering GREEN passed60 tests. No failed intermediate GREEN attempts occurred. `git diff --check` passed.

## Self-review and remaining scope

Reviewed the entire four-file fix diff against I1: scientific authority comes from config or the standalone .95/plannedN contract; saved evidence never chooses confidence or effective N; early checks allocate no coerced vectors; missing-data branches retain the full denominator. Legacy `audit_resamples` logic and original numerical producers remain unchanged. All87 manifest entries were checked against `git show HEAD:<path>`. The original report content and raw logs were preserved, and this section was appended rather than replacing them.

No new concern from I1 remains known. The already documented mandatory common-inventory boundedness follow-up and RF6/RF7 protected/qualification integration remain unchanged release dependencies. Fresh scoped re-review is controller-owned.

Pre-append report SHA256: `37eb2a45bf09f0209507a9444eba0b97ed2730e72a5015446edc64821623ff20`.
Original87-file manifest file SHA256 (preserved): `5e8bf74c033df25a653e96902afa7548e096759b795faee09c483495aff6d40d`.
Updated full committed source manifest: `task-8-results-first-5-fix1-source-manifest.json` (distinct path; original manifest unchanged).
Updated scientific source digest: `6af930821de16c43e98c854777f2975862e0c16deadb2d781202a03e8655a7c8`; files=87.

```json
{
  "bootstrap_smoke.py": "ecbb86c11083713ea7c93c9a7f06dc4897951120e0e57968a2298601c860fa94",
  "pyproject.toml": "80a36764a32bd5074d95c85d38550a692df7b1a74c4d2766839736979dc55c66",
  "src/rilo/__init__.py": "3a71301fc412c8bf7a31fdce8b721f5de7e9dd071cb8a22dce4be1e58e63b8b4",
  "src/rilo/__main__.py": "26a2916ee9770b94e4d792b4ac29aae9997b1de55fe994452847c2f96c5c7519",
  "src/rilo/analysis.py": "184ce73de7cd82d1f0aae86297d0a08c3ba8b9e4e8d526df16eaf92cf05dc0ee",
  "src/rilo/artifacts.py": "00b37b5c45b5113c5b10aa32a55d0f444da7c6f97b510b0113032491ecebed10",
  "src/rilo/bootstrap_samples.py": "60f1dbd3fed7ae492bdf54cf45d5fbe8efe1f1d50a0faadf8e954cd17e57c698",
  "src/rilo/case_failures.py": "051e7d26a5b9f024bd801514f58e291199694d09fb72dd9b3c67f3f9aef0e69e",
  "src/rilo/circuits.py": "7a2d01b910112206058cf9788461858f7de4c8077e4d9ad970323df5501d7979",
  "src/rilo/configuration.py": "1ccd923948d83f21555d55b315275f8adc8f2306f6a0b0b32eb704b8a20688a4",
  "src/rilo/context.py": "89479850195820d5273b6b8b5513e6458bbf6bbad69fec49dfc307fedc0ecfd8",
  "src/rilo/environment.py": "ab6b98106fbdd4e9e34ff9ad4d6706d2aebbadd33495ae6d5a951d30e2c1cb53",
  "src/rilo/execution_policy.py": "0fc41532462b9bf1a61d43742f6fefc306c49183a215c9e401854a8b929727a3",
  "src/rilo/generators.py": "e82435c5f594e9352f40490c9138d9cb7c3dcd8c7bd58d6af15c0a9e86788738",
  "src/rilo/integrators.py": "bc8dc330917aa86e53fb80cb196411b3f717814d23e2e94e3ec97654a3d612de",
  "src/rilo/metrics.py": "96fb90c100e71d97827c9f65432ff6b2a0c3c92ee12837760d10dde02d2b3372",
  "src/rilo/profiling.py": "b493245aff386996ce8d0770f507e02431b33e6aa353ab1a0bec55daa67f9428",
  "src/rilo/protected.py": "b42071377c532ec1e84a6af2c4398cf3d93259f5b78a6c3404d275190bfc42fd",
  "src/rilo/provenance.py": "82a9f5c308e90ed02aabf4b0b20b0190e7fdee117875674b06f978a9a6095020",
  "src/rilo/report_figures.py": "249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735",
  "src/rilo/report_operations.py": "d2b385dbd1550b8484f9b8b2c379853d00f1c719a3ebeebcc683b284d456f192",
  "src/rilo/reporting.py": "48ae6b1b501d135e7744fc229a88669e5df90be7d4d6c298611bd62248df8756",
  "src/rilo/resource_provision.py": "29f32eeb5274471be6e5c4ea5643e19aa934a15367e12852c80000833c0ea5da",
  "src/rilo/robustness.py": "3c166a41ca94fa25d7dbff803fd75fe52c495b953368993572de85af507143e7",
  "src/rilo/rules.py": "4a336c0e1846c3dd97d4f81960a212e4245db6d43249bd1175508d7d69e2fa21",
  "src/rilo/runner.py": "5aefea0fcc632ff38a44e009f96b20f0436df8c79bc6a02145765121e1bbb1c2",
  "src/rilo/study.py": "e66e76f1f7fa4e63bed1fba234e3fd63d8edf541d949121a194a9005cf5de570",
  "src/rilo/trajectories.py": "76987a25e4ef84e9e958dee683fd4ac0661935073042128a9b06c5ec331410f8",
  "src/rilo/trajectory_analysis.py": "c0a034e5d5134041fc83dc6da1f605a7d1009f01458e0a5b764f8e18de483b08",
  "src/rilo/trajectory_artifacts.py": "23514b1c8353636ba80f3a7a81347fec210b8ceb61d5f2f14ba7871e8f64ea30",
  "src/rilo/trajectory_config.py": "825cec104d54d758b51b67ff109217c2581523abe38d2b415eee7fd6582b2039",
  "src/rilo/trajectory_engine.py": "609e9b31f80e9d285c5c00f0b128d084cd04865c55c1b3dfc470cf3f5ed95daf",
  "src/rilo/trajectory_evidence.py": "74140b0f1afe7abfedd5d19c18e948d8f4785aed257bab78b0927d673245b909",
  "src/rilo/trajectory_execution_scope.py": "a98dd4a6b5f240fdc7213057d04f216c40ef9f8ab9820d4e5eb1f7e4f7e8394e",
  "src/rilo/trajectory_figures.py": "4dba2a49e3a993f1e63007c359e453f13e6fc25051e762a42c7a30d6e6eccc3d",
  "src/rilo/trajectory_native.py": "f5ebdb175ea1d233af63be537a0586594dbcf5efd9127524b457d4812c61c85e",
  "src/rilo/trajectory_oracle.py": "4c422814d0f03042c977b2107f066fb3ef70032b39c43123e4dee9d95cb2bbd4",
  "src/rilo/trajectory_oracle_operations.py": "4d9938343b82690b61cef38444a611d92ea528e1a67fa296651ea3e81d63831e",
  "src/rilo/trajectory_profiles.py": "058482127ffd6be43b8a73dd4543e78a5ccc94021fb4b60547b7280fa9c3775f",
  "src/rilo/trajectory_protocol.py": "7efe36f3b0c9345e55a31dd44e01b4d0e717480a507fc7809dcfc38713b8b414",
  "src/rilo/trajectory_recovery.py": "ab26a66ab855213b8c4482812b30e3351b109082592665175ea9c1c4c01dd259",
  "src/rilo/trajectory_report_inputs.py": "f84afef9f31ec349c4566de49fcd0d56f51a6512ec27a6f446ee055a4a735119",
  "src/rilo/trajectory_report_read.py": "8c4082f09bac660daa21d22d0be07cd60fac39d9c036ff0614bcf11d296f92a7",
  "src/rilo/trajectory_reporting.py": "6607884f0aa0f45ade90211240fd57e72a9e1eb36536fadc5de84074917ef168",
  "src/rilo/trajectory_state.py": "75d497064eab4e707d06e49916446e18fc9ee6e3624753f9bca12e485e005c34",
  "src/rilo/trajectory_steps.py": "217b26fe5708f3f032a298e92d84c9b28d1e26ad64b859fac179b8526020d034",
  "src/rilo/trajectory_tasks.py": "31cbd63558642a3ee54db6b003bbf6de2e68e9756f5d42c31b1abff9112386ca",
  "src/rilo/trajectory_tuning.py": "0b62b002059b4bf103f531b9a376c62630e4e25408ea2283d491f786b313713d",
  "src/rilo/trajectory_unfinished.py": "456ff7de6a3450f4cd1a2962a5ca9af12931d050b0f9839f32f773ad404af104",
  "src/rilo/tuning.py": "97989159975a10eb63483bceb0479ffc3150b8bb21fc1f723de5deae9ba08f89",
  "src/rilo/validation.py": "32afb2d34a42e08b09321fcf02bc3facde634e751ca8555f2cc43d4f189e9305",
  "tests/__init__.py": "7f88a9c9df94e9801b7cfd3601596bcafaefdd6265d9386038bf6d918e5877eb",
  "tests/test_algebra.py": "441b63099c7defd0682399a5d961b4f0c79aadb44d294d0a828741ad065404fd",
  "tests/test_analysis.py": "5f38bae87ed0f6bd453526d38cd6509d37c47b86c668104c815b7da6ae527f6e",
  "tests/test_artifacts.py": "400688f14cfddf224a9dfaf94253838f08508cd3ed867ef6c0ae1ecc03631537",
  "tests/test_bootstrap_samples.py": "d7711346e546b9f1a9049da62bfcb11574cee1d6b4438e37da1b817b0902056f",
  "tests/test_circuits.py": "f200792e92cb5bb46e79f067fcb4d294d406ae664bcade30a738353d730f584c",
  "tests/test_cli.py": "cd23d26a13a06a40860fb6e0bd56a7c175058b8ccf5488392c549fb1675b5529",
  "tests/test_confirmation.py": "120737a687d8d59d6cd5a1528eeee7ca2ca23c53e47a62f58753444ac42ea2c3",
  "tests/test_controls.py": "964511d47c4523d6954844b7ee09e09578d6c2963cb21f9efc219de9cb5509ca",
  "tests/test_environment.py": "8f0365640d8a079725e87749a4ca2c632b7ede80fa5afb89cb56bdaec56b7513",
  "tests/test_execution_policy.py": "5e156fb7bce71ae89dcc8be3504f5faadaf81d96e3fac4c63b260d09320a9c0b",
  "tests/test_freeze.py": "722f5ab1bb52e15b2dc3ec4435e0b85a2d11df311779db3eab8b1c894fdc427a",
  "tests/test_generators.py": "c6c1780ea12c5f3122a6292b08d9e397b02a1e4595463295e281790c62182ba3",
  "tests/test_gradients.py": "62ae1c33e59b71aa2aa4e66eb841dd0bb3c96f60704797c3304dfcc0e9f1163b",
  "tests/test_integrators.py": "a456ed05fd830b40f63f6592b038952efaae306052dd46a343bd76d0645e6719",
  "tests/test_metrics.py": "cee972676e54efd730c8a2bb7d0e52ad0f2737beaaf037cce4a8544001f0ba10",
  "tests/test_reporting.py": "a903ebd6368fc3a28c0560a01c1348e7b20e89f2c26cb57a10d0faf9b2ee6d9e",
  "tests/test_resource_provision.py": "a6f19fd616d426475e015ea76ff67f53e149003930d8e522717cc83d9f999fec",
  "tests/test_results_first_execution.py": "64a059b0f4a7df3e0667039dcd16836dcf9735aeb20430662e7b8e6a06e5fa05",
  "tests/test_resume.py": "f485e437fae4577514653d54ee0d7e33cabce6771de353ce0537744ef28bb02e",
  "tests/test_robustness.py": "521ef25fa4f4f403142e56d4a14c550f0ca2c1c577ea49c17f57024748a14e57",
  "tests/test_rules.py": "499784885abc4c5661294ef93fa8686649ce5fdaeaf9da79b88811a9a14736d1",
  "tests/test_runner.py": "2b2f613e48f5c84f4bc8a16bc7e92efa86ef72c21ce7132770313c8958763cde",
  "tests/test_study.py": "14b5e75b13c424b9eec377bc8e5295fdb81730b6d9110703b5b35a31213515e8",
  "tests/test_trajectories.py": "7c6611e8f05a60a4c57ee763fa59a4f9a3e1b294315687a5e4a52cb8b8ed9f5e",
  "tests/test_trajectory_analysis.py": "7106d8aee329ae83351606a9c963bfb131474092e4ecc3b69f9f54e068c19327",
  "tests/test_trajectory_artifacts.py": "dc2ec3b86c2605d9d1e14f195385802122128701ff4941633153de78a8e1eb8d",
  "tests/test_trajectory_config.py": "c0cc2eb1ac6da1ac11eeabd72ed99cb989a99aac6dcb6b43d8da229b5f3f0b55",
  "tests/test_trajectory_execution_recovery.py": "f890709648637087af0bf3ae43c27cf8e613079371fe88be1d59dd6b1179be06",
  "tests/test_trajectory_native.py": "fedde3e58ab4b4241fd13f2da16b968eda9d5be032ecad8e04bb1bb784c07353",
  "tests/test_trajectory_protocol.py": "29dfe409462fad4d81cde08b6e441c5d5297739d88c11fbc5fcf12b5dc09d8f1",
  "tests/test_trajectory_report_read.py": "0e154530b7e9c504725de358d3233f31ec75739ad3acace1db78ccfb3a6a78ff",
  "tests/test_trajectory_reporting.py": "68a1c104e3c0deb64c9f9c4013636358cf40be5b669c197c280fbb349fda90c0",
  "tests/test_trajectory_steps.py": "b667831cbeb37f845dd5957f3393fcc0c52f48e0ff9c9baa7ba109a5bb479611",
  "tests/test_trajectory_tasks.py": "13b48d195cfa2ccfda68107948765dd80bebb9ecb267f59a00bcf9902accc634",
  "tests/test_tuning.py": "801f0f95b90e4fa6cfe97a5692e4e29f1db7647b5c2f9291907235633f8b926b"
}
```
