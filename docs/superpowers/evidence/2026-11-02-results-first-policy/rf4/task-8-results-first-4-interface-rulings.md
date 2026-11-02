# RF4 interface rulings 59 and 60

These resolve the implementer's concrete oracle/recovery questions within the approved results-first scope. They supplement the released RF4 brief and adopted spec. No actual project operation is authorized before RF7 source freeze.

## Oracle operation and frozen-input binding

Persist `trajectory_oracle_operation_v2` independently of the numerical oracle receipt. Bind the exact finalized numerical receipt, config/source identity, execution policy, observed elapsed and explicit publication boundary. Distinguish fresh execution from cached readback; a cache-only return cannot claim that a complete independent audit was rerun. Preserve cached numerical/scientific bytes and their passed/resource/qualification outcomes. Keep the existing numerical `trajectory_oracle_v1` required schema and meaning exact; if a required numerical payload binding changes, use an explicit new version with its reader/closure instead of an optional reinterpretation.

Do not put this record into eta controls, interrupted attempts or qualification_snapshot_v1. Add `trajectory_report_input_v2` with exact integer schema_version2 and a dedicated required top-level `operation_references` list, alongside the unchanged v1 top-level fields. Add keyword `operation_references=None` to the input builder. Historical inputs without this field and with only old protocols remain v1. Explicit operation_references, including an empty list, or a declared v3 protocol selects v2. Unknown/mixed kinds reject explicitly. V1 remains closed and rejects the new field.

Initially operation_references admits only exact typed oracle-operation-v2 references. Validate each against an explicitly declared oracle receipt and its matching config/protocol/source; hidden, duplicate, mismatched or unknown operations reject. V2 cold and owned closure retain every declared operation and its immutable dependencies; historical reads use the frozen refs, never a later oracle-operation pointer or live directory scan. Report/audit operation receipts belong to their report manifest, not this scientific-input list.

RF6/RF7 must bind the new oracle operation refs in the versioned protected/all-linked-replica qualification path before actual release. Do not mutate qualification_snapshot_v1 or pretend this later graph is implemented in RF4. Keep the unfinished new qualification/production routes closed. Shared pure operation-policy normalization in execution_policy.py is authorized; preserve its existing strict policy values and old config/reader semantics.

## Legacy recovery

Keep trajectory_recovery.py and TRAJ007 _amendment's v1 report-manifest, v1 audit-operation and fixed600s proof contract unchanged. The controller inspected that exact parser. Its legacy recovery fixture must request explicit legacy operation compatibility when constructing its prior report/audit. This is a fixture migration after changed defaults, like RF1's explicit legacy constructors; no test-only flag or weakened assertion.

New-policy historical publication and future results-first authorization use the new operation records and later RF7 parser. They do not enter or broaden the old capped recovery amendment. No new actual capped recovery is authorized. The narrow test_trajectory_execution_recovery.py fixture call migration is authorized in RF4; no recovery source edit is needed.

## Ruling61 — independent operation implementation identity

The oracle operation retains source_tree_hash bound to its exact scientific config/oracle/protocol. It also records a separate current implementation source manifest and its digest, inline or through an immutable hash-bound reference. Collect this static identity without discovery or RNG, before the final elapsed observation so its substantial publication is measured. Cold readers validate the recorded manifest/digest and preserve the difference from historical science; they do not require historical operation code to equal current live files. Actual fresh production later binds the reviewed implementation at RF7. Do not attribute a new checker solely to an old scientific source hash. No numerical payload/qualification change or runtime cap is introduced.

Finish any running gate unchanged. Preserve its result as pre-identity evidence; add targeted RED/GREEN and affected oracle/input/closure checks for this final metadata delta rather than repeating unrelated broad suites.
