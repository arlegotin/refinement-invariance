# Claim registry

| ID | Claim | Evidence class | Current status and boundary |
|---|---|---|---|
| G0-CPU | Native CPU float64 multiply, QR, SVD, solve and exponential are available | Executed consistency check | Passing initial local discovery; actual machine fields and errors are in ignored `runs/environment.json` |
| G0-BOOTSTRAP | Blueprint §§5.3–5.4 fixtures reproduce independently | Executed consistency check | Passing `bootstrap_smoke.py`; no `rilo` imports; fixed small well-conditioned matrices only |
| G0-SOURCE | Supplied blueprint and notebook are unchanged | Executed integrity check | SHA-256 values checked against specification §1 by tests |
| M1 | Continuous local classification, forced nilpotent zero update, sharp degree and Lipschitz slowdown | Self-contained mathematical deduction from supplied inputs; executed consistency checks | `theory.md` gives companion/density/uniqueness, nilpotent, degree and regularity proofs; algebra/rule tests check finite fixtures, not general validity |
| M2 | Exact simultaneous old-gradient exponential product identity | Self-contained mathematical deduction from supplied inputs | Telescoping proof in `theory.md`; package integration and refreshed-gradient/Cayley checks are implemented and exercised on deterministic fixtures |
| M3 | Both identity insertions at one fixed ratio imply full compatibility; sharp two-insertion minimax | Self-contained mathematical deduction; executed deterministic fixtures | Equal, unequal and allocation-supremum results and finite-gain assumptions in `theory.md`; numerical tests at t=.1,.5,.9; scope is two insertions with prescribed K |
| M4 | A raw symmetric rule does not uniformly improve general splits | Exact adverse example and executed independent formulas | GD residual zero; symmetric residual 1.5 E12 at the required split; normalized symmetric removes only this example |
| M5-LOCAL | Calibrated local metrics strictly descend; compatible witnesses and invalid controls are distinct | Mathematical pairing identities and executed local tests | Raw/scalar-normalized calibrated families and simplex weights validated; witnesses excluded from candidate selection; bad skew pairing −2 and central larger stall set reproduced |
| M5-CONTEXT | Contextual constructions escape the local information model | Inherited mathematical arguments | Exact contextual controls and separate update/diagnostic information access are implemented and tested; actual matched-case production costs/value remain unmeasured |
| EMPIRICAL | A local candidate improves general-rewrite behavior | Unperformed proposal | Completed full-population development found no distinct blend: raw weights [0,0,1] equal strongest fixed right_raw. Recorded no-candidate branch omits redundant pilot/freeze/protected comparison; no superiority or continuum-optimality statement |
| PERFORMANCE | Practical optimizer or target-machine performance | Unperformed proposal | CPU capability is measured; timing/memory instrumentation and report audits are tested; actual study timing, training and application value remain unmeasured |
| PRIORITY | Historical novelty and priority | Inherited source review with access limitations | No new literature verification; source ledger preserves inspection limits |

The zero rule and nilpotent zero updates are stalls, never invariance successes.
The adverse split `B=diag(1,2)`, `C=diag(2,1)`, `G=E12`, `t=0.5` is mandatory:
GD residual is zero and the raw symmetric residual is `1.5*G`.
Numerical consistency, mathematical deduction, exploratory observations,
protected confirmation and resource estimates must remain distinct.

Task 11 execution: production development completed and passed admission; matched frontier/stress are prospectively configured. Pilot, freeze, confirmation and replication are omitted by the recorded no-candidate applicability gate; optional trajectories remain conditional. Generated reports qualify each run separately, require completed admission and fresh eligible replication for a new population-specific positive claim, and preserve negative, resource-limited and inference-sensitive outcomes.
