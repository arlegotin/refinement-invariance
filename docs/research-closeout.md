# Research closeout: formulation, evidence and limits

**2 December 2026.** The supported artifact is a mathematical diagnostic and a preserved negative/tradeoff study. It does not establish a new optimizer, improved learning or production readiness. This closes the investigation at the user's requested bounded scope; it does not mark the unfinished research program's acceptance criteria as achieved.

## Original objective, observation and finished promise

The original program asked whether a local learning rule could be less sensitive to function-preserving factorization rewrites, beat the strongest fixed local alternative, and ultimately improve prediction risk under a fixed training budget. The completed instantaneous study found no differentiated local candidate. The later learning attempts did not complete their planned comparison. The finished artifact promises reproducible small-matrix mechanisms, an inspectable mathematical argument, and an accurately attributed historical result—not an answer to the unresolved learning question.

Continuing the full execution framework or starting another search/training cycle would add substantial integration and compute to answer a different acceptance condition. Neither is needed to understand or reuse this artifact. The larger implementation and every retained unfavorable outcome remain available as research history.

## Mathematical mechanism and code

Let `W=A₁…Aₖ` have real invertible square factors of a fixed dimension `n≥2`. A shared, memoryless rule `F(A,G)` sees only a factor, its ordinary local gradient and fixed configuration. Positive learning masses multiply its negative direction externally and sum to one. Splitting a factor conserves its mass. For every invertible split `A=BC`, every real output gradient `G`, and every `0<t<1`, exact instantaneous refinement compatibility requires

\[
F(BC,G)=tF(B,GC^\top)C+(1-t)BF(C,B^\top G).
\]

The obstruction additionally assumes continuity and **universal weak descent**,
\(\langle G,F(A,G)\rangle_F\ge0\) for all admissible `A,G`. Invariance alone is insufficient: the exactly compatible control `AGᵀA` has pairing −2 at `A=I`, `G=[[0,1],[-1,0]]`, so it is not universally descending.

The [self-contained argument](../protocol/theory.md) derives a trace-coordinate classification. For `H=AᵀG`, write `p_j(H)=tr(H^j)`. Compatibility expresses the rule using continuous coefficients `a(p)`; universal descent becomes `a(p)·p≥0` on all of `Rⁿ`, realized by real companion matrices. If `a(0)=v≠0`, taking `p=−sv` for small positive `s` makes the pairing negative. Thus `a(0)=0`. Newton's identities and Cayley–Hamilton identify zero power traces with nilpotence, giving

\[
A^\top G\text{ nilpotent}\quad\Longrightarrow\quad F(A,G)=0.
\]

For `W=PᵢAᵢQᵢ` and local `Gᵢ=PᵢᵀGQᵢᵀ`, the matrices `AᵢᵀGᵢ` are similar to `WᵀG`. The obstruction therefore applies at every factorization of that product. It is an entire zero vector field at a point. Uniqueness of a stationary ODE solution needs additional local Lipschitz regularity; no global convergence or perpetual-invertibility theorem is claimed.

A matching construction uses

\[
K_*(H)=\sum_{j=1}^{n}\operatorname{tr}(H^j)(H^{j-1})^\top,
\qquad F_*(A,G)=AK_*(A^\top G),
\]

whose pairing is the sum of the squared power traces. It is strictly positive off the nilpotent cone. Exact invariant local rules therefore **exist**; the obstruction concerns simultaneous universal strict descent at every nonzero gradient under the stated information/regularity assumptions.

For a concrete example take `N=E₁₂`, target `T=I−N`, and `L(W)=||W−T||²_F/2`. At `W=I`, the nonzero gradient is `N`, `N²=0`, and loss is `0.5`. Every rule covered by the theorem returns zero there. Dense GD with step `0.1` gives `I−0.1N` and exact loss `0.405`. This constructed example establishes a failure mechanism, not realistic optimizer performance.

Extra information changes the problem. A dense contextual lift solves for `Uᵢ=Pᵢ⁻¹GQᵢ⁻¹`; pushing the mass-weighted negative directions to the product gives velocity `−G`. The prefix/suffix/global-gradient access violates the local theorem's information assumption. Contextual controls are algebra checks, not a newly invented baseline-beating method.

| Mechanism | Code | Bounded evidence |
|---|---|---|
| Product, local gradients and mass-weighted velocity | [`circuits.py`](../src/rilo/circuits.py) | Simultaneous product-derivative and exact-context tests |
| Trace witness, compatible bad control, companion realization | [`rules.py`](../src/rilo/rules.py) | Independent smoke; 38 package theory records; algebra/rule tests |
| Contextual escape | [`context.py`](../src/rilo/context.py) | Dense product-velocity test at depths two and five |
| Old-snapshot exponential identity and refreshed-gradient failure | [`integrators.py`](../src/rilo/integrators.py) | Both positive and negative finite-step tests |
| Metric direction, planned denominator and independent unit | [`metrics.py`](../src/rilo/metrics.py) | Hand-computed aggregation/failure-retention tests |
| Independent implementation of the small fixtures | [`bootstrap_smoke.py`](../bootstrap_smoke.py) | Actual smoke pass; imports no `rilo` code |

The theorem is supplied in the [notebook](Refinement-Invariant%20Learning%20Obstruction.ipynb) and reconstructed in the proof note. This closeout does not establish novelty or historical priority. Earlier literature inspections and access limitations are recorded in the [source ledger](../protocol/source_ledger.jsonl) and [blueprint](blueprint.md); no new literature search or reproduction of reference optimizers was performed.

## What the completed experiment actually measured

The local candidate family mixed `G`, `A(AᵀG)` and `(GAᵀ)A` with nonnegative simplex weights, in raw and scalar-normalized variants. The development objective was the equal suite/stratum/mass mean of

\[
r=\frac{2\|P-S\|_F}{\|P\|_F+\|S\|_F},
\]

where `P,S` are positive parent/split product directions. Lower is better. A zero direction is not an invariance success: stalls and numerical failures have explicit statuses. Higher split cosine `⟨G,S⟩/(||G||F||S||F)` indicates closer instantaneous alignment, not a measured risk reduction.

The synthetic `main_v1` population has 270 equally weighted strata: dimensions 2/8/32, two factorization-generation regimes, condition-level pairs from 1/2/10, and five gradient families. Each suite uses one draw per stratum and three equally weighted mass allocations 0.1/0.5/0.9. The independent unit is the **whole suite**. Development and the separate matched frontier each have N=2. Method rows, mass splits and timing repeats are not extra independent samples. A global gradient labeled `nilpotent_rank_one` does not necessarily make `AᵀG` nilpotent; the exact obstruction uses separately constructed fixtures.

Development measured eight fixed methods in 12,960 rows. The finite raw/normalized blend search used lattices `q=8,16,32`, 1,836 evaluations and tolerance `10⁻⁶`, ending after two refinements without improvement within the historical 10,000-evaluation/1,800-second limits. Its raw weights `[0,0,1]` give exactly `right_raw`, the strongest fixed comparator, with both objective values `0.45475280961371484`. The record explicitly lacks a continuum certificate and retains unresolved tuning error. The [no-candidate decision](../protocol/no-candidate.json) therefore omitted pilot, seal, protected superiority comparison and replication before those draws.

The separate frontier kept that selection fixed and measured 12 local/alias/context methods on matched fresh cases: 19,440 rows. The selected alias adds no independent method. Raw right versus raw GD had means `r=0.454767` versus `0.966391`, cosine `0.749966` versus `0.851153`, and update-pair cost `44.041 μs` versus `33.555 μs`. Thus the favorable discrepancy comes with unfavorable alignment and measured kernel cost. All comparisons are descriptive; no protected paired superiority result or learning-benefit estimate exists. The original [summary](../reports/execution-summary.md) retains all other methods, uncertainty intervals and 675 targeted stress rows.

Historical timing used one warmup and three repeats per row on native ARM64 M3 Max, CPython 3.12.9, NumPy 2.3.5, SciPy 1.17.0 and CPU float64/Apple Accelerate. Local timing included kernel validation and arithmetic; contextual timing assumed an admitted snapshot. Shared setup averaged about `736.507 μs` per case and was charged once; diagnostics, warmup and stage clocks are separate. Overlapping clocks must not be added. These measurements do not establish training speed or broad practical efficiency.

The [bundled figure](closeout/tradeoff.png) is an unchanged 74,715-byte copy of the historical tradeoff plot, SHA256 `00df394a51a6913d5140d3344fb6884457b7a2bb94eae06e161e55b4db33dc6f`. Its N=2 bars are unadjusted descriptive suite-t intervals; context controls have different information access.

## Learning outcome and experimental boundary

The later paired-training program asked whether lower rewrite sensitivity improves whole-suite rewritten-twin excess population-risk AUC over a fixed 128-gradient horizon. That is a different endpoint from instantaneous `r` or cosine. Negative right-minus-GD AUC would favor right; this protected endpoint was never obtained.

The original attempt retained four partial rows and no completed development suite. Corrected Run2 retained one complete 576-row suite out of two planned; both primary tuning profiles remained unresolved under their historical allowance. Its four-suite frontier, pilot, confirmation and replication did not run. The lone suite is not substituted for the prespecified comparison. The corrected report build was also interrupted; its frozen input remains, without a corrected audit/regeneration claim. See the [execution history](paired-training-execution.md) and [audited Run1 interruption](../reports/trajectories/run-1-interrupted/findings.md).

The subsequent results-first integration was unfinished when this closeout began. Its 17 pre-existing changed source/test paths were preserved rather than repaired, discarded or promoted in the closeout commits. The [generic reader's known limitation](superpowers/paired-training-known-limitations.md) also remains. The supported deterministic path does not exercise or certify new trajectory generation, resource renewal, protected inference, arbitrary report graphs or the full test suite. Those paths require a separate release effort.

## Claim-to-evidence map and provenance

| Conclusion | Inspectable evidence | What it does not establish |
|---|---|---|
| Exact local universal descent has nilpotent zero updates | [Proof](../protocol/theory.md), notebook, smoke and focused tests | General impossibility for practical/stateful/context-aware learning |
| The finite search found no new local candidate | [Decision](../protocol/no-candidate.json), [projection](closeout/historical-results.json), original selection/checkpoint hashes | Global blend optimality, protected precision or a new optimizer |
| Right/GD show a discrepancy/alignment/cost tradeoff | Matched frontier entries in the projection and [historical summary](../reports/execution-summary.md) | Prediction-risk superiority, convergence or large-scale utility |
| Learning comparison remains incomplete | [Execution record](paired-training-execution.md), interrupted report, preserved Run2 snapshot/input | A positive or negative learning-performance estimate |
| Current supported code passes finite checks | [Verification record](closeout/verification.json), [`closeout_check.py`](../closeout_check.py), [runner tests](../tests/test_closeout.py) | Full-package correctness, historical numerical recomputation or production readiness |

Original scientific source-tree fingerprint: `ced296c672dc47653da55e4e75fc2b5d7a1c08c637b20b6fc945fe389ea16d35`. The scalar table records development Git revision `4b76862f5a824d97ec1acacdb71c8c1616a2484b` and frontier/stress revision `afab4c2601c7eb2251d42fe67f3f3dae1a2d99fc`. Later original-study publication amendments reached source `d39d9120…905a1ca` with the scalar hash preserved. Git revision and scientific source-tree fingerprint are distinct identities. Current closeout code did not produce those data.

The portable [projection](closeout/historical-results.json) preserves full-precision values, original hashes, selectors, configuration and source metadata. Main scalar SHA256 is `c64ca126c528c3e2da58fd791a7762bc672c0e1fe20e30982d2e7ea2ca5b7e7c`; main manifest SHA256 is `6dfd5327c9f8d06d6f061c123843d83059fba88a0f065fe90d4859276d3d2d94`. This new summary is not the raw dataset or a new measurement.

The closeout audit found all 71 top-level main references present and rehashed all 59 smaller than 2 MB. Twelve larger raw/checkpoint references were checked for presence, not fully rehashed or semantically replayed. All six main-report and seven interrupted-report direct outputs matched their manifests; the retained Run2 suite also matched its manifest hash. Historical audit/regeneration receipts remain historical evidence; they were not replaced by a new full replay. No scientific result, configuration, source ledger or prior output was rewritten.

## Reproduction and actual closeout checks

The supported command is `.venv/bin/python closeout_check.py` from the repository root. The [README](../README.md#run-the-supported-check) gives the dependency route and expected output. The runner uses this checkout's `src` and `tests`, fixes its numerical thread environment variables, creates a fresh log directory, and enforces a 120-second work deadline plus bounded process-group cleanup. Evidence readback runs in a supervised child under the remaining budget. The published projection's entire SHA256 is pinned, including its provenance fields. The runner rejects `python -O` and clears inherited child optimization so the smoke assertions remain enabled. Default output is under `runs/closeout/`; `--output` may name a new directory, never an existing one.

Actual verification used the existing pinned environment, without reinstalling dependencies:

- Independent smoke passed; 38 theory, 6 harness and 35 baseline records passed. Ten focused mathematical/metric tests passed. The main workflow completed in about 2–3 seconds.
- Twelve new runner tests passed in about 7.5 seconds, including real failure-log retention, missing-vs-changed evidence, assertion protection with inherited optimization, failed/timed-out descendant cleanup, FIFO rejection under supervised readback and the frozen projection digest.
- The workflow passed from committed base source plus closeout-owned files, excluding the 17 pre-existing changes, with existing dependencies. It completed in about 2.4 seconds and explicitly reported nine unavailable historical originals. No fresh dependency installation or cross-platform test was performed.
- A forced `--timeout .001` exited 124 and terminated its active child, launching no later checks. This is an expected negative control, not a passing scientific gate.
- The first new wrapper readback failed on a decision-schema assumption. A targeted regression reproduced it and the reader was corrected to the actual archived layout. The failed log was retained; no historical value was changed.
- Independent review passed the mathematical/empirical claims and found four runner gaps. Their five new regression cases failed before correction and passed afterward; the complete 12-test runner suite and supported workflow then passed. No underlying numerical method or historical result changed.

The compact [verification record](closeout/verification.json) distinguishes these checks from the historical experiment. Full logs remain in the fresh local verification directories. The full test suite, long integration test, old report semantic replay/rerender, hyperparameter search, training, protected inference and replication were not run for closeout: they are unnecessary for this endpoint and would restart the research program. No newly launched experiment is left running.

## Deliberately deferred

A prospectively frozen learning comparison; broader/stateful/context-aware methods; independent novelty assessment; and repair/release of the experimental execution and report readers. These are separate research questions and engineering projects, not unfinished promises of this closeout. The mathematical diagnostic and historical negative/tradeoff result stand without claiming their answers.
