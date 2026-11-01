# Actual study: execution and interpretation

Development returned an existing fixed rule, not a differentiated blend. The
declared best-found search selected raw simplex weights `[0,0,1]`, exactly
`right_raw`, with the same development discrepancy objective
`0.45475280961371484`. The search used q=8,16,32 and 1,836 evaluations, stopped
after two refinements without improvement under `tau_tune=1e-6`, and has no
continuum-optimality certificate. This result does not show that no other blend
could improve a different objective, population or search.

The [recorded decision](../protocol/no-candidate.json) applies specification
§7/E3 and §11/G4. Identical coefficients and normalization remove the proposed
paired superiority question. Pilot calibration, protocol sealing, confirmation
and fresh replication were **not executed**. No protected interval, SD precision
achievement, improved optimizer or population-wide superiority is claimed.
This is the predeclared no-candidate outcome, not a failed resource admission.

The separate matched frontier completed both planned suites with all 19,440
rows ok and passed resource admission. Its two-suite descriptive means show a
discrepancy/descent tradeoff, not a new local winner:

| Method | Mean relative discrepancy r | Mean split descent cosine | Mean update pair, microseconds |
|---|---:|---:|---:|
| GD raw | 0.966391 | 0.851153 | 33.555 |
| Left raw | 0.527412 | 0.762707 | 43.908 |
| Right raw | 0.454767 | 0.749966 | 44.041 |
| Selected blend (same right rule) | 0.454767 | 0.749966 | 49.178 |
| Symmetric raw | 0.532523 | 0.771729 | 52.883 |
| Dense contextual flow | 3.819e-16 | 1.000000 | 42.057 |
| One-metric contextual, factor form | 4.354e-16 | 0.810701 | 34.455 |
| One-metric contextual, Gram form | 1.427e-15 | 0.810701 | 38.452 |

Relative discrepancy is `2||P-S||/(||P||+||S||)`. Lower discrepancy does not
automatically mean greater descent: the existing right rule's mean cosine is
below GD's. Scalar-normalized fixed rules have mean discrepancies 0.846698
(right), 0.880910 (left), 0.901981 (symmetric), and 1.247292 (GD) in this draw.
All methods use the same matched cases; no frontier retuning occurred.
The contextual controls validate their exact algebra to numerical precision.
Their additional information places them outside the theorem's factor-local
model.

These means come from **two independent suites**, not 1,620 independent
method rows per method. The unadjusted descriptive 95% suite-t interval for
right-rule r is [0.439355,0.470179], versus [0.825048,1.107734] for GD; these
are separate descriptive mean intervals, not a protected paired superiority
test. No percentile-bootstrap protected interval was computed. Per-stratum
intervals can be very wide or extend outside the physical range [0,2]; they
are retained without clipping, and do not supply a reliable high-precision
condition-response estimate.

| Stage | Actual execution | Interpretation |
|---|---|---|
| Theory/harness/baseline checks | All deterministic gates passed | Finite consistency checks accompanying the mathematical arguments |
| Development | 2 full suites; 12,960/12,960 rows ok | Best-found search returned the existing fixed right rule |
| Pilot / seal / confirmation / replication | Unexecuted by no-candidate gate | No paired comparison or fulfilled precision target |
| Matched frontier | 2 full suites; 19,440/19,440 rows ok | Exploratory; no retuning or protected pooling |
| Stress | 675/675 rows ok; independent formulas passed | Targeted algebra checks, not population inference |
| Training trajectories | Unexecuted; not admitted | No differentiated candidate or declared application-value question |

The main population uses 270 equally weighted strata: dimensions 2,8,32; two
factor/product generation regimes; prescribed condition pairs from 1,2,10;
and five gradient families. Three equally weighted mass splits 0.1,0.5,0.9 give
810 case/mass combinations per suite. Suite index is the independent unit;
method rows and timing repetitions are not additional independent samples.
Development uses suites 1000000/1000001; the frontier uses 5000000/5000001;
stress uses 4000000, all under run 0 / replication 0. The earlier isolated
N=1 preview is excluded.

The 675 stress rows cover transpose, orthogonal rotations, independent scales,
unequal endpoint masses, near-nilpotents, reciprocal factors, bounded-condition
compositions, the adverse symmetric split, and split/merge chains. All rows
passed independent formula comparisons with retained condition-aware error
bounds. A passing oracle comparison validates the computed defect; it does not
say the tested method is invariant. Eight cap-2 compositions have condition 256: bounding each rewrite's
condition does not bound unrestricted compositions. The required adverse split
still gives GD residual zero and raw symmetric residual `1.5 G`; scalar
normalization removes that example only. A zero update at a nilpotent witness
remains a stall, not successful useful invariance.

The deterministic record contains 38 theory checks, 6 harness checks and 31
baseline checks, all passing. Its 36 shear measurements agree with the analytic
values to at most `5.551115123125783e-17` absolute error. The 36 cycle points
retain the analytic logarithm at float64 underflow: n=10, epsilon=1e-32 has
`log10(q_star)=-638`, even though direct measured dissipation becomes zero.
Exact curves have no confidence bands.

The actual machine is an Apple M3 Max with 36 GiB physical RAM, native arm64
CPython 3.12.9 on macOS 26.7.1, NumPy 2.3.5 and SciPy 1.17.0 using Apple
Accelerate. Matplotlib 3.10.7 and its dependencies were installed, pinned and
discovered before scientific code was fixed. All actual commands use the same
authorized native discovery context. Thread variables are retained as observed;
unset variables do not establish a native-library thread count.

| Phase | Authoritative accounted seconds | Peak RSS bytes | Retained storage bytes | Admission |
|---|---:|---:|---:|---|
| Development | 1654.059473709 | 805126144 | 188617386 | Passed |
| Frontier | 2886.869865584 | 1040252928 | 332106015 | Passed |
| Stress | 0.558390625 | 108249088 | 1269751 | Passed |

Each phase budget is 4 GiB RAM, 8 GiB storage and 14,400 seconds. Development
includes selection, calibration, case measurement, growing checkpoints,
validation and publication. Selection stage 24.851221083 seconds, calibration
7.552122833 seconds and retained case processing 1582.847498749 seconds overlap
the total and must not be added to it. Stress accounting starts after native
discovery and ends after artifact publication, excluding receipt bookkeeping;
its inner elapsed 0.399116667 seconds is not the final cost. Representative
per-method subprocess RSS is not a population worst-case memory guarantee.

Update timings measure the implemented APIs: local validation plus arithmetic,
versus contextual arithmetic on an already admitted immutable snapshot.
Context condition checks and independent residual oracles are measured in the
separate diagnostic boundary. Shared snapshot/setup cost is charged once per
case; an amortized update pair adds that setup with horizon one. Diagnostic and
warm-up totals remain separate, and all overlap the authoritative phase total.
These measurements therefore do not establish a validation-free arithmetic
ranking or an application-level speedup. The selected blend and fixed right
rule can also have different measured timing despite identical mathematical
directions, because their implementation paths and timing noise differ.
The frontier's shared setup is 736.507 microseconds per case on average;
for example the right-rule pair plus horizon-one setup is 780.548 microseconds,
far above its update-only 44.041 microseconds. Shared setup totals 0.397713741
seconds across 540 cases and is not multiplied by methods or masses.

Conditional Task12 is **not admitted**, as recorded in `STUDY-003` in the
[decision ledger](../protocol/decisions.jsonl). The search returned the same
fixed rule; a selected-versus-right trajectory comparison would duplicate a
mathematical rule. The completed context diagnostics establish algebra, but
this study has not declared an application objective and rewrite constraint
that justify extra context against anchor/collapse alternatives. A future
trajectory study needs that specific question, its own prospective protocol,
fresh allocation and the required application baselines. This recommendation
does not claim that training questions are uninteresting or that contextual
methods cannot be useful.

All four generated figures were visually inspected. Shear and cycle plots
preserve exact formulas, with a measured-underflow marker; the tradeoff plot
distinguishes contextual information. An authorized post-study presentation
amendment corrected the condition plot's automatic log-axis range and legend.
The corrected axes use observed conditions, while the genuine wide two-suite
intervals remain unmodified. Exact per-stratum values remain in
`tables/scalars.json`; the scalar hash did not change.

All actual study data were generated under historical scientific source
`ced296c672dc47653da55e4e75fc2b5d7a1c08c637b20b6fc945fe389ea16d35`.
The post-study fixture/renderer amendment had full source hash
`f86ff05b56ae7568ac156aacf9945c79a3de4e2179760251926565b336f454d8`.
The final publication-classification amendment has current full source hash
`d39d91204c82a01ebe357bcdd645237ba0f7a1aff85a9f021d7342059905a1ca`.
These are deliberately separate identities. Historical artifact reporting and
audit use retained source evidence. Live generation/resume with old configs
requires the exact recorded study source; current amended code correctly
rejects source mismatch. A new scientific run needs fresh linked IDs/configs;
no provenance equality check was relaxed and no measurement was rerun.

Code was independently reviewed and passed 243 tests before actual execution.
No source or dependency changes occurred during measurement. The later
amendment changed only two test files and the figure renderer. Branch/config commit
`afab4c2` preceded all frontier/stress draws. The original blueprint and notebook
remain unchanged. No new literature retrieval or novelty verification was done;
the source ledger retains inherited access limitations.

Before the presentation amendment, the actual artifact audit passed:
71 references, three runs, canonical scalars/claims/stages and all four re-rendered figures. Independent regeneration
to `/tmp/rilo-study-regenerated` reproduced all six outputs byte-for-byte with
identical evidence references. Reporting took 108.539837625 seconds; regeneration
took 106.093649250 seconds. These are publication overhead, separate from the
completed experiment receipts, and exclude final manifest writing/audit.

The first final configuration-aware test run exposed two pre-existing fixture
assumptions: durability tests copied the live project registry but asserted its
first allocation was run 0, after the actual study had correctly advanced its
next available run ID to 1. The allocator and real registry were correct.
Amendment `POST-STUDY-001` replaces that dependency with a canonical temporary
registry fixture, preserving both filesystem-sync transition checks. The two
focused tests and all 21 artifact tests now pass.

Amendment `POST-STUDY-002` records the renderer diagnosis: repeated interval
artists after log scaling introduced log10(1+eps) into Matplotlib's data limits.
The fix uses the observed-condition range and a shared readable method legend.
A self-contained regression verifies range/legend behavior, unchanged scalar
bytes, and preservation of unbounded interval endpoints. All 46 covering
artifact/reporting/study tests passed. The final independent full suite passed
**244 tests in 132.558 seconds**,
exit 0 (`/tmp/rilo-final-amended-tests.log`). The earlier two-failure run remains
part of the amendment history. The later classification correction is recorded
below; its fresh final gate is separate. The renderer-amended actual report
changed only `figures/condition.png`; scalars,
findings, the other three PNGs and all 71 evidence references are unchanged.
The amended actual audit passed with 71 references and three runs. Independent
regeneration to `/tmp/rilo-study-amended-regenerated` reproduced all six amended
outputs byte-for-byte, with the same 71 evidence references and unchanged
scalar hash. Amended reporting took 114.273563833 seconds; regeneration took
109.964824916 seconds under the same publication-only timing boundary. The
final verification also rechecked every historical reference, original inputs,
real registry, no-candidate copies and both source identities. No unresolved
implementation issue remains from the two post-study findings.

Old renderer SHA-256:
`e097dfb79690efe39b1a1737aeb3b54a557fd9fb159d72fbae61fe54fe3516bc`.
New renderer SHA-256:
`249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735`.
The [amendments](../protocol/amendments.jsonl) bind both hashes, historical and
current source identities, unchanged scalar hash and archived prior manifest.
The pre-amendment report/audit/regeneration evidence remains retained in
`runs/study/pre-amendment-report` and the earlier command records. No actual
registry entry, raw study artifact, config or no-candidate decision changed.

Final review identified a mixed-replication publication issue: one favorable
eligible child could give its parent an unqualified replicated-improvement
label despite another linked sensitive, failed or negative child. Amendment
`POST-STUDY-003` requires a nonempty eligible linked child set with every child
reporting `robust_superiority`. Otherwise the parent retains
`replication_required_or_sensitive`; each numerical `claim_status` and each
child outcome remains unchanged. Unrelated or ineligible children do not
qualify or veto a parent's label. This is a publication-classification change,
with no schema expansion, generation, protected draws or bootstrap recomputation.
The in-memory regression failed in all ten mixed-outcome/order cases before
the correction and then passed; all 27 reporting/study covering tests passed.
The controller's fresh full suite passed **246 tests in 122.711 seconds**, exit 0
(`/tmp/rilo-final-publication-tests.log`). The actual artifact audit passed with
71 references, three runs, historical evidence only and the unchanged scalar hash.
The earlier 244-test result above belongs to the fixture/renderer source.
The captured controller commands/results and full test log are retained locally
in `runs/study/final-controller-verification.json` and
`runs/study/final-controller-tests.log`; these observation records add no draws.

Classifier SHA-256 before the correction:
`9435f523e9bf5ffd853d06a5bd4ee44fdf1cb0bb1b8dc0c69c0acb0c58c397bf`.
Classifier SHA-256 after the correction:
`54636cf41d3a58336008535b4453d9d44ae54aa259f380bc72ef9088b429176d`.
The renderer identity remains
`249fd231a7daa52665e20bb13a11f14ae3851008c4753126ae8754b5d74aa735`.
The actual study has no confirmatory candidate or replication, so its six report
outputs, scalar hash, report manifest, raw/config/decision/registry bytes and
historical source bindings remain unchanged. Future generation retains strict
source identity; historical reporting/audit uses the retained evidence.

The optional [execution decision record](../docs/superpowers/execution-decisions.md)
preserves all 16 chronological controller rulings, their reasons and costs if
wrong, and the 13 individually adjudicated final-review scope exclusions.
It documents coordination choices and claim boundaries; it adds no scientific
measurements or inference.

| Retained evidence | SHA-256 |
|---|---|
| Development selection | `9a229e018db11ee370ac63e3e6d534577673e1cb0e212f18ad7ecc33630cea52` |
| Development admission | `e80794ecdf109549e1ad2ee1503773e6842444489e140f17bde16c354be4826e` |
| Identical tracked/development no-candidate decisions | `9967175318a383719d10069d16949cb335570df7c6250c1838ab8ce980321c77` |
| Stress artifact | `d1cb7de482e79c0c0d5bfb21b4ec01b223ad712faffeac7513f1a1eba0daf2f8` |
| Stress admission | `9bf2cb6f66e3a8df28d34798845c002fc9a9d2bf9b0c8add3fa1196d907783c3` |
| Frontier receipt | `58be412ecf1cb28b049b42bc5c95463d7093f140c1468e88f8b3f971fee4a592` |
| Explicit report input index | `a7e0ae9ec123fc4d58041c05fbe1b87a98dff55e02c94560f1a2a82fb5cb3dd1` |
| Canonical scalar table | `c64ca126c528c3e2da58fd791a7762bc672c0e1fe20e30982d2e7ea2ca5b7e7c` |
| Pre-amendment report manifest (archived) | `92e327a64741d11850c4a4ef6b1c4cf2d0f6305c22739ced7609f10aaeb659b0` |
| Amended report manifest | `6dfd5327c9f8d06d6f061c123843d83059fba88a0f065fe90d4859276d3d2d94` |
| Amended condition figure | `86080abce8c6aa6ccf37bb414534ed483ff020d115e3f395e99cfe6d3c37f547` |

Raw runs and generated tables/figures remain retained locally and ignored by
git. A repository clone alone does not contain those bulky artifacts. Final
report regeneration requires the retained artifact roots and pinned environment;
paths and all input/output hashes are in the generated report manifest. The
generated [findings](findings.md) remain unedited, with supporting
[scalar tables](tables/scalars.json) and four figures:
[shear](figures/shear.png), [cycles](figures/cycles.png),
[condition diagnostics](figures/condition.png), and [tradeoff](figures/tradeoff.png).
