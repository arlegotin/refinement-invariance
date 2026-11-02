### Finding Verdicts

- **I1 — staging could truncate a foreign target before ownership validation: ADDRESSED.** Both alias-stream and descriptor staging now use the verified descriptor opened without `O_TRUNC` or symlink following (`src/rilo/resource_inventory.py:285-307`, `:576`, `:652`). The regression replaces each staging pathname with either a symlink or hardlink and verifies the foreign `b'keep'` bytes survive while the invocation is invalidated (`tests/test_resource_inventory.py:409-443`).
- **I2 — publication linked without reserving destination-directory growth: ADDRESSED.** Each `_publish_file` call reserves a destination-directory allocation unit through `workspace.check` before `os.link`, then charges observed directory growth and the staged inode once (`src/rilo/resource_inventory.py:597-619`). The zero and insufficient-capacity fixtures reject before either link; the successful fixture checks shared inode identity and retained accounting (`tests/test_resource_inventory.py:445-503`).

### New Breakage in the Fix Diff

- None (Critical 0, Important 0, Minor 0).

### Out-of-Scope Observations

- None. BI2 receipt/adoption, BI3 typed closure, and RF7 release remain later gates under the task brief.

### Checks

- Reviewed the complete packaged fix diff once in three bounded chunks, the original findings, implementer FIXROUND1 appendix, canonical design, builder correction, and controller proof records. No source, test, index, branch, science, report, audit, discovery, registry, or ID change was made.
- Confirmed raw focused GREEN logs: I1 1/1 and I2 2/2 passed; covering module 18/18 passed in 54.695 unittest seconds. Controller records show frozen-source stability and all 89 source hashes at the fix digest `0b22f1c2527fb3dc0a5c7523aecd8adb3b6c7932174c0ab54bbe1ab35874df53`. No suite was rerun because the existing runs answer both findings and no concrete new risk required a test.

### Verdict

**Fix round: All findings addressed, no new Critical/Important breakage.** Open findings: 0.
