# Cold discovery depth, wave 1: implementer report

Brief: `docs/briefs/2026-12-15-cold-depth.md`, wave 1 only. File touched: `grok_bridge.py`. No other file changed.

## Changes

1. `grok_bridge.py:43` module constant `COLD_WATCH_GROUP_MAX = 10`, beside the other cold-bundle limits.
2. `grok_bridge.py:893-903` in `build_cold_bundle`: after the existing id/handle/lane/exclusion validation, the handles are split into `ceil(N/10)` balanced, contiguous slices in roster order, computed with integer `divmod` so the first `remainder` slices get one extra handle. There are no empty slices (`N >= 1` is already guaranteed by the existing validation, both the text and list paths raise on empty input). Each slice's bare `from:` terms go through the existing `pack_queries(..., COLD_SUFFIX, wrap=False)`, so the 512-character check, the one-suffix-per-query rule and the refuse-an-unsplittable-term behaviour are unchanged. Emitted `watch:` specs are numbered consecutively from 1 across all slices.
3. `grok_bridge.py:1604-1630` new selfcheck block `2b` in `_cold_bundle_selfcheck`: synthetic 15-character (maximum-length) handles for N = 1, 10, 11, 103; expects watch group sizes `[1]`, `[10]`, `[6,5]`, `[10]*4+[9]*7`; checks consecutive `watch:` keys, per-query `from:` counts, `watchlist.md` source and `max_results` 100, every query <= 512 with exactly one suffix, and that the flattened terms equal the input roster exactly once in order. For N = 103 it also asserts 11 watch specs, 16 total specs against the 3-lane fixture, and that every non-watch spec is byte-identical to a single-handle build.
4. `grok_bridge.py:1632-1639` new selfcheck block `2c`: an explicit `max_thread_candidates: 110` passes through while `max_api_reads` stays the default 50, the default thread ceiling stays 75, and no `target` is transmitted anywhere.
5. Unchanged by design: breakout list spec, all active lanes and their packing, manual query, exclusions, followup block, every flag and wire key, default 50 API reads, `max_results` 100, one ID-only send, `cosctl.py` CLI defaults (shared `--max-thread-candidates` default stays 75; the hunt passes 110), no SQL or config edits, no receiver work.

## Deviations

None from wave 1. Two implementation notes, no behaviour change: the selfcheck additions are numbered `2b`/`2c` so the existing checks 1 to 6 keep their numbers and text, and the slice split is inline in `build_cold_bundle` rather than a new helper function, because the brief asked for the change in that function only.

## Verification

- `python3 -m py_compile grok_bridge.py` exits 0 (compile only).
- Not run, per the brief and AGENTS.md: `--selfcheck`, the dry-run plan, any test, any live or network call, `cosctl.py`, and any X read. Syntax and dry-run acceptance are the orchestrator's checks.
- Read-only reading of the brief, `~/Repos/agent-rules/README.md` and `agent-loop.md`, `AGENTS.md`, `rules/INDEX.md`, `rules/RULES.md` §§18-19, `rules/strategy/grok-bridge.md`. No writes outside the two named files, no git, no agents.
