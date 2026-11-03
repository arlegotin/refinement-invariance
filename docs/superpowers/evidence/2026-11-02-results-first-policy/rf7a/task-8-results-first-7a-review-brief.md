# RF7A frozen staged static review — RELEASED

You are reviewing one task's implementation: first whether it matches its
requirements, then whether it is well-built. This is a task-scoped gate,
not a merge review — a broad whole-branch review happens separately after
all tasks are complete.

## What Was Requested

Read the task brief: .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-7a-brief.md

Global constraints from the spec/design that bind this task:

- Work on current `main`; meaningful local commits, no push/merge/worktree switch. Parent whole-branch review base remains `3323774`; no duplicate broad review.
- Preserve original field evidence, run1/run2, archived source82, frozen input8f/snapshotbf1 and their registry history byte-for-byte. Append fresh allocations/decisions; never rewrite old records.
- CPU float64, existing locked environment, one scientific compute worker, no new dependencies/accelerator.
- Preserve all32strata,2development suites,4fresh all18method frontier suites, primary twins, H128, native gradient accounting, milestones4/16/48, numerical tolerances and optimizer/row/curve mathematics.
- Preserve exact11-word PCG64 construction/maps, training-only tuning, evaluator isolation, full denominators, independent protected data and fixedN inference.
- Preserve confidence.95, h=.02, materiality.01, SD relative half-width.4 and MC target h/10. No protected outcome top-ups, favorable interval selection, protected retuning or repeat-until-positive replications.
- Use measured physical memory/storage safeguards and prospectively recorded safe provisioning. Preserve old4GiB/8GiB facts only in legacy policies; new policy does not invent a fixed resource envelope unrelated to real capacity.
- New trajectory configv2/protocolv3 and field config/protocol schema2 use strict `results_first_execution_v1`. No infinity/huge-deadline workaround, unknown-field loophole, legacy promotion, source trust bypass or old-failure relabeling.
- New live constructors/templates/CLI default to results-first. Old explicit schemas remain for historical reads and synthetic conformance; no new actual work under capped policies. Never mutate source-bound old actual configs to change defaults.
- Source/test review and freeze precede actual report/science. No tests draw actual suite data or use mutable actual registries/configs as fixtures. Do not rerun completed original field science.

## Review Focus

1. A slow last pair, calibration child, final seal or audit must remain complete under new policy; fake clocks beyond every old limit must change timing only (Tasks2–4).
2. A rehashed new-kind wrapper around capped old config/source/receipt must reject before discovery/RNG; old inputs retain exact outcomes and new roots cannot pool run2observations (Tasks1/7).
3. More than20bootstrap batches must reduce the retained MC standard error through `1/sqrt(B)`, with complete contiguous chunks, exact pooled percentiles and bounded memory even in audit (Task5).
4. Pilot expansion beyond28 and fixedNabove32 must follow SD-only immutable prefix evidence; source/config remain fixed, no range overlap or outcome-based protected top-up (Task6).
5. Removing time gates must not hide real memory/storage failure, unknown interrupted tails, missing primary rows or unfavorable linked replication results (Tasks2/3/6/7).




## What the Implementer Claims They Built

Read the implementer's report: .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-7a-report.md

## Diff Under Review

**Base:** d314fb46c3a077e50e03c44a7e2af05b2556b275
**Head:** IMMUTABLE_STAGED5599e0e0_HEAD_HELD_AT_D314
**Diff file:** .superpowers/sdd/2026-11-01-paired-training/review-rf7a-staged-5599e0e0.diff

Read the diff file once — it contains the commit list, a stat summary,
and the full diff with surrounding context, and it is your view of the
change. The diff's context lines ARE the changed files: do not Read a
changed file separately unless a hunk you must judge is cut off
mid-function — and say so in your report. Do not re-run git commands.
If the diff file is missing, fetch the diff yourself:
`git diff --stat d314fb46c3a077e50e03c44a7e2af05b2556b275..IMMUTABLE_STAGED5599e0e0_HEAD_HELD_AT_D314` and `git diff d314fb46c3a077e50e03c44a7e2af05b2556b275..IMMUTABLE_STAGED5599e0e0_HEAD_HELD_AT_D314`.
Do not crawl the broader codebase. Inspect code outside the diff only
to evaluate a concrete risk you can name — one focused check per named
risk, and name both the risk and what you checked in your report.
Cross-cutting changes are legitimate named risks: if the diff changes
lock ordering, a function or API contract, or shared mutable state,
checking the call sites is the right method.

Your review is read-only on this checkout. Do not mutate the working
tree, the index, HEAD, or branch state in any way.

## You Do Not Dispatch Subagents

Do all of this review yourself. Never spawn a subagent to review part
of the diff, and never spawn another reviewer for a second opinion.
This process already provides every review seat the work gets; a
reviewer you spawn duplicates one of them at full cost, and its
verdict counts for nothing. If the diff feels too large for one
pass, review it in passes yourself and say so in your report.

## Do Not Trust the Report

Treat the implementer's report as unverified claims about the code. It
may be incomplete, inaccurate, or optimistic. Verify the claims against
the diff. Design rationales in the report are claims too: "left it per
YAGNI," "kept it simple deliberately," or any other justification is the
implementer grading their own work. Judge the code on its merits — a
stated rationale never downgrades a finding's severity.

## Tests

The implementer already ran the tests and reported results with TDD
evidence for exactly this code. Do not re-run the suite to confirm their
report. Run a test only when reading the code raises a specific doubt
that no existing run answers — and then a focused test, never a
package-wide suite, race detector run, or repeated/high-count loop. If
heavy validation seems warranted, recommend it in your report instead of
running it. If you cannot run commands in this environment, name the
test you would run.

Warnings or other noise in the implementer's reported test output are
findings — test output should be pristine.

Evidence you cannot see is not evidence that doesn't exist. If the
report or its test evidence looks truncated, or you cannot locate the
results it claims, re-read the file at its stated path — and if it is
genuinely missing or garbled, report that as a gap for the controller.
Re-running the suite to regenerate what you failed to read is not
verification; illegibility of the evidence is not invalidation of it.

## Part 1: Spec Compliance

Compare the diff against What Was Requested:

- **Missing:** requirements they skipped, missed, or claimed without
  implementing
- **Extra:** features that weren't requested, over-engineering, unneeded
  "nice to haves"
- **Misunderstood:** right feature built the wrong way, wrong problem
  solved

If the brief lists several files each with its own change (a batched
dispatch), check the diff against that list file by file: every listed
file must have its corresponding hunk. A listed file the diff never
touches is a Missing finding, no matter how clean the rest of the
batch looks.

If a requirement cannot be verified from this diff alone (it lives in
unchanged code or spans tasks), report it as a ⚠️ item instead of
broadening your search.

## Part 2: Code Quality

**Code quality:**
- Clean separation of concerns?
- Proper error handling?
- DRY without premature abstraction?
- Edge cases handled?

**Tests:**
- Do the new and changed tests verify real behavior, not mocks?
- Are the task's edge cases covered?

**Structure:**
- Does each file have one clear responsibility with a well-defined interface?
- Are units decomposed so they can be understood and tested independently?
- Is the implementation following the file structure from the plan?
- Did this change create new files that are already large, or
  significantly grow existing files? (Don't flag pre-existing file
  sizes — focus on what this change contributed.)

Your report should point at evidence: file:line references for every
finding and for any check you would otherwise answer with a bare
"yes." A tight report that cites lines gives the controller everything
it needs.

Write the FULL report at the specified path: begin directly with the
spec-compliance verdict. Every line is a verdict, a finding with
file:line, or a check you ran — no preamble, no process narration,
no closing summary.

## Calibration

Categorize issues by actual severity. Not everything is Critical.
Important means this task cannot be trusted until it is fixed: incorrect
or fragile behavior, a missed requirement, or maintainability damage you
would block a merge over — verbatim duplication of a logic block,
swallowed errors, tests that assert nothing. "Coverage could be broader"
and polish suggestions are Minor.
If the plan or brief explicitly mandates something this rubric calls a
defect (a test that asserts nothing, verbatim duplication of a logic
block), that IS a finding — report it as Important, labeled
plan-mandated. The plan's authorship does not grade its own work; the
human decides.
Acknowledge what was done well before listing issues — accurate praise
helps the implementer trust the rest of the feedback.

## Output Format

### Spec Compliance

- ✅ Spec compliant | ❌ Issues found: [what's missing/extra/misunderstood,
  with file:line references]
- ⚠️ Cannot verify from diff: [requirements you could not verify from the
  diff alone, and what the controller should check — report alongside the
  ✅/❌ verdict for everything you could verify]

### Strengths
[What's well done? Be specific.]

### Issues

#### Critical (Must Fix)
#### Important (Should Fix)
#### Minor (Nice to Have)

For each issue: file:line, what's wrong, why it matters, how to fix
(if not obvious).

### Assessment

**Task quality:** [Approved | Needs fixes]

**Reasoning:** [1-2 sentence technical assessment]

Read FULL adopted authority/field companion including R86 exact fixture projection, and the resource companion's required authority rule. Review ONLY RF7A immutable authority/cold historical lineage/legacy trajectory producer guards and its exact implemented scope; RF7B lifecycle and RF7C field/public completed pipeline remain distinct future gates. Assess all actual changes independently; no pre-judged findings. FULL report .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-7a-review.md, final short spec/quality verdicts+counts/path. No source imports/tests/mutations/subagents without a concrete task-specific reason; root independently verifies frozen logs/current/committed identities. Old cold histories must be constructed once source-distinct via codecs/real temporary allocation and stopped evidence, validated by unchanged readers, without live legacy production exception, forged completed owner or patched trust validator. Actual project data/config/registries are never test authorities. R86 preserves fixture2/prod4 frontier and immutable stage-word seed separation without config/generator/map changes.


CurrentcandidateisEXACTSTAGEDsnapshot, no sourcecommit. Rootverified95current/index/standalonesnapshot, exact17filepatch and all10protectedbasefiles, scopedhistory/math/generatorproof andformat0. Proof rf7a-logs/controller-staged-identity.json. Full required95actualPASS/source5599e0e0, rootEVERYverboseparent/MFs/flagsverified. affected01runningwithfailuresobserved; R89test-onlymigrations2filesplannedafterexit. Review THIS immutable17filepackage STATICONLY(noimports/tests); source/tests willchangeonlyafteractiveprocessfullyexits. R89finaltestdeltaneedsexactscopedreview/finalidentityandactualmodulepassesbeforeacceptance. Do not inferfinalaffected/full-discoverysuccess or wholeRF7release. Initialreport'squeuedwordingwasupdated; latestreportedactualstatusisrunning/failuresobserved. Fullyassessproductioncodeindependentlyandrecordactualgaps; no pre-judgedfindings. Rootwillnotapplyverdicttodifferentcodewithoutreviewingdelta.
