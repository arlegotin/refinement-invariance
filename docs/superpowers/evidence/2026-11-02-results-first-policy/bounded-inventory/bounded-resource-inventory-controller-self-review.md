# Bounded inventory controller self-review and preflight

The controller read both complete drafts and checked spec coverage, signatures, review focus, scope and task size. It required an exact ASCII-escaped canonical JSONL codec for filesystem surrogates, pinned the existing ReportReadScopeTests class, and replaced speculative staged-free normalization with the real free observation before workspace creation. The terminal commit boundary charges exact staged bytes, includes substantial cleanup/content checks before the final gate, and retains any post-commit cleanup orphan without revoking a durable committed receipt. The fresh builder check is complete: feasible after the preparation-hold correction. Receipt durability precedes exact owned hold unlink; every live chain/adoption route checks the hold before inventory I/O, cold historical reads ignore it, and no required fsync follows release. The hold is charged and only the current verified marker is temporarily excluded.

| Tasks | Shared file/interface or internal contract | Finding and disposition |
| --- | --- | --- |
| BI1 | Primitive tests vs workspace/scan/stage/read/publish signatures | Exact dictionaries and method names match the spec; pure component is testable without changing live routes. |
| BI2 | v2 producer/readers vs legacy/live tests | Early outer v2 rejection precedes v1 inventory I/O; historical and explicit v1 conformance stay separate. No test-only producer switch. |
| BI3 | typed closure vs cold/owned barrier/RSS tests | Same descriptor roots and exact backing stream obligations; opaque observed aliases never become scientific dependencies. |
| BI1→BI2 | workspace, scan/stage/publication/read helpers | Same names and summary fields; BI2 owns final provision commit and equations, BI1 never creates provision authority. |
| BI1→BI3 | streaming reader/workspace guards | BI3 reuses exact bounded codec rather than generic full-file decode. Cold operation capacity is distinct from historical provision arithmetic. |
| BI2→BI3 | resource_provision.py private report_read hook | BI2 introduces inert optional hook; BI3 owns complete stream obligations before actual release. No proof reuse claim is made early. |
| All | main/single source writer/legacy/math/RSS/physical guards | Agree with existing results-first spec. Three serial source reviews in the same parent pipeline; actual execution remains closed through RF7. |

No test asserting nothing, implementation-mirroring-only test, verbatim duplicated algorithm or arbitrary experiment time/count stop is mandated. RSS fixture counts/tolerances exercise scaling; they are not project resource/count limits. Public memory/free safeguards remain measured physical constraints.

Builder correction disposition: incorporated into both canonical documents, including the optional publication_hold constructor and release_publication_hold method, exact v2 output-to-descriptor binding, post-link fsync/hold-unlink failure tests and conservative orphan handling. No material question remains.
