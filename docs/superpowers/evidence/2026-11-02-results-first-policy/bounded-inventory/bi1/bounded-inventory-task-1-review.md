### Spec Compliance

- ❌ Issues found: the two-file BI1 implementation supplies the declared interfaces and most contracts, but owned staging writes can modify a foreign file before rejecting a pathname replacement, and immutable publication does not reserve destination-directory growth before linking. These violate the specified symlink/ownership protection and pre-growth physical guard requirements (`src/rilo/resource_inventory.py:552`, `:574`, `:602`, `:613`).
- Scope reviewed: BASE `259256370bae153030f5a3416c9b3512c6ab1e92` through HEAD `f31e3348d6d321bc57be334650aab0388419628a`, using the complete supplied diff in consecutive bounded chunks. Only the two new files are in that package. No source/test/index/branch edits or broad codebase review occurred.
- ⚠️ Cannot verify from this component: BI2 final-receipt durability/hold ordering, homogeneous v2 admission and current physical observations; BI3 typed closure and integrated RSS; RF7 actual release. These are explicitly later-task obligations, not missing BI1 implementation. The supplied controller preservation proof supports unchanged source/history but explicitly leaves full historical inventory revalidation for the integrated gate.

### Strengths

- `src/rilo/resource_inventory.py:70`, `:267`, `:447`, `:514`: lossless UTF-32-BE path keys, unsigned decimal identities, indexed disk traversal and cursor iteration avoid file-count-sized Python metadata collections. `tests/test_resource_inventory.py:94`, `:270`, `:409` exercise alias order, query plans and fresh-child RSS across widely separated fixture sizes.
- `src/rilo/resource_inventory.py:329`, `:365`: capacity calculations keep retained forecast separate from transient allocation, gate each device independently, and constrain SQLite page growth. The targeted forecast and spill tests cover these equations (`tests/test_resource_inventory.py:176`, `:227`).
- `src/rilo/resource_inventory.py:631`, `:665`, `:683`: strict streaming validation returns historical arithmetic while live retention checks current regular paths independently, consistent with Ruling66. Tests include mutable contents and atomic inode replacement (`tests/test_resource_inventory.py:56`).
- `src/rilo/resource_inventory.py:395`, `:407`, `:575`: explicit hold release, conservative orphan handling and no-clobber publication preserve already published immutable artifacts. The implementation does not create provision/adoption receipts (`tests/test_resource_inventory.py:254`, `:382`).
- Supplied controller evidence confirms final 15/15 tests passed (55.984 unittest seconds, 56.062 wrapper seconds), the 13-test legacy run used identical production source, all recorded GREEN source manifests were stable, and all 89 committed source blobs match the final manifest. The declared surrogate-filesystem and RSS diagnostics are transparent fixture evidence, not unexplained warnings or machine-capability claims.

### Issues

#### Critical (Must Fix)

- None.

#### Important (Should Fix)

1. **Staging reopens an owned pathname with truncation before verifying the opened inode.** `src/rilo/resource_inventory.py:552` and `:613` use `Path.open('wb')` after `_create_owned` has closed the exclusive creation descriptor. If the temporary pathname is replaced with a symlink in that interval, opening it follows the symlink and truncates its target before subsequent ownership checks reject the invocation. The same pattern affects alias-stream and descriptor staging. A focused fixture replaced `aliases.jsonl` with a symlink to an external four-byte sentinel immediately before `Path.open`; staging raised `unexpected inventory workspace directory mutation`, but the sentinel had already become zero bytes. Failure invalidation therefore happens too late to preserve unrelated data. Keep and write through the exclusive creation descriptor, or reopen without truncation using `O_NOFOLLOW`, validate the fd against the owned inode, and only then truncate/write. Add regression fixtures for both staging paths and assert the foreign target is byte-for-byte unchanged as well as the invocation invalidated.

2. **Publication performs a directory-entry growth operation with no growth reservation.** `src/rilo/resource_inventory.py:574` calls `os.link` after a zero-growth boundary check at `:602`; `_publish_file` has no pre-link reservation. Hardlinking avoids duplicate payload blocks but can still allocate destination-directory blocks. With `envelope_bytes` set exactly to current retained plus transient allocation, a focused fixture observed `os.link` being reached with `workspace._capacity[workspace.device] == 0`. The later check at `:586` can detect consumption only after immutable publication has already spent the protected headroom. Reserve a conservative destination-directory allocation unit before every publication link, account any actual metadata growth without duplicating the staged inode cost, and reject before the link if that reservation cannot fit. Add a boundary regression with zero/insufficient capacity that asserts `os.link` is never reached, plus a successful case that preserves the single-inode payload transfer.

#### Minor (Nice to Have)

- None.

### Focused Checks and Evidence Limits

- Read the task brief, canonical design including current historical/current separation, retained builder hold correction, full implementation report, supplied diff and both controller proof JSON files. No external helper or unrelated source was inspected.
- Ran one small inline Python fixture command with the locked `.venv/bin/python`, `PYTHONDONTWRITEBYTECODE=1` and all five prescribed native-thread environment variables set to 1. It used temporary directories only and `unittest.mock.patch`; it did not rerun any passed test suite or write source/tests. Exit 0. Results: `staging_rejected: unexpected inventory workspace directory mutation`; `foreign_file_preserved: False`; `foreign_file_bytes: 0`; `publication_link_called_with_capacity: 0`; `publication_stopped: inventory filesystem operation failed: focused stop before link`.
- The publication fixture intentionally stopped at the link boundary. It proves the missing pre-growth reservation, not an actual filesystem reserve exhaustion or actual directory-block allocation on this filesystem. The supplied design requires a guard before that possible growth.
- Required follow-up checks are the two focused regression groups above, then appropriate affected module verification on frozen corrected source. No additional suite was run here. RSS evidence remains the supplied 1,000/20,000-file fixture result, and raw surrogate filename creation remains platform-limited as reported.

### Assessment

**Task quality:** Needs fixes.

**Reasoning:** The bounded traversal, wire validation and historical/current separation are well covered, but the owned-write race can damage an unrelated file and publication can initiate unreserved metadata growth. Both are localized BI1 correctness gaps that should be repaired before relying on this primitive in BI2.
