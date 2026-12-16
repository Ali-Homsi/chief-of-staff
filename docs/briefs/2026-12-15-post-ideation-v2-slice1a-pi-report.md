# Slice 1a Pi report: grok_bridge raw acquisition

Date: 2026-12-15
Scope: `~/cos-agent/grok_bridge.py` only (Slice 1a). No edits to `cosctl.py` or any other file except this report.

## Delivered

- Added `idea_roster(watchlist: str) -> list[str]`.
  - Uses `parse_watchlist`, excludes `Ali_Homsi` and `COLD_OFF_NICHE_HANDLES` case-insensitively.
  - Requires at least 20 eligible watchlist accounts.
  - Prepends the nine primary builders in brief order.
  - Stable casefold dedupe keeps first spelling.
- Added `build_idea_bundle(rid: str, watchlist: str, *, days: int = 7, max_results: int = 50, now: datetime | None = None) -> dict`.
  - Freezes UTC now once.
  - Rejects bad rid, bool/non-int/out-of-range days (1..7) and max_results (10..100).
  - Returns exact wire shape `{"id", "kind": "x_fetch", "fetch": {"fetches": [...]}}`.
  - Every fetch entry has only `key`, `query`, `since`, `max_results`.
  - Format groups in brief order with keys `idea_format_NN`.
  - Roster from: terms with keys `idea_roster_NN`, chunked at most ten handles per group via `pack_queries(..., wrap=False)`.
  - Popping expression `("Grok Bot" OR "Claude Code" OR Codex OR "X growth") (launch OR audit OR update OR broken OR workflow)` with implicit AND and key `idea_pop_01`.
  - All queries use full `COLD_SUFFIX`, separate `since` fields, and stay within 512 characters. Roster since min(days, 2), popping since min(days, 1), format since days.
  - Rejects duplicate keys and unsplittable terms.
- Added `idea_bundle_cmd(rest: list[str], *, watch_path=None, sender=None, waiter=None, now=None) -> int`.
  - Strict flags: `--days`, `--max-results`, `--dry-run`, `--wait`, `--timeout`.
  - Rejects repeated flags, unknown/abbreviated flags, stray args, bad values, `--dry-run` plus `--wait`, and `--timeout` without `--wait` (exit 2).
  - Dry run prints only the generated JSON object and does no log, stage, credential read, send, or wait.
  - Reads local watchlist, validates roster before send; invalid roster exits 2 before send.
  - Sends full payload once via `send_staged(payload, sender=sender)`; refusal exits 2.
  - Waits only on `--wait`; timeout exits 3 with pending id, no retry.
  - Validates result id, kind, ok, fetched_at (aware UTC, normalized Z), keyed data coverage, and per-key errors (`errors`, `key_errors`, top-level `error` dict, nested `data[key].error` / `ok: false`).
  - Empty arrays count as covered. Failed or missing coverage exits 1 with safe reason and missing keys, without printing remote error text or raw result dumps.
  - Reports actual `x_reads_used` or `null`; never infers from requested key count.
- Added `_idea_bundle_selfcheck()` and wired it into `selfcheck()`.
  - Covers roster exclusions, minimum account count, primaries order, casefold dedupe, deterministic builder schema, group order, suffix, horizons, bounds, packing overflow, unsplittable term, dry run purity, one ID-only webhook send with private staged file, refusal exit 2, timeout exit 3, empty success, null reads, and failed/missing/per-key result validation exits 1 and 2.
  - Uses temp roots, fixed clock, injected sender/waiter, and restores patched globals (`COLD_SUFFIX`, `REQ_DIR`, `new_id`). No secrets or live paths.

## Deviations and interpretations

- Did not edit `cosctl.py` per slice 1a exclusive write scope. Slice 1b must register `idea_bundle_cmd` in `cosctl.main` command tuple and dispatch map and update usage.
- Added `from __future__ import annotations` so the exact annotations work on older Python 3 versions.
- Format groups use quoted phrase terms with `pack_queries(..., wrap=False)` so output matches the brief query shape without double inner parentheses. Roster uses `from:` terms with `wrap=False` and at most ten handles per group.
- Popping query is constructed directly from the product and action groups with a space as implicit AND, then length checked against 512.
- `--timeout` without `--wait` is rejected with exit 2, matching the existing cold bundle parser.
- Result validation failures (id/kind/fetched_at/ok/data/per-key coverage) return exit 1; timeout returns exit 3; usage and send refusals return exit 2.

## Unrun checks

- Per instruction, did not run tests or `--selfcheck` and did not run any live fetch.
- Only syntax validation via Python `ast.parse` was run on `grok_bridge.py`.
- No cosctl integration or command routing test was run in this slice.
- No em/en dashes were introduced in the edited file.
