# Re-review brief, half 1: monidread.py only

Read-only. Do NOT edit. Do NOT run anything (no selfcheck, no py_compile, no python, no monid CLI, no git).

Judge `monidread.py` as it is now. It has had four fix passes since the last review.

Spec: `docs/briefs/2026-12-08-monid-primary-x-read.md` sections 3, 4, 5, 6, 7.2, 12 and the 9.5 amendment.
Reports: `docs/briefs/2026-12-08-monid-fix{A,A2}-pi-report.md`.

## Must be true

1. **`ERROR_CLASSES`** holds exactly: `not_installed, auth, transport, run_failed, timeout, empty_payload,
   bad_output, bad_rows, route_error, money`.
2. **`billed` on every failure payload.** `_fail` sets `billed: true` whenever a receipt exists (any status), false for
   the no-receipt path and `not_installed`. Printed shape is `{"error", "error_class", "billed"}`.
3. **In-flight statuses are `timeout`, not `run_failed`.** `STARTED`, `RUNNING`, `PENDING`, `QUEUED` must be
   `timeout` with `billed: true`, because the run may still complete and bill. `TIMED_OUT`/`STOPPED` stay `timeout`.
   `BLOCKED` stays `run_failed`. `FAILED`/`ERROR`/`CANCELLED` stay `run_failed` **and** carry `billed: true`.
4. **Balance trouble is `money`, not `run_failed`**, in `_classify_no_receipt`, with `billed: false`.
5. **The timeout ceiling.** `monid_wait_s` clamps `10..90`, default 60; `monid_run_timeout_s = wait + 60`, so it is at
   most 150 for every env value including `9999`, `0`, `-1`, `" 90 "`, `"90.9"`. Docstrings state the reason.
6. **Rows keep `id: 0`.** `_tweet_id_of` (or equivalent) must treat only `None` and `""` as missing, in `row_search`,
   `row_tweet` and `row_user_post`.
7. **`_items_of` filters list-branch items to dicts**, like its other branches.
8. **The handoff write**: `left_before`, `source: "monid"`, `kind`, `nonce`, `cost_usd`, `run_id`, `result`. Written
   before the slim stdout copy, and the stdout copy cut at 12000 chars.
9. **No write path**: only `run` and `balance` argv, five read endpoints, four providers, `scrapecreators` refused for
   both its reasons. No curl, browser, session or extra subprocess.
10. **Selfcheck honesty**: m1-m12 must each fail if the behaviour they test is removed. m7 must pin the 10..90 clamp and
    assert `monid_run_timeout_s <= 150`; m12 must cover `money` in `ERROR_CLASSES`, the `billed` key on every failure,
    and all four in-flight statuses as `("timeout", True)`.
11. **`REFUSAL_TEMPLATES` and m11**: m11's monidread half searches for each template inside the file that defines it,
    which is a tautology; the `missing_cos` half (only if `"def resolve_source(" in cosctl_src`) has teeth. Report it if
    it is still framed as a real cross-file check. M12, M7B and M2B live in `cosctl.py` and are in no table at all.

## Output

Every finding: `file:line`, severity (blocker / should-fix / nit), the concrete input or state that breaks. Unpinnable
worries go in "unverified suspicions", never in FAIL. End with exactly one line: `VERDICT: PASS` or `VERDICT: FAIL`.
Cap at 25 lines, no preamble. 15-minute hard cap.
