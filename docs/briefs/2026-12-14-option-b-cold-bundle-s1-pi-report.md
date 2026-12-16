# Slice 1 report | request and dispatch | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent. Brief: `docs/briefs/2026-12-14-option-b-cold-bundle.md` (shared wire contract v1, Slice 1).

## Files changed

- `/home/xcreation/cos-agent/grok_bridge.py`
- `/home/xcreation/cos-agent/cosctl.py`

No other file touched. No memory, draft, push, state or inbox write.

## grok_bridge.py

New module constants (no side effects on import): `COLD_KIND`, `COLD_LIMIT` (512), `COLD_MAX_RESULTS` (100),
`COLD_REPLIES_MAX` (6), `COLD_FILTERS`, `COLD_NEGATIVES`, `COLD_SUFFIX`, `COLD_BREAKOUT_LIST_ID`,
`COLD_MANUAL_QUERY`, `COLD_ALI_HANDLE`, `COLD_OFF_NICHE_HANDLES`, `COLD_WATCHLIST`, `COLD_LANES`,
`COLD_SNAPSHOT`, `COLD_PUSHED`, `HANDLE_RE`, `TWEET_ID_RE`. Added `math` import. Extended the module docstring with the
`grok-cold-bundle` usage.

Added functions:

- `cold_bundle_cmd(rest, watch_path=None, lanes_path=None, snapshot_path=None, pushed_path=None, sender=None, waiter=None)`
  the CLI command: strict parsing, load inputs, build, dry run or one `send(payload)`, optional `--wait` via the existing
  `wait_result`, result verification and a compact usage/path report. Returns 0 / 2 / 3 as specified. The optional
  path/sender/waiter kwargs exist only so the offline selfcheck can inject fixtures and a fake transport.
- Pure builders and parsers, no filesystem or network inside them:
  `parse_watchlist(text)`, `_strip_common_filters(query)`, `parse_lanes(lanes)`, `pack_queries(terms, suffix, wrap=True)`,
  `_strict_tweet_id(raw)`, `_ids_from_snapshot(doc)`, `_ids_from_pushed(doc)`, `_ids_from_extra(doc)`,
  `bundle_exclude_ids(snapshot, pushed=None, extra=None)`,
  `build_cold_bundle(rid, watchlist, lanes, exclude_ids, options)`, `_bundle_options(options)`,
  `_bundle_value(name, raw)`, `_parse_bundle_args(rest)`.
- The only filesystem reads for this feature sit in `_load_cold_inputs(...)`; the only transport call is
  `(sender or send)(payload)` once; the only waiting is `(waiter or wait_result)(rid, tmo)`; result checks are in
  `_bundle_result_problem(res, rid)`.
- `_cold_bundle_selfcheck()` called from `selfcheck()` after the existing checks; existing checks untouched.

Behaviour against Slice 1 clauses:

1. Strict command-local argument parsing, no abbreviations: only `--target`, `--max-age-h`, `--max-thread-candidates`,
   `--replies-per-thread`, `--extra-exclude`, `--dry-run`, `--wait`, `--timeout`. Stray words, unknown options, repeated
   options, missing values, a value that starts with `--`, `0`, negatives, fractional counts, exponent/sign forms,
   `--dry-run` with `--wait` and `--timeout` without `--wait` are all refused with exit 2 before any send. The generic
   `_flags` parser and the fetch/ask/inbox commands are unchanged.
2. Watchlist roster: every `- ` / `* ` bullet's leading `@handle` roster, comma-separated multi-handle bullets
   (`watchlist.md` line 27) supported, prose mentions such as `@grok` ignored because parsing stops at the first non-`@`
   token, deduped case-insensitively, sorted by lowercase, original spelling kept.
3. Lanes read dynamically: only `active is True`, stable `priority` descending then file order, duplicate lane IDs refused,
   active lane with no usable query refused. Only the repeated terminal `-is:retweet -is:reply lang:en` is removed; each
   intact clause is parenthesized and joined with ` OR ` inside outer parentheses, phrase quotes and implicit AND kept.
   Watchlist terms stay bare `from:handle` inside one pair of parentheses. The common filters plus the six negatives are
   appended exactly once per search query. Manual stays literal `from:Ali_Homsi is:reply`.
4. Greedy packing on the complete decoded string (parentheses, joins and suffix included). A term that overflows is
   flushed to the next group and retried; a term that cannot fit alone is refused rather than shortened. A whole query
   of exactly 512 characters is accepted, 513 is refused.
5. `exclude_ids` is the lexical sorted unique union of the read-only snapshot values (dict of lists or flat array),
   `state/cold-pushed-exclusions.json` `entries[].tweet_id` and `tweet_ids` (legacy flat arrays included), and the optional
   extra file in either documented form. Integers normalize to decimal strings, metadata ignored, malformed explicit extra
   input refused.
6. Payload matches the shared contract: `id`, `kind: cold_hunt_bundle`, ordered `discovery` (one List read first, then
   `watch:<n>`, then `lane:<id>:<n>` in lane order, then `manual`), `exclude_ids`, `gate1` with the documented defaults.
   Chunk indices start at 1 per family/lane, keys are unique, every active clause appears exactly once, paused lanes never
   appear, and `--target` is local progress metadata only (never in the payload, never a stop-after count).
7. Dry run: complete parseable payload on stdout, one counts/target line on stderr, and no `~/.config/x-creation` read, no
   send, no log line, no wait and no inbox write. Live: exactly one `send(payload)`; accepted prints its ID/path and
   returns 0, refusal returns 2. With `--wait`: waiting indicator, reused `wait_result`, then ID, kind, non-empty source
   and `ok:true` verified before it reports `x_reads_used`, `stats` and the result path; a mismatch, failed run or timeout
   returns 3 with no resubmit and no raw inbox dump.

cosctl.py: added the `grok-cold-bundle` line to the module docstring, added the command to the grok dispatch tuple and its
map entry. Nothing else changed.

## Assumptions

- Breakout List id is a module constant (`2126784361575899343`) taken from `rules/reply-bot/breakout-list.md`; one List read,
  no membership-table substitution. The contract names no parser for that doc, so it is not parsed at run time.
- Every discovery spec uses `max_results` 100 (List read up to 100; searches 100 per the same line).
- `--replies-per-thread` accepts 1 to 6 only, because the helper samples `[:6]` (helper line 780) and a larger budget
  could not be honoured; the default is 6.
- No `since`/`until` is added to discovery specs. The contract's spec keys are one of `list_id` or `query`, and
  `gate1.max_age_h` is transmitted, so the routine derives the same window for searches and manual coverage from it.
- Orchestrator update after fix1. `--wait` now requires the matching ID, `cold_hunt_bundle` kind, exact
  `grokbot-x-api` source, `ok:true`, a countable parents collection and a threads map.
- Snapshot is required (missing/unreadable refuses the command); the pushed file is optional (missing means no prior
  pushes, matching helper lines 131 to 170); the extra file is optional and strict.
- `gate1` defaults: `fresh_h` 3, `min_vph` 100, `min_eng` 2, `ratio` 0.3, `ratio_window_h` 6, `dead_age_h` 1,
  `dead_views` 100, `ali_handle` `Ali_Homsi`, off-niche handles as the lowercase list in the contract example,
  `require_full_expansions` true.
- Paths, credentials and tokens never enter the payload; the only ID-like strings in it are tweet IDs, the list ID and the
  lane IDs.

## Deviations

None.

## Compile status

`python3 -m py_compile grok_bridge.py cosctl.py` exits 0.

## Gates

Not run, as instructed: no selfcheck, no live request, no test run. `_cold_bundle_selfcheck()` is written but unexecuted.
Ali owns `python3 cosctl.py --selfcheck`. The orchestrator's routing check
`python3 -B cosctl.py grok-cold-bundle --target 0 --dry-run` should print
`cold bundle: --target must be at least 1` and exit 2 with no side effect, because the argument parser refuses before any
file read or send.

## Unresolved risks

- The offline selfcheck extension covers the 512/513 boundary, multi-handle versus prose mention, priority ties, every
  active clause once, paused lanes absent, exclusion union, malformed inputs, dry run with no side effect, invalid
  arguments before send, single live send, and wait success/mismatch/failure/timeout. It has not been executed here, so a
  fixture or assertion bug could still surface at Ali's gate.
- The routine owner must confirm it accepts `gate1` without an explicit time window in each search spec.
- `_strip_common_filters` removes a terminal `lang:en` token from any lane clause that ends with it, which is correct for
  today's file (all 42 active clauses end with the common filters) but would trim a future clause that legitimately ends
  with the text `lang:en`.
- The hardcoded Breakout List id will drift if the list is replaced; the constant carries the doc reference.
- `exclude_ids` mirrors the helper's tolerant snapshot/pushed parsing, so a structurally malformed snapshot value that is a
  non-list would be ignored rather than refused; only the explicitly supplied extra file is validated strictly.
