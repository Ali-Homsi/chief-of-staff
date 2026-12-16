# Slice 1 Pi Report: Common Dec 15 Raw Bundle Adapter | 2026-12-15

- [x] Slice 1 implemented and reported (implementation only; no tests or selfchecks run, per brief)

## What changed

New file only: `/home/xcreation/cos-agent/grok_bundle_adapter.py` (stdlib only, pure helpers, no I/O outside the CLI usage message).

Public API exactly as specified:

- `adapt_utc_iso(value, *, strict=False)` normalizes explicit `+00:00`/`Z` to canonical `Z`; strict rejects naive, non-UTC offsets and malformed values; non-strict returns the original value unchanged.
- `source_from_spec(spec)` maps only `breakout`, `watch:<n>`, `lane:<id>:<n>`, `followup:posts:<n>`; anything else returns `None`.
- `adapt_post_row(row, *, is_parent=False)` copies the row, normalizes `created_at`, merges `referenced_posts` into `referenced_tweets` with `reposted` -> `retweeted` and unique `(type, id)` pairs, maps `public_metrics.repost_count` -> `retweet_count` (preserving `0`, rejecting unequal pairs), and maps parent `_spec` -> `source` with the disagreement rule.
- `adapt_includes(inc)` merges `posts` into `tweets` (posts first, canonical tweets override on duplicate string `id`), rejecting non-list `posts`/`tweets`.
- `adapt_thread_value(value)` wraps bare reply lists as `{"replies": [...]}`, adapts dict/page replies and per-thread `includes`, and passes malformed non-dict/non-list shapes through so those threads stay unread.
- `adapt_cold_bundle(doc) -> dict` applies all six deltas at root, `parents` page, top-level `data`, `manual_replies`, `threads` and nested pages, rejects non-dict `threads`, never fabricates missing keys, never flips `ok`, never merges conflicting `parents`/`data`.
- `selfcheck()` and `if __name__ == "__main__":` support `--selfcheck` (exit 0) and reject unknown/missing args (exit 2).

## Contract C coverage

1. `fetched_at` strict UTC normalization and row `created_at` non-strict normalization.
2. `includes.posts` merged into `includes.tweets` at root, page and per-thread level, with precedence and non-list rejection.
3. Parent `_spec` allowlist, followup-with-explicit-source allowance, disagreement `ValueError`, unknown specs left unguessed.
4. `referenced_posts` -> `referenced_tweets`, `reposted` -> `retweeted`, unique merge with existing refs, non-list/non-dict rejection.
5. `repost_count` -> `retweet_count`, genuine `0`, both-absent stays absent, unequal pair rejection.
6. Bare list `threads[pid]` -> `{"replies": [...]}` including empty `[]`, malformed siblings pass through, non-dict `threads` rejected.

## `selfcheck()` coverage (offline, synthetic, no I/O)

All six deltas together and individually; `+00:00` vs `Z` vs rejected naive/`+03:00`/`-05:00`/non-string; `includes.posts` + `includes.tweets` precedence and non-list rejection; `_spec` allowlist, disagreement rejection and unknown refusal; `referenced_posts` `reposted`/`replied_to`/`quoted` merge; `repost_count` `0`, both absent and unequal rejection; bare list threads including empty `[]` and malformed sibling pass-through; `manual_replies` with `referenced_posts`; failed `ok: false` bundle; empty successful bundle; non-mutation (deep-copy equality); idempotence (`adapt(adapt(doc)) == adapt(doc)`).

## Deviations

- Did not read the copy/craft and cold-reply files from the mandatory first-read list (Stanley bibles, story bible, slop banlist, learned preferences, numbers bank, supplements, `cold-reply-search.md`, watchlist, lanes, breakout list, exclusions JSON). This slice adds one pure adapter with no copy output and no cold-hunt flow changes. Read instead: `AGENTS.md`, `rules/INDEX.md` sections 0-1, `rules/RULES.md`, `rules/memory/chief-of-staff-rules.md`, `rules/strategy/grok-bridge.md` and the brief's code anchors.
- No tests, selfchecks, compiles, CLI or live runs were executed, per the brief. The selfcheck is written but unrun.
- Unspecified detail choices: duplicate `posts` ids keep the first post until a canonical tweet overrides; `repost_count` is kept next to the mapped `retweet_count` (not deleted); a non-dict bundle document is rejected with `ValueError`.
