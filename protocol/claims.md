# Claim registry

| ID | Claim | Evidence class | Current status and boundary |
|---|---|---|---|
| G0-CPU | Native CPU float64 multiply, QR, SVD, solve and exponential are available | Executed consistency check | Passing actual native M3 Max discovery; full records are retained with each study phase and `runs/study-discovery.json` |
| G0-BOOTSTRAP | Blueprint §§5.3–5.4 fixtures reproduce independently | Executed consistency check | Passing `bootstrap_smoke.py`; no `rilo` imports; fixed small well-conditioned matrices only |
| G0-SOURCE | Supplied blueprint and notebook are unchanged | Executed integrity check | SHA-256 values checked against specification §1 by tests |
| M1 | Continuous local classification, forced nilpotent zero update, sharp degree and Lipschitz slowdown | Self-contained mathematical deduction from supplied inputs; executed consistency checks | `theory.md` gives companion/density/uniqueness, nilpotent, degree and regularity proofs; algebra/rule tests check finite fixtures, not general validity |
| M2 | Exact simultaneous old-gradient exponential product identity | Self-contained mathematical deduction from supplied inputs | Telescoping proof in `theory.md`; package integration and refreshed-gradient/Cayley checks are implemented and exercised on deterministic fixtures |
| M3 | Both identity insertions at one fixed ratio imply full compatibility; sharp two-insertion minimax | Self-contained mathematical deduction; executed deterministic fixtures | Equal, unequal and allocation-supremum results and finite-gain assumptions in `theory.md`; numerical tests at t=.1,.5,.9; scope is two insertions with prescribed K |
| M4 | A raw symmetric rule does not uniformly improve general splits | Exact adverse example and executed independent formulas | GD residual zero; symmetric residual 1.5 E12 at the required split; normalized symmetric removes only this example |
| M5-LOCAL | Calibrated local metrics strictly descend; compatible witnesses and invalid controls are distinct | Mathematical pairing identities and executed local tests | Raw/scalar-normalized calibrated families and simplex weights validated; witnesses excluded from candidate selection; bad skew pairing −2 and central larger stall set reproduced |
| M5-CONTEXT | Contextual constructions escape the local information model | Mathematical arguments; matched exploratory diagnostics | Two full matched suites measured exact contextual controls and local rules with separate update/diagnostic information access; synthetic cost does not establish application value |
| EMPIRICAL | A local candidate improves general-rewrite behavior | Recorded no-candidate branch | Declared best-found search returned raw weights [0,0,1], exactly existing fixed right_raw within tau. Completed full-population development passed admission. Pilot/freeze/protected comparison/replication were not executed; no fulfilled precision, superiority or continuum-optimality statement |
| PERFORMANCE | Practical optimizer or target-machine performance | Executed synthetic CPU diagnostics; practical claim unperformed | Actual M3 Max development/frontier/stress timing and memory admissions passed; timing boundaries include implementation validation and separate contextual diagnostics. Training and application value remain unmeasured |
| PRIORITY | Historical novelty and priority | Inherited source review with access limitations | No new literature verification; source ledger preserves inspection limits |

The zero rule and nilpotent zero updates are stalls, never invariance successes.
The adverse split `B=diag(1,2)`, `C=diag(2,1)`, `G=E12`, `t=0.5` is mandatory:
GD residual is zero and the raw symmetric residual is `1.5*G`.
Numerical consistency, mathematical deduction, exploratory observations,
protected confirmation and resource estimates must remain distinct.

Task 11 execution: production development, two-suite matched frontier and targeted stress completed and passed admission. All 33,075 method rows are ok; suite index, not row count, is the main-population independent unit. Pilot, freeze, confirmation and replication are omitted by the recorded no-candidate applicability gate; optional trajectories were not admitted under recorded decision STUDY-003. Artifact audit and independent report regeneration passed. Generated reports qualify each run separately, require completed admission and fresh eligible replication for a new population-specific positive claim, and preserve negative, resource-limited and inference-sensitive outcomes.
