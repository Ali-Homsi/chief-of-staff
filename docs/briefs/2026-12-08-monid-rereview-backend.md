# Re-review brief: backend after fixes (monidread.py + cosctl.py)

Read-only. Do NOT edit. Do NOT run anything (no selfcheck, no py_compile, no python, no monid CLI, no git).

This is the SECOND review of these two files. Six fix slices have landed since the last review. Judge the code as it is
now, not the earlier reports.

## Files

- `/home/xcreation/cos-agent/monidread.py`
- `/home/xcreation/cos-agent/cosctl.py`

Spec: `docs/briefs/2026-12-08-monid-primary-x-read.md`. Read section 4, 7.2, 7.3, 12 and **9.5** (the amendment).
Fix reports: `docs/briefs/2026-12-08-monid-fixA-pi-report.md`, `-fixA2-`, `-fixB-`, `-fixB4-`, `-fixB5-pi-report.md`.

## What must now be true

1. **The fallback decision is exactly this table.** Verify each row against code, and that no other path can fall back:

   | Situation | `auto` | `--source monid` |
   |---|---|---|
   | Monid succeeded (including 0 rows) | payload returned, no burner | same |
   | `not_installed`, `auth`, `transport`, `run_failed` with no output | one burner read | refuse (M11/M4) |
   | `money` (empty wallet) | one burner read | refuse (M12) |
   | balance below floor | one burner read (M7B note) | refuse (M7) |
   | balance unreadable | refuse (M8) | refuse (M8) |
   | `billed: true` on any fallback class or `money` | refuse (M6) | refuse (M6) |
   | `timeout`, `empty_payload`, `bad_output`, `bad_rows`, `route_error` | refuse (M5/M6) | refuse |

2. **A billed run can never fall back.** `billed: true` beats the class table. Check the guard's exact placement: a
   class that is both `money` and billed must refuse, not fall back.

3. **No Monid slot is spent when the floor refuses.** The check sits before `acquire_monid_slot`; prove it by reading
   the branch, and confirm nothing else writes `state/monid-reads.json` on that path.

4. **The timeout stack fits.** `probe 30 + monid outer 150 + burner precheck 60 + xread 300 = 540 < 600`
   (`cold_hunt_helper.HELPER_READ_TIMEOUT_S`). Also check the inner wait: `monid_wait_s` clamps to 10..90, default 60,
   so `monid_run_timeout_s = wait + 60` is at most 150 for every env value including `9999`.

5. **`--source` is stripped anywhere after the kind, and only for a real source value**, order preserved, first flag
   wins. `x search "getting --source right"` must search the whole string. `x search a --source monid b` must search
   `a b`.

6. **A truncated-but-paid payload is a success, not a refusal.** A 12000-char cut of the wrapper must not become
   `bad_output`; the full rows are in `state/last-xread.json`. A truncated `{"error": ...}` must still refuse.

7. **Every failure payload carries `billed`.** Missing key means false. `money` is in `ERROR_CLASSES`.

8. **M1 to M12 are still exactly the brief's text** (section 6), plus M7B. `main()` exit-code mapping unchanged.
   `x status` with a `runner` still returns the stub byte for byte. The `usage:` string is unchanged.

9. **The selfcheck still proves what it claims.** New cases (v), (w), (x1)-(x5), (y1)-(y4) must each fail if the
   behaviour they test is removed. Flag any case that would pass with its feature deleted. Note that `(x2)`'s `auto`
   half was rewritten by B5: check the rewrite still asserts a real fallback and did not become a tautology.

10. **No write path was introduced**, no `scrapecreators`, no main session, no curl/browser, no new subprocess beyond
    `monidread.py`, `monid balance` and `xread.py`.

## Output

Every finding: `file:line`, severity (blocker / should-fix / nit), the concrete input or state that breaks. Anything
unpinnable goes in "unverified suspicions", never in FAIL. End with exactly one line: `VERDICT: PASS` or
`VERDICT: FAIL`. Cap at 35 lines, no preamble. 15-minute hard cap.
