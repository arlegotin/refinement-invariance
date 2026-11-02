# RF6 interface and schema feasibility handoff

Read-only preparation against the stable RF5 source seams at `7e91162`; no BI1 implementation inspection, tests, imports, discovery, registry/ID work or project operations. Only this report was written. Recommendations require controller adoption before RF6; this is not source authorization or an additional broad review.

**Verdict:** feasible with the narrow contract additions below. Task6 currently underspecifies the immutable extension/check graph, independent selection validation and new qualification snapshot, and overstates what can be exercised before RF7 authorization/inference wiring. No new subsystem, recovery mechanism or human preference decision is needed.

## Resolved numeric conflict and unchanged authority

The audit brief originally said 10,000 SD resamples. The adopted results-first specification says **2,000 per trajectory pilot prefix** (`docs/superpowers/specs/2026-11-02-results-first-execution-design.md:130`); both config versions already use 2,000 (`src/rilo/trajectory_config.py:118`, `:165`). The controller confirmed that 10,000 was an inherited-summary error, not an amendment, and is correcting the brief/recovery notes. Retain 2,000 for trajectory pilot SD; do not change separate original-field settings. This conflict is resolved, not a user question.

Preserve .95 confidence, h=.02, materiality=.01, SD relative half-width=.4, exact stream13/prefix-in-suite-slot/repetition0 seed inputs, all32 production strata, native gradient clock, selection tie order and all numerical/generator/optimizer/row/curve mathematics. Source identity must remain exact across each newly authorized graph; this audit does not authorize reusing old scientific source identities after implementation changes.

## Concrete gaps and smallest scope amendments

| Stable seam | Missing contract / recommendation |
| --- | --- |
| `trajectory_tuning.py:34`, `:77`, `:149` | Search reads removed setting/time keys and pair execution skips at a deadline. Dispatch by the validated tuning shape; retain exact legacy path. New path completes the finite grammar and every planned pair, with no deadline argument consulted. Keep public signatures; make private `_evaluate_setting(..., deadline=None, execution=None)` use `None` only for new policy. |
| `trajectory_protocol.py:27`, `:37`, `:131`, `:194` | Selection refs and readers are hardcoded v1, and v3 rejects all real predecessor evidence. RF6 must enable exact new selection/pilot/predecessor validation for nonclaimable fixtures; production authorization remains RF7-closed. |
| `trajectory_analysis.py:44`; `trajectory_oracle.py:117` | Pilot numeric producer assumes initial/max only and capped bootstrap fields; the oracle does not validate the new chain, full seed/range identity, failed-prefix branches or expansion decision. Add explicit check-v2 dispatch and an independent saved-evidence audit. |
| `trajectory_protocol.py:384`, `:412`, `:426`, `:481`, `:545`; `trajectory_evidence.py:204` | Admission and suite readback reject any ID beyond the immutable initial config list. Both live admission and cold evidence must use a validated extension prefix, not a copied config with enlarged suite_ids. |
| `trajectory_evidence.py:395`, `:455`; `trajectory_report_inputs.py:19` | Selection2/pilot2/check2/extension1 are not dispatched or closed. Add their producer, strict readers, finalization kind sets and closure recognition together. Do not only loosen generic validation. |
| `trajectory_config.py:299`, `:302`, `:330` | Production N>32 is already allowed up to namespace capacity, but validation creates another full expected list. Compare length and enumerated consecutive IDs instead. Fixture policy deliberately remains N2/initial2, so do not fake an N33 fixture by bypassing config validation. |
| `trajectory_protocol.py:293`, `:310`, `:350` | Reservation2 exists but cannot verify pilot2; live freeze must use provision2 after BI2, while cold readers preserve exact historical dispatch. The full protected forecast, not only suite bytes, is required. |
| `trajectory_protocol.py:604`, `:676`, `:728` | Uncached public inference still calls the legacy producer without an owner; oracle finalization also lacks the required new owner. RF5 explicitly assigns protected inference routing to RF7. Keep public protected execution closed until that routing is complete; removing guards alone is insufficient. |
| `trajectory_protocol.py:780`; `trajectory_report_inputs.py:387`, `:410` | Only qualification snapshot1 exists; its optional caller-supplied link list can represent a subset. New policy needs an authoritative captured link set, snapshot2 and oracle-operation bindings. Keep snapshot1 exact. |

RF6's file list also needs narrowly scoped suite-admission/owner integration wherever the existing owner/driver checks config suite membership or blocks selection/pilot. The accepted RF3 report already identifies those gates. Do not amend their signatures or finalization design, and do not broaden this audit into those modules. RF6 should identify the exact required lines before editing. If changes are required in `trajectory_execution_scope.py` or `trajectories.py`, add just those operational seams to its allowlist; no numerical changes.

## Exact proposed interfaces

Keep all existing public select/phase/freeze/analyze/replicate signatures. Add the three adopted public planning functions unchanged:

```python
next_pilot_prefix(used_suites: int, *, precision_satisfied: bool,
                  suite_range: tuple[int, int]) -> int | None
authorize_pilot_extension(config: dict, prior_check: dict, output: Path) -> dict
admitted_pilot_ids(config: dict, extensions: list[dict]) -> range
```

Pin ambiguous inputs now: `prior_check` is an immutable typed check2 reference, not caller-supplied numeric JSON; `extensions` is the ordered list of immutable extension1 references; authorization returns a typed extension reference and publishes its immutable pointer at `output`. Choose canonical pointer `artifact_root/pilot-extension-{next_count}.json`, with ordinary immutable evidence publication underneath. Require output to equal that path. No raw check payload is accepted as authority.

Small private helpers, with no new public API family:

```python
# trajectory_planning.py: pure/cold evidence and deterministic pointer enumeration
_read_pilot_check(ref, *, config, report_read=None) -> dict
_read_pilot_extension(ref, *, config, report_read=None) -> dict
_pilot_extension_refs(config) -> list[dict]

# trajectory_protocol.py: owned producer and cold readers
_pilot_check_v2(config, provenance, n, *, extensions, execution) -> dict
_verify_pilot_plan_v2(ref, config, provenance, *, require_feasible=True,
                      report_read=None) -> dict
_validate_frozen_plan_v2(config, planning, provision) -> None
_capture_qualification_v2(protocol, *, output, operation_references) -> dict
_validate_qualification_v2(protocol, snapshot, *, report_read=None) -> dict

# trajectory_oracle.py: independent replay of retained decisions, never RNG
_audit_selection_v2(receipt, *, report_read=None) -> dict
_audit_pilot_samples_v2(check, samples, config) -> dict
```

`_pilot_check_v2` returns its typed check reference. Existing `verify_pilot_plan` dispatches to the private reader; add a private report-read-aware wrapper rather than changing its public signature. Existing `audit_pilot_samples` dispatches to the new independent audit. Extend `finalized_suites(config, provenance, *, suite_ids=None, pilot_extensions=None)` only with the optional keyword: legacy rejects non-null extensions; new pilot requires the supplied chain when reading beyond initial IDs. Internally thread report-owned reads for new references; never reconstruct an enlarged config.

`_pilot_extension_refs` checks only deterministic pointer names from the doubling schedule (O(log namespace capacity)), validates each chain entry and rejects a later pointer after a gap. It never adopts unpointed evidence, reconstructs an interrupted operation or lists a million suite IDs. Cold snapshot validation takes explicit refs and does not call this live-pointer helper.

`next_pilot_prefix` validates exact ints/bool, positive used count and a valid half-open UInt32 suite interval; rejects used>capacity; returns None when precise or exhausted, otherwise min(2*used, capacity). It need not know the initial14 setting. The config/chain validator independently requires the initial prefix and the exact reachable sequence. The configured initial IDs must equal `range(start,start+initial_suites)`, including fixture pilots; mere membership in the range is insufficient (`trajectory_config.py:333`).

## Closed new wire contracts

All following field sets are exact raw payload fields, before the existing receipt codec's arrays/durability metadata. Exact bool/int checks, finite numeric/null rules, duplicate-key rejection, ordered unique identities and strict kind/version pairs apply. Plain refs are `{path,sha256}`; typed refs additionally have `kind`. Finalized selection/pilot payloads additionally receive exactly the existing RF3 `execution_owner,finalization_pointer` fields. Their returned historical joins are not serializable raw-payload alternatives.

### Selection2

`trajectory_selection_v2`, schema2, fields:

```
schema_version,kind,provenance,search_config,objective,incomplete_ordering,
profiles,selected_methods,selected_rates_hash,primary_eligible,statuses,
limitations,claim_eligible,artifact_root,elapsed_ns,peak_rss_bytes,
accounting_status,evidence,admission,resource_gate,resource_passed,
grammar_complete,finite_primary_trial_available,boundary_diagnostic,
comparison_scope
```

`comparison_scope='prespecified_finite_search_policy'`, `claim_eligible=false`. Each profile has exactly `profile,selected,trials,status,stop_reason,elapsed_seconds,grammar_complete,finite_trial_available,boundary_diagnostic`; `profile` is the existing closed method config minus rate. Trial summary/reference fields stay exactly those produced at `trajectory_tuning.py:93`; retained numerical trial kind stays `trajectory_trial_v1` because its mathematical schema does not change. Each trial must contain all configured `(suite_id,stratum_id)` pairs, in order, with both prescribed arms attempted; numerical failures remain explicit and score remains null if the full finite denominator fails.

Profile status vocabulary: `resolved`, `all_incomplete`, `incomplete_grammar`, `resource_unresolved`; no edge-failure status. `stop_reason` is null for completed grammar, otherwise an explicit physical/integrity failure classification, never a time/settings budget. Boundary diagnostic vocabulary: `none`, `lower_domain_edge`, `upper_domain_edge`; top-level diagnostic is an ordered list of exactly `{profile_index,diagnostic}` for non-none profiles. `statuses` has exactly the searched method IDs, retaining per-method failure distinctions; `limitations` uses existing `{method_id,status,role}` rows. A completed numerical failure does not become a finite candidate because grammar completion is true.

The cold audit independently consumes the ordered retained observations and reconstructs the grammar, tie decisions, selected rate/moments and summary flags without calling `search_profile`, its callback or RNG. It checks the exact expected profile roster (including four Adam moment competitors), all pairs and the full denominator. Missing traces/competitors cannot acquire `grammar_complete`; an all-null primary cannot acquire `finite_primary_trial_available` or `primary_eligible`. Keep descriptive-control limitations separate from primary claims; do not silently declare a numerically failed Adam competitor optimized.

Derive the invariant from the frozen grammar: seven initial points, at most four outward points in one direction (once a new edge fails to beat the previous winner the outward loop ends), at most two neighbors in each of two midpoint rounds. Hence <=15 unique points, not a stop budget. The deepest reachable trace need not attain the loose upper bound15; test the real trace and the derived bound, not an invented mandatory fifteenth point. Both domain edges remain qualified finite-policy diagnostics.

### Pilot check2 and extension1

`trajectory_pilot_check_v2`, schema2, exact fields:

```
schema_version,kind,configuration_hash,provenance,protocol,previous_extension,
used_suites,suite_range,suite_ids,values,details,evidence,
prefix_complete,sd_samples_complete,sd,sd_interval,sd_upper,degenerate,
relative_half_width,sd_precision_satisfied,expand_for_sd,required_n,
planning_status,resource_reason,rng_spec,repetition_range,resamples,elapsed_ns
```

It has exactly one array `sd_samples`: finite nonnegative float64 rank1, fixed2,000 entries on a completed production check. `protocol` is the immutable authorized pilot protocol ref, binding the original config/source; `suite_range` is the declared full namespace; `suite_ids` is only the actual checked contiguous prefix. `previous_extension` is null initially, otherwise the extension that admitted this prefix. `values` has exactly primary/final_risk/D vectors of length used_suites; SD decisions use primary only. Failed primary rows or physical failure set `prefix_complete=false`, no SD decision/N/extension, and an empty SD array. Keep all fields present with explicit nulls for unavailable SD quantities; avoid a shorter alternative failure schema.

`sd_samples_complete` is derived from the fixed count, dtype, finite samples and valid complete prefix. Repetition range retains existing inclusive `[0,resamples-1]` convention, or null for no samples; do not import RF5's half-open chunk range convention. RNG spec equals `bootstrap_spec(base_config,'pilotSD',suite_id=used_suites)` exactly. Positive sample count without the full work unit cannot authorize extension. Planning statuses: `feasible`, `sd_precision_unresolved`, `pilot_namespace_exhausted`, `confirmation_namespace_exhausted`, `missing_or_failed_primary_rows`, `resource_limited`. A genuine seed-representation failure remains explicit in resource_reason; it never substitutes a smallN cap. A complete degenerate prefix may expand while capacity remains, as before.

`trajectory_pilot_extension_v1`, schema1, exact fields:

```
schema_version,kind,configuration_hash,provenance,protocol,prior_check,
previous_extension,suite_range,previous_count,next_count,next_interval,
reason,claim_eligible
```

`reason='SD_precision_only'`, `claim_eligible=false`; interval is exactly `[start+previous_count,start+next_count)` and uses a two-element JSON list. `prior_check` is check2; `previous_extension` equals that check's predecessor extension. Both bind the original config hash, exact provenance and same pilot protocol. Initial null predecessor, no skip/repeat/reorder/fork/cycle, exact clamped doubling. Require the independently validated prior full primary prefix and complete SD evidence with unresolved precision. If precision is satisfied, never extend merely because protected N is large or physically infeasible.

Publish extension evidence and its pointer before the first newly admitted draw. Extension publication/check validation belongs to the already-open phase owner; use that owner's physical boundaries. An authorization receipt is not permission to resume an owner with an unknown tail. Failed publication leaves ordinary retained artifacts and explicit failure; no orphan adoption.

### Pilot2 and protocol binding

`trajectory_pilot_v2`, schema2, exact fields:

```
schema_version,kind,config,provenance,stage,artifact_root,elapsed_ns,
peak_rss_bytes,accounting_status,evidence,planned_suite_ids,missing_suite_ids,
resource_passed,claim_eligible,passed,status,controller_elapsed_ns,
publication_reserve_ns,planning_status,required_n,sd_precision_satisfied,
checks,extensions,admitted_prefix,measured_suite_bytes,
measured_suite_elapsed_ns,memory_allowance_bytes,suite_storage_increments
```

Keep `publication_reserve_ns=0` as existing raw phase bookkeeping; it is not an elapsed reserve. `checks` and `extensions` are the complete ordered typed-ref lists; `admitted_prefix` is the final admitted count. Lists of actual observed/planned prefix IDs are acceptable; do not preallocate the whole namespace. `checks` count is extensions+1 for a normally completed pilot; a failed final prefix still has its explicit failed check. The last check independently derives the pilot summary. `passed` requires both physical completion and feasible SD planning; resource-passed does not mean precision-passed. Cold validation derives suite resource measurements from retained completed-suite evidence, not caller scalars.

No additional protocol version or mutable base protocol is necessary. Protocol3 already binds exact base config, source and the frozen expansion rule through config. Each check/extension binds that authorized protocol. The protected protocol's existing `pilot` field then binds the finalized pilot2 receipt, which transitively binds **every** check/extension and the actual prefix. This temporal distinction avoids a hash cycle and does not pretend that the initial pilot authorization already knows future check hashes. `_finalization_references`, `FINALIZED_KINDS`, stage-kind tables and report closure must retain the whole graph.

The independent check audit validates saved SD quantiles/.95 interval/relative criterion, original primary SD, upper_SD and exact required N without calling the producer or RNG. It also verifies all unavailable-value/failure branches, seed inputs, counts and full vectors. Chain audit separately validates original config/source identity, prefix evidence and expansion decision. Algebraic validation of retained draws is not a claim to regenerate or authenticate random draws independently.

### Qualification snapshot2 (RF6 contract/reader; RF7 producer release)

Use `trajectory_qualification_snapshot_v2`, schema2, exact fields:

```
schema_version,kind,parent_protocol,parent_inference,parent_oracle,
parent_oracle_operation,parent_error,link_set,children,finalizations,
attempt_evidence
```

Child rows: exactly `link,inference,oracle,oracle_operation,error`. Nullable inference/oracle/operation refs represent unfinished or failed children, never omission. Parent/child inference kinds are inference2; numerical oracle stays oracle1 unless its required numerical payload changes. Oracle operations are exact RF4 oracle-operation2 refs, bound to their scientific receipt, source/config/protocol and implementation source manifest. A cache-readback operation cannot claim a fresh independent execution. Preserve RF4 operation semantics rather than inventing a new audit.

Small immutable `trajectory_replication_links_v1`, schema1, exact fields `schema_version,kind,parent_protocol,links,policy`, with `policy='all_registered_parent_links_at_capture_v1'`. Capture every recognized immutable parent link once, in numeric replication-ID order, rejecting malformed/duplicate links. Publish it before snapshot2; `link_set` is its typed ref. Snapshot children must match it exactly in order and membership, including failed/negative/mixed children. This separate frozen authority catches a child omitted from an otherwise rehashed qualification snapshot. A snapshot cannot prove that arbitrary independently forged link-set evidence was once the whole filesystem; completeness is a producer capture obligation, checked against all parent links before publication, not a magical cold filesystem claim.

For new policy, `linked_children` must not create a qualification snapshot from a caller-selected subset. Use the complete capture path or a validated immutable snapshot2. Cold readers use the retained set, never enumerate current links or follow later mutable oracle pointers. Later append-only children require a new capture/report; earlier historical reports remain exact. Existing report-input2 top-level `operation_references` remains its RF4 field: require every qualification operation there, and every listed operation to match a declared oracle/protocol. No operations are added to snapshot1. Preserve the existing consensus algorithm's all-linked behavior; derive eligibility from exact parent/child N, rates, source and independently registered identity, never from a serialized favorable flag.

## Frozen N, physical forecasts and owner handoff

The prospective N calculation is SD-only, independent of mean/sign: `max(8,choose_suite_count(upper_SD,.02))`, checked against confirmation `[8000000,9000000)` capacity. A changed sign/constant shift with the same spread must not change expansion/N. Materialize only the actual chosen confirmation N, once; the pilot base config/hash stays fixed. A protected result wider than .02 is a completed imprecise outcome, never a reason to top up N.

Retain the already closed reservation2 fields at `trajectory_protocol.py:288`; no new reservation schema is needed. Bind exact pilot2/config/provenance/source/N and validate the full provision forecast with confirmation, equal-N replication, inference retained samples/sort scratch and publication estimates. Existing suite estimate is ceil(1.5*N*measured_suite_bytes) per batch; measured suite seconds remain descriptive. Do not label an uncapped inference estimate a guaranteed upper bound or invent a final time allowance. Per-device physical estimates and live provision adoption handle real growth without changing N.

BI2 owns provision2 implementation and unchanged public prepare/validate/observe APIs. RF6 consumes its `_require_resource_provision_v2` at **new-live preparation/freeze** boundaries before inventory traversal; cold reservation/protocol readers retain exact version dispatch via the report-aware private reader. No new-live v1 provision/predecessor and no pending publication hold is admitted. Use active adopted provision on later boundaries without rewriting the sealed protocol; retained sample/sort/inventory/publication bytes all count. Reject genuine memory/storage shortage explicitly, never by elapsed forecast. This audit does not inspect or modify BI1/BI2 source.

RF3's corrected finalizer already binds `operation_journal_index`, publishes bulk snapshots/index before the last observation, and bounds combined final journal end+seal to65,536 bytes (`trajectory_evidence.py:491`). New selection/pilot and later confirmation/inference/oracle must supply the genuine admitted owner to this finalizer. Keep one top-level phase owner, reuse its suite boundary methods, preserve the explicitly excluded terminal write, and do not double-sum nested clocks. Numeric pilot resampling needs per-repetition owner boundary checks without adding time termination: use a private owned new-policy numeric helper, leaving public `pilot_sd(differences,config)` intact. Public pure numerical calls still enforce their working-memory check. No automatic restart of selection/pilot/inference/oracle with an open marker/journal, even if some suites or chunks were committed.

**Ownership:** RF6 implements finite selection2, pilot check2/extensions/pilot2, cold independent audits and closure, fixture-operational selection/pilot, prospective fixed-N/reservation/freeze validators, and snapshot2/link-set reader/capture contract with synthetic fixtures. RF7 supplies fresh production authorization/role-root bindings, actual parent/child allocation and provision adoption, public protected phase -> owned inference2 routing, owned oracle publication, replication orchestration, full report-input2 qualification integration and release guards. Specifically, `_retain_oracle` must not call `finalize_stage_receipt(..., execution=None)` on config2, and `analyze_trajectories` must route through RF5 `retain_results_first_inference`, not the v1 body. The final integrated release remains RF7 after BI1–BI3 acceptance; RF6 does not remove that prerequisite.

Keep fixture N2/initial2 exactly. Task6's “N33 can freeze” should mean production-shaped config and pure SD/reservation/frozen-plan validation accepts N33 before protected draws, plus genuine N2 fixture seal validation. A public production N33 freeze cannot honestly be demonstrated before RF7 production authority exists. RF7 owns that complete authorization-to-freeze integration test using temporary evidence, without actual protected science. Likewise, use real 2→4→8 fixture pilot operations plus pure production14→28→56 checks; do not mutate a fixture to initial14 and claim it passed the closed config validator.

## Required focused cases and cost expectations

1. Finite grammar: deepest reachable lower expansion/midpoint trace, both edge winners, late final work beyond180s, exact profile roster/four Adam competitors, all planned pairs, ties, all-null primary, missing/duplicated/reordered trial/pair/profile, numerical failures. Cold rehashed summary/selection/edge tampering rejects without calling search/RNG/evaluator. Preserve literal old capped tests.
2. Pilot14→28→56 pure numeric/chain cases and authentic fixture2→4→8 owner cases. Shifted/sign-reversed spread produces equal decisions/N; degenerate unresolved prefix expands; incomplete primary, incomplete SD samples, physical failure, precise prior check, gaps/forks/replays/source/config/protocol mismatch all reject authorization. Test clamped final prefix and capacity exhaustion, bool integers, exact namespaces and original seed words.
3. Source-bound check/extension/pilot2 round trips through direct and owned cold closure with discovery/RNG/registry sentinels. Rehash altered SD count/interval/range/N/vector denominator/extension evidence; every route rejects. Mutating a later live pointer cannot change a frozen read. Large prospective range returns `range`, not a million-item list.
4. Prospective N33 and namespace edge/overflow, N fixed before seal, changed N/rates/source after seal rejects; physical forecast omitting or understating confirmation/equal-N storage fails; full provision2 and pending-hold/v1 early rejection are exercised after BI2. No estimate based on elapsed time can reject a long valid plan. Fixture N2 exactness remains tested.
5. Actual new-policy phase/SD/finalization clocks exceed historical limits and remain admissible if physical checks pass. Publication beyond last substantial observation retains RF3 terminal exclusion. Open parent/check/finalization marker rejects retry; unpointed extension/SD artifacts never become authority. No trust-guard patch is an acceptable fixture.
6. Qualification2 includes parent plus every captured child: positive, negative, mixed, unfinished, failed oracle, missing oracle operation and duplicate identity. Drop a child from snapshot while preserving link_set, pass a selective linked_children list, change N/rates/source, or substitute a foreign oracle operation: all reject. Frozen snapshot survives later links without adopting them; fresh capture includes them. Snapshot1 byte/field semantics remain exact.
7. RF5 correction is retained: every endpoint and saved vector has full fixedN, exact .95 Student-t confidence, and primary/final_risk/D keys; saved missing values cannot shrink N or become finite. RF6 should consume, not reimplement, RF5 bootstrap validation.

Finite search has <=15 setting evaluations per profile and production64 planned pairs per setting (2 suites×32 strata); no cost-saving skipped pairs. Each completed pilot prefix adds2,000 O(prefix_N) SD resamples and keeps only its fixed sample array plus actual prefix data; extension metadata is O(log capacity). Full suite/evidence data remains proportional to actual executed work, subject to real memory/storage admission; this is not an O(1)-whole-study claim. Cold selection replay uses only retained finite traces; independent SD audit reads saved draws and never resamples. Large-capacity tests should use range arithmetic and small synthetic retained graphs; no million-suite fixture allocation or scientific production is necessary.

The specified RF6 four-module RED/GREEN command is a useful base, but any changed owner/read-closure seam must also run its existing targeted fixture coverage, including cold/owned report-input qualification cases. This report ran none. Controller self-review/adoption should resolve the narrow file allowlist and the N33 test wording above; no unresolved numerical policy or user preference remains.

## Appendix: resolved RF6 scope and qualification feasibility

Controller-requested clarification, based on targeted read-only inspection of the two additional stable operational modules. This appendix resolves the allowlist/test-scope points above; it does not authorize source changes itself.

**Operational allowlist:** explicitly add `src/rilo/trajectory_execution_scope.py` and `src/rilo/trajectories.py` for these seams only:

| Exact current location | RF6 change boundary |
| --- | --- |
| `trajectory_execution_scope.py:28` | Split the combined selection/pilot/confirmatory closure: enable implemented fixture selection/pilot under genuine protocol/provision admission; keep confirmatory owners closed until RF7. Preserve the separate production guard at `:32`. |
| `trajectory_execution_scope.py:202` | `suite()` currently rejects expanded IDs at `:204` and checks pilot authorization only for production at `:205`. Validate new-policy pilot prefix membership and extension evidence for fixtures too, before `suite_start`; keep all owner/source/store checks. |
| `trajectories.py:49` | Top-level admission currently rejects IDs outside the base list before discovery at `:59`. Substitute validated admitted-prefix membership only for config2 pilot; preserve exact membership for every other route. |
| `trajectories.py:160` | `_cheap_suite_identity` has the same base-list check at `:164`. Validate the extension prefix here before ownership/draws; do not merely accept any ID in the reserved namespace. This also covers twins through `_cheap_twin_identity` at `:177`. |
| `trajectories.py:791`, `:797` | Public suite execution enters `_cheap_suite_identity` then the owner; private phase suites enter `owner.suite` at `:798`. Both paths must enforce the same original-config/prefix authority. Existing child-owner wiring is reused, not replaced. |
| `trajectory_protocol.py:500`, `:509` | Existing allowed file: phase dispatch must enable implemented new selection/pilot while retaining the confirmatory guard. The existing phase -> inference calls at `:530` and `:584` remain unreachable for new protected execution until RF7. |

Preserve unknown-tail rejection at `trajectory_execution_scope.py:66` and `trajectories.py:808`; extension admission cannot become a resume route. No task/generator/engine/math changes, new owner signatures, trust flags or alternate resource path. BI2 separately owns the provision boundary at `trajectory_execution_scope.py:123`; RF6 consumes its accepted implementation rather than overlapping that task.

**N33 coverage is now pinned:** RF6 tests production-shaped config, pure SD planning and `_validate_frozen_plan_v2` acceptance of N33, plus a genuine provisioned **fixture N2** protocol seal. This does not claim a public production N33 freeze was executed. Fixture N2/initial2 remains exact; RF7 owns public production-authority-to-freeze integration and public protected execution. RF6 authentic expanded-pilot tests remain initial2→4→8; production14→28→56 is pure planning/check coverage.

**RF6 qualification coverage without completed protected owners:** split the private capture/reader's structural-and-incomplete result from the public completed-inference join. This requires no new API family and no bypass. The already proposed snapshot2 `parent_inference` field is explicitly nullable, just like child inference, for an incomplete snapshot. When absent, `parent_error='inference_not_retained'`, parent oracle/operation are null unless independently valid retained evidence exists, and the derived parent eligibility/positive/overall qualification is false. A child without inference remains present with the same explicit error and false eligibility. Snapshot fields remain the exact set above. Errors are derived from missing evidence or validated retained attempts, not accepted as authority to suppress a present invalid receipt. A present malformed receipt/reference rejects; it cannot be converted to null.

RF6 can therefore use real, source-bound, provisioned, sealed N2 fixture parent/child protocols with distinct fixture replication identities and exact parent metadata, but **no protected draws or completed protected stage**. The ordinary strict protocol reader validates those seals. The private capture creates the real immutable link-set receipt and an incomplete snapshot2 containing every linked child. `_validate_qualification_v2` validates that graph and returns its derived ineligible result. Public `load_trajectory_inference` continues to require a non-null completed parent inference, and public report-input completed-inference validation continues to require matching execution/inference evidence. An incomplete private snapshot is never promoted into completed stage/report evidence.

Meaningful RF6 passing tests are: empty link-set capture; two or more genuine sealed fixture child links with all outcomes retained as incomplete; numeric link ordering; missing inference/operation keeps qualification false; exact kind/field/reference/parent/N/rate/source validation; omitted/duplicated/reordered child versus frozen link_set rejection; selective `linked_children` rejection; malformed or foreign non-null inference/oracle/operation rejection; preserved incomplete-attempt refs when legitimately present; cold direct/owned closure round trips under discovery/RNG sentinels; later live-link append leaves the frozen capture unchanged while a fresh capture includes it. Synthetic failure inputs exercise strict rejection or false eligibility, not fabricated successful finalization. Pure `replication_consensus` unit tests may still use boolean outcome dictionaries for positive/negative/mixed logic, but those are explicitly algebraic unit tests, not qualification2 integration evidence. No test patches `_StageExecution`, protocol validation, finalization, source trust or fixture claim eligibility to manufacture a completed protected owner.

**RF7 owns the full genuine N2 all-linked integration test:** run the actual new protected fixture phase under its admitted owner; retain inference2 via RF5's owned producer; finalize the numerical oracle1 under its genuine owner and retain RF4 oracle-operation2 (there is no numerical oracle2 requirement); execute/link independent N2 fixture children; capture/read snapshot2 and build/read report-input2. Exercise positive/nonpositive numerical outcomes and an unfinished/failed child, and prove that all captured children and matching operations reach the derived result. Test omission/mixed-outcome failure using real retained receipts, not hand-written completed receipts; any controlled synthetic training/data fixture must retain the full owner/denominator/reader checks. Fixtures remain `claim_eligible=false` even if both numerical primary intervals are positive in the study's direction. Thus the N2 integration test proves claim suppression/all-linked derivation and can never assert production claim eligibility; production authorization eligibility is checked separately through RF7's genuine authority fixtures. Legacy qualification1 full-path and all-linked tests remain unchanged and continue running in RF6.

This narrows Required Case6 above: RF6 supplies capture/reader/incomplete-adversarial and pure consensus coverage; RF7 supplies completed protected inference/oracle/replica/report integration. No remaining feasibility question requires user clarification. No tests or operations were run for this appendix.
