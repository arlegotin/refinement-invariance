# R1 source review: historical report reader repair

## Spec Compliance

- **❌ Issues found — one new Important issue (R1-I1).** Tentative deferred reads acquire authoritative owner dependencies even when validated FIELD context excludes those files from the historical closure. This violates the required preservation of contextual interpretation and historical purity: `src/rilo/trajectory_report_inputs.py:235`, `src/rilo/trajectory_report_read.py:116`, `src/rilo/trajectory_report_read.py:206`.
- **Task quality: Needs fixes.** The owner/proof implementation and recorded gates substantially cover the requested repair, but the newly introduced dependency contamination must be corrected before this source deliverable can be trusted.
- **Counts for this source delta:** Critical **0**, Important **1**, Minor **0**. Separately inherited and still disclosed: Important **1**, H1. H1 is not counted again as a new R1 finding.
- **⚠️ Cannot verify — downstream R2:** actual frozen-input report/audit duration within 600 seconds each, process peak memory within 4 GiB, byte-identical actual regeneration of all seven scientific outputs, and visual inspection of all four actual plots. These require the separately held operator run; neither the synthetic counters nor the source gates establish them. The report correctly leaves these unclaimed (`docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/task-8-report-reader-repair-report.md:91`).

## Strengths and assessed requirements

- Explicit ownership and lifetime are enforced without ambient state. Closure clears retained state; proof rechecks require the active owner, completed identity, and exact stored proof. Pending cycles reject before authority is returned (`src/rilo/trajectory_report_read.py:78`, `:199`, `:212`). Payloads use immutable canonical bytes and detached exports; the lifecycle test exercises mutation, foreign owners, closed owners and cycles (`tests/test_trajectory_report_read.py:92`).
- Cold and owned envelope readers share the canonical parser, while private task/terminal/curve adapters retain the existing numerical and array validation bodies (`src/rilo/artifacts.py:140`, `src/rilo/trajectory_artifacts.py:36`). The failed earlier cold-dispatch gate is preserved, and the final diff restores public cold helper dispatch rather than weakening the cycle test.
- Supported reads hash the bytes actually consumed and bind file identity; proof hits rehash every recorded dependency. Derived index/seal pins and path-resolution/absence guards survive reuse (`src/rilo/trajectory_report_read.py:103`, `:131`, `:144`, `:199`). The array/journal/row, seal/overrun, encoding and path-resolution tests cover concrete failures (`tests/test_trajectory_report_read.py:127`, `:213`, `:282`, `:293`, `:320`).
- Opaque protected/pilot ancestry is marked before its cold route, and nonreusability propagates to every enclosing frame (`src/rilo/trajectory_protocol.py:153`, `src/rilo/trajectory_report_read.py:195`). The unfinished-ancestor test checks null proof and two complete semantic validations (`tests/test_trajectory_report_read.py:112`). Completed-suite and qualification paths remain conservatively marked (`src/rilo/trajectory_report_inputs.py:315`, `:343`; `src/rilo/trajectory_reporting.py:230`, `:245`).
- Unfinished validation retains exact frozen closure comparison, row/evidence checks and false eligibility. Closure views preserve references, roots, admission projections and FIELD contexts; merges retain conflict checks (`src/rilo/trajectory_unfinished.py:137`, `src/rilo/trajectory_report_inputs.py:268`, `:275`). The shared-history test checks two unique unfinished validations, one recovery validation and canonical cold/owned equality (`tests/test_trajectory_report_read.py:63`); the row-bearing fixture also compares complete outputs (`:82`).
- Public assembly/build/audit receive fresh owners. Build barriers precede output writes and manifest certification; audit independently reconstructs scalars and figures before its final barrier, within the operation timer (`src/rilo/trajectory_reporting.py:320`, `:325`, `:338`, `:349`, `:377`). Render-time evidence changes are exercised in both build and audit (`tests/test_trajectory_report_read.py:176`).
- The 64 MiB decoded-JSON LRU measures retained Python objects and evicts safely; the report distinguishes that bound from total process memory (`src/rilo/trajectory_report_read.py:172`, `tests/test_trajectory_report_read.py:271`). No actual timing or peak-memory assertion is inferred from this implementation.
- The source delta contains the ten scoped source modules and new reader tests, with no scientific/configuration/dependency changes in the supplied package. Private recovery/admission/stage paths share validation and keep live inventory validation out of owned historical use (`src/rilo/trajectory_recovery.py:181`, `src/rilo/trajectory_evidence.py:148`, `:450`). Recorded preservation checks cover the source allowlist and unchanged producer bodies separately from the archived science identity (`docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/task-8-report-reader-preservation.py:60`, `:70`).

## Issues

### Critical — 0

### Important — 1 new issue

**R1-I1: tentative contextual reads leak into reusable proof and final-barrier dependencies.**

**Locations:** `src/rilo/trajectory_report_inputs.py:225`, `:235`, `:236`; `src/rilo/trajectory_report_read.py:116`, `:122`, `:165`, `:206`. Related coverage gap: `tests/test_trajectory_report_read.py:147` and `:255`.

`_deferred_order()` is explicitly tentative: it may inspect a source-ledger citation to determine ordering, then authoritative FIELD/admission context can suppress that citation. Its new owned branch nevertheless calls `report_read.bytes(plain)` and owner-aware `_evidence_value`. Every successful read goes into the owner's permanent `_dependencies`/`_paths` and every active semantic frame. Relative-path planning also records owner guards through `_absolute_reference`. There is no removal or separation when the eventual contextual owner excludes the prospective edge. Consequently `barrier()` rechecks files that are absent from the authoritative closure, and an enclosing proof can similarly adopt tentative dependencies.

This is observable with canonical absolute references, one wrapper and one schema-owned FIELD graph. No ambiguous shared relative wrapper is needed. In the focused reproduction below, the owned and cold closures/roots are identical and the contextual citation is absent from both. Nevertheless, the owned ledger pins the citation. Changing only that unretained citation leaves a fresh cold closure identical but makes the owned final barrier reject. A source document that is merely contextual can therefore block publication after a change during rendering; the adopted historical dependency boundary has changed.

**Focused reproduction, executed once on the candidate:**

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1 .venv/bin/python - <<'PY'
from pathlib import Path
import tempfile, json
from tests.test_trajectory_execution_recovery import retained_field_report_fixture
from rilo.trajectory_evidence import file_reference
from rilo.trajectory_report_inputs import EvidenceClosure
from rilo.trajectory_report_read import _ReportReadScope
from rilo.artifacts import IntegrityError
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    citation=root/'context-only.txt'; citation.write_text('original citation')
    citation_ref=file_reference(citation)
    manifest,field=retained_field_report_fixture(root/'field',citation=citation_ref)
    wrapper=root/'wrapper.jsonl'; wrapper.write_text(json.dumps(manifest)+'\n')
    refs=[file_reference(wrapper),field['ledger']]
    cold=EvidenceClosure(); cold.walk(refs); expected=cold.result()
    with _ReportReadScope() as owner:
        owned=EvidenceClosure(_report_read=owner); owned.walk(refs); actual=owned.result()
        print('closure_equal',actual==expected,'roots_equal',owned.roots==cold.roots)
        print('citation_retained',citation_ref in actual,'citation_pinned',(str(citation),citation_ref['sha256']) in owner._dependencies)
        owner.barrier(actual)
        citation.write_text('later contextual citation')
        cold2=EvidenceClosure(); cold2.walk(refs); print('cold_after_mutation_equal',cold2.result()==expected)
        try: owner.barrier(actual)
        except IntegrityError as e: print('owned_barrier_after_mutation',type(e).__name__,str(e))
        else: print('owned_barrier_after_mutation PASS')
PY
```

Observed output (exit 0, 0.757 seconds):

```text
closure_equal True roots_equal True
citation_retained False citation_pinned True
cold_after_mutation_equal True
owned_barrier_after_mutation IntegrityError immutable evidence hash/path mismatch
```

**Required repair:** keep speculative ordering reads and resolution observations separate from authoritative operation/proof dependency state. Authoritative traversal must still perform the complete expected-hash, parser, namespace and semantic checks when it actually adopts an edge. Do not remove a dependency/guard that another authoritative route already established, grant authority merely because tentative traversal read a file, or weaken the final barrier. Add a regression using an existing, hash-matching contextual citation whose bytes change after closure validation: closure/root equality, proof reuse where applicable, and final barrier must remain unaffected. Cover the analogous admission/context path and confirm ordinary retained dependencies still invalidate reuse/barriers. This is a scoped dependency-capture correction, not a request to redesign H1 ordering.

### Minor — 0

## Inherited H1 and effect of this delta

- The disclosed H1 is still real: tentative discovery deduplicates a newly discovered shared wrapper by path/hash and may choose a different inherited namespace from authoritative traversal (`src/rilo/trajectory_report_inputs.py:215`; preserved finding at `docs/superpowers/paired-training-known-limitations.md:1`). The R1 diff retains that ordering algorithm; it adds owned readers/guards rather than a namespace-ordering repair.
- I ran the documented two-wrapper/one-shared-wrapper reproduction once against both current cold and owned routes, using the existing temporary FIELD fixture. The only ordering change between inputs was the separately pending ledger. Both successful routes were checked against the complete expected reference list and exact scientific roots; the owned route also ran its barrier:

```text
wrappers_then_ledger cold IntegrityError immutable evidence hash/path mismatch
wrappers_then_ledger owned IntegrityError missing or symlinked report evidence
ledger_then_wrappers cold PASS expected_equal True roots_equal True
ledger_then_wrappers owned PASS expected_equal True roots_equal True
```

- This preserves evidence that H1 is inherited, not a new R1 repair claim or a newly counted R1 ordering defect. R1-I1 is different: it reproduces with canonical absolute citations and no competing inherited namespaces. The new owner ledger turns tentative contextual reads into persistent requirements, even though returned references and roots remain correct. The canonical-reference/schema-owned-root contract used to park H1 does not exclude that reproduction.

## Evidence assessed and checks performed

- Reviewed source package BASE `12c0e0fba54a5df2819bbae5d5a8e36d944b22f3` through HEAD `a8a0b3d5086ad3739a7909cc269ec80b607992a3`, all five commits. Read source hunks once, in file order. The task brief's relative design link was unavailable in its scratch location; the linked committed design was read at `docs/superpowers/specs/2026-11-02-historical-report-reader-repair-design.md`, including its builder resolution. No git derivation or branch/source/index changes were performed.
- Named additional inspection: **tentative-read authority contamination**. The diff cuts off the middle of `EvidenceClosure.file()` and the deferred `scan()` helper, so I read their missing context in `src/rilo/trajectory_report_inputs.py:145` and `:244`. To build the one focused check, I inspected the existing temporary FIELD/admission fixtures and relevant deferred-context tests at `tests/test_trajectory_execution_recovery.py:627`, `:688`, `:734`, `:774`, `:796`. No broader codebase crawl was performed.
- The genuine pre-implementation RED assertion is `4 != 1`, not an import failure (`docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/task-8-report-reader-initial-handoff.md:16`). Preserved schema and parser/guard RED logs describe concrete missing-exception failures, followed by source corrections and GREEN evidence. The first covering attempt's cold-dispatch failure remains in the evidence and is not represented as a final passing gate.
- Parsed all retained unittest logs, counted actual test result lines, and checked nonpassing/diagnostic lines. Final focused **14/14**, covering **229/229**, full **475/475** match their recorded summaries, with all final test lines `ok` and no warning/error/traceback output (`task-8-report-reader-focused.log:17`, `task-8-report-reader-covering.log:232`, `task-8-report-reader-full.log:478`, all under `docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/`). A passing test name containing `overflow_warnings` is a test name, not emitted warning noise.
- Assessed the serial gate runner and structural summary: exact locked environment and required commands, before/after source-manifest comparison, exit 0, wall seconds 7.219/244.026/356.634 (`docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/task-8-report-reader-gates.py:11`, `:16`; `task-8-report-reader-gates.json:1`). Independently hashed the three retained manifest artifacts; each matched its corresponding gate identity. Final manifest has 78 entries and SHA `24a773671fee547e03229ee7603dfc9d79c874a6c2deb5a4ecfd590531ff4807`. The controller-supplied independent live-source/every-test-line check was not repeated.
- Assessed preservation verifier and matching JSON/log evidence: frozen science82 archival manifest is separated from new renderer identity; 85 historical items, old summary, 17,355 stopped paths, append-only registry, 17,476 inventory entries, input/snapshot hashes and 39,995 references are reported preserved. The report retains 576 rows, completed ID6000000, false observation eligibility, null protected protocol/qualification, valid four actual/seven draft configurations, and 1,592,676,073 retained bytes below 8,589,934,592 (`docs/superpowers/evidence/2026-11-02-historical-report-reader-repair/task-8-report-reader-preservation.py:20`, `:30`, `:47`, `:60`; `task-8-report-reader-preservation.log:2`). No preservation or broad test suite was rerun in this review.
- Only the two named, small temporary metadata checks above were executed. No actual report/audit/science/capture, allocation, registry edits, source changes, commits or subagents occurred. This requested review document is the only persistent write.

## Assessment

**Spec compliance: Issues found. Task quality: Needs fixes. New severity counts: 0 Critical / 1 Important / 0 Minor; separately inherited: 1 Important H1.**

The operation-owned design, conservative opaque fallback, shared validation bodies and gate evidence support the central once-per-operation repair. R1-I1 nevertheless changes which files have authoritative historical status, so the passing suites do not close this source deliverable. The separate actual R2 timing, memory, audit and regeneration gate remains pending.
