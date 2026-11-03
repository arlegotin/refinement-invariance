# RF6 frozen staged static review — released under R82

You are reviewing one task's implementation: first whether it matches its
requirements, then whether it is well-built. This is a task-scoped gate,
not a merge review — a broad whole-branch review happens separately after
all tasks are complete.

## What Was Requested

Read the task brief: .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-6-brief.md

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



## What the Implementer Claims They Built

Read the implementer's report: .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-6-report.md

## Diff Under Review

**Base:** 22142a546d43095bd1f94a422361e8c9bab8ce49
**Head:** STAGED_CANDIDATE_233b96c1_HEAD_HELD_AT_BASE
**Diff file:** /Users/artemlegotin/Documents/git_alter/refinement-invariance/.superpowers/sdd/2026-11-01-paired-training/review-rf6-staged-233b96c1.diff

Read the diff file once — it contains the commit list, a stat summary,
and the full diff with surrounding context, and it is your view of the
change. The diff's context lines ARE the changed files: do not Read a
changed file separately unless a hunk you must judge is cut off
mid-function — and say so in your report. Do not re-run git commands.
If the diff file is missing, fetch the diff yourself:
`git diff --stat 22142a546d43095bd1f94a422361e8c9bab8ce49..STAGED_CANDIDATE_233b96c1_HEAD_HELD_AT_BASE` and `git diff 22142a546d43095bd1f94a422361e8c9bab8ce49..STAGED_CANDIDATE_233b96c1_HEAD_HELD_AT_BASE`.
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

Write the full report at the specified report path: begin directly with the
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

Write the FULL report to .superpowers/sdd/2026-11-01-paired-training/task-8-results-first-6-review.md. Return short spec/quality verdicts and issue counts/path. Read FULL canonical planning contracts, including adopted Rulings78–82, and complete implementer report/evidence at their paths in bounded chunks. Record concrete cross-task requirements as cannot-verify with their exact future owner, and assess all implemented scope. No source/test/index/HEAD mutations or subagents.


R82: this is an exact STAGED source candidate, no source commit yet. Root has independently verified all92 current/index/report blobs, exact source patch SHA and history/math preservation; identity proofs in rf6-logs/controller-staged-*.json. Required final base and affected tests are running/pending on identical frozen bytes. Staged format check records exit2 at tests/test_trajectory_planning.py:320 (extra EOF blank), not waived; its eventual fix requires an exact new identity/delta review. Perform static review only; no tests, source/index/HEAD mutation or acceptance claim from pending validation. Report code spec/quality verdict independently; root later requires actual gate exits and final committed patch/source identity before applying it.
