# RF5 scoped review

## Spec Compliance

- ❌ Issues found: the new inference reader does not enforce configured Student-t confidence or the saved values' fixed-N denominator. See Important I1, `src/rilo/trajectory_oracle.py:314` and `src/rilo/trajectory_evidence.py:760`. These are explicit Global Constraints, not optional validation polish.
- Reviewed BASE `f39e82f6e05a09a9641ed4cf49a292983408e04d` through HEAD `5f5e1bb1188cd72a846f4a3f8ab4a2517b89ee94`, against the supplied brief, interface rulings62/63, and the adopted bootstrap specification, including Ruling64.
- All named source/test deliverables have corresponding hunks in the packaged diff. The additional RF3 test edit updates the pure bootstrap-budget accessor expectation while retaining its actual execution/freeze guards (`tests/test_results_first_execution.py:215`).
- ⚠️ Cannot verify end-to-end memory boundedness or actual release readiness from RF5: common physical inventory still retains per-file metadata. The dedicated implementation and independent review remain mandatory before actual RF7 release (`docs/superpowers/specs/2026-11-02-results-first-execution-design.md:112`; implementer report:52,202). RF5 does not remove the inventory checks or claim that this dependency is complete.
- ⚠️ RF6 pilot/frozen-N integration and RF7 protected, field-confirmation, and all-linked qualification publication are outside this gate. Their handoff remains explicit in implementer report:196–202; this review does not authorize removing those guards.
- ⚠️ Historical preservation and final source identity are controller evidence, not independently rerun here: `task-8-results-first-5-controller-source-history-check.json` records 87 committed source hashes, unchanged math/seed paths, and the exact scope of its preservation check, including `full_old_inventory_recheck=false`.

## Strengths

- The new helper has no elapsed/batch ceiling or outcome-directed continuation. It records the full positive batch count and checks UInt32 capacity before drawing; endpoint moments retain constant state and divide by sqrt(B) (`src/rilo/analysis.py:177`; `src/rilo/bootstrap_samples.py:99`). The 26-batch/52,000-draw and sign-reversal regression checks the actual repetition sequence and MC value (`tests/test_bootstrap_samples.py:25`).
- Immutable original-order chunks are bound by strict identity, exact byte/count/range checks, and the ordered commit chain; readers reject unknown root entries and constructors do not adopt unclosed work (`src/rilo/bootstrap_samples.py:146,271`). External merge fan-in is two, and existing sorted runs are verified instead of rewritten (`src/rilo/bootstrap_samples.py:190`).
- The independent audit uses saved data, rank-count scans, and separate endpoint-moment calculations rather than the producer's sort/merge or Welford accumulator (`src/rilo/trajectory_oracle.py:199`). The fixture compares pooled quantiles and MCSE with NumPy and records working-allocation/RSS evidence (`tests/test_bootstrap_samples.py:47,171`).
- The narrow typed closure keeps child records out of generic dependency maps, propagates obligations through nested views, rechecks at owned barriers, and streams child inodes before output writes (`src/rilo/trajectory_report_inputs.py:139,309,540`; `src/rilo/trajectory_report_read.py:209,217`). Mutation, nested-view, and hardlink regressions exercise those guarantees (`tests/test_bootstrap_samples.py:113,137`).
- The new producer binds the supplied protocol to the admitted owner's immutable protocol before constructing sample roots or drawing (`src/rilo/trajectory_protocol.py:859`). The existing capped bootstrap branch remains intact (`src/rilo/analysis.py:145`).

## Issues

### Critical

None.

### Important

**I1 — Bind Student-t confidence and the actual saved denominator to scientific configuration.**

Locations: `src/rilo/trajectory_oracle.py:314–316`, `src/rilo/trajectory_evidence.py:760`.

The new audit recomputes a Student-t interval using `entry['student_t']['confidence']`, which is itself untrusted evidence, rather than the configured confidence. It also converts `values[name]` without checking its length against `inference['planned_n']`. The enclosing reader only compares the declared `planned_n` with config fixed N; bootstrap `n` is checked against that declaration separately. Consequently, the Student-t denominator can differ from both while all reader checks pass.

A focused temporary fixture exercised the actual `validate_inference_samples` path with a valid results-first fixed-N2 configuration, three endpoint vectors `[-.031, -.029]`, and genuine retained bootstrap chunks. The original payload passed. Two separate mutations also passed:

1. Recompute every saved Student-t interval at confidence `0.5`; configuration and bootstrap confidence remain `0.95`.
2. Replace every saved values vector with `[-.031, -.030, -.029]` and recompute its 95% Student-t interval; configuration fixed N, inference planned N, and bootstrap n remain `2`, but Student-t n becomes `3`.

No hashes, chunks, RNG identity, claim flags, or configuration were changed in either case. Captured output:

```text
confidence ACCEPTED configured_n= 2 t_n= 2 t_confidence= 0.5
denominator ACCEPTED configured_n= 2 t_n= 3 t_confidence= 0.95
```

This violates preserved confidence and full fixed-N inference, and permits a self-consistent rehashed receipt to present intervals computed under different scientific settings. Fix the typed receipt validation to require exact endpoint/value keys, vector lengths equal to configured fixed N, and Student-t confidence/n equal to configuration before recomputation. The standalone schema2 audit should independently enforce its 0.95 confidence contract and planned-N denominator. Add regression cases for both mutations through the new reader. Validate missing-endpoint vectors consistently as part of that binding.

### Minor

None.

## Focused Checks and Evidence

- Read the supplied reviewer template and all project requirement/report inputs. Read the complete packaged diff in consecutive bounded chunks; an aggregate tool-output truncation required rereading only the obscured opening diff/spec portion. No fresh git diff or broad crawl was performed.
- Named cross-cutting risk: introducing inference2 validation might interact with the RF3 finalization boundary. Inspected the omitted `_finalize_stage_v2` context at `src/rilo/trajectory_evidence.py:471` (the packaged hunks did not include that function). The new payload validation runs before publication and the final physical/time observation. Physical resource observation and owner boundary calls remain in place. No separate RF5 finding is asserted about the pre-existing finalization/readback accounting contract.
- Named cross-cutting risk: reader scientific authority might be weaker than producer validation. Ran one focused two-case reproduction using `.venv/bin/python` with `PYTHONDONTWRITEBYTECODE=1` and all five supplied numerical-thread environment variables set to `1`; exit 0, 1.09 seconds. It generated only temporary synthetic numeric sample stores, invoked `validate_inference_samples` on the original payload and the two mutations above, and produced the quoted evidence. No actual study, registry, discovery, report, or protected suite data was accessed.
- Inspected final log tails: `rf5-logs/protocol-owner-final-green.log` records 119 tests in 102.457s, OK; `rf5-logs/final-affected-green.log` records 85 tests in 96.831s, OK. Searched those logs for warnings, errors, failures, and tracebacks; none found. The memory diagnostic is intentional fixture output. The report correctly distinguishes the earlier 85-test gate from the final committed-candidate 119-test gate (`task-8-results-first-5-report.md:192`). No suite was rerun.
- No source/test/index/branch changes were made. The only persistent reviewer write is this report.

## Assessment

**Task quality: Needs fixes.**

The retained-sample storage, precision continuation, and typed closure form a coherent RF5 implementation with meaningful bounded-state and mutation tests. Approval is blocked by I1's demonstrated scientific-authority gap in the new reader; the required common-inventory follow-up remains a separate release dependency.

Counts: 0 Critical, 1 Important, 0 Minor.
