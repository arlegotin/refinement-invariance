# Paired-training evidence-reader limitation

> **Closeout context, 2 December 2026:** this is a preserved historical limitation and review, not a claim that the generic reader is fixed or released. New scientific execution and arbitrary historical-report replay are outside the [supported closeout](../research-closeout.md). The earlier prospective recovery policies below remain historical context.

This page records the historical capped recovery and its parked generic-reader finding. The old 7200-second/8-GiB/descriptive-only authorization below applies to that sealed attempt. Prospective work follows the [results-first design](specs/2026-11-02-results-first-execution-design.md) and [plan](plans/2026-11-02-results-first-execution.md), with measured physical safeguards and scientific completion criteria. Elapsed duration cannot end the new project. The generic namespace finding still requires final triage; the preserved review below is unchanged.

The final source-repair review found one remaining Important issue in the generic historical reader. It is real and parked after the five-round fix cap. The exact stopped-study protocol passes with 17,313 references, seven protected roots and closure digest `6ad9ea41e9ca49cf7f1e0c7c90e55e7e9b5a1d92685b2491a36b76edd748f025`; the general reader does not yet guarantee order independence for a newly discovered shared JSONL wrapper interpreted under two different inherited relative roots.

The supplied reproduction has two wrappers supplying different roots, with only one relative target present. Moving the separately pending ledger changes failure into success. It does not demonstrate changed numerical results or evidence corruption in the actual stopped graph. It demonstrates an unresolved generic namespace/discovery contract. The full review is preserved verbatim below.

## Prospective bounded execution decision

Before any corrected data draw, the controller admits the already authorized single descriptive recovery only with canonical absolute external references and schema-owned artifact namespaces. Ordinary metadata wrappers that give the same referenced file different inherited roots are outside this execution's admitted metadata contract. The operator must validate the complete explicit closure before the interrupted report is frozen and before every corrected producer stage; retain each closure count/digest and canonical-root evidence. A failure holds dependent work without rewriting references or bypassing validation.

This is a bounded release with one known Important issue, not a clean general-reader review. It preserves all source/hash checks, original unknown cost, exactly one fresh run, 7200 additional scientific seconds, shared 8 GiB, unchanged mathematical settings and descriptive-only gates. Actual publication remains subject to audit, regeneration, preservation and Task8/final whole-branch review. The broad reviewer must triage this parked finding. No sixth source-fix round is dispatched.

**Cost if wrong:** a supposedly canonical generated graph could encounter the same ambiguity and block publication, causing rework or an incomplete descriptive outcome. A generic caller can still get order-dependent rejection. No further scientific retry or favorable-result selection is authorized. The controller's source identity is commit `f63438eae583f3c07492cf5202f57297434a25ab`, scientific hash `82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055`; current covering 126/full 461 passed on that source.

## Preserved scoped review

# Remaining H1 deferred owner discovery — scoped re-review, round 5

**H1 — NOT ADDRESSED in full. The exact round-4 wrapper/ledger reproduction is repaired, but tentative discovery still uses the wrong namespace for a shared wrapper that is not yet authoritatively pending. Moving the separately pending ledger changes failure into a complete successful closure.**

Reviewed the supplied `review-9645b5e..f63438e.diff` once, BASE `9645b5e904f8c1d3495477a6f556ab23ec987562`, HEAD `f63438eae583f3c07492cf5202f57297434a25ab`. Read the round-4 review first, including its verbatim Important reproduction, then round-5 constraints and only the ROUND5 report appendix. Scope is the remaining deferred wrapper-to-owner ordering requirement and breakage from this finalization change. Earlier FIELD projection, actual stopped-protocol boundary, direct admission resolution and I1/I2 remain closed.

## What this fix establishes

`src/rilo/trajectory_report_inputs.py:200` introduces tentative dependency ordering without calling authoritative `file()` traversal, installing contexts, retaining references or adding roots. `result()` at `:241` executes a planned entry only while its exact path/hash is authoritatively pending. This preserves the distinction between ordering information and ownership authority: descendants found only through a subsequently suppressed contextual citation do not independently become evidence.

The new tests exercise the exact round-4 two-order reproduction, nested JSON/JSONL wrappers, scalar outputs, ordinary dependency tampering, contextual-only owner isolation, wrapped conflicting FIELD contexts and wrapped typed admissions. Expected FIELD closures are assembled from fixture declarations. The already-pending shared-wrapper regression also correctly protects its established namespace. Source changes are confined to the closure module and tests; the FIELD projection helper is unchanged.

## Important — a newly discovered shared wrapper still gets a speculative namespace

**Locations:** `src/rilo/trajectory_report_inputs.py:214`, `:219`, `:236`–`:237`, and `:241`. Related coverage: `tests/test_trajectory_execution_recovery.py:796`.

Tentative DFS deduplicates a discovered file by path/hash alone. When that file is not already pending, it interprets relative references using the namespace of whichever referring wrapper the tentative pass visits first (`:219`). Authoritative execution follows reverse postorder (`:237`), so a different referring wrapper can actually establish the file's namespace. The already-pending override cannot protect a wrapper that has not yet been discovered authoritatively.

A single temporary metadata-only check reproduced the remaining order dependence on the final source. Create two ordinary JSONL wrappers, in `a/` and `b/`, each referencing the same absolute `shared.jsonl`. That shared file references `field/published/manifest.json` relatively. Put the valid FIELD fixture under `b/field`. The relative order of the two outer wrappers is identical in both inputs; only the separately pending ledger moves:

```python
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    a = root / 'a'; a.mkdir()
    b = root / 'b'; b.mkdir()
    manifest, field = retained_field_report_fixture(b / 'field')
    shared = root / 'shared.jsonl'
    shared.write_text(json.dumps(dict(
        path='field/published/manifest.json',
        sha256=manifest['sha256'])) + '\n')
    wrappers = []
    for directory in (a, b):
        p = directory / 'wrapper.jsonl'
        p.write_text(json.dumps(file_reference(shared)) + '\n')
        wrappers.append(file_reference(p))

    for refs in (wrappers + [field['ledger']],
                 [field['ledger']] + wrappers):
        closure = EvidenceClosure()
        closure.walk(refs)
        result = closure.result()
```

Use a fresh closure for each input, as above, catching the first exception to run both cases. Observed output:

```text
wrappers_then_ledger IntegrityError immutable evidence hash/path mismatch
ledger_then_wrappers PASS 25 expected_equal True roots_equal True
```

The successful result was checked against the exact sorted list of both wrappers, the shared wrapper, the manifest, every declared manifest reference and every declared output; roots equaled the fixture's scientific roots exactly.

Tentative discovery first reaches `shared.jsonl` through `a/wrapper.jsonl`, attempts the relative owner under `a/field`, then suppresses reconsideration through `b/wrapper.jsonl` because the shared path/hash is already seen. With the ledger last, it therefore schedules that ledger's ordinary fallback before the real owner. With the ledger first, authoritative traversal reaches `b/wrapper.jsonl` first, establishes the shared wrapper's namespace as `b/`, and loads the valid owner before the ledger falls back. The absent `a/field` path is a tentative interpretation, not an authoritative dependency in the successful traversal. No bytes or wrapper ordering changed between the inputs.

For controller adjudication: the two incoming wrapper paths genuinely supply different inherited namespace roots, `a/` and `b/`, under `_evidence_value()` at `src/rilo/trajectory_report_inputs.py:44`. Only `b/field/published/manifest.json` exists and hash-matches; the corresponding `a/field/published/manifest.json` does not exist. This reproduction does not assert that both interpretations independently define valid closures. It establishes that tentative discovery selects one interpretation while the successful authoritative traversal selects the other, and that moving only the pending ledger exposes the mismatch. The actual stopped graph's canonical schema-owned namespaces and its passing exact closure are separate evidence for the controller's release assessment.

The namespace regression at `tests/test_trajectory_execution_recovery.py:796` makes its relative wrapper a direct initial input. Its namespace is therefore already fixed in `pending` before discovery begins, which avoids this case.

**Required focused repair:** make tentative ordering account for the namespace that authoritative traversal will establish for newly discovered shared wrappers; do not let a first speculative namespace hide a reachable contextual owner. Add the two inputs above with exact equal-closure/root assertions. Preserve the current authority barrier: tentative alternatives must not install contexts or independently execute descendants, and genuinely unowned dependencies must still validate or fail normally. This is the remaining H1 ordering issue, counted once.

## Verification and scope limits

Read final gate summaries directly: 12 focused tests in 2.702s, 126 covering tests in 171.180s and 461 full tests in 291.013s, all OK. Read the complete mandatory real closure log: 17,313 references, seven roots and exact digest `6ad9ea41e9ca49cf7f1e0c7c90e55e7e9b5a1d92685b2491a36b76edd748f025`; all 71 foreign references and six outputs, three original scientific roots and both historical document snapshots retained; mutable origins absent and discovery/generation forbidden. This validates the actual stopped graph, but does not establish the general ordering requirement.

Read the after-gate preservation log. The controller separately supplies independent verification of every complete covering/full log line and all 76 source/test hashes, stable-manifest wrapper `662172bac06aa28fea589ab1b83f42808c071e978eb720e7d4fe25900967df01`, scientific source digest `82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055`, and before/between/after preservation of 85 historical hashes, the old summary, 17,356 exact stopped paths and membership, registry/records, mathematical modules/maps and clean state. These full-log and independent-rehash claims are controller-supplied evidence, not repeat verification by this reviewer.

The one targeted check used the existing `.venv`, disabled bytecode writes and single-thread numerical environment variables. It only created temporary fixture metadata and called `EvidenceClosure`; it did not rerun a suite, scientific producer, discovery, report construction, actual historical operation or allocation. No unchanged helper or caller crawl was needed. No source, index, HEAD or branch was changed. This review document is the only persistent write.

Cannot verify: actual recovery publication/release remains outside this source review and held. No other scoped item requires unavailable evidence or a broad rerun; the residual finding above is directly reproduced.

## Counts and scoped verdict

- New Critical: 0.
- New Important: 1 — residual H1 namespace-dependent deferred owner discovery.
- New Minor: 0.
- Nonblocking out-of-scope ledger: none.

**Scoped spec compliance: incomplete. Scoped task quality: the original round-4 reproduction and the tested authority barrier are repaired, but newly discovered shared relative wrappers retain an order-dependent failure. The actual recovery operator remains held; the controller owns residual adjudication and any release.**
