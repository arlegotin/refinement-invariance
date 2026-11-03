# RF6 R85 test-only delta review

## Verdict

**ADDRESSED** — the exact R85 assertion split is present. **New issues: 0** (Important: 0; Minor: 0). This verdict covers only the single `tests/test_execution_policy.py` hunk in the frozen candidate4 `d03` to candidate5 `b065` delta. It does not reopen the prior production/source review or assert RF7 release readiness.

## Scope and finding

The reviewed diff, `review-rf6-r85-policy-expectation-only.diff`, has SHA-256 `d8067937a2d959a0eb16aab274776b73b221493c8c2168f80a34176e7e671e91`. Its sole code hunk is inside `test_null_authorized_v3_fixture_is_constructible_but_not_production`:

- The first three calls—`run_trajectory_phase(c)`, `admit_execution(c)`, and `prepare_trajectory_protocol(production)`—remain under the unchanged `ValueError` closed/integration regex.
- Only the fourth call, `authorize_trajectory_protocol(protocol, Path(tmp)/'live.json')`, moves to a separate `ValueError` assertion for the exact `results-first operations/seals require a resource provision` message. That matches the actual failure from `green-affected-02.log` and Ruling85's null-provision fixture expectation.
- Both assertions remain inside the unchanged discovery and child-RNG sentinels. The empty execution-journal assertion and all following missing-authorization, production-config, claim-eligible, production-scope, and legacy-version tamper/validation assertions remain untouched in the hunk. The earlier null-authority, nonclaimable fixture protocol checks also remain untouched.

This is a test expectation reconciliation only. The supplied frozen-candidate comparison and full92 source/test maps identify no production or other-test change; I reviewed the exact R85 diff rather than broadening the source review. The snapshot names `d03` and `b065` are content identities, not commit references; the final patch identity is reported as `dabecd280ddc552e98b007d2d7a240d253a0aee71c1c398c3665eabee42f50ed`, with actual source commit pending at review time.

## Validation evidence and limits

`green-policy-01.log` records all 10 tests in the complete amended policy module passing in 1.188 seconds. Its JSON ledger reports exit 0, stable before/after full92 maps, and final digest `b065cff35179488f8b3d3dbad47098b53d7eb29456ebed25cb39e7ed79a547c9`. The prior `green-affected-02.log` records 142 tests on reviewed `d03`, with 141 passes and one obsolete fourth-call regex failure; that run was not relabeled as passing or repeated on `b065`. The main task report records the R85 substitution of the complete corrected module and exact production/other-test equivalence evidence. This review ran no tests or imports and made no source, Git, index, or HEAD changes.

Prior source-review findings I1/I2/I3/M1 remain closed by the earlier review. The M2 diagnostic remains deferred. No full discovery, completed protected owner, or production authorization is inferred from this small test correction.
