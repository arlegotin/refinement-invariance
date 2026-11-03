# Paired-training controller decisions

This record preserves every chronological controller ruling in the paired-training ledger, with a readable decision and its cost if wrong. It is coordination provenance, not scientific evidence. The earlier study’s decisions remain in [execution-decisions.md](execution-decisions.md). The [paired-training design](specs/2026-11-01-paired-training-design.md) and [execution recovery design](specs/2026-11-02-paired-training-execution-recovery-design.md) define the scientific contracts.

Scientific admission snapshots preserve the prospective decision history; actual execution records are separately retained in [trajectory-execution-decisions.jsonl](../../protocol/trajectory-execution-decisions.jsonl). The interrupted attempt and single capped descriptive recovery are historical evidence. Their elapsed limits and no-protected-draw authorization apply to those attempts. The user subsequently authorized prospective results-first completion under the [new design](specs/2026-11-02-results-first-execution-design.md) and [plan](plans/2026-11-02-results-first-execution.md); the final rulings below record that change. Unknown old cost remains unknown, and no new-policy scientific run is claimed complete.

Ledger snapshot: `.superpowers/sdd/2026-11-01-paired-training/progress.md`, SHA-256 `4e21833b1ad6de5372f80dd3b3810120193d6a21658eb83ffe4ab08d4017baa6`. The 99 original lines below are verbatim and in source order. Later entries must be appended and this snapshot refreshed before scratch cleanup.

## 1. Execution authorization

Proceed under the user’s existing instruction and approved paired-training scope.

**Cost if wrong:** A mistaken interpretation requires a linked amendment and fresh data.

<details>
<summary>Original ruling, ledger line 5</summary>

```text
- Ruling: existing approved spec§11/originalTask12 plus user proceed authorize the paired-twin linear-regression approach and its execution without repeating approval questions. The supplement fixes builder-latitude/runtime choices prospectively, reviewable before draws. Cost if wrong: linked protocol amendment and new data required; historical study remains untouched.
```

</details>

## 2. Current branch

Use the current main checkout and local milestone commits.

**Cost if wrong:** Shared checkout conflicts may require targeted rework.

<details>
<summary>Original ruling, ledger line 53</summary>

```text
- Ruling: Current main is the user-selected workspace; normalrepo detected, no newworktree. Milestonecommits keep changes reviewable; costifwrong is currentcopyconflict/rework, not a hidden merge.
```

</details>

## 3. Primary endpoint

Normalize finite-budget learning risk by target signal.

**Cost if wrong:** Different horizons or normalizations may rank methods differently.

<details>
<summary>Original ruling, ledger line 54</summary>

```text
- Ruling: Admit risk-AUC primary normalized by targetsignal, not initialerror; this measuresfinitebudgetlearning and avoidsnearidentity/noise instability. Costifwrong: otherhorizons/scales mayrankmethods differently; no broaderclaim.
```

</details>

## 4. Population and horizon

Use all 32 strata, dimensions 2 and 8, 128 gradients and fixed rewrite events.

**Cost if wrong:** Large, stochastic and nonlinear tasks remain untested.

<details>
<summary>Original ruling, ledger line 55</summary>

```text
- Ruling: Use all32strata atn2/8; H128/fullbatch/depth2 and fixedsplitclock4/16/48. Costifwrong: stochastic/large/nonlinear tasks remain untested; protocolscope explicit.
```

</details>

## 5. Baseline comparison

Use two development suites and four fresh descriptive suites across 18 methods.

**Cost if wrong:** The frontier cannot establish protected best-optimizer superiority.

<details>
<summary>Original ruling, ledger line 56</summary>

```text
- Ruling: Use2devsuites and4fresh18methodfrontiersuites; pilot/confirmation/replication onlyright/GD twins withall32strata. Costifwrong: strongbaseline comparisons aredescriptive, so no best-optimizer/application superiorityclaim.
```

</details>

## 6. Native optimizers

Preserve native Adam and resumable L-BFGS semantics under the gradient budget.

**Cost if wrong:** Additional state complexity needs independent recurrence and restart checks.

<details>
<summary>Original ruling, ledger line 57</summary>

```text
- Ruling: Native denseAdam/LBFGS retainnative semantics; use explicitresumableL-BFGS state and hardgradientbudget. Costifwrong: implementationcomplexity; independentrecurrence/Wolfe/resumetests required.
```

</details>

## 7. Persistence format

Add an explicit trajectory row mode, immutable curves and bounded checkpoints.

**Cost if wrong:** Shared storage changes can regress historical evidence handling.

<details>
<summary>Original ruling, ledger line 58</summary>

```text
- Ruling: New trajectory rowmode/immutablecurves/boundedpackedcheckpoints; keep oldfielddefaults and71refs unchanged. Costifwrong: sharedstorage regression; fulllegacytests/manualhashgates required.
```

</details>

## 8. Original resource limits

Use 4 GiB RAM, 8 GiB retained artifacts and 14400 scientific seconds, preserving inconclusive outcomes.

**Cost if wrong:** The requested precision may be infeasible within those limits.

<details>
<summary>Original ruling, ledger line 59</summary>

```text
- Ruling: Resourcecap4GiBmemory/8GiBnewartifacts/14400scumulativeexecution andN8..32,h.02; preserveinconclusivebranch. Costifwrong: precisionmaynotbefeasible; no post-hocrelaxation.
```

</details>

## 9. Fresh identities

Keep old seed maps and allocate fresh trajectory IDs and reserved suite ranges.

**Cost if wrong:** Incorrect encoding would invalidate the new data.

<details>
<summary>Original ruling, ledger line 60</summary>

```text
- Ruling: Keep globalnamespace/maps unchanged; namespace6+newstage/purposemaps and reserved6M/7M/8M/9M/10Msuite ranges withfreshregisteredIDs. Costifwrong: identitymisencoding wouldinvalidatefreshdata; exactwordtests/freeze gatesrequired.
```

</details>

## 10. Twin request schema

Wrap an unchanged runtime configuration in a strict per-pair request.

**Cost if wrong:** New schema integration needs codec and fixture-promotion checks.

<details>
<summary>Original ruling, ledger line 61</summary>

```text
- Ruling: Treatrun_twins config asstrictTwinRequest wrapperaround unchangedrun_config; fixture-onlysmallH/suites neverproductioneligible. Costifwrong: type/schema mismatch; explicitcodec/anti-promotiontestsrequired.
```

</details>

## 11. Agent selection

Use scoped implementation/review agents and stronger architecture/final-review agents.

**Cost if wrong:** Higher model cost may fail to save rework.

<details>
<summary>Original ruling, ledger line 62</summary>

```text
- Ruling: Use gpt-6.1-sol high for scopednumeric implementations/reviews; gpt-6-astra high forstate/protocol/report architecture andfinalwholebranchreview. Costifwrong: highermodelspend; intendedfewerintegration/reworkturns.
```

</details>

## 12. Calibration identity

Permit the dedicated calibration suite only through the explicit nonstatistical profiling branch.

**Cost if wrong:** Calibration must never be mistaken for study observations.

<details>
<summary>Original ruling, ledger line 66</summary>

```text
- Ruling: explicit resources.profiling.enabled calibration branch may use dedicateddevelopmentSID10000000 while ordinary development2suiteIDs stayfixed. Profiling is nonstatistical and normalrun/tuning/freeze/inference/report-run gates reject it evenunderproductionscope. Costifwrong: calibration couldbe mistakenforstudydata; Task5/6admissiontestsrequired. Numericpop/methods/primaryprotocolunchanged.
```

</details>

## 13. Prospective document snapshots

Preserve old journal bytes and bind immutable admission snapshots.

**Cost if wrong:** Historical reference validation becomes more complex.

<details>
<summary>Original ruling, ledger line 68</summary>

```text
- Ruling: mutableprospectiveplan/spec hashes inTRAJ-001 arehistorical b0ad350 observations; preserveoriginaljournalrecord and resolvewithimmutablecontent-addressedsnapshots, appendTRAJ-002 forprofilingclarification/currentprospective snapshots. Futurefreeze/report bindsimmutableadmission snapshots andfinalruntimeconfig, not mutablechecklists. Costifwrong: historicalreferencevalidationcouldbreak; directshaassertionsverifiedbothold/current snapshots beforeappend.
```

</details>

## 14. Search and chosen-development stores

Keep search settings immutable and materialize a separate selection-bound development configuration.

**Cost if wrong:** Two artifact roots require linkage and duplicate-observation checks.

<details>
<summary>Original ruling, ledger line 77</summary>

```text
- Ruling: Task6 materializes positive starting-grid rates for strict runtime generation, retains immutable search-config provenance and per-trial settings, then uses a separate selection-bound chosen-development store/config. Never mutate an open store configurationhash or relax null-rate rejection. Reason: resolve runtime schema vs rate-search producer/consumer boundary without scopechange. Costifwrong: two developmentartifactroots and explicit linkage; tests must prevent duplicate suite observations. Handoff recorded in integration-notes.md.
```

</details>

## 15. Step scaling

Apply the configured rate scale once and reuse a valid ordinary gradient across a rewrite.

**Cost if wrong:** A scaling or clock mistake would bias the comparison.

<details>
<summary>Original ruling, ledger line 79</summary>

```text
- Ruling: Task2 eta0 is actualstepsize; driver scalesconfiguredrate/Lxonce. Permitfocusedtrainingpoint/batchhash/direction/finitecontrolhelpers toserveTask5 withoutduplicatingarithmetic. Reusedpoint aftervalidrewrite mustacceptpolicy-boundedproductroundoff withoutgradientrefresh; unchangedrejectionstate andinitialgradientscale diagnostic remainrequired. Costifwrong: scaling/gradientclockbias; Task2explicitbehaviorchecks andTask5clocktests.
```

</details>

## 16. Existing test targets

Use the repository’s actual controls/rules modules for the requested coverage.

**Cost if wrong:** Missing legacy coverage remains possible and requires full discovery.

<details>
<summary>Original ruling, ledger line 81</summary>

```text
- Ruling: Task2 coveringchecks name existing tests.test_controls/tests.test_rules in placeof nonexistent tests.test_context/tests.test_local_rules. Repositoryrgconfirmed contextvelocity/one-metric/illconditionedcoverage; no coverage or scientific requirement dropped. Correctedplan/brief prospectively; initialimporterrors retainedinreport andcorrectedfullresultrequired. Costifwrong: missedlegacycoverage; fullunittestdiscovery followsstablecode.
```

</details>

## 17. Timing windows

Record nonoverlapping gradient, objective and residual update/context costs outside scientific state.

**Cost if wrong:** Instrumentation adds charged overhead and needs reconciliation.

<details>
<summary>Original ruling, ledger line 84</summary>

```text
- Ruling: add internalobservationaltimingwindows inTask2 beforefullgate becauseopaqueoutertiming cannotrecoverrequiredTask5gradient/objectivetrial/context costs. Residualstep/update/validationwork isexplicitlydefinedcontext window, not claimedpurecontextarithmeticonly; gradients/objectivetrials nonoverlap andsumtototal. Timingsoutsideacceptedscientificstate anddecisions; rewriteouterwindowsnotdoublecounted. CarryanalogousnativeboundarytoTask3. Costifwrong: additionaldiagnosticoverhead, explicitlycharged; testshapes/reconciliation ratherthanspeed. Task2correctedcover32tests passedbeforetimingaddition; finalsourcegaterestartsafteraddition.
```

</details>

## 18. Trajectory provenance

Bind the new row mode in trajectory-only provenance.

**Cost if wrong:** An additional identity field requires legacy byte checks.

<details>
<summary>Original ruling, ledger line 104</summary>

```text
- Ruling: Task4alsochangesprovenance.pyconditionallytoaddtrajectory-onlyrow_schema=trajectory_v1, becauseSuiteStoreconstructorhasnoconfigandcurrentprovenanceonlyfivehashes cannotexplicitlybindmode. Legacyprovenanceomitsnewtag/fieldenvelopebytesunchanged; configsha stillbindsschema. Plan/Task4brief Files/tests correctedbeforeimplementation. Costifwrong: extraidentityfieldonlyfornewstudy; fulllegacysuite/oldbytegatesrequired. Thisimplementsalreadyrequiredmodebinding, nochangetoscientificscope.
```

</details>

## 19. Native API location

Keep new native optimizer APIs in their focused module.

**Cost if wrong:** Consumers must import that module directly.

<details>
<summary>Original ruling, ledger line 108</summary>

```text
- Ruling: Task3native_step/least_squares/codecs remain directtrajectory_native APIs; nointegratorslazywrapperneeded. CheckedoriginalTask12interfaceatplanline248: nativeAPIsarenew,sowordingoriginalTask12publicnamesonlybindsTask1generation/Task2StepResult+propose/Task5run_twins. Reason: avoidunrequestedlegacyexports; costifwrong: consumersimportfocusedmodule(notlegacymodule), coveredbyTask3/4/5integrationtests.
```

</details>

## 20. Saved evaluator evidence

Persist task cases and terminal states outside checkpoint garbage collection.

**Cost if wrong:** More persistence helpers require transitive hash and tamper checks.

<details>
<summary>Original ruling, ledger line 114</summary>

```text
- Ruling: Task4alsoownsminimalimmutabletask-case/terminal-state publication/load helpers becauseterminalrows andindependentoracle/reportmustbindsavedT/Sigma/X/Y/noise/descriptor/factors/W outsidecheckpointGC. ExactAPIslefttopersistencearchitectandreport, notparallelcodecs; Task3nativecodeccomposed. Plan/briefproducercontract clarifiedbeforeTask4dispatch. Costifwrong: modestpersistencehelperarea increase; transitivehash/tampertests andTask5/6/7consumerreviewsrequired. No population/estimand/budgetchange.
```

</details>

## 21. Persistence module split

Separate pure state codecs from filesystem artifacts.

**Cost if wrong:** Extra imports and composition require integration checks.

<details>
<summary>Original ruling, ledger line 121</summary>

```text
- Ruling: approveTask4two-module split followingarchitect's650–850lineforecast: trajectory_state.py puretyped/model/drivercodecs+boundedvalidation, trajectory_artifacts.py files/hashchains/rows/refvalidation/save-restorecomposition. Addtest_trajectory_state.py andcoveringtarget; requiredartifactpublicAPI retained. Reason: focusedresponsibilitieswithoutduplicatenativecodec; costifwrong: extraimportsurface, thincomposition/import/fulllegacytestsrequired. Plan/briefupdatedbeforecompletion.
```

</details>

## 22. Logical and physical budgets

Treat 128 as the logical optimizer horizon; charge replay and preserve unknown interrupted cost.

**Cost if wrong:** Readers could mistake the logical horizon for a physical all-call cap.

<details>
<summary>Original ruling, ledger line 125</summary>

```text
- Ruling: H128 boundsauthoritativelogicaloptimizertrajectory; recoveryreacquiresoriginalclockpositionsonce whilephysicalexcesslost/replay/cacheworkisvisibleoverhead. Knownextra-callcountersmustnotdoublecountcanonicalredo; unknowninterruptedwork retainsincomplete/lowerboundstatus, insufficientaloneforresourceceilingadmission. Reason: satisfyexactscientificresume+chargedphysicalworkwithoutfakeprogress. Costifwrong: userscouldmisreadH asphysicalall-callcap; spec/plan/TRAJ-003 prospectivelyexplicitandreportmustdistinguish. No actualdraws/population/endpoint/horizon/resourceallowancechange. Immutablecurrentdoc snapshots verified; TRAJ-003appendonlyuncommittedcontrollerdocs/journaluntilTask4milestone.
```

</details>

## 23. Shared persistence test fixture

Keep state/artifact/crash coverage in one shared test module.

**Cost if wrong:** The test file may become unwieldy.

<details>
<summary>Original ruling, ledger line 128</summary>

```text
- Ruling: retainall26state/artifact/crash testsinshared tests/test_trajectory_artifacts.py fixture ratherthanrequireanextratestmodule. Controlleroriginallyapprovedtestsplitasoptional butplaneditmadeitmandatory; correctedFiles/commands toactualsingleintegrationmodule. Reason: samecoverage/sharedrealfilesystemfixture withoutduplicatingtestsetup. Costifwrong: testfileorganizationcouldbecomeunwieldy, reviewerjudgesquality; nostatecoveragewaived,nosourcetestrewriteorfullrerunneeded. Sourcecode splitremainsasapproved.
```

</details>

## 24. Post-rewrite reconstruction

Rebuild the exact outstanding ordinary point from saved pre-rewrite products and charge the extra gradient.

**Cost if wrong:** One extra physical gradient and lookup complexity are incurred on such resumes.

<details>
<summary>Original ruling, ledger line 133</summary>

```text
- Ruling: resolveTask4pendingTrainingPointCannotVerify withexistingtypedpre-Wcurve+chargedrebuild, notnewslot. Architectactualtwo-locationfixtureproof shows exactoldW/loss/G/hashandnextstep despite1.1102230246251565e-16rewrite drift; save/restoreexistingclosedstate/costschemaaccepted. Task5mustvalidateexplicitoutstandingmarkerandexactarm/kproduct, chargeextraGphysicallywithoutcanonicaladvance,skipconsumedrewrite,clearwithattempt. Reason: sourcecontractalreadyadequateunderTRAJ-003; costifwrong: extraonegradientperpostrewriteresumeandlookupcomplexity; fullTask5crash/bitwise/costtestsrequired. No source/index/HEADchanges forproof.
```

</details>

## 25. Driver module split

Separate numerical events, orchestration and profiling while keeping evaluator data outside the learner.

**Cost if wrong:** More seams require explicit isolation, clock and recovery checks.

<details>
<summary>Original ruling, ledger line 140</summary>

```text
- Ruling: approveTask5threefocusedmodules(engine,orchestration,profiles) afterarchitectforecast>900lines; useaccepted-model/trainingeventiteration withcanonical evaluator/training-onlyscoreroutsidecore, no evaluatorclosureorcasecapturedrewritecallback intolearnercore. Outcome-independentS predeterminedoutsidecore. Reason: reusabletraining-onlyselectionwithoutduplicatedloop/oracleinfluenceandfocusedfiles; costifwrong: event/seamcomplexity, explicitisolation/clock/recoverytestsrequired. Plan/Task5briefupdatedbeforeimplementation.
```

</details>

## 26. Large suite summaries

Publish a bounded immutable summary index before the compact final receipt.

**Cost if wrong:** An extra reference and reader contract require boundary/tamper checks.

<details>
<summary>Original ruling, ledger line 163</summary>

```text
- Ruling: includeimmutableboundedsummaryindexinTask5fixround1finding2layout becausefull32×18=576summaryrefs canexceed64KiBcompletedreceipt. Keep64KiB/1secfinalreceipt/sealallowanceunchanged; largeindexpublished/countedbeforefinalchecks andcompactreceiptbindsindexref/statictransitivevalidation. Reason: actualmandatorypopulationmustnotbe falselyresourceblockedbyreceiptformat; costifwrong: oneextraindex/ref andreadercontract,576-refboundary/tampertestandscopedrereviewrequired. No population/budget/algorithmchange.
```

</details>

## 27. Saved bootstrap draws

Retain computed bootstrap/SD arrays for historical audit without new RNG.

**Cost if wrong:** Roughly 1 MiB plus pilot arrays is retained and charged.

<details>
<summary>Original ruling, ledger line 173</summary>

```text
- Ruling: Task6 retainscomputedbootstrapmeans andpilotSDresample arrays soTask7auditspercentile/MC/SDplanningbounds withoutnewRNG; preservelegacygenericdefaultrandorder/output viaopt-inhelperextension. Reason: pooledbootstrapquantiles cannotbeverifiedfrombatchendpointsalone. Costifwrong: <=roughly1MiBfor3max40000float64vectorspluspilotarrays, insideexistingbudgets andfullycharged; nonewestimator/resampling. Plan/briefclarifiedbeforeTask6code.
```

</details>

## 28. Eta control artifact

Collect deterministic eta controls after source freeze and audit their saved inputs.

**Cost if wrong:** A small nonclaimable artifact and compute cost are added.

<details>
<summary>Original ruling, ledger line 174</summary>

```text
- Ruling: Task6providesexplicitdeterministiceta-controlcollectorusingexistingfinite_controls/frozenfixtures; Task8generatesretainedreceipt aftersourcefreeze,Task7auditreads/validateswithoutfreshscience. Reason: requiredetaplotneedstraceabledata, unittestpassesisnotevidence. Costifwrong: smallnonclaimablecontrolartifact/CPUcost, retainedinputs/source/costsandfourfiguretestsrequired. No newstatisticalpopulation.
```

</details>

## 29. Shared evidence helpers

Centralize focused immutable receipt/allocation/admission/cost validation.

**Cost if wrong:** Another import surface requires strict read-only and closure checks.

<details>
<summary>Original ruling, ledger line 180</summary>

```text
- Ruling: approveTask6trajectory_evidence.py focusedsharedreceipts/arrays/finalizedsuite/allocation/admission/crossstagecosts; no newstatistics/livehistoricaldiscovery/cycles. Keepstatsinanalysis/tuning/oracleandseals/controllersinprotocol; prepare_trajectory_protocol helperapprovedforprospectiveimmutableauthorization. Reason: avoid>700lineprotocolandduplicatedreceipthelpers; costifwrong: extraimportsurface, strictreadonly/source/closuretestsrequired. Plan/briefupdated.
```

</details>

## 30. Incomplete tuning

Prefer full finite training objectives and leave all-incomplete profiles unresolved.

**Cost if wrong:** Conservative tuning gates can prevent protected comparison.

<details>
<summary>Original ruling, ledger line 181</summary>

```text
- Ruling: completefinitefull-denominatortrainingobjectives outranknull/incomplete; nulltiesusefailedarms/work/rejections/rate/moments; all-incompleteprofilesunresolved. Primaryeligibilityrequiresresolvedright/GD; failedtrace/othercontrolsretaineddescriptivelyandneverusefulinvariance. Reason: undefinedfullHscoresmustnotbeaveragedovervalidsubset; costifwrong: conservativesearchadmission/provisionalbaselinechoices, futurefinalreportmustlabeltuninglimits. Choiceprospectivebeforeactualdata.
```

</details>

## 31. Pre-discovery checks

Reject invalid production requests before discovery, then run full admission.

**Cost if wrong:** Duplicated validation and imports add complexity and cost.

<details>
<summary>Original ruling, ledger line 183</summary>

```text
- Ruling: Task6addsminimalproduction-onlystaticpreflightintrajectories.admit_execution BEFOREbuild_provenance/discovery, existingfullverifierafterwardunchanged. Reason: directproductionpair/suite/calibration routesmustrejectbadclosedconfig/source/sealsbeforediscovery too,notonlynewCLI. Costifwrong: doublevalidation/importsurface, zero-discovery/RNG directroute regressions andtest_trajectoriescoverrequired; no optimizer/accounting/fixture/legacychange. PlanFilescorrected.
```

</details>

## 32. Primary and guardrails

Use the prespecified primary C endpoint; retain final-risk and D guardrails separately.

**Cost if wrong:** Primary benefit can coexist with secondary uncertainty or adverse tradeoffs.

<details>
<summary>Original ruling, ledger line 187</summary>

```text
- Ruling: primaryqualification/degeneracy/MC/precision areprespecifiedC-only; F/D retainedsecondaryguardrails, guardrails_resolvedexplicit, Dsupportblockedifdegenerate/MCunresolved, finalriskmean/costregressionflaggedprominentlyevenifsecondaryunresolved. Reason: donotchangeto3endpointjointsignificance; costifwrong: primarybenefitmaycoexistwithsecondaryuncertainty/tradeoff, forbiduniform/mediationclaims. RestatesexistingSpec, noTRAJ-004planned.
```

</details>

## 33. Ordered admission history

Bind immutable ordered decision snapshots instead of a mutable latest lookup.

**Cost if wrong:** Additional metadata must be validated before data generation.

<details>
<summary>Original ruling, ledger line 188</summary>

```text
- Ruling: Task8admissionreceiptusesorderedimmutableTRAJ-001/002/003decision snapshots withhash/order/availablepriorlinks; nevermutablelatestlookuporreplacehistory. OriginaldocSHAobservationsr1resolvedvia r2immutable_snapshotrefs; latestruntimeSource/configboundseparately. Future substantiveamendmentappendsnapshot. Reason: preserveauthorization/history andavoidmutablehumanpathfalsemismatch; costifwrong: moreexplicitmetadata/testfixtures, fullsnapshotclosurevalidatedbeforedata.
```

</details>

## 34. Stage finalization

Charge large publication before checks and require successful finalization seals.

**Cost if wrong:** More seals and journals require unknown-tail and cost-carry checks.

<details>
<summary>Original ruling, ledger line 191</summary>

```text
- Ruling: reuseTask5-stylefinalizationforTask6stage/inference results;64KiBterminalsealboundmustnotbeclaimedforlargepayload. Measuredlargepayloadpublication/arrays beforechecks, successfulsealrequiredforcache/admission, preserveunknownfinalization/elapsed+reserve. Reason: crossstagecost/eligibilitymustremainfailclosed; costifwrong: extra immutable seal/journal metadata, before-afterseal/large-receipt/carrytests andhistoricalreadonlyvalidationrequired.
```

</details>

## 35. Decision hash encoding

Preserve historical bytes and explicitly declare raw versus canonical prior-link encodings.

**Cost if wrong:** A small admission wrapper and additional lineage tests are required.

<details>
<summary>Original ruling, ledger line 204</summary>

```text
- Ruling: appendTRAJ-004metadataresolution,preservealloriginaljournalbytes, declareprior_link_encoding canonical;historical_prior_link_encodings{TRAJ002:raw,TRAJ003:canonical};future canonical. Explicitencodingdefinitionsandsavedrawdecision001..003/currentprospectivedoc snapshots. Futureadmissionordered001..004 validatesdeclaredpolicy,notautomaticmultiplehashguess. Reason: removehashambiguitybeforedata; costifwrong: smallstaticadmissionwrapperfollowup/tests, nomathematics/experimentalparameterchange.
```

</details>

## 36. Safe calibration boundary

Place durable accounting around raw and safe profile producers.

**Cost if wrong:** Additional markers/helpers and crash/cache coverage are required.

<details>
<summary>Original ruling, ledger line 221</summary>

```text
- Ruling: includeminimaltrajectory_profiles.collect_trajectory_profilespreworkboundarywithinTask6finding2 andexposecollect_trajectory_calibration(config) safeTask8wrapper. Rawcollectorotherwisebypassespost-hocretainmarker; staticpreflightbeforemarker/fulladmission+collectionaftermarker, retentionbindsmarker. Reason: samephysicalaccountingrequirement; costifwrong: extra marker/helperandfixturemocks, profiling/drivercrash/cachecoverage+scopedrereviewrequired. No optimizer/statistic/budgetchange. PlanFilesupdatedbeforefixcommit.
```

</details>

## 37. Report input module

Separate frozen input/closure validation from scalar assembly and plotting.

**Cost if wrong:** An extra public/import surface needs snapshot and tamper checks.

<details>
<summary>Original ruling, ledger line 236</summary>

```text
- Ruling: allowfocusedtrajectory_report_inputs.py forstrictimmutableinputschema/builder/transitiveclosure; scalarassemblyclaims staytrajectory_reporting andplots staytrajectory_figures. Reason: avoidmonolithicreader/renderer whilematchingSpec responsibilities. Costifwrong: extraimport/API surface, closure/tamper/frozen-snapshot tests andTask7reviewrequired; no newscience/liveinventory.
```

</details>

## 38. Historical subsets

Validate only the exact frozen report subset; do not adopt later completed data.

**Cost if wrong:** Pure reader validation adds code and regression burden.

<details>
<summary>Original ruling, ledger line 243</summary>

```text
- Ruling: reportconsumer independentlyvalidatesexactfrozenreferencedsuite/row/productsubset; do not invokeall-current-configsuiteoracle onhistoricalpartialreports oradoptlatercompleteddata. Reason: source-independenthistoricalasofsemantics; costifwrong: extra purevalidationcode/regression, latercompletionunchangedauditrequired. No numericalproducerchange; substantialduplicationrequiresfocusedpure-readerextractionproposal.
```

</details>

## 39. Pre-study root hardening

Resolve the eta-output root protection Minor before scientific execution.

**Cost if wrong:** A focused import/test/consumer check is added.

<details>
<summary>Original ruling, ledger line 259</summary>

```text
- Ruling: resolveMinorwithonevoluntarypre-studyhardeningfollowup(notCritical/Importantfixloop), sameTask7implementer +focusedfreshreview. Verifiedrootcollectorreadsconfigonly; eta standalonevalidatedreceiptretainsartifact_root. Reason: completeconsistentwhole-rootoutputboundarybeforecalibration, costifwrong extraimport/test/consumercheck, no scientificsource/datachange; do notrerunfullfornonnumericfocusedfix,52ishcoverandTask8finalfullsuffice.
```

</details>

## 40. One corrected descriptive attempt

After the stopped attempt, allow one fresh linked descriptive run with 7200 additional scientific seconds and shared 8 GiB.

**Cost if wrong:** Up to two additional compute hours plus repair/review time; the original combined ceiling remains uncertified.

<details>
<summary>Original ruling, ledger line 303</summary>

```text
- Ruling: authorizednecessarysource/reporterrepairandONEfreshlinkedDESCRIPTIVEcorrectedexecution underexistinguserproceed; prospectiveadditionalcap7200000000000ns(7200s), notcertifiedremainingoriginal14400s. Oldunknownelapsedremainsunknownandoriginalaggregateceilinguncertified. Shared8GiBacrossbothattempts,4GiB/native/oneworker/600sreport-auditunchanged. ExactlyfreshregisteredID/source/calibration/eta/selection,2chosenDev+4full18methodfrontier; SAME180sprofile/scienceparams; NO pilot/protected/replication evenifnewtimingsearchresolves; no furtherretry/positivityhunt. Reason: finishactualbaselinecomparisonafterengineeringdefectwithoutweakeningsource/history orsilentlyreinterpretingoldcost; costifwrong≤2additionalhours+repair/reviewtime,inconclusiveallowed. Userinformedchoiceexplicitly; no newapprovalloop.
```

</details>

## 41. Versioned recovery evidence

Use explicit v2 protocols and typed recovery/unfinished evidence while preserving v1 source and history rules.

**Cost if wrong:** New metadata interfaces and regressions need independent review.

<details>
<summary>Original ruling, ledger line 304</summary>

```text
- Ruling: typedtrajectory_protocol_v2+trajectory_execution_recovery_v1 links ORIGINALprospectiveadmission001004 andhonestactualrecords005006/recovery007; v1strictsource/prospectiveparserunchanged, nocrosssourcecompatibilityreuse. Ownedprivateexecutioncontext+boundedtransactionchecks, genuineunfinishedsnapshotunion inreportattempts andomission-safelowerboundaccounting; no numericalkernel/seed/estimatorchanges. Reason: repairs operationalproofboundary, costifwrong newversionedmetadatainterfaces/regressions andindependentreviewbeforeactual.
```

</details>

## 42. Every producer owns its budget

Extend only operational wrappers so direct calibration, eta, search and suite entry points enforce the recovery allowance.

**Cost if wrong:** More integration and fixture scope require direct-entry fake-clock checks.

<details>
<summary>Original ruling, ledger line 307</summary>

```text
- Ruling: expandrepairpermissionsONLYoperationalwrappers intrajectory_tuning/profiles/oracleEta/evidence topropagateownedparentledger; no globalambientcontext, no optionalexternaldispatcher thatallowsnominalfallback. Initialadmissionincludedonce; raw+safeprofiles oneowner; Eta dedicatedV2selectionpurpose fullmethoddevconfig; childworkbounded; allmathematics/searchgrammarunchanged. Reason: everyproducer mustenforce7200cap, costifwrong integration/fixturescopegrowth, direct-entryfakeclockregressions+freshsourceReviewrequired.
```

</details>

## 43. One corrected root

Bind exactly one fresh root with fixed calibration/eta/selection/development/frontier children.

**Cost if wrong:** A restrictive path contract requires operator adjustment and review.

<details>
<summary>Original ruling, ledger line 316</summary>

```text
- Ruling: fixedcorrectedRootparentofinitialcal root; childrencalibration/eta-controls/selection/development/frontier, operation_kind+purpose/rootbindingpreventspermissioncrossuse/alternate-rootretry. Actualpathruns/trajectories/recovery-run-freshId, fixturebasenamefree. Old+allnewmetadata/siblingbyteschargedonce. Reason: exactlyoneattempt/source-boundbudgetowner; costifwrong restrictivepathcontract/operatoradjustment, tests+independentreviewrequired.
```

</details>

## 44. Immutable historical inventory

Keep historical inventory reads pure; check live storage membership only at execution boundaries.

**Cost if wrong:** The live/historical validator split needs regression coverage.

<details>
<summary>Original ruling, ledger line 331</summary>

```text
- SourceactoraskedhistoricalInventoryboundarybeforefreeze. Ruling: STRICTPUREread_execution_recovery validatesimmutableinventoryonly; observedorigin entriesDESCRIPTIVE notgenericpath+sharefs, soGC/orphanphysicalspacefilesnotScientificDeps. LIVEpath/size/membershipcheckatcold/publicationONLY; live=Falsehistoricalneverglob. Existingfrozenoldreportinputownsactualscientificclosure. Reason: asofhistoricalreport andno mutableGC dependencies; costifwrong live/historicalvalidator split+regression. Testlaterunreferencedinventorychangehistoricalstable/coldV2rejectprediscoveryRNG; avoidbroadparentrootsconsumingfuturecorrectedfiles. Sourceactorfinishactivegatebeforeedit/newfinalgates, no actualproducers.
```

</details>

## 45. Frozen owner accounting

Represent outer owner journals as a typed attempt snapshot with copied bound configuration.

**Cost if wrong:** Additional metadata and reference closure require scoped review.

<details>
<summary>Original ruling, ledger line 344</summary>

```text
- Ruling: acceptfocusedthirdattemptkindforownedaccounting snapshots insteadoftopindexextension, preserveoldstageentryfields; copiedexecution_owner.config digest/root/provenance/resultbound. Protocol-freesnapshotONLYfixturematchingdeclaringfinalizedreceipt; productionnewownersrequireexplicitproto; oldproduction79Eta withoutowner/config stayslegacyhistorical. Reason: retainstandaloneforeign-outputfixtureAPIwithoutfalseownerproof; costifwrong extraMetadata/refclosure/regressions, source-scopedreviewrequired.
```

</details>

## 46. Order-independent historical records

Resolve exact hash-bound raw decision records through verified typed admissions; traverse every unowned record normally before closure publication.

**Cost if wrong:** Deferred closure state adds finalization complexity and requires ordering, tamper and end-to-end checks.

<details>
<summary>Original ruling, ledger line 364</summary>

```text
- Ruling: permit small per-EvidenceClosure deferred traversal for exact raw decision/record-snapshot files, keyed by full path+hash and interpreted only through verified typed admission; immediate byte/hash retention, no global/path/ID waiver or inherited external mapping. Before result/protection/publication every unowned deferred record must traverse normally; conflicting resolutions and genuine dependency tampering reject. Reason: frozen reference ordering must not change declared historical evidence semantics; cost if wrong: extra closure state/finalization complexity, permutation/unowned-record/end-to-end audit and independent scoped review required. No persisted schema, history, numerical or execution-policy change.
```

</details>

## 47. Foreign report evidence graph

Read the earlier report through its declared, schema-validated files, outputs and relative artifact edges; keep bibliography metadata contextual.

**Cost if wrong:** Another pure validator and ordering context require tamper, alias, actual-protocol and independent review checks.

<details>
<summary>Original ruling, ledger line 379</summary>

```text
- Ruling: consume the exact existing legacy FIELD report manifest through a pure schema-validated declared-graph projection, checking known input roles, nested suite/checkpoint array edges, all explicit references/outputs and precise scientific/output roots; full legacy scalar/figure recomputation remains explicit audit_artifacts only. Retain contextual source-ledger/provenance bytes without inventing live dependencies, exact path+hash roles and order-independent unowned fallback; no broad skip/cwd waiver/live glob. Permit one focused pure helper module if needed, no general type framework or persisted schema change. Reason: faithful historical foreign-report semantics without rerunning old science per trajectory read; cost if wrong: extra pure validation/import surface and context complexity, actual-shaped foreign-report fixtures, genuine-edge tamper/alias checks, exact real protocol read, stable gates and independent review required.
```

</details>

## 48. Bounded release with a known reader limitation

Proceed only with canonical external references and schema-owned roots, recording closure checks before each stage; preserve the residual Important namespace finding for final triage.

**Cost if wrong:** Generated metadata could still encounter the edge and block publication; generic callers retain order-dependent rejection, with no further scientific retry allowed.

<details>
<summary>Original ruling, ledger line 408</summary>

```text
- Task8recovery: parked — H1sharedrelativewrapper genericorderfailure — Ruling: real but not load-bearing for the bounded actual canonical graph; accept source repair with one parked Important after five-round cap. Prospectively restrict admitted metadata to canonical absolute external refs/schema-owned roots and require full explicit closure checks before old report freeze and each corrected producer; anyfailure holds dependent work. Preserve verbatim review in docs/superpowers/paired-training-known-limitations.md; final whole-branch reviewer must triage. Reason: actual17,313-ref/seven-root graph independently passes with all71foreignrefs/sixoutputs and bothdocarchives, current126cover/461full/preservation pass; reproduced residual requires conflicting inherited namespaces not used by this execution. Cost if wrong: generated metadata could hit the edge and block publication, causing rework/inconclusive outcome; generic callers retain order-dependent rejection. No scientific/hash/budget relaxation, retry or favorable selection.
```

</details>

## 49. Count mandatory stage preparation in the additional allowance

Count mandatory corrected-stage protocol preparation and closure checks alongside producer work in the same 7200-second allowance, preserving separate timing categories.

**Cost if wrong:** Conservative supervision can stop earlier and leave fewer complete suites or unknown tails; no retry is allowed.

<details>
<summary>Original ruling, ledger line 432</summary>

```text
- Ruling: count mandatory corrected per-stage protocol preparation and closure validation toward the same additional7200s allowance as associated scientific orchestration, while retaining separate nonoverlapping categories. Producer-only totals cannot stand for complete corrected-stage elapsed. Require operator supervisor/phase admission to enforce the stricter remaining aggregate using genuine records, conservative forecasts and exact-owned-process watchdog if needed; never pad receipts/priors or alter source/config limits. Known prefix~357.707s before current selection work; fixed profile maxima fit, later development/frontier must pass aggregate gate. Old pre-recovery report/audit stays separately bounded. Reason: preserve original declared runtime scope despite added canonical-graph checks; cost if wrong: conservative early stop/fewer complete suites and unknown interrupted tails, all retained; no retry or outcome-based decision.
```

</details>

## 50. Bound retrospective report operations

Keep the600-second native acceptance gate; permit an identity- and phase-checked stop only after600 seconds of genuinely observed same-operation time, preserving incomplete metadata evidence.

**Cost if wrong:** A mistaken phase identification could interrupt a valid later operation; receipt and process guards must prevent that.

<details>
<summary>Original ruling, ledger line 487</summary>

```text
- Ruling: retain the native600s report/audit acceptance gates and add phase-aware exact-owned-PID metadata supervision. Start from a genuine monotonic observation while the specific operation is active; if the SAME operation remains active after600s observed time plus small detection/grace, it cannot meet its allowance and targeted SIGINT may bound further work. Recheck PID identity/operation receipt/phase so a passed build's audit/regeneration is never hit by the prior deadline. Prefer natural native gate failure/completion, preserve every artifact/log, label external time lower-bound/operational only, never manufacture exact receipts. Mtime remains context, not proof. Reason: API gate is retrospective and input graph scaling is large; cost if wrong: premature interruption/unknown metadata tail and rework, controlled by phase+identity guards; no scientific data/retry/budget change. Any actual bound failure routes a separately authorized report-only scaling repair, not sixthH1/source or new science.
```

</details>

## 51. Report-only reader repair after science closed

Authorize one scoped historical report-reader repair with operation-owned typed proofs, full dependency rechecks and a separate reviewed renderer identity; reuse the frozen input under unchanged limits.

**Cost if wrong:** Added reader complexity could still exceed the allowance or weaken integrity; fresh builder/source reviews, adversarial tests and publication barriers hold release.

<details>
<summary>Original ruling, ledger line 497</summary>

```text
- Ruling: authorize a distinct report-only reader repair after the demonstrated605.723s build lower bound; preserve scientific source82 and frozen input8f, add independent prospective TRAJ-RPT administrative records, private per-operation completed typed-proof reuse with full dependency/guard rechecks, fresh builder/source gates and same-operator historical-only R2 under unchanged600s/4GiB/8GiB. Existing execute/proceed supplies authority; no new science, capture, allocation or sixth parked-H1 loop. Reason: repeated full evidence semantics blocks necessary publication after science has closed. Cost if wrong: added reader complexity may still miss the allowance or introduce integrity bugs; adversarial tests/fresh review/final barriers and preserved failed evidence hold release.
```

</details>

## 52. Bind bytes on reusable reader paths

Add only private exact-byte adapters in three additional reader files; preserve opaque suite/protected paths as cold and transitively nonreusable.

**Cost if wrong:** Broader read plumbing can regress parsing or leak proof authority; parser, mutation, nonreusability and independent review gates are required.

<details>
<summary>Original ruling, ledger line 512</summary>

```text
- Ruling: prospectively expand report-only private reader scope to artifacts.py shared from-bytes envelope parsing, trajectory_artifacts.py owner-threaded task/terminal/curve/evidence readers, and reporting.py retained-FIELD closure; preserve public/cold behavior and all numerical checks. Keep opaque completed-suite, sealed/pilot/parent/protected paths cold and nonreusable, propagate to every ancestor and unfinished result with proof=None; performance acceptance is the actual descriptive/null-protected input. Reason: builder proved the original allowlist cannot bind every consumed byte or implicit guard; exact-byte adapters cover the needed path without producer edits. Cost if wrong: broader read plumbing can regress legacy parsing or leak authority, so explicit parser-mode/dependency/guard tests, nonreusable-ancestor regression and fresh source review are mandatory. TRAJ-RPT-002 records expansion before code; record003 later binds reviewed renderer.
```

</details>

## 53. User-directed results-first execution

Remove prospective wall-clock admission and termination gates; complete the declared science under versioned policy, preserve old evidence and archive the original blueprint before its authorized revision.

**Cost if wrong:** This requires more compute, storage and implementation without guaranteeing a positive result; physical safeguards, independent review and honest negative or imprecise outcomes remain required.

<details>
<summary>Original ruling, ledger line 556</summary>

```text
- Ruling: follow the user’s explicit results-first instruction: remove artificial elapsed-time admission/termination conditions from active blueprint/specs/plans and future executable scientific/reporting paths; continue the declared learning experiment rather than ending at a capped partial attempt. Keep clocks/costs, scientific workload/precision/failure rules, physical headroom/integrity checks and all historical capped evidence truthful. Use strict new policy/schema/source admission and a fresh scientific identity, never pool old attempts or seek favorable retries. Preserve the user-authorized revised blueprint separately from its exact archived mathematical source; old85 preservation is now84live plus originalblueprintarchive. Reason: the user prioritizes completed scientific evidence and explicitly supersedes earlier controller time-budget choices. Cost if wrong: substantially more compute/storage and implementation work, with no guaranteed positive result; measured progress, physical safeguards, independent review and transparent negative/imprecise results remain mandatory.
```

</details>

## 54. Scientific completion and measured provisioning

Complete declared finite-domain selection, computational precision and SD planning; freeze protected N, keep scientific invariants and use measured memory plus30%disk headroom with append-only reprovisioning.

**Cost if wrong:** Finite-domain claims do not certify global tuning; more compute/storage may be needed and forecasts can err, so scope disclosures, live capacity checks and independent audit remain required.

<details>
<summary>Original ruling, ledger line 561</summary>

```text
- Ruling: adopt the results-first contract as a fixed prospective scientific policy: complete the declared finite trajectory rate grammar and qualify comparisons to that domain; complete field refinement by tau_tune; continue bootstrap by both MC standard errors and pilot by SD precision, then freeze N before protected outcomes. Use measured memory headroom and per-filesystem70%freegrowth/30%headroom with append-only reprovisioning, rather than fixed old4/8 envelopes. Preserve H128/seeds/population/endpoints, legacy readers, full denominators and all linked outcomes. Reason: remove incidental computational exits without inventing global-optimum or positive-result requirements; physical capacity and confidence definitions remain explicit. Cost if wrong: finite-domain conclusions may not describe globally tuned methods, estimates may need more computation/storage, and headroom forecasts can be inaccurate; disclose scope, measure live capacity, retain scientific safeguards and independent checks.
```

</details>

## 55. Resource inventory is a measured snapshot

Preserve immutable capacity/inventory receipts; remeasure current retained files and mutable progress sizes at live boundaries, while typed readers enforce every immutable scientific/source hash.

**Cost if wrong:** A mistaken mutable-path classification could conceal altered evidence, so complete inventory and typed integrity checks remain mandatory.

<details>
<summary>Original ruling, ledger line 627</summary>

```text
- Ruling: interpret a resource provision inventory as an immutable measurement snapshot, not as authority to replace scientific artifact validation. Cold reads verify the receipt, measured inventory and source/config/policy bindings; live boundaries and reprovisioning re-inventory all covered roots, account new files and mutable checkpoint sizes, reject deleted retained paths or symlink redirection, and preserve all prior provision/measurement/inventory receipts. Immutable scientific and historical inputs remain subject to their typed full byte/hash checks. Reason: legitimate mutable progress files must not make normal work impossible, while a physical inventory must not become a global integrity waiver. Cost if wrong: a misclassified mutable path could hide altered evidence; strict typed readers and complete live inventory checks must remain mandatory at their owning execution/publication boundaries.
```

</details>

## 56. Physical observation cost at trajectory boundaries

Allow RF3 to factor metadata-only current capacity observations while provision snapshots and typed immutable scientific/source dependencies retain full byte validation.

**Cost if wrong:** Separating responsibilities can omit an integrity check if done incorrectly; focused no-payload-read resource tests and typed evidence tamper checks must preserve the owning guards.

<details>
<summary>Original ruling, ledger line 650</summary>

```text
- Ruling: authorize RF3 to factor a narrowly scoped metadata-only current physical inventory helper in resource_provision.py if frequent trajectory-owner boundaries require it. Snapshot/provision acquisition still hashes every retained payload; typed immutable artifact/source/config/provision validation remains full and exact, and live per-device capacity, retained-path deletion and symlink/device guards remain. Reason: current RF2 observe_resources hashes the whole retained payload tree (~1.6GB historical) on each observation; repeating this per gradient would be unnecessary physical-accounting overhead, not scientific validation. This is a code-path inference, not a measured timing claim. Cost if wrong: separating capacity from content checking could omit an owning integrity check; RF3 must prove its typed immutable checks remain and test physical observations without payload reads, with no cache/trust bypass or broader framework.
```

</details>

## 57. Admitted fixture calibration

Allow only schema2 nonclaimable development fixtures to profile under real source/provision checks, using declared low fixture suites and strata; preserve production calibration and legacy restrictions.

**Cost if wrong:** A fixture could otherwise leak into actual seeds or eligibility; explicit namespace, nonclaimability and production-guard regressions must prevent promotion.

<details>
<summary>Original ruling, ledger line 666</summary>

```text
- Ruling: allow profiling.enabled only for new schema2 nonclaimable fixture development calibration in addition to the unchanged production mode, with genuine validated source/provision/operational protocol, H8/milestones[1,3,5], declared profiling strata[0,16] and fixture suite IDs wholly below6000000. Fixture calibration collector uses its first declared low suite; production keeps dedicated10000000 and all legacy production-only validation exact. Authorize the narrow trajectory_config.py validator seam and collector/strictreader dispatch, with rejected legacy/promoted/other-stage tests; do not change the mathematical generator or seed maps. Reason: RF1 inherited production-only profiling makes real calibrated fixture owners unreachable while RF7 correctly keeps actual production closed; patching guards would be invalid. Cost if wrong: fixture calibration could leak into actual scientific seeds or eligibility; explicit low-namespace, fixture identity/nonclaimability/provision and production-guard regressions must prevent promotion.
```

</details>

## 58. Keep operational regressions coherent

Accept RF3 new-policy cases in the new operational test module and protocol tests while retaining and running existing recovery/trajectory assertions.

**Cost if wrong:** A distinct behavior could still lack coverage; retain the placement finding for final triage and add targeted tests for real gaps rather than duplicating tests.

<details>
<summary>Original ruling, ledger line 684</summary>

```text
- Ruling: accept RF3 new-policy operational regressions in the coherent new test_results_first_execution module plus extended protocol tests, with existing recovery/trajectories assertions unchanged and run in the required combined gate. Update the plan/brief test-location contract instead of duplicating equivalent tests solely to create hunks. Reason: the spec requires the behaviors and legacy conformance, not duplicated placement; the complete123-case combined gate and focused final tests provide those checks. Cost if wrong: a distinct recovery/trajectory behavior may lack a regression; retain M2 for final triage and require any actual missing behavior to receive targeted coverage.
```

</details>

## 59. Independent oracle operation lineage

Persist oracle operation v2 separately from numerical results and freeze exact refs in report-input v2, preserving old qualification/input schemas.

**Cost if wrong:** Additional version integration is required; reject hidden/mismatched refs and mutable-head adoption before actual qualification.

<details>
<summary>Original ruling, ledger line 704</summary>

```text
- Ruling: persist independent trajectory_oracle_operation_v2 bound to the finalized numerical receipt/config/source/policy/elapsed/publication boundary, distinguishing execution from cached readback without relabeling cached scientific outcomes. Bind these refs through new trajectory_report_input_v2/schema2 required operation_references and matching builder keyword, not eta controls/attempts/qualification_snapshot_v1; v3-protocol inputs or explicit operations choose v2, old inputs remain exactv1. RF6/7 owns versioned protected/all-linked qualification binding before actual release. Reason: operation policy must be auditable without changing historical numerical evidence or sneaking new required fields into old schemas. Cost if wrong: more strict version integration is needed; hidden/mismatched operations, mutable-head adoption and legacy promotion must be rejected by producer/readers/closure tests.
```

</details>

## 60. Preserve historical recovery admission

Keep TRAJ007 v1 audit/manifest/600-second proof unchanged and make its fixtures request explicit legacy operation compatibility.

**Cost if wrong:** New uncapped operation lineage must use the new results-first authorization, rather than the historical capped recovery API.

<details>
<summary>Original ruling, ledger line 705</summary>

```text
- Ruling: keep legacy trajectory_recovery._amendment/TRAJ007 unchanged, including its exact v1-manifest/v1-audit/600s proof. Migrate legacy recovery fixture build/audit calls to explicit legacy operation compatibility after defaults change, retaining all assertions. Reason: accepting new uncapped operation records through that old capped amendment would change its historical admission contract; new results-first authorization belongs RF7. Cost if wrong: a genuinely needed new operation lineage cannot use the old recovery API and must use the new versioned path, which is intentional; test legacy closure and new publication independently.
```

</details>

## 61. Oracle checker implementation identity

Record the independent operation implementation manifest/digest separately from its historical scientific source binding, without discovery or RNG.

**Cost if wrong:** The two source roles can be confused or form hash cycles; keep them explicit and immutable, and validate historical records without comparing them to live code.

<details>
<summary>Original ruling, ledger line 715</summary>

```text
- Ruling: record the oracle operation implementation source manifest and digest separately from the scientific source hash bound to its numerical receipt/config/protocol. Capture static code identity without discovery/RNG before the final elapsed sample; cold validation checks the recorded manifest, not equality to mutable current source. Reason: a new independent checker or cache readback must not be attributed solely to an older scientific implementation; actual fresh production binds the reviewed implementation at RF7. Cost if wrong: extra version metadata can confuse historical/scientific identity or create hash cycles; keep the two roles explicit, immutable, fully hash-bound and tested without changing numerical outcomes.
```

</details>

## 62. Retain measured bootstrap sort scratch

Allow retained verified scratch under the existing inventory rule, account its disk cost, and reuse sorted runs/incremental merges.

**Cost if wrong:** Extra retained disk can limit the computation; forecast it explicitly and avoid quadratic whole-pool duplication.

<details>
<summary>Original ruling, ledger line 727</summary>

```text
- Ruling: permit RF5 to retain external-sort scratch, with measured storage/forecasting and reused sorted runs or incremental bounded merges, instead of deleting paths recorded in immutable resource inventories. No retention waiver or arbitrary batch/history/time cap is added. Reason: the spec permits retained scratch and existing inventory guards correctly prohibit deleting retained paths. Cost if wrong: extra disk can become the limiting resource; account it explicitly and avoid quadratic duplicate whole-pool scratch creation.
```

</details>

## 63. Stream typed sample dependencies at barriers

Use a bootstrap-specific bounded streaming closure with root refs, complete hash/count checks at final barriers, propagated obligations and prewrite inode alias checks.

**Cost if wrong:** A missing transitive guard could admit mutation; dedicated cold/owned/barrier/alias tests and conservative nonreusability must preserve integrity.

<details>
<summary>Original ruling, ledger line 728</summary>

```text
- Ruling: allow a strictly typed streamed bootstrap-manifest closure instead of placing every sample chunk/journal byte/ref in growing generic maps. Small root refs/protected roots remain; cold finalization and every owned publication/audit barrier stream-revalidate all backing hashes/identity/count/order with bounded state, and obligations propagate through nested/merged views. Prewrite streamed child-inode checks prevent hardlink overwrite; symlink/root/source/unknown-tail guards and old flat closures stay exact. Reason: generic per-child retention violates bounded audit memory. Cost if wrong: an omitted transitive guard could admit mutation after numerical validation; explicit barrier/alias/nested-view tests and conservative nonreusability are mandatory, with no generic trust flag or hash waiver.
```

</details>

## 64. Bound the upstream resource inventory before release

Keep RF5 statistical boundedness precise, retain current physical checks, and complete a dedicated common-inventory follow-up before actual release.

**Cost if wrong:** An extra source phase/spill mechanism can delay results; constrain it and verify the complete owner path rather than skipping inventory or overstating the bound.

<details>
<summary>Original ruling, ledger line 732</summary>

```text
- Ruling: keep RF5 boundedness claims precise to statistical storage/saved-sample audit/typed closure while leaving existing common physical checks active, and add a dedicated load-bearing shared resource-inventory boundedness follow-up before actual RF7 release. The common _inventory/_physical_inventory still allocate per-file maps/lists, including samples; this is not accepted as a final end-to-end limitation. A read-only architecture audit identifies the smallest fix while RF5 remains the sole writer; implementation/review will be serial in the same branch/parent ledger. Reason: silently skipping sample inventory or claiming whole-owner boundedness would violate integrity/memory requirements; folding a general inventory rewrite into RF5 would obscure the statistical deliverable. Cost if wrong: an extra source phase or spill complexity delays results; constrain the follow-up, preserve old schemas/guards and verify the complete owner path before source freeze.
```

</details>

## 65. Bounded inventory and conservative adoption

Use private bounded SQLite state and exact v2 streams for all new live owners, preserve cold v1, and release live adoption only after durable receipt publication and verified preparation-hold unlink.

**Cost if wrong:** Spill and strict version/path/hold boundaries can consume disk or delay work; resource/RSS, semantic integrity and publication-failure tests plus independent review must precede actual release.

<details>
<summary>Original ruling, ledger line 763</summary>

```text
- Ruling: adopt the bounded-inventory follow-up with private stdlib SQLite work state, canonical one-alias streamed inventory/provision_v2/measurement2 for every new live owner and homogeneous v2 chain, and exact v1 historical/cold/explicit conformance outside the new bounded guarantee. Reject live v1 before inventory I/O; no mixed-chain parser is needed because no actual results-first v1 provision exists. Use real free observations before work, account transient bytes separately from retained forecasts, preserve every retained alias and scientific hash, and bind a deterministic descriptor-derived preparation hold: receipt durability precedes verified hold unlink, which releases live adoption; uncertain/failed/crash-left holds block every live chain/adoption path and are never automatically removed. Three serial source/review tasks in the same parent ledger precede RF7, with no experiment deadline or generic exclusion. Reason: RF5 requires a bounded upstream owner path, and link visibility alone cannot prove publication durability; the complete self-review and fresh builder establish this smallest feasible contract. Cost if wrong: spill, strict version/path boundaries or conservative holds can delay execution and consume disk; test memory scaling, every live entry, semantic tamper and publication failures, preserve exact legacy reads, and require scoped reviews before actual release.
```

</details>

## 66. Keep historical and current inventory summaries distinct

Return the recorded stream summary exactly; optional live alias-retention checks do not rewrite it, and current occupancy comes from a separate physical scan.

**Cost if wrong:** Another sequential scan costs time, but conflating current values with old observations could corrupt history or reject valid mutable checkpoint replacement; test both cases.

<details>
<summary>Original ruling, ledger line 769</summary>

```text
- Ruling: _read_inventory always returns the exact historical descriptor/stream summary; retain_paths=True adds current regular-nonsymlink alias retention/race checks without replacing historical sizes/hashes/inodes or rejecting legitimate mutable atomic checkpoint replacement. BI2 independently scans physical-only current occupancy with content_hashes=False after retention validation. Reason: one summary cannot truthfully represent both historical accounting and current physical state, and the existing mutable-observation contract must remain exact. Cost if wrong: duplicate sequential scan work may cost time, but mixing observations could corrupt historical arithmetic or reject valid updates; test both stale historical sizes and current growth/deletion explicitly.
```

</details>

## 67. Preserve the trajectory pilot SD work unit

Keep2000 SD resamples per trajectory pilot prefix, as specified in both designs and configuration; correct the erroneous10000 in a preparatory handoff.

**Cost if wrong:** Changing the work unit could alter SD planning; pin the literal2000 production contract and preserve separate field settings and legacy dispatch.

<details>
<summary>Original ruling, ledger line 773</summary>

```text
- Ruling: retain exactly2000 trajectory pilot SD resamples per complete prefix, as fixed by both adopted results-first and original paired-training designs and trajectory_config; correct the RF6 read-only audit brief and live recovery note that mistakenly said10000. No adopted amendment authorized10000, and separate original-field settings remain as configured. Reason: a controller handoff must not override the scientific source of truth through inherited-summary error. Cost if wrong: silently changing this work unit could alter SD planning; RF6 must pin the literal production2000 contract and keep old/new fixture dispatch exact.
```

</details>

## 68. Exact planning contracts and genuine fixture boundary

Pin immutable selection/pilot/extension/qualification contracts; RF6 validates planning and incomplete fixture graphs, RF7 owns completed protected integration. Keep production minimum8, fixture minimum2/fixedN2 and2000 SD draws.

**Cost if wrong:** Version integration or missing completed coverage can delay release; exact references, operational scope tests and full RF7 protected qualification must pass before actual science.

<details>
<summary>Original ruling, ledger line 779</summary>

```text
- Ruling: adopt the exact results-first planning companion contracts and RF6/RF7 task boundary after full read-only feasibility audit, controller self-review and fresh focused builder. RF6 supplies selection2/check2/extension1/pilot2, immutable SD-only prefix authority, production-shaped pure N33 planning plus genuine fixture N2 sealing, and link-set/qualification2 capture/readback with honest incomplete fixture outcomes. RF7 owns completed protected inference2/oracle1+operation2/all-linked/report integration and production authorization. Explicitly permit only operational membership/phase seams in trajectory_execution_scope.py and trajectories.py, with no mathematical/engine/generator edits. Production N uses minimum8; fixtures keep existing minimum2 and feasible derived fixedN2; retain2000 production SD resamples and exact legacy schemas. Reason: unspecified wire graphs and unavailable protected owners would otherwise force contradictory tests or trust bypasses; the immutable temporal graph and genuine fixture boundary are feasible without those. Cost if wrong: additional version/reader integration or missing completed coverage could delay release; pin all fields/references, run focused owner/closure tests, and require the full genuine protected/qualification path in RF7 before actual science.
```

</details>

## 69. Bind trajectory provision updates before release

Keep BI2 focused on bounded v2 resources and preserve initial owner bindings; RF7 must implement the explicit in-flight adoption ledger and exact initial-to-effective finalization chain before production.

**Cost if wrong:** An old envelope could stop valid work or an unbound update could borrow capacity; test append-only enlargement, unchanged seals, foreign/held rejection and cold reconstruction before source freeze.

<details>
<summary>Original ruling, ledger line 790</summary>

```text
- Ruling: keep the bounded-inventory BI2 deliverable scoped to v2 acquisition/cold/live/history/field-adoption and new owner version integration; require RF7 to implement the remaining in-flight trajectory provision-adoption ledger and initial-to-effective chain/finalization binding before production release. Do not loosen the current exact protocol/admission/seal/gate equality opportunistically. Reason: a focused source check found trajectory check_boundary still observes its initial self.provision and finalization requires the same initial reference; homogeneous provision creation alone does not implement the spec’s live-update rule. Cost if wrong: production could stop at an obsolete capacity envelope or borrow unauthorized capacity; RF7 must test genuine append-only enlargement under one open owner, sealed-protocol immutability, hold/foreign-chain rejection and cold reconstruction before source freeze.
```

</details>

## 70. Keep BI2 caller coverage coherent

Accept forecast/live-caller sentinels in resource-provision tests and saved-admission shortage tests in runner tests, while retaining and running existing analysis tests unchanged.

**Cost if wrong:** A distinct analysis behavior could be missed; retain the review allocation note and add a targeted test if a concrete gap is found, rather than duplicate cases for file placement.

<details>
<summary>Original ruling, ledger line 808</summary>

```text
- Ruling: accept BI2 forecast/new-live caller sentinel assertions consolidated in test_resource_provision.py, with the genuine completed-admission cold-shortage regression in test_runner.py and existing test_analysis.py unchanged but included in required covering commands. Update the Task2 file-location contract instead of creating redundant analysis-test hunks. Reason: the initial fresh review found no missing independently specified assertion and the source-level caller tests exercise the actual field/forecast routes; placement alone does not improve coverage. Cost if wrong: a distinct analysis behavior could be missed; retain the explicit review note and require targeted tests for any concrete missing behavior in final triage.
```

</details>

## 71. Stream the whole typed provision chain

Keep only explicit provision/current-descriptor roots and bounded child-identity aggregate, stream-revalidate the full predecessor graph at cold/owned barriers and protect every child inode before writes.

**Cost if wrong:** Additional typed plumbing can omit transitive guards or pollute ownership; chain-length, mutation, alias and failed-prebinding tests plus independent review remain required.

<details>
<summary>Original ruling, ledger line 818</summary>

```text
- Ruling: add the narrow BI3 typed provision-chain root adapter alongside standalone inventory hooks. Keep root provision/current descriptor flat, stream-verify all predecessor provision/measurement/descriptor/backing children with bounded workspace and constant aggregate over reference plus full immutable file identity; commit proof state only after successful validation, propagate through nested/merged views and recheck every cold/owned barrier/prewrite inode scan. Exact private resource_provision methods and root-only maps/view tuple are specified in the canonical design/plan; no generic trust flag or per-ancestor byte/ref/identity graph. Reason: descriptor-only registration leaves generic previous traversal growing with history and undoes the bounded common-reader contract. Cost if wrong: more typed plumbing can miss a transitive child or pollute scope ownership; require chain-length/mutation/alias/failed-prebinding regressions and independent scoped review before actual release.
```

</details>

## 72. Exact resource renewal and owner completion

Adopt the explicit resource-only callback, append-only owner ledger, prospective memory checkpoint and new versioned terminal evidence; publish owned oracle-operation3 before the last observation and preserve exact historical/cache paths.

**Cost if wrong:** New lifecycle versions can miss recursive, partial-close or alias/resource checks; bounded replay, genuine authority fixtures, failure-order tests and independent source review remain required.

<details>
<summary>Original ruling, ledger line 822</summary>

```text
- Ruling: adopt the exact RF7 resource-update companion after controller self-review and fresh focused builder plus scoped lifecycle recheck. New rule-authorized owners use the append-only unified ledger, explicit finalization3/index2/inference3, prospective immutable memory admission, and owned oracle-operation3 published before the last owner observation; index2 binds exact operation evidence, profiles finalize under the same owner, caches precede new starts and direct standalone suite/twins reject before owner creation. Keep old/null-authority versions and operation2 exact; apply the builder's exact corrected operation3 boundary literal. Reason: current initial-only bindings cannot implement authorized capacity enlargement, and hidden post-seal publication/unclosable ingress would undercount work or break durable handoff. Cost if wrong: the new lifecycle/versions can create recursive validation or missed partial-close/alias/resource guards; require bounded replay, genuine authority fixtures, failure-order/cold-closure tests and independent source review before RF7 release.
```

</details>

## 73. Fresh authority, cold lineage and field completion

Adopt cycle-free initial-provision authority, exact role/decision bindings, original-field frozen-cap/confirmation2 and producer-only legacy rejection; construct historical test lineage cold and preserve recorded facts while testing new live rejection.

**Cost if wrong:** Genuine lineage and production-shaped freeze or field integration can expose additional dependencies; real temporary owners/readers and independent review are required, without fabricated completed success or trust flags.

<details>
<summary>Original ruling, ledger line 824</summary>

```text
- Ruling: adopt the exact fresh-authority/role/amendment and original-field integration companion after full audit/self-review/fresh builder plus scoped correction. Bind a config-specific initial provision before amendment/authority, strict immutable decision/context bytes and stage projections, genuine allocated nonclaimable fixture authority, field protocol2 frozen provision/cap with later pre-allocation approval and confirmation2 saved-sample readback, and producer-only rejection of new legacy production. Construct test historical recovery lineage cold from once-published source-distinct synthetic archives using unchanged readers; preserve recorded cap/schema/lineage assertions while migrating former successful fresh legacy production calls to guard-rejection tests. Reason: authority hash cycles, unsupported field versions and a live-production fixture exception would undermine prospective results-first admission; cold construction resolves the fixture collision without weakening production guards. Cost if wrong: genuine lineage/production-shaped freeze and field integration may need substantial test construction or expose missing cold dependencies; require full temporary owner/reader evidence and separate production N33 freeze coverage before release, with no fabricated completed success or trust flag.
```

</details>

## 74. Overlap frozen static review with pending validation

Allow an exact source commit and explicitly provisional full report after focused verification, so read-only review overlaps final discovery; hold completion, edits and downstream release until both gates resolve.

**Cost if wrong:** A late failure or fix invalidates the provisional candidate; preserve identities/results and review changed code after the active gate exits, without treating pending validation as success.

<details>
<summary>Original ruling, ledger line 830</summary>

```text
- Ruling: overlap BI3 static task review with its running final full discovery on an exact committed frozen candidate. After GREEN7 current-source41/41 and pre-final-fix covering165/165, actor may commit scoped source/tests and issue full provisional report/currentMF labeled VERIFICATION_PENDING; fullgate result remains explicitly RUNNING and source/tests stay unchanged. Root verifies available bytes/logs and fresh reviewer performs static review only, while no task completion/fix edits/next source release occurs before fullgateexit and review closure. Reason: independent read-only review and the long unchanged-source validation need not occupy sequential critical paths; user requested continuous subagent execution and meaningful commits. Cost if wrong: a late test failure or review fix can invalidate the provisional candidate/verdict; retain exact identities and failed logs, reroute fixes after gate exit and re-review changed code before acceptance, never promote a pending test into success.
```

</details>

## 75. Keep revision-dependent validation stable

Hold HEAD during the full suite and review the exact hashed staged candidate; after validation require final committed source and patch bytes to equal that reviewed snapshot.

**Cost if wrong:** An index or candidate drift invalidates the verdict; mismatches require exact new review and no downstream release while validation is pending or failed.

<details>
<summary>Original ruling, ledger line 832</summary>

```text
- Ruling: preserve HEAD049e6aa during BI3 full discovery after actor named provenance.py62/analysis.py539–540 git-revision-dependent draft validation. Overlap review against the exact immutable staged source patch/digest instead of advancing HEAD; retain fulltrueBASEcandidatepatch plus allnineBI3sourcehunks and complete90current/indexblob proof. After full exit, commit scoped source and require both patch bytes and source manifest to equal the reviewed candidate before applying the verdict. Reason: a commit during a prepare/validate fixture could create an unrelated revision race despite unchanged source/test bytes; read-only staged review retains the critical-path overlap without that mutation. Cost if wrong: candidate/index drift could attach a verdict to different code; any mismatch invalidates it and requires a fresh exact diff/review, and no taskcompletion or downstream source release occurs with pending/failed validation.
```

</details>

## 76. Reconcile provenance fixtures and diagnose memory measurement

Permit test-only current-blueprint/archive expectation repair and evidence-led RF5 memory-harness diagnosis, retaining original hashes and exact working/RSS bounds.

**Cost if wrong:** A harness repair could mask actual growth or weaken history; failing-baseline/allocation evidence, explicit old/new hashes, affected tests and independent scoped review are required.

<details>
<summary>Original ruling, ledger line 838</summary>

```text
- Ruling: extend BI3 fix1 test-only scope to reconcile the authorized live blueprint revision and preserve its archived original explicitly in tests/test_environment.py; diagnose the unchanged RF5 memory assertion in tests/test_bootstrap_samples.py with systematic evidence before any measurement-harness correction. Keep notebook/original archive hashes and1MiBworking/5MiBRSSgrowth assertions exact, no production bootstrap/math change or threshold increase by assumption. Reason: full625gate exposed2preexisting golden-hash mismatches after user-authorized blueprint revision plus an order-sensitive/unclassified tracemalloc failure; these cannot be hidden or called GREEN. Cost if wrong: a harness change could conceal real memory growth or a provenance test could forget history; require focused failing-baseline reproduction/allocation evidence, explicit active96/original3c/notebooka50 assertions, affected coverage and fresh scoped review of these extra test hunks before acceptance.
```

</details>

## 77. Protect FIELD reads before config authority

Reuse the exact hash-bound protection-only chain walk to reject typed children before FIELD metadata reads; bind its identity aggregate to later strict config validation without granting early authority.

**Cost if wrong:** Recognition could leak trust or refresh identities; forged-role, ordering, rollback and fingerprint tests plus independent scoped review remain required, with no new legacy file-size ceiling.

<details>
<summary>Original ruling, ledger line 844</summary>

```text
- Ruling: permit BI3 I1's FIELD pre-read rejection pass to reuse the existing hash-bound protection-only resource declaration/whole-chain walker and bounded member lookup before declared input/config metadata reads. Retain only explicit root refs and their full immutable child-identity aggregate; later strict exact-config validation must match that fingerprint before typed authority is installed. config=None grants only rejection/protection, never closure/admission/cache proof or resource-root authority. Preserve rollback/preexisting roots and exact legacy metadata behavior; introduce no W/16 rejection ceiling on ordinary FIELD metadata. Reason: a forged run-role can point to a known predecessor backing before the genuine config is available; early small-file decoding alone either materializes it or imposes a new legacy size ceiling. Cost if wrong: protection recognition could accidentally grant authority or refresh identities; require forged-role/child-first/cold-owned/failure rollback tests plus matching-fingerprint enforcement and fresh scoped source review, without per-ancestor maps or generic trust flags.
```

</details>

## 78. Bind pilot extensions to their live phase

Keep the public extension signature and use a private context-local real phase owner for strict freshness/physical publication checks, resetting the binding on exit.

**Cost if wrong:** A leaked or stale context could authorize the wrong phase; require genuine owner/config/protocol checks, mismatch/nesting/error-reset regressions and independent review, with no learner owner handle.

<details>
<summary>Original ruling, ledger line 860</summary>

```text
- Ruling: implement RF6 authorize_pilot_extension's fixed public signature through a private context-local binding to the sole real open pilot phase owner in trajectory_planning.py, installed/reset by trajectory_protocol.py only around that pilot loop. Use a context-manager/ContextVar with finally token reset; reject absent, nested, stale, foreign-config/protocol/source or non-phase/non-pilot owners before publication, preserving public signatures and no standalone extension rights. Run existing owner freshness/physical publication checks and charge validation/publication to that owner's one clock. Reason: the approved public signature has no execution argument yet extension must be published inside genuine ownership; a scoped internal binding supplies it without a global registry or test trust flag. Cost if wrong: leaked/stale context could authorize work outside the right phase; real-owner mismatch/nesting/exception-reset regressions and independent source review are required, and learners receive no owner handle or binding.
```

</details>

## 79. Admit authorized pilot draws at the task boundary

Allow only _draw admission to use the same strict immutable pilot prefix before RNG, preserving all generator and seed construction statements.

**Cost if wrong:** Unauthorized draws or hidden mathematical changes would invalidate the study; require genuine expansion, early rejection, exact outside-prefix preservation and independent review.

<details>
<summary>Original ruling, ledger line 862</summary>

```text
- Ruling: extend RF6 only to the admission prefix of trajectory_tasks._draw: use the same strict config2 pilot admitted-prefix membership as the owner and top-level ingress, retaining exact nonpilot/legacy suite and stratum checks and validating seed identity/membership before the unchanged trajectory_rng call. Preserve public signatures, original config, every seed-construction statement and the full generator body; no alternate generator or bypass. Replace the old whole-file task-generator preservation assertion only with an exact outside-prefix/body preservation proof, keeping seed-map and four other mathematical files byte-identical. Reason: genuine 2-to-4 pilot execution passed authorized ownership then failed the unconditional base-suite check in _draw, so the existing scope cannot execute its required pilot expansion. Cost if wrong: an overbroad predicate could admit unauthorized draws or a preservation exception could hide mathematical changes; require real 2-to-4-to-8 fixture execution, absent/tampered-prefix rejection before RNG, exact preserved-body proof and independent task review.
```

</details>

## 80. Distinguish fixture seals from SD planning

Preserve null-authority no-pilot N2 conformance with genuine provision/source checks; supplied pilot evidence must fully derive feasible N2 and explicit-authority routes retain complete upstream proof.

**Cost if wrong:** Conformance could be confused with scientific admission; pin false eligibility, missing-provision/invalid-pilot rejection, honest evidence labels and independent review.

<details>
<summary>Original ruling, ledger line 864</summary>

```text
- Ruling: preserve the existing null-authority no-pilot fixedN2 fixture seal as nonclaimable conformance, requiring genuine unchanged config/source, released provision2 and the protected resource forecast; this is not a completed SD-derived plan. If any pilot2 ref is supplied, strictly validate its full saved SD chain and derived feasible N2 before sealing, never ignore malformed or infeasible present evidence. RF7 explicit-authority fixtures and production still require their complete upstream role/pilot proofs. Reason: RF6 explicitly permits genuine sealed but unfinished fixture parent/children for incomplete qualification and preserves old null-authority conformance; the derived-N wording governs supplied planning evidence rather than manufacturing a new mandatory completed pilot for every conformance seal. Cost if wrong: a fixture shortcut could be mistaken for scientific admission; pin null-authority/fixedN2/false-eligibility boundaries, missing-provision and invalid-present-pilot rejection, label the evidence honestly and independently review it; no production/protected release is granted by RF6.
```

</details>

## 81. Update the implemented stage boundary test

Replace only the obsolete all-statistics-closed assertion with exact missing-provision and wrong-stage/protected-production rejection checks after RF6 fixture selection/pilot becomes available.

**Cost if wrong:** A migration could erase a guard; retain explicit before-work negative regressions, failed raw logs, affected coverage and independent review.

<details>
<summary>Original ruling, ledger line 866</summary>

```text
- Ruling: permit the single obsolete RF3 all-new-statistics-closed assertion in tests/test_results_first_execution.py to migrate to exact missing-provision and mismatched-stage/unsupported protected-production rejection coverage now that RF6 fixture selection and pilot are implemented. Retain the real negative checks and every unrelated operational assertion; no blanket removal or permissive validation. Reason: affected68 gate failed only because a non-confirmation freeze now correctly reports its stage error rather than the former pending-integration message; the subsequent focused RED additionally exposes real present-pilot/forecast/oracle/stage-binding gaps that must be fixed in allowed source files. Cost if wrong: test migration could erase a protection; require explicit before-work rejection regressions and affected covering GREEN, retained failed logs and independent scoped task review.
```

</details>

## 82. Overlap RF6 frozen review and final validation

Reuse the exact frozen staged-candidate workflow for RF6, holding HEAD stable and requiring both final gate exits plus eventual patch/source identity before acceptance.

**Cost if wrong:** A late failure or candidate drift invalidates acceptance; retain raw evidence, review fixes independently and release no downstream or actual work while unresolved.

<details>
<summary>Original ruling, ledger line 868</summary>

```text
- Ruling: overlap RF6 static task review with its two final required gates once the implementer provides a complete provisional VERIFICATION_PENDING report, full frozen source manifest and exact staged source patch. Hold HEAD22142a5 and all source/tests fixed throughout both gates; reviewer is read-only and cannot run duplicate tests. After both actual gate exits and scoped source commit, require patch bytes and every committed/current source blob to equal the reviewed candidate before applying its verdict; any failure/fix or identity mismatch invalidates provisional acceptance and routes new evidence/re-review. Reason: the already proven BI3 frozen-staged workflow avoids serializing independent static review behind unchanged-source validation, while HEAD stability prevents provenance races. Cost if wrong: a late failure can invalidate the candidate or review; retain all pending/failed evidence and allow no task completion, fix edits, downstream release or actual science before both gates and review resolve.
```

</details>

## 83. Stop the proven recursive conformance test

Administratively terminate the temporary evidence-readback loop after its real pilot owner has closed; preserve the interrupted gate and require the narrow cycle/transaction fix, fresh validation and exact delta review.

**Cost if wrong:** An interruption could be mistaken for success or a time cap; retain actual signal/source identities and never accept the failed candidate or release science from it.

<details>
<summary>Original ruling, ledger line 872</summary>

```text
- Ruling: terminate only the temporary green-base conformance process for the proven new closure recursion, preserving its partial raw stdout, complete static before/after manifests and actual signal exit; invalidate the RF6 staged candidate acceptance. The pilot owner has genuinely closed and test is looping in finalized pilot-to-seal-to-raw evidence traversal because walk creates a fresh tentative closure before consulting seen refs. Root read exact walk302–320/_retain170–184 and fresh static reviewer independently confirmed the same cycle. After process exit, original actor fixes only the in-scope cycle/transaction regression, retains failed-candidate rollback and typed-finalization obligations even for earlier plain refs, and reruns required base/affected under new labels on corrected frozen bytes. Reason: this is a concrete correctness failure, not an elapsed/time/scientific cap; leaving an identified recursive test running produces no useful validation. Cost if wrong: administrative interruption could be confused with a passing or completed experiment; retain interruption identity and all old artifacts, require exact corrected source/delta review and real final gate exits, never accept the interrupted gate or release actual science from it.
```

</details>

## 84. Verify the narrow relative-reference fix without repeating unchanged science

Keep the genuine base03 result bound to candidate3, then require final-source focused relative/absolute and full affected closure tests plus exact scoped delta review.

**Cost if wrong:** A namespace or reuse regression could be missed; test root/hash/kind/context/rollback/finalization, retain distinct source identities and require RF7 full integrated discovery without claiming a final-source whole-base rerun.

<details>
<summary>Original ruling, ledger line 882</summary>

```text
- Ruling: let the current frozen candidate3 required four-module base03 run finish because it validates the main completed I1/I2 and absolute-reference routes; after its actual exit, correct only the new repeated rooted-relative semantic-reference normalization and its tests, then require focused direct/owned relative-plus-absolute repeat/rejection/rollback/finalization regressions and the full affected owner/report/task modules on the final corrected bytes. Preserve the original base source identity/result and final-source manifests separately; do not claim one all-final-source whole-base pass or repeat unchanged finite-search/scientific execution solely to update a hash. If the fix changes planning, numerical producers, source guards or another concrete shared behavior, reassess coverage. Reason: this is a narrow path-normalization regression inside the correction, and the fix-loop explicitly calls for tests covering amended code rather than a ritual full-suite repetition; the user prioritizes real outcomes. Cost if wrong: a namespace or reused proof could be missed; require strict same-root/hash/kind/context/late-child checks, all affected closure regressions, exact candidate3-to-final delta review and current git/source proof before acceptance, retaining failed/interrupted evidence and mandatory RF7 integrated full discovery.
```

</details>

## 85. Keep the null-authority policy test aligned with live provisioning

Split only the authorization call to require its actual missing-provision error, retaining the firstthree closure assertions and every negative guard; verify the whole amended module and unchanged production bytes.

**Cost if wrong:** An overly broad error assertion could hide admission; retain sentinels, all142raw results and exact one-test-file delta proof plus scoped review rather than rerun unrelated tests.

<details>
<summary>Original ruling, ledger line 888</summary>

```text
- Ruling: extend RF6 test-only scope to split the fourth call in ExecutionPolicyTests.test_null_authorized_v3_fixture_is_constructible_but_not_production: preserve the first three closed/integration assertions exactly, require the existing explicit missing-resource-provision error for authorize_trajectory_protocol on the unprovisioned null-authority fixture, and retain all discovery/RNG/journal/claim/production/tamper/legacy guards. No production source change. Accept the full affected142 log as141passes plus1obsolete assertion failure, never as a passing gate; require the corrected complete policy test module GREEN on frozen final bytes, exact proof that this one test file is the only delta from reviewed d03, and scoped review of that delta instead of repeating unchanged142tests. Reason: the completed affected run proves the live provision guard acts before work, while this RF1-era blanket pending-integration message no longer describes implemented fixture paths; repeating unrelated scientific/closure tests adds no coverage. Cost if wrong: a relaxed expected error could hide admission or alter an unrelated check; use the narrow exact assertion, preserve all before-work sentinels and142raw failures, verify everyother production/test byte unchanged, run the entire amended policy module and review its exact delta before source acceptance.
```

</details>

## 86. Project explicit fixture roles within existing invariants

Use deterministic two-suite role lists and an unchanged common pilot interval; calibration draws only its first suite, and distinct PCG stage words separate pilot/frontier/protected data despite numeric overlap.

**Cost if wrong:** A wrong role or seed map could pool data or reject fixtures; test exact projections/capacity/seed identities and genuine authority, preserving production ranges and all old/null-authority behavior.

<details>
<summary>Original ruling, ledger line 897</summary>

```text
- Ruling: pin explicit-authority fixture role suites from initial calibration pair[s,s+1] and unchanged common pilot interval[p,q], exactintegers0<=p<=s ands+7<=q<=6000000: calibrationcollectoronlys; eta/selection/development[s+1,s+2]; frontier[s+3,s+4]; pilotbase[p,p+1]withunchangedinterval; confirmatory[s+5,s+6]/fixedN2. Preserve existing two-suite fixture configs for every stage, productionfour-frontier/dedicatedranges and all old/null-authority behavior. Numeric pilot overlap is permitted only across distinct immutable stage words, so seeds/data are distinct; development roles intentionally share their pair and actual calibrationseed is separate. Reason: audit shows the proposed one-suite calibration/four-suite fixture frontier and numerically disjoint pilot range contradict the existing validator, which requires two suites and one interval containing every fixture role; stage-word separation resolves this without schema/validator/math changes. Cost if wrong: incorrect role/seed projection could pool data or reject valid fixtures; require exact config/range/capacity/rejection and seed-identity tests, genuine ordinary authority validation and independent source review before release, with no production promotion.
```

</details>

## 87. Bind completed child ancestry without double charging

Require the parent six fresh anchors plus exact protected stage/inference3/oracle1, preserving parent operation identities and an independent child clock; completed child admission stays closed until RF7B strict readers exist.

**Cost if wrong:** Foreign outcomes or overlapping cumulative charges could corrupt lineage and cost; require ordered parent bindings, full kind joins and deduplicated clocks, with genuine membership and independent review before release.

<details>
<summary>Original ruling, ledger line 899</summary>

```text
- Ruling: require new explicit-authority child prior_stages to be exactly the parent six ordered fresh pre-confirmatory anchors followed by that exact parent finalized protected stage1, inference3 and numerical oracle1, all same parent protocol/config/source/N/settings with complete finalization3/index2/operation evidence. Deduplicate overlapping parent cumulative prefixes by owned operation identity and keep the child clock independent; no double charge. RF7A proves child membership/config projection but keeps completed child-protocol admission closed until RF7B strict new-kind readers exist; no placeholder future-kind acceptance or six-only child escape. Legacy/null-authority paths unchanged. Reason: the existing legacy replication extension accounts for parent protected/inference/oracle work, whereas applying only the six-anchor role rule to children would reject correct future accounting or omit parent evidence; pinning the exact forward contract avoids guessing schemas. Cost if wrong: a foreign outcome or overlapping cumulative charge could corrupt lineage/cost; test exact order/parent membership/full kind joins/nonoverlap and fresh child clocks in RF7B, plus genuine allocation/projection/rejection and explicit closure in RF7A, with independent source review before actual release.
```

</details>

## 88. Preserve calibration coverage without a legacy production exception

Reject the three patched legacy production paths before work and exercise interruption/cache/attempt integrity through genuine admitted schema2 fixture calibration, keeping historical incomplete flags and eta checks.

**Cost if wrong:** Migration could lose a failure or cache invariant; require corresponding genuine fixture regressions and exact legacy guards without fabricated completed owners or relaxed validators.

<details>
<summary>Original ruling, ledger line 903</summary>

```text
- Ruling: migrate the three patched live legacy-production calibration tests to before-discovery/write rejection without changing the validator that prohibits legacy fixture profiling. Preserve interrupt/no-retry and finalized-cache/attempt-integrity coverage using genuine admitted schema2 null-authority calibration fixtures and actual worker/readback; interrupt only the child-collection boundary, never source/admission validators. Keep eta extension assertions and historical lower-bound/cap readback on valid cold incomplete histories; do not fabricate completed legacy calibration/owner receipts to keep patched success cases. Reason: required91gate exposed three incompatible legacy-production test paths, while the existing genuine new calibration test covers38profiles/resource/elapsed but not these additional lifetime/caching assertions. Cost if wrong: migration could silently lose a useful failure/cache invariant or introduce a production exemption; preserve explicit corresponding new-policy regressions, legacy before-work sentinels/cold flags and independent source review before release.
```

</details>

## 89. Keep pure numerical conformance valid under producer guards

Migrate only malformed legacy pilot/memory and admission tests to valid fixtures or existing pure planning, preserving stream/draw/degeneracy and memory-failure assertions without validator or math edits.

**Cost if wrong:** A migration could hide an invariant; require both full amended modules, byte-identical production, raw failed gates and independent exact delta review, with no false whole-suite pass.

<details>
<summary>Original ruling, ledger line 905</summary>

```text
- Ruling: permit only tests/test_trajectories.py legacy-admission expectation and tests/test_trajectory_analysis.py invalid pure-fixture examples to migrate after affected01 exits: early historical-only legacy rejection retains no-work sentinels; valid legacy pilot initial/max2 preserves stream13/2000draws/shift-sign/degeneracy with no beyond2 expansion; retain14-value SD-only/flat expansion via accepted results-first production-shaped pure planning, respecting productionmin8 and independent minimum2 arithmetic3 without claiming fixtureN3. Memory-unresolved inference keeps frozen valid64MiB config and injects only the numeric bootstrap_budget working allowance downward, otherfieldsunchanged, no source/admission/provisionvalidator patch or publishedfake receipt. Require both amended fullmodules GREEN and exact production/other-test byte identity; no unrelated95/allaffected rerun solelytestchanges. Source17filefrozencandidate may receive staticreview while affected completes, with final tinytestdelta review/currentGitidentity beforeacceptance; anynewproductionfix invalidates that assumption. Reason: closed-config validation correctly rejects the formerly malformed test inputs and legacyproduction, while useful numerical conformance can remain under valid scopes without modifying kernels/validators/APIs. Cost if wrong: testmigration could lose an invariant or disguise a policy bypass; retain exact SD/seed/count/degeneracy/memorymapping checks and all raw failures, independent delta review and honest split-source coverage before release.
```

</details>

## 90. Migrate the remaining calibration and shared-history tests honestly

Use real schema2 child failure and published cold recovery input, preserving exact call/count/unknown-time assertions; keep plotting unchanged and retain its isolated and module results plus order concern.

**Cost if wrong:** A migration could lose failure, prefix or figure coverage; retain real owners/exact counters/full amended module evidence and raw failed gates, with independent delta review and RF7C full release checks.

<details>
<summary>Original ruling, ledger line 909</summary>

```text
- Ruling: extend the approved test-only migration to the remaining child-calibration failure test and shared historical-prefix test: use a genuine admitted schema2 calibration fixture/real first worker/second child exception, exactly2 calls/attempt/no completedcache/incomplete accounting and known0 for an unclosed first owner; replace live legacy recovery preparation with the already published corrected cold input, retaining exactly2 unfinished validations/1recovery/2unfinishedrows/cold-owned equality. Add tests/test_trajectory_report_read.py scope alongside the two R89modules. Keep plotting source/test unchanged after its isolatedpass; preserve originalplotfailure and full-modulepass evidence and carry unreproduced order concern into RF7Cfull. Require amendedthree fullmodules and targetedlast trajectories rerun for the new incorrect partial-elapsed assertion, with allproduction/othertests byte-identical; never label original120 or77failedgates passing. Reason: new legacy guards correctly expose two more patched live-production fixtures, while the saved graph and supported fixture preserve their actual invariants without exceptions or fake elapsed. Cost if wrong: migration could lose partial-failure/caching/prefix or figure coverage; retain exact assertions/real owner checks/unchanged plotting/full module evidence, rawfailures and independent exact test-delta review before sourceacceptance, with fullintegratedrelease stillmandatory.
```

</details>

## 91. Bind suite constituents to their actual owner adoption

Preserve suite2 field sets with strict initial-chain proof, then require exact same-owner adopted-state validation at live consumption and complete stage/report/barrier closure; no standalone completion or reuse rights.

**Cost if wrong:** A chain-only consumer could borrow unused or foreign capacity; require negative successor/owner regressions, bounded replay and independent task review while preserving old/null exact behavior.

<details>
<summary>Original ruling, ledger line 920</summary>

```text
- Ruling: keep the existing completed-suite admission2/finalization2 field sets for genuine rule-enabled execution, dispatching through its fully validated explicit authority. Their effective provision must be a strict homogeneous provision2 chain descending from the exact protocol initial ref, and all suite admission/resource/seal refs must agree. This constituent cold proof alone grants no stage completion, owner handoff, scientific eligibility or reuse. Before live consumption under the active owner, and during enclosing finalization3/index2 validation and cold/owned stage/report closure including final barriers, stream-verify every retained suite gate against an actually adopted state in that exact owner prefix; a valid but unadopted successor or another owner's state must reject. Capture the effective state before suite start and prohibit adoption inside the suite. Preserve standalone rule-enabled suite/twins rejection and exact legacy/null-authority initial-equality behavior; no new suite schema/checkpoint/trust flag or generic skip parameter. Reason: existing suite2 payloads have no owner-prefix field and the adopted resource contract deliberately binds completion through finalization3/index2, so chain validation can establish only the constituent resource proof while actual adoption remains an enclosing-owner obligation. Cost if wrong: a chain-only reader or cache consumer could borrow unadopted capacity; require genuine adoption and forged-unused-successor/foreign-owner rejection through live consumption, cold/owned stage/report and final barriers, plus independent task review, with bounded replay and no current-tail reads.
```

</details>

## 92. Retain terminal failure acknowledgment

Use the existing overrun marker on terminal exceptions and preserve exact successful E/J/S; propagate failure if storage also cannot record that guard.

**Cost if wrong:** A failed filesystem may leave uncertain visible bytes; never claim durable completion or automatic retry, and test negative guards and failure propagation.

<details>
<summary>Original ruling, ledger line 924</summary>

```text
- Ruling: use the existing finalization-pointer .overrun marker on every rule-enabled terminal publication exception, including a visible S followed by failed directory fsync, without adding a success-path write or changing E/J/S schemas. Completed reads and direct/merged owned barriers must reject the marker; failures poison the owner and forbid success or automatic retry. If the filesystem also rejects the failure-marker write, preserve the original exception with the explicit fencing failure and require controller resolution; no durable-fence guarantee is claimed for a filesystem that cannot record either operation. Reason: the existing negative completion guard is the smallest compatible acknowledgment of a reported terminal failure, while a second success marker or pending-token protocol would change the adopted terminal boundary. Cost if wrong: unrecorded catastrophic storage failure can leave visible but unacknowledged bytes; test reported-failure/no-success behavior, retained-marker/direct-owned/merged rejection and marker-write failure propagation, and never promote uncertain work as completed.
```

</details>

## 93. Renew before complete selection trials

Add a private complete-trial-start boundary with controlled forecasts, immutable resource context and durable adoption before next work; preserve learner isolation and scientific settings.

**Cost if wrong:** An unsafe boundary or underestimated growth can mask shortage; test before-draw ordering, failed-current no-hook and exact trial completion.

<details>
<summary>Original ruling, ledger line 925</summary>

```text
- Ruling: require a private complete-trial-start resource boundary for rule-enabled selection before any next trial marker, allocation or numeric work, after the previous complete trial is durably published. Use controlled full-trial retained geometry/declared provision forecast and existing current-gate→immutable hook→direct-successor adoption→next-unit gate ordering. No callback occurs inside learner steps, an open suite/batch or partial trial; legacy/null-authority behavior and the callback field set stay exact. Reason: a tuning trial is a complete predictable work unit under the adopted including language; exposing only initial/final selection hooks would make renewal unreachable during the largest stage. Cost if wrong: a boundary inside incomplete work or an underestimated forecast could hide exhaustion; test two-trial prospective renewal, failed-current no-hook/no-draw, durable adoption before next trial and unchanged settings/denominators/math.
```

</details>

## 94. Count each completed owner once in reports

Allow the narrow trajectory report cost join to use immutable prefix operation identities and separate parent/child clocks rather than summing cumulative seals.

**Cost if wrong:** Bad dedup could hide or double-charge work; require genuine complete-owner sums, fork/duration checks and cold/owned/legacy regressions.

<details>
<summary>Original ruling, ledger line 926</summary>

```text
- Ruling: extend RF7B scope narrowly to trajectory_reporting.py cumulative scientific-cost joins and its affected tests. Consume the accepted full immutable owner-prefix/operation-identity duration proof so phase/inference/oracle cumulative seals from the same root are charged once, including exact parent/child separation, with no scalar max used as a substitute for lineage. Preserve old report/capped histories, cost-window semantics and all source/numeric identities. Reason: the mandatory new report-input/qualification closure otherwise feeds cumulative new3 receipts into an old per-stage sum and can double-charge real work; this is necessary integration, not an unrelated renderer redesign. Cost if wrong: incorrect dedup can hide work or double-charge it; assert exact identity/duration sums, fork/disagreement rejection, cold/owned equality and legacy cost regression using genuine new completed owners.
```

</details>

## 95. Validate exact ancestry once per call with full constituent obligations

Adopt private active-call protocol/anchor capabilities and streamed owner/check-prefix witnesses, plus complete typed stage obligations across direct reads, closure adoption, atomic rollback and fresh barriers.

**Cost if wrong:** An invalid capability or dropped negative/typed obligation could authorize wrong evidence; require exact identity/mode/owner and tamper/rollback tests, bounded streaming and complete genuine lifecycle before reviewed release.

<details>
<summary>Original ruling, ledger line 928</summary>

```text
- Ruling: adopt the focused RF7B builder's explicit single-validation-call frame, internally issued exact protocol/authority/closed-anchor capabilities, streamed adjacent owner/check-prefix witnesses and constituent-versus-completed-owner validation. Preserve every predicate and all ordinary/contextual/typed inventory/provision/bootstrap/stream/absence/location obligations; direct cold returns finish their ephemeral proof, while direct owned-stage reads register complete typed stage/prefix roots that survive atomic closure adoption and fresh final barriers. Bound anchor state to the exact closed graph (at most nine); stream arbitrary suite/check/event/provision/child histories and store no unbounded payload cache. Handles require active issuing-call identity/exact ref/config/mode/completed status; caller dictionaries, fake/stale/cross-call/in-progress handles, generic trusted/skip flags, globals/contextvars/LRU or disabled nonreusable markers grant nothing. Cold as-of proof and genuine current read-workspace safeguards stay distinct from live source/registry/durable-close/effective-resource admission. Allow narrow propagation through trajectory_planning.py binding/check/extension and trajectory_report_inputs.py view/result/merge/rollback seams, without numerical/planning/seed/wire-schema changes. Reason: full code inspection confirms same-call duplicate deletion alone leaves per-suite/pilot/inference and prior-END recursive graph expansion, and flat closure transfer misses suite-overrun absence; the explicit complete-protocol/constituent/prefix/full-owner separation removes the repeated semantics without weakening proof. Cost if wrong: a forged capability, wrong producing owner or lost rollback/barrier obligation could authorize invalid science; require call-count/identity/mode/cycle/retry tests, direct-owned and merged tamper/absence/atomicity tests, bounded streaming and the complete genuine protected-child-report lifecycle plus final required gates and independent task review before release.
```

</details>

## 96. Stop only the obsolete pre-trial conformance traversal

Conditionally interrupt the exact still-active RED19 child for the independently proven repeated-ancestry setup, preserving actual exit and frozen evidence before implementing the adopted proof layer.

**Cost if wrong:** Partial baseline could be misreported; require real corrected regressions/full lifecycle and final gates, with no elapsed threshold, pass inference or scientific stop.

<details>
<summary>Original ruling, ledger line 930</summary>

```text
- Ruling: if temporary RF7B RED19 is still inside its pre-trial repeated ancestry setup, administratively interrupt only that exact conformance child after confirming its command/process identity; retain actual signal exit, full raw output and stable before/after manifests, and make no completed-second-test claim. Do not signal a completed or replaced process. Hold source/tests/HEAD until confirmed child exit, then prioritize R95 proof layering with focused regressions before the combined R93/R94 GREEN. Reason: the independent builder has now proven the current protocol/constituent path repeatedly expands already validated ancestry before reaching the trial hook; the first RED19 cost regression already failed as expected and continuing this obsolete setup cannot validate the newly adopted architecture. This is a correctness-driven diagnostic interruption, never an elapsed threshold, watchdog or scientific stopping rule. Cost if wrong: partial baseline could be mistaken for a completed gate or hide a test defect; preserve exact interruption/source identity and require real corrected focused/lifecycle/final gate exits, with no pass or actual-science release inferred.
```

</details>

## 97. Retain genuine stopped owners without promoting incomplete science

Add one closed typed stopped-attempt record and narrow unchanged-container dispatch, with immutable partial-publication archives, exact prefix accounting and all-linked nullable outcomes; keep completed/live/legacy readers strict.

**Cost if wrong:** A stopped wrapper could hide corruption, drop unfavorable attempts or transitive guards, or double-charge work; require genuine interruption, partial terminal, cold/owned/barrier/rollback/omission/accounting negatives and scoped review before release.

<details>
<summary>Original ruling, ledger line 958</summary>

```text
- Ruling: add exactly trajectory_stopped_owned_attempt_v1 with the closed schema1 payload/archive/state/accounting contracts in rf7b-r97-adopted-contract.md, narrow typed-ref alternatives in unchanged qualification2/report-input2 attempts, and existing RF7B file seams including trajectory_reporting prefix accounting. Preserve full completed readers/live unknown-tail rejection, original source/typed/barrier obligations, all-linked nullable outcomes, old attempt/journal grammars and honest unknown/lower-bound cost. Canonical valid open/partial E/J/S/fenced-S states are retained; arbitrary malformed/torn bytes remain rejected diagnostic evidence and the existing all-writes-refused durability limit stays explicit. Reason: immutable code and independent implementer/builder checks prove old unfinished/operation/producer attempts cannot encode new owner adoption or orphan publication, so catching errors or relaxing live closure would hide evidence or grant false success. Cost if wrong: a stopped wrapper could conceal corruption, omit an unfavorable child, drop transitive obligations or double-charge clocks; require exact publication/protocol/prefix joins, bounded capture/replay and source-preserving cold/owned/merged/rollback/negative/accounting regressions, final corrected lifecycle gates and scoped fix review before release. No new stop condition, recovery permission, public numerical API, math/seed change or actual science authorization; canonical installation and implementation release follow GREEN32 actual exit under a brief no-compute hold.
```

</details>

## 98. Freeze phase-store membership for stopped evidence

Add the exact archived phase_manifest slot and narrow constituent/closure context so stopped reads preserve original membership while ordinary and prior-completed readers remain unchanged.

**Cost if wrong:** An alternate context could hide suites or omit guards; require archived membership/partition/source/adoption proof, original typed dependencies, fresh direct/merged barriers and post-change/tamper regressions before release.

<details>
<summary>Original ruling, ledger line 972</summary>

```text
- Ruling: extend the still-unproduced stopped-owned-attempt1 publication object from nine to exactly ten slots with phase_manifest, preserving the same origin_location/archive shape. It applies only to the current captured phase owner archived raw trajectory_stage_v1 and binds the canonical root manifest as an opaque stable capture; absent means all planned suites missing. Use archived provenance/key/hash membership plus full present-suite/evidence/admission/seal/row/direct-work/source/provision/adoption proof, with narrowly factored trajectories.py and stopped-context closure dispatch; ordinary/direct/prior-completed manifest validation remains unchanged. Reason: immutable _iter_finalized_suites and _load_completed_admission both reread/pin the mutable global manifest, so missing-suite appearance would invalidate the frozen stop capture; explicitly archive the membership predicate instead of dropping it or trusting raw labels. Cost if wrong: an alternate context could hide a suite or bypass ordinary proof; require exact stopped-record/current-owner role issuance, partition/membership/tamper negatives, preserved original ordinary/typed obligations, fresh direct/merged barriers and post-change snapshot invariance, with no caller skip flag, suffix authority, broad dependency suppression or successful incomplete-stage proof. No new module, legacy schema, math/seed/API or production stopping condition; source/tests/HEAD remain frozen through GREEN32 and the canonical contract changes precede correction release.
```

</details>

## 99. Replace a redundant baseline with the complete prepared regression

Supersede only the exact verified GREEN32 test with one administrative SIGINT, preserving its partial output and actual exit before the guarded docs checkpoint and original-production test-first corrections.

**Cost if wrong:** A late baseline defect could be missed or partial work misreported; require all original lifecycle coverage plus meaningful reviewed-gap RED, corrected full/affected gates and scoped review, with no elapsed stop or pass inference.

<details>
<summary>Original ruling, ledger line 985</summary>

```text
- Ruling: supersede only the still-active GREEN32-final-four baseline with the prepared complete original-production regression run, after exact test PID/command/start verification and one administrative SIGINT if still matching. Preserve actual interruption/exit/raw output and stable full source/test/HEAD evidence; hold all source and canonical writes through verified exit and the guarded documentation checkpoint. Reason: initial review established four Important release-blocking gaps, and independent AST evidence proves the amended driver retains every original lifecycle/helper statement while adding their meaningful reproductions, so the older baseline cannot close those gaps and duplicates the required run. Cost if wrong: a late baseline failure could be missed or partial progress misreported; retain all diagnostic evidence without a pass claim, require focused I2/I3 and combined literal I1/I4 RED on original production, then the corrected full four-module and affected gates plus scoped review. This is test supersession based on reviewed correctness and preserved coverage, never an elapsed threshold, watchdog, scientific stopping condition, source acceptance or project completion.
```

</details>
