# RF6 correction round2 — only new I3 open

FIX_BASE is frozen candidate3 source92 e7b70c7a2d2066a65e798d4308323d5b4d2dff7014883594e3d096772f5ddb32, full staged task patch83e06965f5081cc414cad5ec037341145aa45077f4025a49185955fd3db225cc. No source commit yet; actualHEAD22142a5 stays fixed through base03. Fresh scoped review confirms original I1/I2 and M1 ADDRESSED. M2 inherited diagnostics remains deferred finaltriage. Read FULL fix1 review before correcting this exact new breakage.

## Verbatim new finding


- **Important — repeated rooted relative typed references now fail.** `src/rilo/trajectory_report_inputs.py:310-318`: `walk(value, root)` resolves the reference for its seen-path check and `_retain`, but passes the original `value` to `read_receipt`. For a valid relative nonfinalized planning reference such as `trajectory_pilot_check_v2`, the first walk uses `candidate.file(value, root)` and can succeed; the second walk reaches the new branch and `read_receipt(value)` calls `verify_file`, which requires an absolute path (`src/rilo/trajectory_evidence.py:23-27`). This breaks idempotent report closure for the supported rooted-relative reference form. Pass the resolved typed reference to semantic validation, retaining the caller's read context.


## Controller verification and Ruling84

Root checked walk310–318, _absolute_reference34 and verify_file absolute-path requirement. The repeated typed branch resolves for seen lookup/_retain but uses original relative value for semantic validation; valid nonfinalized receipt repeat therefore fails. Normalize the semantic typed ref consistently while preserving declared kind/hash, caller root/read context, existing conflicting-hash rejection and finalization obligations. No generic trust flag, mathematical code, source guard, membership/pilot/search/qualification policy change or broader H1 namespace redesign.

Base03 continues FROZEN through actual exit; do not start affected02 before this fix or edit midgate. Preserve candidate3 report/map/patch and its all-file bytes for exact round2 delta. Write focused regression before implementation, demonstrate rooted-relative first/repeat in cold and owned closure and matching absolute form, with wrong kind/hash/root and child/rollback/finalization checks as applicable to real retained planning evidence. Then run full affected owner/report/task modules on final frozen source. No fabricated completed owner or source/receipt validator patch. Do not rerun unchanged finite-search/scientific base solely for a source-hash change from this narrow normalization; keep base03 and final regression identities distinct and honest. Any broader behavior change requires root coverage reassessment.

Append FULL fix2 report, raw commands/results/all-source stability/current full map+digest. Stage corrected source after focused/affected evidence; under R82 frozen static scoped review can overlap affected validation once the full focused report/new candidate identity is READY. No source commit/HEAD mutation during tests, root3docs unstaged. Root later requires actual affected exit and committed/current patch identity before acceptance. Fresh scoped round2 review covers only I3 plus new breakage in its exact delta; I1/I2 remain closed unless the delta changes their fix.
