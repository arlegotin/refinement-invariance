# RF5 resource and streamed-closure rulings 62/63

## Retained sort scratch

RF5 may retain verified external-sort scratch rather than delete paths captured by an immutable resource provision. The spec permits retention. No deletion/provision exemption is added. Account and forecast the extra retained bytes and filesystem headroom. Reuse sorted runs or incremental bounded merges; do not create a fresh duplicate whole-pool scratch history for every batch. This choice spends disk to preserve the exact retention contract, without a batch/history/time ceiling.

## Typed streaming sample closure

A sealed, strictly typed bootstrap sample manifest may represent its complete transitive sample/journal dependency graph without expanding every batch/chunk into generic EvidenceClosure/_ReportReadScope maps. Keep small immutable root refs and scientific protected roots in the ordinary closure. The typed root must bind the immutable journal/index and every ordered chunk through hashes, identity, repetition ranges and counts. This is hierarchical typed evidence, not an exemption from dependency validation. Old flat evidence contracts remain exact.

Do not load a growing journal or child array via owner.bytes/json or cache every child in generic dictionaries. Cold closure finalization and each owned publication/audit barrier must stream-revalidate every immutable backing file with bounded buffers/state. Mark these reads nonreusable where the owner does not own those child proofs. Nonreusability by itself is insufficient: typed stream obligations must survive nested/merged closure views and must run at the final barriers even if the numerical value was computed earlier.

Retain symlink, canonical-root, source/identity and unknown-tail checks. Before output writes, stream child file metadata against the bounded candidate output-target inode set, so a hardlink to an omitted flat chunk/journal cannot be overwritten before a later barrier notices. Protected root checks remain. Add meaningful cold/owned mutation-between-validation-and-publication, nested-view propagation and prewrite hardlink/symlink regressions.

Implement this as a narrow bootstrap-specific typed adapter/hook in the named reader/closure modules; no generic trusted-manifest flag, global hash/path waiver, speculative proof cache or universal framework. Production and independent saved-sample audit remain bounded in sample count/batch count, including metadata, not merely chunk arrays. Document exact closed root schemas, streaming validation and proof/barrier responsibilities for RF6/RF7 consumers.
