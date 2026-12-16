# Cold discovery depth, Dec 15

Plan row | One VPS sender change | One ID-only bundle, 50 reads, target 30 verified candidates | Pending review

Read ~/Repos/agent-rules/README.md and agent-loop.md, AGENTS.md, rules/INDEX.md, rules/RULES.md §§18–19, rules/strategy/grok-bridge.md and rules/cold-reply-search.md first. This task covers request packing only. No copy, X, dashboard, network, secrets, deployments, agents, git, tests or selfcheck execution. Use edit tools. Write only grok_bridge.py and the required docs/briefs/2026-12-15-cold-depth-pi-report.md (changes and deviations).

## Wave 1, sole implementation task

The last run returned 25 rows per search despite requesting 100. Watchlist queries found 13 of 17 verified cards, including overlaps. Give each author more room in the existing bundle.

- In build_cold_bundle(rid, watchlist, lanes, exclude_ids, options, followup=None), add a module constant COLD_WATCH_GROUP_MAX = 10. After existing validation split handles into ceil(N/10) balanced, contiguous groups in existing order. Use integer divmod with the first remainder groups getting one extra. No empty groups. Feed each group's bare from: terms through existing pack_queries with COLD_SUFFIX and wrap=False. Number all emitted watch specs consecutively starting at 1 across splits. Preserve the existing 512-character validation and one suffix per query. No ranking by historical results, extra file reads, hardcoded authors or query operators.
- Keep breakout, all active lanes, manual, existing exclusions and followup, all flags, wire keys, default 50 API reads, max_results 100 and one ID-only send unchanged. No SQL or config change. The orchestrator can pass the existing --max-thread-candidates 110 for this hunt without changing the shared CLI default of 75. This is a ceiling inside 50 reads. Receiver time bounds, page sizes and adaptive allocation belong to the separate receiver instructions.
- Extend _cold_bundle_selfcheck by inspection. Use synthetic valid handles for N=1,10,11,103, including maximum-length handles. Expect respective watch group sizes [1], [10], [6,5], [10]*4+[9]*7. Verify flattened terms exactly match input order once, watch keys consecutive, each query <=512 with one suffix, unchanged non-watch specs, explicit 110 and default 50 read ceiling, no transmitted target. Preserve existing boundary checks.

## Acceptance and risks

Orchestrator checks syntax and dry-run plan, two independent static reviews on the same diff. Current roster near 103 should produce 11 watch specs and 27 discovery specs overall, leaving up to 23 reads for evidence and replies. Shortfalls remain possible. No lower gates, retry or second wake. No open decision for Ali.

Changelog draft for orchestrator. What changed: balanced watchlist searches. How: cap each group at ten handles under existing query and API limits. Follow-up: measure actual eligible posts, thread coverage and reads on the authorized hunt.
