# Bounded paired-training execution

The actual study was allocated on 2 November 2026 as run 1, replication 0. The original instantaneous study and its no-candidate outcome remain unchanged. This follow-up tests finite-budget population prediction risk under the prospectively fixed paired trajectory design.

The native capability refresh passed. All 85 historical preservation entries and the separately pinned old execution summary matched before allocation. The registry append retained the old run record. Source and test files are frozen throughout scientific producers; the science source hash is `79ea96a706b242126d3a75ef4a49b0a061bfe6efed50795b02a0b4cd5f2edc0e`.

Every native scientific command uses the installed locked `.venv` and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMEXPR_NUM_THREADS=1`. One compute worker is used. Full production population, H=128, numeric policies and resource limits remain as specified in [the design](superpowers/specs/2026-11-01-paired-training-design.md).

The safe calibration producer completed all 38 profiles (two dimensions, import baselines and all 18 methods). Its finalized elapsed cost was 17.224643167 s and measured peak RSS was 98,631,680 bytes; its resource gate passed. The explicit eta-control producer retained all 286 controls at a finalized cost of 1.980971543 s and passed its resource gate. These controls describe finite-step effects with a fixed gradient, and are not statistical learning observations.

The fair training-loss development search finalized all 18 profiles and 188 settings at a finalized cost of 2,185.380681749 s. Its overall resource gate passed with exact accounting. It used two suites starting at 6000000, both twins equally, and the unchanged 180-second/profile limit. GD tuning resolved, while primary right_raw tuning exhausted that allowance during its last refinement setting. The pilot and protected inference gates are therefore closed: this is tuning-inconclusive evidence, not a negative learning-performance result. No pilot or protected observations were drawn. The best-found chosen development attempt was subsequently stopped by the controller before its forecast cost exceeded the fixed allowance. Four terminal rows were retained, with no complete suite. Fresh frontier execution has not started.

Retained local evidence and exact producer logs are under `runs/trajectories/execution-metadata/`, `runs/trajectories/calibration/`, `runs/trajectories/eta-controls/`, and `runs/trajectories/development-search/`. Raw stores follow the repository's generated-artifact ignore policy. Configurations and stage authorizations are committed separately from those generated stores.

## Bounded execution stop

The chosen development process was stopped with SIGINT at 2026-11-02T03:04:42Z and exited 130. Repeated full validation of all 188 selection settings took about 49.3 seconds per row; a 576-row suite would therefore require roughly 28,400 seconds, exceeding the entire 14,400-second study allowance. The current resource gate checks after a whole suite. The stopped stack was inside selection-trial JSON validation. This is an execution defect and does not establish a learning-performance result.

All stage/suite journals, partial rows and logs are preserved. The unmatched suite-start journal means the cumulative scientific cost is a lower bound with unknown unfinished work. The three completed prior stages account for 2,204.586296459 seconds; that is not the complete study total. No retry, reset, source edit, protected draw or report publication followed the stop.

The existing report attempt schema does not admit these unfinished stage/suite markers, so a report must wait for a reviewed amendment that accurately preserves their unknown-cost status. The controller is routing that amendment before further computation. All original evidence and all 72 source-manifest files still match their pre-execution hashes.

## Audited historical closure and one descriptive recovery

The original interruption now has a frozen [historical report](../reports/trajectories/run-1-interrupted/findings.md). Its audit passed with17,370 references in303.686 seconds; independent regeneration reproduced the scalar table, findings, summary and four plots byte-for-byte. All four plots were inspected. Four partial terminal rows remain outside every suite denominator, and the known2,204.586296459 seconds remain a lower bound with unknown unfinished work.

Exactly one fresh descriptive recovery has been allocated as run2/replication0. Its prospective TRAJ-007 binds repaired source `82a1709279d4ff2c4006972ee3e644ee2963c79b35bf6541688a4c069954a055`, the audited original history, a7200-second additional scientific allowance and a shared8GiB retained-artifact limit. The full original population, H128,180-second/profile tuning and18-method baseline set remain fixed. No pilot, protected inference or replication is authorized, regardless of the fresh search result.

The [known reader limitation](superpowers/paired-training-known-limitations.md) remains an Important parked review finding. This execution uses canonical absolute external references and schema-owned artifact roots, with complete closure checks before each producer; it does not claim general reader correctness. Corrected calibration and all286 eta controls have now completed with exact owner accounting and passed resource gates:26.927503293 and9.972974125 seconds respectively. Their mandatory pre-draw closures passed with17,382 and17,388 references. The one fresh training-loss selection is underway; it cannot reopen protected inference.
