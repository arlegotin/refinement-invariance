# Refinement-invariant learning: research PoC specification

Execution policy revised 2 November 2026: complete the prescribed work and scientific resolution criteria under the [results-first design](2026-11-02-results-first-execution-design.md) and [plan](../plans/2026-11-02-results-first-execution.md). Runtime forecasts and measurements are observational; old sealed evidence remains governed by its recorded historical policy.

**Date:** 1 November 2026
**Status:** Implementation independently reviewed; actual development, matched frontier and stress complete. The predeclared no-candidate branch omits redundant pilot/seal/protected inference. Artifact audit and independent regeneration passed; conditional training was not admitted. See the implementation plan and execution summary for outcomes, the authorized post-study fixture/presentation amendment and scientific scope.
**Branch:** Use the current branch, as requested.
**Inputs:** [research blueprint](../../blueprint.md) and [original mathematical notebook](../../Refinement-Invariant%20Learning%20Obstruction.ipynb).

## 1. Intent and evidence boundary

Build a reproducible theory-and-diagnostics package for researchers studying learning through rewrites of linear operator circuits. The central question is how a shared local learning rule can preserve the represented operator's velocity when an invertible factor is split and its learning mass is conserved.

The blueprint already selects this direction. This specification turns that selection into engineering contracts and acceptance gates. The notebook supplies the original classification, obstruction, sharp construction, degree bound, slowdown, and exponential identity. Blueprint §§3.5–3.9 add the identity-insertion strengthening, quantitative relaxation, adverse split, and contextual controls. Proofs remain mathematical arguments; numerical checks supply consistency evidence.

Source SHA-256 values:

| Input | SHA-256 |
|---|---|
| `docs/blueprint.md` | `3c2e3141fae888a8255f62331b7a8c08c7800afb2b403b6e6e54471d519d86c1` |
| `docs/Refinement-Invariant Learning Obstruction.ipynb` | `a50d87b15fcaa3a9d4bf7bb49cc18844750fe1f697c461ff5eea3e9510cc8758` |

The blueprint's previously executed Linux checks are inherited evidence, not new runs by this project. Saved notebook outputs cannot stand in for reproduction. The present documentation task makes no new execution, M3 Max performance, literature verification, priority, or optimizer-superiority claim. External-source assertions retain the blueprint's inspection dates and limitations until independently checked.

## 2. Goals, exclusions, and approaches

### Required outcomes

1. A self-contained theorem note and independent executable checks of all primary notebook results and the blueprint's quantitative extension.
2. A reliable measurement harness that detects both known equalities and deliberately invalid controls.
3. Fair development selection among strong local baselines, followed by a frozen general-rewrite evaluation when resources and a distinct candidate justify it.
4. Resumable, auditable artifacts from which the final report can be regenerated.
5. An explicit positive, negative, replication, or inconclusive conclusion for every pursued claim.

### Exclusions and failure criteria

Rectangular/singular factors, rank changes, nonlinear layers, a production rewrite engine, sparse or butterfly performance, and the notebook's secondary gate-word Hessian theorem are separate projects. No external dataset, remote compute, paid API, or accelerator is needed for the required path. Training trajectories are conditional (§11).

The project fails its scientific purpose if it rewards zero updates as invariance, hides the adverse split, tunes on protected results, deletes failed cases, presents contextual methods as local, or presents an old metric formula as a new optimizer. A negative empirical result is a valid completed study.

### Approaches carried forward from the blueprint

| Approach | Tradeoff | Decision |
|---|---|---|
| Theory plus quantitative diagnostics | Tests a precise local-information obstruction with small matrices; application value remains unknown | Selected by blueprint §§1 and 4.3; implement this scope |
| Develop a contextual optimizer | Can escape the obstruction, but established contextual methods and anchor/collapse controls already occupy much of the space | Use exact constructions as correctness/cost controls |
| Start with broad training/structured-model benchmarks | Could address application value, but introduces workloads, state transport, and integrator confounds before the mechanism is validated | Admit only through the conditional gate |

No new user choice among these directions is assumed. This is a full project specification using the blueprint's existing choice. Engineering decisions introduced here are labeled in §12.

## 3. Global constraints

The following lines are also copied into the implementation plan.

- Use the current branch; make meaningful commits at independently verified milestones.
- Use real, square, invertible factors; the main theorem has n >= 2, with n = 1 as a control.
- Use CPU float64 as the reference; local rules receive only their factor, local gradient, and fixed method configuration.
- Use unweighted positive directions F; apply the negative sign and positive mass exactly once in represented velocities.
- Preserve total mass 1 in experiments and use one immutable old-gradient snapshot for every simultaneous trial.
- Use NumPy, SciPy, and standard-library unittest for the required path; lock the discovered native environment before scientific execution.
- Use master seed 20261031 and namespaces development=1, pilot=2, confirmatory=3, robustness=4, timing_order=5, trajectories=6, bootstrap=7.
- Use the 270-stratum, 810-case-per-suite main population and suite index as the independent statistical unit.
- Never drop planned failures or report a zero-rule stall as an invariance success.
- Preserve source/configuration/dependency/environment provenance and exactly-once completed-suite accounting across recovery.
- Keep training, large-scale measurements, and practical optimizer claims conditional on their declared gates.

## 4. Mathematical contracts and fixtures

Write `W=A_1...A_ell`, `P_i=A_1...A_{i-1}`, `Q_i=A_{i+1}...A_ell`, and `G_i=P_i.T @ G @ Q_i.T`. For a two-factor split `W=B @ C`, positional mass fraction `t` belongs to B. The positive-update residual is

\[
R_F=F(BC,G)-tF(B,GC^\top)C-(1-t)BF(C,B^\top G).
\]

The velocity difference is its negative. All tests and records name which sign they use.

### M1: original theorem package

With `H=A.T @ G`, `p_k=tr(H^k)`, exact continuous local compatibility gives

\[
F(A,G)=A\left[\sum_{k=1}^{n}a_k(p(H))H^{k-1}\right]^\top,
\quad a:\mathbb R^n\to\mathbb R^n\text{ continuous}.
\]

Universal descent is equivalent to `a(p)·p >= 0` for every real p. It forces `a(0)=0`, hence a zero update whenever H is nilpotent. The companion/Newton recursion, density of cyclic matrices, extension to noncyclic matrices, and coefficient uniqueness must be included in `protocol/theory.md`; do not substitute numerical evidence for these proof steps.

The matching rule is `trace_K(H)=sum_{k=1}^n tr(H^k)*(H^{k-1}).T`, `trace_rule(A,G)=A @ trace_K(A.T @ G)`. Its pairing equals `sum_k tr(H^k)^2`. The minimum polynomial degree is `2n-1`; local Lipschitz regularity near the Jordan witness yields `q(epsilon*P)=O(epsilon^(2n))`, with exact matching value `n^2*epsilon^(2n)`. Continuity alone proves a zero vector field, not ODE uniqueness. Direct trace powers cost O(n^4).

At `W=I`, `N=E12`, `T=I-N`, the quadratic loss is `0.5`, the trace update is zero, and dense GD with eta `0.1` has loss `0.405`. Check this with exact triangular fixtures; rotated nilpotents require a floating-point error audit rather than exact-zero eigenvalue tests.

### M2: finite-step identity

Simultaneous old-gradient updates `A_i^+=A_i exp(-eta*m_i*K(A_i.T @ G_i))` must reproduce `W exp(-eta*K(W.T @ G))` at total mass one. Test depths above two, unequal masses, and both determinant components. A refreshed-gradient sequential implementation must produce a detectable counterexample. Exact compatibility does not imply unconditional finite-step loss decrease.

Define `C(X)=solve(I-X/2,I+X/2)`. The exact scalar witness `C(-I/2)=3I/5`, `C(-I/4)^2=49I/81` must expose Cayley's failed semigroup identity.

### M3: identity-insertion strengthening and sharp relaxation

The theorem note must show that requiring both identity insertions at one fixed `0<t<1` implies full compatibility. With prescribed `K(H)=F(I,H)`, set `U=A K(A.T @ G)` and `V=K(G @ A.T) A`.

For equal masses, the best worst two-insertion defect is `||U-V||_F/4`, attained by `(U+V)/2`. At fixed positional t it is `t(1-t)||U-V||_F`, attained by `(1-t)U+tV`. The midpoint's worst value over both orientations and all positive allocations is `||U-V||_F/2`; these are different experiments.

For `K(H)=H`, use `F_sym=(A A.T G+G A.T A)/2`. At `A=diag(1,1/kappa)`, `G=E12`, kappa in `{1,2,10,100}`, its equal-mass defect is `(1-kappa^-2)/4`; GD and either one-sided rule have twice that worst defect. Include the finite-gain lower bound of blueprint equation (17) and its assumptions in the theorem note.

### M4: mandatory adverse general split

At `B=diag(1,2)`, `C=diag(2,1)`, `G=E12`, `t=0.5`, GD has zero residual and raw symmetric metric has residual `1.5*G`. Independently check

\[
R_{sym}=\tfrac12\{tWW^\top G+(1-t)GW^\top W-BB^\top GC^\top C\}.
\]

Every final report includes this counterexample. Its removal by scalar normalization is a reason to compare normalized variants, not a general superiority result.

### M5: context and diagnostic controls

Required local calibrated methods are GD, left metric `A A.T G`, right metric `G A.T A`, symmetric metric, and nonnegative simplex blends `(w0,wL,wR)`. Compare raw and scalar-normalized forms, dividing by `||A||_F^2/n` without hidden epsilon. These give eight fixed nominal comparators plus searched blends; record duplicates.

Separate witnesses are trace rule and central `tr(A.T @ G)*A`. Required invalid controls are zero, ascending-compatible `A @ G.T @ A` (pairing `-2` at an identity/skew witness), and Cayley.

Required contextual controls are dense-flow `P_i^-1 G Q_i^-1` (output velocity `-G`), one-suffix-metric control (velocity `-W W.T G`), exact anchor finite step (product `W-eta*G`), and cheapest admissible collapse/update representation. Implement the one-metric control through both factor solves and explicit `R_i=Q_i Q_i.T`; log the Gram conditioning penalty. One SPD metric is sufficient, with no minimality claim. Use solves, never hidden pseudoinverses or damping.

## 5. Package and information architecture

Create the package directly at repository root; the blueprint's `refinement_learning/` tree denotes this project, not an additional nested checkout. No package exists today. Proposed module responsibilities:

| Files | Responsibility |
|---|---|
| `pyproject.toml`, `requirements.lock.txt`, `bootstrap_smoke.py` | Discover a native interpreter, install/lock binary dependencies, and run independent bootstrap algebra |
| `src/rilo/environment.py`, `__main__.py` | Capability/provenance collection and strict CLI dispatch |
| `src/rilo/circuits.py` | Validated circuits, immutable snapshots, local gradients, represented velocities, split/merge events |
| `src/rilo/rules.py`, `context.py` | Strict local directions and separately registered contextual adapters |
| `src/rilo/integrators.py` | Old-gradient exponential, anchor, and conditional trajectory proposals |
| `src/rilo/generators.py`, `metrics.py` | Frozen population, deterministic RNG, metrics and status semantics |
| `src/rilo/artifacts.py`, `runner.py` | Atomic suite store/recovery and phase orchestration |
| `src/rilo/tuning.py`, `analysis.py` | Development-only selection, freeze validation, suite-level inference |
| `src/rilo/reporting.py` | Regenerable report, tables, static figures, claim-to-evidence audit |
| `protocol/`, `configs/`, `data/manifests/` | Proofs, claims, source ledger, amendments, decisions, phase definitions and IDs |
| `tests/` | Independent algebra, gradients, controls, generators, metrics, tuning, inference, CLI and recovery checks |

Add `artifacts.py` to keep recovery logic separate from experiment scheduling. Generated `runs/`, report tables/figures, and environments are ignored by git; commit source configs, protocol definitions and a concise final findings note. Store artifact locations/hashes in the report. Tests use temporary directories.

`Circuit` owns copied finite float64 matrices and positive masses summing to one. Reject empty circuits, mismatched/non-square shapes, singular/nonfinite factors, and invalid masses. Do not silently normalize invalid input. A snapshot copies arrays, sets them read-only, and stores tuples of prefixes, suffixes, local gradients, W and global G; freezing a dataclass alone is insufficient. Prefix/suffix lists have length ell+1 with identity endpoints. A rewrite validates B,C and `B@C` against the old gate under the recorded numerical policy, preserves the global product and mass, and returns a new circuit plus event; it never mutates its source.

Local adapters receive `(A, local_G, fixed_config)` only. No snapshot, global gradient, output-dependent normalizer, depth, or state is available through the API. Contextual adapters explicitly declare access and computation. A rejected trial cannot alter input factors, snapshot, accepted state, or RNG progression.

## 6. CLI and numerical acceptance

Implement the blueprint commands: `discover`, `verify-theory`, `validate-harness`, `baseline-checks`, `run --phase ...`, `freeze`, `analyze`, `confirm-replication`, `report`, `audit-artifacts`. The plan defines exact APIs and config schemas. Exit codes are `0` completed/valid, `2` invalid invocation/config/freeze, `3` integrity failure, `4` scientifically unresolved numerical/resource gate. A valid negative result exits `0`. Per-method failures are recorded as terminal rows; they do not erase a completed suite.

Freeze/config validation rejects unknown keys, nonfinite numbers, missing required fields, and incompatible phase data before consuming protected seeds. All file formats carry `schema_version=1`. Serialize JSON with `allow_nan=False`; use null plus status/reason for undefined metrics.

Small well-conditioned algebra fixtures use `rtol=1e-11`, `atol=1e-13` unless a fixture states a stricter exact/absolute assertion (blueprint §5.4). Record absolute and scaled errors `||X-Y||/max(1,||X||,||Y||)`, plus a sum-of-term-norms denominator when cancellation matters. Condition sweeps require a separately frozen, dimension/operation/conditioning-aware error policy. A failed equality is diagnosed through independent algebra or selective higher precision; never enlarge a tolerance to make it pass. Gradient checks retain a centered finite-difference step ladder.

## 7. Population, metrics, and selection

### E1: random population and RNG

Implement blueprint §6.4 exactly: dimensions `{2,8,32}`, two regimes (independent B,C; independent W,S with B=S and C solved), nine ordered prescribed-condition pairs from `{1,2,10}^2`, five gradient families (dense, symmetric, skew, trace, rank-one nilpotent), and masses `{0.1,0.5,0.9}`. This is 270 independent base strata and 810 evaluated case/mass combinations per suite index, per method. Average masses equally, then strata equally.

Generate orientations with independent sign-corrected Gaussian QR draws; endpoint log singular values are ±log(kappa)/2, interior values are uniform, positions permuted, and log scale uniform on `[log(1/2),log(2)]`. For kappa=1 all logs are zero. Normalize gradients to Frobenius norm one, logging zero-norm redraws. Record prescribed and realized conditions; the derived C can reach condition 100 without rejection. Stress populations remain separate.

Copy blueprint §10.1's exact `SeedSequence`/PCG64 seed-word order and validation. Stable stratum IDs follow the listed dimension, regime, ordered-pair and gradient-family order; mass IDs map 0→0.1, 1→0.5, 2→0.9. Allocate integer run/replication IDs in a single-writer registry before drawing. Base seeds have mass slot zero and are independent of methods/timing; timing and bootstrap use their own namespaces. Persist maps and seed material. No process `hash()` or shared mutable RNG may determine cases.

### E2: metrics and failures

For positive output directions P,S, primary empirical `r=2||P-S||/(||P||+||S||)`. Also retain absolute defect, defect/||G||, angle, pairing, descent cosine, gain, speed, local update norms, conditions, time, and memory for both representations. Do not confuse this r with the deterministic absolute minimax defect.

Both directions zero at nonzero G means `r=null`, status `stall`; one zero means `r=2`. Zero G is a named fixture excluded from positive-gradient aggregates. Ascent, nonfinite results, solve failures, and unresolved arithmetic have explicit status/reason. Use the blueprint failure codes: `IMPLEMENTATION_INVALID`, `NUMERICAL_UNRESOLVED`, `PROXY_INADEQUATE`, `RESOURCE_BLOCKED`, `HYPOTHESIS_REJECTED`, `NO_ADVANTAGE`, `INCONCLUSIVE`, `SUCCESS_NARROW`. A failure in either primary method on any planned main case blocks an unqualified superiority conclusion; conditional summaries retain planned denominators and failure rates.

### E3: development selection

Use the same development cases/objective for candidate and all eight fixed comparators. Search both blend families on simplex lattices q=8,16,32,... and SLSQP from fixed weights, previous distinct optima, and lexicographically first representatives of local-minimum plateaus. Cache component parent/split/residual 3×3 Gram matrices; verify cached objectives against direct matrix algebra.

Freeze `tau_tune` and its numerical/sampling justification before confirmation. Two consecutive refinements with local search improving by less than `tau_tune` stop the search. Continue the prescribed refinements until that scientific resolution criterion holds; record best-found results and any unresolved numerical or scientific error without treating elapsed time as a completion condition. Within `tau_tune`, break ties by fewer dense products, fewer nonzero weights, raw before normalized, then lexicographic weights. If candidate equals the selected fixed comparator, omit the redundant superiority test. The optional lattice certificate in blueprint §6.2 is an extension, not an acceptance gate.

## 8. Protected inference and protocol freeze

Pilot suites estimate paired-difference SD, numerical noise, and resources. Roughly 14 suites is a starting calibration; an SD bootstrap interval determines whether that estimate is adequate. The run config must record the chosen SD-precision criterion, runtime forecast, prescribed tuning work and resolution criteria, `tau_tune`, and interval half-width target h; these are prospective engineering/research choices, not constants invented from protected outcomes.

The freeze binds generator source/maps/weights, method configs and selection trace, primary comparison, independent unit, fixed N, interval method, failure policy, memory/storage limits and timing measurement boundaries, seed IDs, source revision/tree hash, dependencies and environment. It fails closed on missing fields. Allocate N>=2 using an upper pilot SD estimate and iterated Student-t quantiles until the planned half-width is <=h; record a precision-versus-compute curve and any inconclusive decision grounded in the declared precision policy or demonstrated physical constraint, never an elapsed-time allowance.

Compute `d_j=r_candidate,j-r_comparator,j` from whole suites. The primary 95% paired-t interval and mandatory whole-suite percentile-bootstrap sensitivity interval are both reported. Independent bootstrap batches continue until endpoint Monte Carlo variability is below h/10; record batch counts and an explicit unresolved precision status if the declared scientific resampling policy cannot achieve it; elapsed duration cannot truncate the required batches. Identical observed differences get an explicit degeneracy label. Opposite conclusions from the two intervals withhold a robust superiority statement. No favorable early stopping, best-of-interval selection, or method-specific valid subsets. Other comparisons are exploratory unless prospectively multiplicity-adjusted.

Changing source, definitions, population, metric, information access or protected-analysis rules after inspection requires an append-only methodological amendment and fresh linked confirmation. Neither an existing freeze nor old measurements are overwritten.

Seal the production protocol only after all required scientific execution and analysis code passes its tests. Earlier freezes are temporary test fixtures. To avoid a circular dependency between committing a protocol and freezing its source revision, use an authoritative source-tree SHA-256 over a sorted path/content manifest of `src/rilo/**/*.py`, `tests/**/*.py`, `bootstrap_smoke.py`, and `pyproject.toml`; bind configs, protocol payload, dependencies and environment through their separate hashes. Record the actual git revision as additional provenance. Protocol/report-only commits do not change the scientific source hash. Source-tree changes invalidate reuse of a freeze for new computation; they never erase the old run. Audit historical artifacts against their recorded source manifest/revision, rather than silently attaching them to current code.

## 9. Persistence and recovery

The unique row key is `(run_id, replication_id, phase, suite_id, case_id, method_id, mass_id)`. A canonical completed suite contains exactly the expected row-key set, including terminal failures and nested timing repetitions, with no pending entries. A completed suite is one statistical observation regardless of its row count. JSONL is a regenerable export.

Use one writer per run and immutable completed-suite JSON plus a hashed manifest. Publish referenced arrays first with dtype/shape/hash, then fsync a same-directory temporary suite and atomically rename it, then fsync/replace the manifest. Record directory-fsync limitations. If the final suite already exists, validate/reuse it; never overwrite it. Conflicting keys, corrupt/missing referenced arrays, or inconsistent provenance are integrity errors.

Recovery must handle temporary writes, suite-published/manifest-not-updated, and interrupted manifest replacement. Validate canonical finals and adopt or reconcile each suite exactly once. Partial working rows add zero completed observations. Checkpoints retain factors, masses, state, RNG/iterator position, accepted step/time, rewrite position, timings and all hashes. Recompute W and derived caches on resume. A changed environment requires differential smoke verification and a linked run if behavior changes materially. Confirmatory source/config mismatches cannot silently resume.

## 10. Hardware, cost, and reporting

Discovery records native architecture, chip/model, OS, RAM/available memory, free storage, interpreter/packages/BLAS, layout, thread configuration, power-mode availability, and multiplication/QR/SVD/solve/expm capability results. Unknown values are explicit; do not collect serial numbers. Prefer the blueprint's reference NumPy 2.3.5/SciPy 1.17.0 on a compatible native interpreter; inspect actual wheel compatibility and record an amendment if another stable CPU set is needed. Python 3.12 is the proposed initial baseline. Do not claim target-Mac verification from another machine.

Start with one worker. Admit scale from measured peaks and a named scientific uncertainty; use runtime forecasts to schedule and checkpoint the complete work, never as elapsed-time rejection predicates. The initial memory allowance is `min(half physical RAM, 0.7*trustworthy available memory)`; unavailable estimates require a recorded conservative allowance. Stream cases and never construct the full Jacobian/Fisher. Include setup, solves, context/metric maintenance, rewrites, tuning, rejected trials and reporting overhead in their appropriate cost categories.

Warm kernels; randomize paired timing order using separate seeds; use `perf_counter_ns`. Timing repetitions remain nested. Measure per-method peak RSS in fresh sequential subprocesses with common baseline/import policy, recording original units and byte conversion. Shared-process peaks are whole-run measurements only. Analytical memory estimates are labeled estimates.

The final report must regenerate from validated canonical artifacts and include claim-to-evidence mapping, exact adverse split, theorem scope, source limitations, strongest comparator/selection trace, all failures/regressions, per-stratum effects, both intervals, environment, setup/steady/amortized costs, and applicable robustness/replication. Produce static exported plots from tables, adding uncertainty only to sampled quantities. Negative and inconclusive branches use the same artifact audit as positive findings.

## 11. Delivery gates and conditional work

| Gate / blueprint WP | Acceptance and allowed next action |
|---|---|
| G0 / WP00 | Provenance and faithful CPU bootstrap pass; unavailable target blocks target-performance claims only |
| G1 / WP01 | Theorem note and independent deterministic controls are coherent and pass; an unresolved proof issue blocks its dependent claim |
| G2 / WP02 | Correct gradients/masses/signs/metrics and injected recovery failures pass |
| G3 / WP03 | All relevant local baselines and contextual controls pass; information access/cost are explicit |
| G4 / WP04 | Development selection and pilot yield a complete feasible freeze, or a recorded no-candidate/resource-limited branch |
| G5 / WP05 | Exactly the frozen suites run; valid negative evidence completes the comparison; unresolved failures limit interpretation |
| G6 / WP06, conditional | A general-rewrite result or named unresolved trajectory question justifies training; separate protocol is complete before protected tasks |
| G7 / WP07 | Relevant adversarial checks and fresh replication of any empirical positive claim resolve its stated boundary |
| G8 / WP08 | Artifacts audit and report regeneration pass; each claim states executed, conditional, negative, or unresolved status |

Do not couple completion of G0–G5/G7–G8 to a favorable effect. If G4 has no distinct candidate, complete descriptive local/control diagnostics without a redundant confirmatory superiority claim. If resources prevent adequate precision, retain the theorem and report the empirical hypothesis as inconclusive.

Conditional trajectories follow blueprint §6.7: `Y=T X+noise`, b=4n, spectral targets with conditions `{1,10}` and same determinant component as W0=I, nonnormal targets `I-a*u*v.T` for a in `{0.25,1}`, covariance conditions `{1,10}`, and zero or 1% scaled label noise. Freeze dimensions/depths/horizon/rewrite milestones/batch policy, all optimizer settings, line-search constants/trial limit and numerical-invertibility threshold before protected execution. Methods cannot access the population-risk oracle. Compare rewritten/unrewritten twins with identical data/order and common old-snapshot Euler-with-backtracking for field comparisons; Adam and L-BFGS keep native semantics. Include dense least squares, dense GD/Adam/L-BFGS, factor GD, selected blend, contextual flow, anchor and collapse where applicable. Report censored time-to-target, loss, exact population risk, determinant/condition trajectories, and eta-ladder consistency. Stateful/fixed-rank claims trigger the additional baselines and state-transport requirements in blueprint §6.1.

## 12. Decisions and builder latitude

The following implementation choices were proposed while drafting and subsequently implemented within the authorized research package: use the repository root for the package; add `artifacts.py`; use immutable copied snapshot arrays; introduce explicit CLI exit codes; freeze stable enumeration maps; and ignore bulky generated runs while retaining report provenance. They implement the blueprint without changing its scientific population or hypotheses.

Builders may choose internal helper names, standard-library schema validation structure, error-budget implementation, temporary-file mechanics, plotting style, and product reuse that respects information boundaries. They must record prospective resource/precision choices before consuming protected data. Numerical values that depend on discovery or pilot are intentionally required freeze fields, not unresolved permission requests. A scope or claim change requires an amendment, not a guessed default.

This document remains the scientific specification. Execution status is recorded in the accompanying implementation plan, protocol decisions and final research report; historical review statements below retain their original scope.

## 13. Specification review

A fresh numerical research software builder reviewed this document against the blueprint on 1 November 2026 and reported “nothing important left” to answer before planning. This is a planning-completeness review, not mathematical peer review or evidence that the proposed package has been implemented. The subsequent plan self-review clarified source hashing and final-freeze ordering above.
