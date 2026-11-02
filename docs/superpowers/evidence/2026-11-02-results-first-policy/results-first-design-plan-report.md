# Results-first design and plan handoff

Prepared 2026-11-02 for the existing Task8 controller. No source/test/science/report/registry changes, staging, commits, allocations, discovery or RNG were performed. Only the two requested documents and this ignored handoff were written; `git diff --check` passed. Current tracked changes from other seats were not modified.

Deliverables:

- `docs/superpowers/specs/2026-11-02-results-first-execution-design.md`
- `docs/superpowers/plans/2026-11-02-results-first-execution.md`

The design adopts explicit trajectory_config_v2/protocol_v3 and original-fieldschema2, strict pure results-first policy, new operational/finalization/report/sample contracts with exact old readers, fresh-run historical linkage without pooling, finite-domain selection completion, bounded chunked precision-driven bootstrap, immutable SD-only pilot extension receipts and fixedN planning. Plan has eight sequential focused deliverables: foundation; field/resources; trajectory ownership/finalization; report operations; bootstrap; selection/pilot/protocol; integrated fresh admission/source freeze; actual operator. Every source task includes named behavioral regressions, RED/GREEN command, commit and scoped review. The parent Task8 retains final review ownership, base3323774 and actual science/publication completion.

Self-review:

1. Coverage: operational elapsed seams across field/trajectory/report/oracle/calibration/publication mapped; numericalH128/population/endpoints unchanged; actual historical-first then fresh complete scientific graph included.
2. Steps: named interfaces and tests replace vague implementation directions; source tasks do not run actual data. Versioned producer/reader/oracle integration belongs to the same owning task.
3. Types/interfaces: resource reprovisioning explicitly takes immutable `previous=None`; bootstrap journal belongs to its root-owning sample object; pilot extension preserves base config hash; authorization binds initial config separately from later exact stage configs to avoid impossible all-stage hash equality.
4. Review Focus: five failure classes map to concrete tasks and test names, including >20bootstrap batches, thirdpilotprefix/N33, latefinalization, kind/source promotion and real resource/unknown-tail/replica failures.
5. Proportion: design163lines and plan146lines at first check, mostly requirements/interface paragraphs and bite-sized checklists, no implementation transcript. No broader refactor or universal resume framework introduced.

Resource refinement adopted: future memory min(.5physical,.7trustworthyavailable), no fixed4GiBcap; prospective append-only storage provision based on actual free capacity and full planned work, retaining historical4/8facts. Concrete proposed safe storage growth is .7of measured free bytes (30%freeheadroom), per filesystem, with current capacity/RSS checks and explicit reprovisioning allowed without changingN/endpoints/source/deleting evidence. The fresh builder/controller should confirm this one implementation choice before source release; no user clarification/approval is needed. Bootstrap64MiB is an initial working buffer and can be provisioned within actual safe memory when fixedNrequires more.

Suite-range clarification: existing source only defines starts6000000/7000000/8000000/9000000 and calibration10000000. Design prospectively defines adjacent half-open nonoverlap reservations, distinguishing their capacity from uint32seedwordcapacity; pilot base config retains initial14only and extension receipts authorize deterministic doubled prefixes. No million-element prospective list or new smallNcap.

Remaining controller actions: self-review, fresh builder check, settle concrete headroom policy and schema-contract findings, adopt/commit docs/amendment, then dispatch source tasks. No unresolved user questions. The prior ignored audit still describes historical4/8envelopes; this new design's measured-capacity section supersedes that recommendation prospectively.
