# Task A Pi report: grok_bridge.py

- [x] Task A implemented in grok_bridge.py (offline selfcheck updated, no test run per agent rules)

## Changes

- Kept `build_idea_bundle` signature unchanged.
- Added exactly one `idea_list_01` spec with `list_id` `2126784361575899343` (`COLD_BREAKOUT_LIST_ID`), `max_results`, no `query` and no `since`.
- Added exactly one `idea_visual_01` query: `(builder OR "Grok Bot" OR "AI agent" OR "X growth") has:images` plus `COLD_SUFFIX`, with `format_since` and `max_results`.
- Kept the original format, roster and popping searches in their original relative order.
- Added query guards for length over 512 and for `min_faves:` or `min_replies:` in all idea queries.
- Preserved single `send_staged` send and existing missing-key and partial response reporting.
- Updated `_idea_bundle_selfcheck` for the new order, list shape, unique keys, single-call checks, horizons, forbidden minimum filters, the visual query terms, and missing list key coverage.

## Deviations

None.

## Verification notes

- Per implementer rules, no test suites, builds, or selfchecks were run. Offline selfcheck code was updated to match the change.
