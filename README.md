# Refinement-invariant learning obstruction

**Research closeout · 2 December 2026.** This repository preserves a mathematical obstruction, executable diagnostics, and a negative selection result with an observed tradeoff. It has **not demonstrated a new optimizer or improved learning**. The planned paired training comparison remains incomplete.

A matrix product can be written as one factor or several without changing the function it represents. Ordinary factor-wise learning can nevertheless change when that representation is rewritten. The original goal was to understand this dependence, find a useful local compromise, and test whether lower rewrite sensitivity improves learning.

The finished scope is smaller: inspect the mathematical argument, reproduce its central mechanisms on small matrices, and examine the completed instantaneous study without mistaking it for a learning benchmark. The larger training and publication framework remains preserved experimental work.

## What the evidence establishes

- **A precise obstruction.** For real invertible square factors of dimension at least two, a shared continuous, memoryless factor-local rule that is exactly refinement-compatible **and universally weakly descending** must return zero at certain nonzero gradients. Invariance alone does not force this conclusion. The [proof](protocol/theory.md) reconstructs the supplied [notebook](docs/Refinement-Invariant%20Learning%20Obstruction.ipynb); no novelty or priority claim is established.
- **A runnable failure example and escape control.** At an explicit two-by-two nilpotent witness, every rule satisfying those assumptions has zero instantaneous update. Dense GD lowers the example loss from `0.5` to `0.405` in one step. A control supplied with prefix/suffix context recovers dense product-space gradient flow; it uses information outside the local theorem.
- **A useful negative search result.** On two development suites, 1,836 evaluations returned raw weights `[0, 0, 1]`, exactly the existing `right_raw` rule. The [recorded no-candidate decision](protocol/no-candidate.json) left the redundant protected comparison unexecuted. This is a finite-search outcome, not a proof that every blend or objective is inferior.
- **A measured tradeoff.** A separate matched diagnostic frontier found less rewrite discrepancy for `right_raw`, but poorer gradient alignment and higher measured update cost than raw factor GD. Neither metric establishes prediction-risk improvement.

## Representative historical results

These are descriptive means from **two independent whole suites**, using the same synthetic cases for each method. Lower discrepancy means more agreement between parent and split directions; higher cosine means closer alignment to the loss gradient.

| Fixed local rule | Rewrite discrepancy ↓ | Split descent cosine ↑ | Parent + split update, μs ↓ |
|---|---:|---:|---:|
| Raw factor GD | 0.966391 | **0.851153** | **33.555** |
| Raw right-sided rule | **0.454767** | 0.749966 | 44.041 |

These are instantaneous directions and kernel timings, **not training losses, learning curves or protected superiority estimates**. Timing excludes shared setup and diagnostics. The original CPU float64 study used an M3 Max, CPython 3.12.9, NumPy 2.3.5 and SciPy 1.17.0. Its source fingerprint was `ced296c6…16d35`; the current code did not produce these measurements. Full-precision values, configurations, source identities and JSON selectors are preserved in the [historical result projection](docs/closeout/historical-results.json) and explained in the [original execution summary](reports/execution-summary.md).

![Historical descriptive rewrite, alignment and update-cost tradeoff](docs/closeout/tradeoff.png)

*Unchanged historical figure. Bars are unadjusted descriptive 95% t intervals across two suite means. `candidate_raw` is the same direction as `right_raw`, not an independent method; their recorded API timings differ. Contextual controls use additional information and are not interchangeable local baselines.*

Development completed 12,960 rows, the separate frontier 19,440, and targeted stress 675. Those 33,075 rows are execution volume, **not 33,075 independent observations**. The main-population phases each have N=2. The [technical closeout](docs/research-closeout.md) describes the population, search limits, metric definitions, unfavorable evidence and claim-to-evidence map.

## Run the supported check

With the existing dependency environment, from the repository root:

```sh
.venv/bin/python closeout_check.py
```

This runs the independent smoke example, three deterministic package diagnostics, ten focused mathematical/metric tests, and readback of available historical originals. It starts no training, tuning, population study, production allocation or report rebuild. The default **total work deadline is 120 seconds**, with bounded child cleanup; output logs and `verification.json` go to a fresh `runs/closeout/…` directory. A timeout exits 124; a failed check exits nonzero. Existing output directories are never overwritten.

The closeout run completed in about 2–3 seconds here: smoke passed, 38 theory checks, 6 harness checks, 35 baseline checks and 10 focused tests passed. Twelve additional runner tests passed, covering failure/timeout cleanup, child assertions, supervised evidence reads and the frozen projection digest. These current counts differ from the historical study's baseline-check count. See the [verification record](docs/closeout/verification.json).

A source-only copy was also checked with the existing installed dependencies. Generated raw runs, scalar tables and most historical report assets are not bundled in a normal clone. The command reports missing originals and checks what is available; **it never claims a full historical semantic replay**. The small projection and the figure above are included so the principal outcome remains inspectable.

For a fresh environment, native ARM64 macOS **14 or later** with CPython 3.12 is the recorded wheel route:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock.txt
.venv/bin/python closeout_check.py
```

The closeout used the already installed environment; it did not repeat dependency installation. The [lock](requirements.lock.txt) and [wheel manifest](wheel-manifest.json) bind that platform. Other platforms require a separately checked binary environment. The example uses small CPU matrices and needs no GPU or training dataset. Use normal Python, without `-O`, so the independent smoke assertions remain enabled.

## How the diagnostic works

For a product `W = A₁…Aₖ`, [`circuits.snapshot`](src/rilo/circuits.py) pulls back one output gradient to the factors. [`rules`](src/rilo/rules.py) or [`context`](src/rilo/context.py) supplies directions; mass-weighted directions are pushed back to product space and compared by [`metrics`](src/rilo/metrics.py). The [technical note](docs/research-closeout.md#mathematical-mechanism-and-code) states the refinement equation, the descent hypothesis, the trace-polynomial witness and their test coverage. [`integrators`](src/rilo/integrators.py) separately checks finite-step behavior using one old-gradient snapshot.

The supplied obstruction is a mathematical input, not evidence that the trace witness is a competitive optimizer. Numerical fixtures support implementation consistency; the proof carries the universal statement. Singular or rectangular factors, stateful rules, nonlinear architectures, realistic training, scalability and generalization are outside the demonstrated result.

## What is closed, and what remains unresolved

The mathematical-diagnostics and historical negative/tradeoff artifact is the supported closeout. **The original learning-benefit objective is unmet.** The original training attempt left four partial rows and no complete development suite. Its corrected descriptive recovery completed one of two planned suites, with unresolved primary tuning. Neither completed the planned learning comparison or produced protected learning inference. The retained suite is not substituted for that comparison.

The subsequent results-first execution extension did not reach a verified integrated release or a fresh completed study. Its existing source changes, tests, logs, checkpoints and plans remain preserved. The [training history](docs/paired-training-execution.md), [known generic-reader limitation](docs/superpowers/paired-training-known-limitations.md), and [historical plans](docs/superpowers/plans/2026-11-02-results-first-execution.md) explain that boundary. Full test discovery, new scientific runs and expensive historical report replay are **not** the supported quickstart. Passing the bounded check does not qualify those paths or imply production readiness.

Deferred questions are a prospectively frozen learning comparison, useful relaxations of the local-information model, independent novelty assessment, and repair of the experimental execution/reporting framework. They require a new scope; none is an active promise of this closeout.

For source attribution and inherited literature limitations, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), the [source ledger](protocol/source_ledger.jsonl), and the [blueprint](docs/blueprint.md).
