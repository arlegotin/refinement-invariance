# RF5 open finding — fix round1

**I1 — Bind Student-t confidence and the actual saved denominator to scientific configuration.**

Locations: `src/rilo/trajectory_oracle.py:314–316`, `src/rilo/trajectory_evidence.py:760`.

The new audit recomputes a Student-t interval using `entry['student_t']['confidence']`, which is itself untrusted evidence, rather than the configured confidence. It also converts `values[name]` without checking its length against `inference['planned_n']`. The enclosing reader only compares the declared `planned_n` with config fixed N; bootstrap `n` is checked against that declaration separately. Consequently, the Student-t denominator can differ from both while all reader checks pass.

A focused temporary fixture exercised the actual `validate_inference_samples` path with a valid results-first fixed-N2 configuration, three endpoint vectors `[-.031, -.029]`, and genuine retained bootstrap chunks. The original payload passed. Two separate mutations also passed:

1. Recompute every saved Student-t interval at confidence `0.5`; configuration and bootstrap confidence remain `0.95`.
2. Replace every saved values vector with `[-.031, -.030, -.029]` and recompute its 95% Student-t interval; configuration fixed N, inference planned N, and bootstrap n remain `2`, but Student-t n becomes `3`.

No hashes, chunks, RNG identity, claim flags, or configuration were changed in either case. Captured output:

```text
confidence ACCEPTED configured_n= 2 t_n= 2 t_confidence= 0.5
denominator ACCEPTED configured_n= 2 t_n= 3 t_confidence= 0.95
```

This violates preserved confidence and full fixed-N inference, and permits a self-consistent rehashed receipt to present intervals computed under different scientific settings. Fix the typed receipt validation to require exact endpoint/value keys, vector lengths equal to configured fixed N, and Student-t confidence/n equal to configuration before recomputation. The standalone schema2 audit should independently enforce its 0.95 confidence contract and planned-N denominator. Add regression cases for both mutations through the new reader. Validate missing-endpoint vectors consistently as part of that binding.
