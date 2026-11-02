# Paired refinement training outcomes

Publication status: **not_run**. Production claim eligible: **False**.

C = A_right,rewritten - A_gd_raw,rewritten. Independent unit: whole suite.
Planned N: None; planned strata per suite: None.

| Stage | Status | Reason / retained outcomes |
| --- | --- | --- |
| calibration | completed | [{'kind': 'trajectory_calibration_v1', 'resource_passed': True, 'accounting_status': 'exact', 'outcome': None}] |
| confirmatory | not_run | Not admitted: original primary right_raw tuning was unresolved under its fixed profile allowance; no protected data drawn. |
| development | incomplete | Controller-directed SIGINT after repeated admission archive reads forecast a suite beyond the fixed scientific allowance; original attempt never resumes. |
| eta_controls | completed | [{'kind': 'trajectory_eta_controls_v1', 'resource_passed': True, 'accounting_status': 'exact', 'outcome': None}] |
| frontier | not_run | Not run after controller-directed stop of original chosen development; no retry under original source. |
| inference | not_run | Not admitted: original primary right_raw tuning was unresolved under its fixed profile allowance; no protected data drawn. |
| oracle | not_run | Not admitted: original primary right_raw tuning was unresolved under its fixed profile allowance; no protected data drawn. |
| pilot | not_run | Not admitted: original primary right_raw tuning was unresolved under its fixed profile allowance; no protected data drawn. |
| replication | not_run | Not admitted: original primary right_raw tuning was unresolved under its fixed profile allowance; no protected data drawn. |
| selection | completed | [{'kind': 'trajectory_selection_v1', 'resource_passed': True, 'accounting_status': 'exact', 'outcome': None}] |

All 18 methods are listed; selected_blend aliases right_raw and adds no hypothesis.

| Method | Status / failed rows | Access |
| --- | --- | --- |
| gd_raw | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| left_raw | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| right_raw | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| symmetric_raw | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| gd_normalized | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| left_normalized | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| right_normalized | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| symmetric_normalized | not_run / 0 | own factor, local gradient, fixed method configuration; no evaluator data |
| dense_flow | not_run / 0 | training X/Y, complete factor context and global gradient; contextual control |
| one_metric_factor | not_run / 0 | training X/Y, complete factor context and global gradient; contextual control |
| anchor | not_run / 0 | training X/Y, complete factor context and global gradient; contextual control |
| collapse | not_run / 0 | training X/Y, complete factor context and global gradient; contextual control |
| trace_exponential | not_run / 0 | training X/Y, complete factor context and global gradient; contextual control |
| dense_gd | not_run / 0 | training X/Y and dense parameter/native state; sham rewrites |
| dense_adam | not_run / 0 | training X/Y and dense parameter/native state; sham rewrites |
| dense_lbfgs | not_run / 0 | training X/Y and dense parameter/native state; sham rewrites |
| least_squares_qr | not_run / 0 | training X/Y; direct one-shot unrestricted dense least squares |
| least_squares_svd | not_run / 0 | training X/Y; direct one-shot unrestricted dense least squares |

| Unfinished stage | Retained partial terminal rows | Complete suite observations from partial rows |
| --- | --- | --- |
| development | 4 | 0 |

Retained scientific elapsed (lower_bound) ns: 2204586296459. Accounting complete: False.
Cost windows: data, gradient, objective trials, context, rewrites, I/O, evaluator, report. Physical recovery and objective-only calls remain separate from optimizer budgets.
Settings, all trials and tuning limitations, all four arm AUC/final risks, signed rewrite penalties, failures, geometry flags, determinant/condition histories and censored risk/training targets are retained in tables/scalars.json.
The time/risk/cost figure uses retained optimizer time and one-shot reference costs; it is descriptive. Exact eta controls have no sampling bands.
Eta controls absence reason: None.

- C is the protected primary finite-gradient-budget population-risk endpoint; negative favors right_raw.
- Final risk and D are separately labeled guardrails/secondary endpoints, never alternate primary tests.
- The fresh four-suite all-method frontier is descriptive, not protected optimizer superiority evidence.
- A positive publication requires unchanged independently seeded replication and an independent oracle; every linked outcome is retained.
- Fixture results, including numerically positive examples, are never production claim eligible.
- AUC improvement with worse final risk or measured cost is a tradeoff, not uniform superiority.
- D support does not establish mediation; this bounded synthetic full-rank diagnostic establishes no generalization, deployment, low-rank, stateful-invariance or best-optimizer claim.
- Whole suites are independent units; tasks, methods, twins, curve chunks and steps never inflate N.
- Failures, geometry stress, stalls and target nonattainment remain visible; no valid-subset primary inference.
- Endpoint invertibility checks do not certify an interpolating segment. Physical replay costs may exceed the logical gradient horizon.
