# Review brief: slice (iii), the docs and rules

Read-only. Do NOT edit any file. Do NOT run anything.

## Files under review

- `/home/xcreation/cos-agent/AGENTS.md` (the "Hard rules" block only)
- `/home/xcreation/cos-agent/OPERATOR.md` (the X-reads section only)
- `/home/xcreation/cos-agent/rules/RULES.md` (section 19 only; section 18 must be untouched)
- `/home/xcreation/cos-agent/rules/INDEX.md` (section 0 pointer only)
- `/home/xcreation/cos-agent/rules/cold-reply-search.md` (sections 7, 14.1 only)

Spec: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` **section 10**, which quotes the exact
intended text for each file. Implementation reports: `docs/briefs/2026-12-08-monid-primary-x-read-T{4,5,6,7,8}-pi-report.md`.

## What to check

1. **Same facts everywhere, and true against the code.** These numbers appear in several files and must agree with each
   other and with the shipped code: `auto` default; fallback only on `not_installed|auth|transport|run_failed`;
   0 rows never falls back; 60 reads/rolling hour; 240 reads/rolling 24h; `$0.10` floor `COS_MONID_MIN_BALANCE`;
   search `$0.00039` (giraffe); tweet/profile `$0.00012` (lynx); burner lane unchanged at 12/rolling 10 min, 15s gap,
   100/day, reserve 30; one shared nonce-bound `state/last-xread.json`; usage log `state/monid-runs.json`.
   Cross-check each number against `cosctl.py` (`monid_limits`, `monid_precheck`, the `MSG_M*` constants) and
   `monidread.py` (`ROUTES`, `min_balance`, `monid_wait_s`). Any doc number that does not match the code is a FAIL.
2. **Nothing forbidden was weakened.** `AGENTS.md` must still say "NO X WRITES AT ALL" and must still carry the
   `IMPLEMENTATION WORK FOLLOWS ~/Repos/agent-rules` bullet verbatim; `scrapecreators` must still be named as banned;
   the main-account session, Ali's API access and Grok Bot's 1,000-a-day reads must still be refused.
3. **Section 18 of `rules/RULES.md` untouched** and section 19 present with all seven of its numbered points. Section
   19 must not contradict section 18.
4. **`OPERATOR.md` keeps every burner sentence that is still true** and does not claim burners are gone. Its new
   subsections ("When Monid fails", "Monid spend") must match brief sections 4 and 5.5.
5. **`rules/INDEX.md` section 0** gained exactly one pointer and no table row; `rules/cold-reply-search.md` section 7
   gained the two-lane sentence and the Monid budget, its five command names are intact, and 13.5 (the tone read) was
   not touched.
6. **No leftover contradiction:** search the five files for "burners only", "no fallback", "burner-only" or any phrase
   that still says Monid is not allowed. Any surviving contradiction is a FAIL.
7. **No secrets, no invented numbers, no private goals** (the follower/revenue targets are internal only).

## Output

Every finding: `file:line`, severity (blocker / should-fix / nit), the exact wrong text and what it should say. Unpinnable
worries go in "unverified suspicions", never in FAIL. End with exactly one line: `VERDICT: PASS` or `VERDICT: FAIL`.
Cap at 30 lines, no preamble. 15-minute hard cap.
