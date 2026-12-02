# Refinement-invariant learning obstruction

Replacing a matrix factor `A` by two invertible factors `B` and `C` with `A = BC` leaves the model's output unchanged. It can still change how the model learns. This project asks whether a learning rule that sees only one factor and its gradient can make the product move the same way after every such rewrite.

**The theorem gives a sharp limit.** On real invertible square matrices of dimension `n ≥ 2`, a shared, continuous, memoryless local rule that is exactly invariant to splitting and always gives weak descent must return **zero at some nonzero gradients**. In the worked example below, it gives no update while one ordinary gradient step lowers the loss from **0.5 to 0.405**.

**The experiments quantify the tradeoff.** A blend search took 1,836 evaluations and returned an existing rule. In a separate matched study, that rule cut mean rewrite discrepancy from **0.966 to 0.455** relative to factor gradient descent, with lower gradient alignment and higher measured update cost. The planned training comparison was incomplete, so the original goal of demonstrating better learning remains unmet.

## Why an exactly invariant local rule can stall

Let `F(A, G)` be the direction computed from a factor `A` and its local gradient `G`. The factor moves at velocity `−m F(A, G)`, where `m > 0` is its learning mass. Splitting `A = BC` divides that mass into proportions `t` and `1 − t`. The chain rule gives the child gradients `GCᵀ` and `BᵀG`. The product moves identically to first order precisely when

```text
F(BC, G) = t F(B, GCᵀ) C + (1 − t) B F(C, BᵀG).
```

Require this equality for all invertible `B` and `C`, all `G`, and every `0 < t < 1`. Also require **universal weak descent**, meaning the Frobenius inner product `⟨G, F(A, G)⟩_F ≥ 0` for every `A` and `G`. The rule sees only its factor, its ordinary local gradient and fixed configuration. Checking both identity insertions `A = AI = IA` at even one fixed `t` already forces the full refinement identity.

**What forces the zero update.** Set `H = AᵀG` and `K(H) = F(I, H)`. The identity insertions force `F(A, G) = AK(H)` and make `K(H)ᵀ` equivariant under similarity. The proof classifies `K(H)ᵀ` as a polynomial in `H` whose continuous coefficients `a(p)` depend on the traces of its first `n` powers, `p = (tr(H), tr(H²), …, tr(Hⁿ))`.

The descent condition becomes `a(p) · p ≥ 0`. Every real vector `p` occurs via a companion matrix. If `a(0) = v ≠ 0`, choosing `p = −sv` for small `s > 0` makes the dot product negative. Thus `a(0) = 0`. Every nilpotent `H` has `p = 0`, so **`F(A, G) = 0` whenever `AᵀG` is nilpotent**.

**A two-by-two example.** Take `N = E₁₂`, the matrix with a single 1 in the upper right, and target `T = I − N`. For the squared loss `L(W) = ½‖W − T‖_F²` at `W = I`, the gradient is `N ≠ 0` and `N² = 0`. All rules covered by the theorem give zero velocity in every invertible factorization of `W`. Dense gradient descent with step 0.1 moves to `I − 0.1N`, with loss 0.405.

**The limit is sharp.** The trace rule below is exactly refinement invariant. Its descent pairing is the sum of the squares of the first `n` power traces of `H`, which is strictly positive everywhere outside the nilpotent set.

```text
H = AᵀG
F*(A, G) = A Σ tr(H^j) (H^(j−1))ᵀ, summed over j = 1, …, n.
```

Weak descent is essential to the obstruction. For example, `AGᵀA` is exactly compatible but can point uphill. A context-aware control can recover dense gradient flow on the product by using the surrounding factors and the product gradient. The theorem concerns the stated local information model. The derivation starts from the supplied notebook, with no established novelty claim. [Full proof](protocol/theory.md) · [Original notebook](docs/Refinement-Invariant%20Learning%20Obstruction.ipynb)

## What the completed study found

The search mixed the gradient `G` with the left-sided direction `AAᵀG` and the right-sided direction `GAᵀA`. It tried raw and scalar-normalized variants. Across two development suites, the best weights found were **`[0, 0, 1]` in the raw family**, exactly the existing right-sided rule `right_raw`. The finite search found no distinct candidate and left optimality over the continuous weight simplex unresolved. The prespecified protected comparison did not run. [Recorded decision](protocol/no-candidate.json)

A separate frontier used the same synthetic cases for each method, with **two independent whole suites**. For parent and split product directions `P` and `S` before applying the minus sign, rewrite discrepancy is `2‖P − S‖_F / (‖P‖_F + ‖S‖_F)`. Split cosine measures how closely `S` aligns with the product gradient `G`.

| Fixed local rule | Mean rewrite discrepancy ↓ | Mean split gradient cosine ↑ | Mean parent + split update time ↓ |
|---|---:|---:|---:|
| Raw factor gradient descent | 0.966391 | **0.851153** | **33.555 μs** |
| Raw right-sided rule | **0.454767** | 0.749966 | 44.041 μs |

The right-sided rule agreed more closely across rewrites on these cases. Its directions were less aligned with the gradient and took longer to compute. These are descriptive statistics for instantaneous directions and CPU kernel timing. Timing includes kernel validation and excludes shared setup and diagnostics. Development completed 12,960 rows, the separate frontier 19,440, and targeted stress checks 675. Rows share suites and do not increase the number of independent observations. The original measurements used CPU float64 on an M3 Max, CPython 3.12.9, NumPy 2.3.5 and SciPy 1.17.0, with source fingerprint `ced296c6…16d35`. [Full-precision results and provenance](docs/closeout/historical-results.json) · [Original execution summary](reports/execution-summary.md)

![Historical plot comparing rewrite discrepancy with gradient alignment and update cost](docs/closeout/tradeoff.png)

*The historical plot includes descriptive 95% t intervals across two suite means. `candidate_raw` duplicates the `right_raw` direction, with separately measured API timings. Contextual controls use additional information.*

**Learning outcome.** The original training attempt completed zero development suites. The corrected attempt completed one of two planned suites, with unresolved tuning for both primary methods. The evidence leaves prediction-risk improvement unresolved. [Training execution record](docs/paired-training-execution.md)

## Two more consequences of the math

- **An exact bound for approximate invariance.** Even if you only ask for agreement after inserting an identity on either side, the two splits can demand different updates. With `F(I, H) = H` and equal masses, the smallest possible worst-case Frobenius residual across those two splits is `‖AAᵀG − GAᵀA‖_F / 4`. The symmetric average `(AAᵀG + GAᵀA) / 2` attains it and gives strict descent at every nonzero `G`. This guarantee is specific to those two insertions. For `B = diag(1, 2)`, `C = diag(2, 1)`, `G = E₁₂` and equal masses, the symmetric rule instead has residual `1.5G` while raw factor gradient descent has zero residual.
- **An exact finite step with one gradient snapshot.** For a compatible rule `F(A, G) = AK(AᵀG)`, simultaneously replacing each factor by `Aᵢ exp(−η mᵢ K(AᵢᵀGᵢ))` gives the same product as `W exp(−η K(WᵀG))` when the masses sum to one. The local gradients `Gᵢ` and factors on the right-hand sides all come from the old iterate. This is a product identity in exact arithmetic. Descent still depends on the step size, and refreshing gradients between factor updates can break the identity.

The proofs and finite numerical checks distinguish mathematical guarantees from implementation behavior and measured performance. [Theorem package](protocol/theory.md) · [Technical closeout and evidence map](docs/research-closeout.md)

## Run the supported check

From the repository root, with the dependency environment set up:

```sh
.venv/bin/python closeout_check.py
```

This runs the independent two-by-two example, deterministic theory, harness and baseline diagnostics, ten focused tests, and checksums and selected values for available historical originals. Expect `PASS` for each step and a `verification.json` in a fresh directory under `runs/closeout/`. The closeout check ran in about 2–3 seconds on the recorded environment. Smoke, 38 theory checks, 6 harness checks, 35 baseline checks, and 10 focused tests passed. Twelve separate checker tests passed. The runner has a 120-second default work deadline and returns a nonzero exit code for a failed check. [Verification record](docs/closeout/verification.json)

For a fresh environment, use **native ARM64 macOS 14+ and CPython 3.12** for the recorded wheel lock:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock.txt
.venv/bin/python closeout_check.py
```

Use Python with assertions enabled. The checks use small CPU matrices and require no dataset or GPU. Source-only verification used the existing installed dependencies. A clone includes the result summary and figure above, while generated raw runs, scalar tables and most original report assets remain local. The checker reports missing originals and does not replay the full historical study. [Dependency lock](requirements.lock.txt) · [Wheel manifest](wheel-manifest.json)

## Code and evidence map

| What to inspect | Where |
|---|---|
| Independent runnable examples | [bootstrap_smoke.py](bootstrap_smoke.py) |
| Pullback of gradients and product velocities | [src/rilo/circuits.py](src/rilo/circuits.py) |
| Local trace, gradient and metric update rules | [src/rilo/rules.py](src/rilo/rules.py) |
| Controls with access to context | [src/rilo/context.py](src/rilo/context.py) |
| Simultaneous exponential step | [src/rilo/integrators.py](src/rilo/integrators.py) |
| Rewrite discrepancy, alignment and suite aggregation | [src/rilo/metrics.py](src/rilo/metrics.py) |
| Supported checks and exact claims they cover | [closeout_check.py](closeout_check.py) · [Technical closeout](docs/research-closeout.md) |

The published scope is the mathematical diagnostics and completed instantaneous study. Stateful methods, singular or rectangular factors, realistic training, scalability, and generalization are outside the demonstrated result. The later training and reporting framework remains experimental. [Known reader limitation](docs/superpowers/paired-training-known-limitations.md) · [Research blueprint](docs/blueprint.md) · [Source attribution](THIRD_PARTY_NOTICES.md)
