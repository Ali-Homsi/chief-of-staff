# Review brief: slice (i), Python backend

Read-only review. Do NOT edit any file. Do NOT run anything (no selfcheck, no py_compile, no python, no monid CLI).

## What to review

Two files, in full, against the brief and the request:

- `/home/xcreation/cos-agent/monidread.py` (1,346 lines, new module)
- `/home/xcreation/cos-agent/cosctl.py` (1,399 lines; the new code is the Monid source layer plus selfcheck cases (o)-(u))

Governing documents you must read first:
1. `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` — THE BRIEF. Sections 2, 3, 4, 5, 6,
   7, 8 are the spec, and section 6 refusal strings are frozen character for character.
2. `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-request.md` — the request; its endpoint facts are verified
   and true (do not dispute them).
3. `/home/xcreation/cos-agent/AGENTS.md` "Hard rules".
4. `/home/xcreation/cos-agent/rules/RULES.md` sections 18 and 19.
5. Implementer reports, for claimed deviations: `docs/briefs/2026-12-08-monid-primary-x-read-T1-pi-report.md`,
   `-T2b-pi-report.md`, `-T2c-pi-report.md` (T2's own report was never written; T2 was cancelled at its time cap).

## What to check, in priority order

1. **No X write is reachable.** No post/reply/like/repost/bookmark/follow/DM path, no endpoint outside
   `ALLOWED_ENDPOINTS`, no provider outside `ALLOWED_PROVIDERS`, `scrapecreators` never usable, no main-account
   session, no browser, no `curl`.
2. **Exact refusal strings M1-M11** in brief section 6: wording, placeholders, the leading `refused:`, and the
   stderr-only `note:` lines. Anything reworded is a FAIL with `file:line`.
3. **Routing order in `run_x`**: source resolution, Monid precheck then slot then read, success returned unchanged,
   fallback ONLY on `not_installed|auth|transport|run_failed`, terminal classes never spend burner budget, 0 rows
   returned as data, timeout terminal, M9 when both lanes fail.
4. **Row mapping** (brief section 3.1) field by field against what `state/cold_hunt_helper.py` actually reads:
   `tweet_id|id`, `author`, `author_followers`, `author_avatar`, `author_bio`, `created_at`, `views`, `likes`,
   `replies`, `reposts`, `conversation_id`, `in_reply_to_tweet_id`, `media`, `quoted`, `card`. A wrong key breaks
   Gate 1 silently, so check every one.
5. **The shared nonce-bound handoff**: both lanes write `state/last-xread.json` with `COS_XREAD_NONCE` and the FULL
   untruncated rows before the slim stdout copy; the slim copy is capped at 20 rows / 12000 chars.
6. **Budgets**: `acquire_monid_slot` (60/rolling hour, 240/rolling 24h, flock, atomic, prunes not resets, no gap,
   slot recorded before the read), `monid_precheck` (floor `COS_MONID_MIN_BALANCE` default 0.10, fail-closed when the
   balance is unreadable), and that a Monid read never touches `state/xreads.json`.
7. **`x status`**: free, no read, merged with the burner status, keeps every burner key at the top level, and still
   returns the stub output unchanged when `runner` is passed (selfcheck case (c) depends on it).
8. **Selfcheck integrity**: cases (a)-(n) must be unmodified in behaviour (an env isolation save/restore is allowed and
   required); (o)-(u) added; the printed count derives from the `# (x)` markers; the `usage:` string unchanged.
9. **Entry points**: `monidread.py` ends with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`; `cosctl.py`
   `main()` still maps refusals to exit 2; `--selfcheck` still runs both selfchecks.
10. **Timeout ordering**: `MONID_READ_TIMEOUT_S` (240) plus precheck stays under `cold_hunt_helper.HELPER_READ_TIMEOUT_S`
    (600); `monid_wait_s` clamp 10..600.
11. **Offline purity**: every `do_*` and `main()` honour the `runner` seam so no selfcheck can spawn a real paid read
    (this was a real finding in T2, fixed in T2c: `monid_call` now honours `runner`).
12. **Crash safety**: no traceback escapes with locals; error payloads are `{"error", "error_class"}` with exit 0; a
    missing/corrupt state file is recovered, never reset; atomic writes use part-file + fsync + replace.

## Rules for your answer

- Read the brief sections you need rather than the whole 623 lines twice. Stay inside these files.
- Every finding: `file:line`, severity (blocker / should-fix / nit), and the concrete failing input or state that
  breaks, not a category of worry.
- A finding that cannot name a concrete case goes in a separate "unverified suspicions" list, never in FAIL.
- End with exactly one verdict line: `VERDICT: PASS` or `VERDICT: FAIL`.
- Cap the answer at 40 lines. No preamble.
