# Re-review brief, half 2: cosctl.py only

Read-only. Do NOT edit. Do NOT run anything (no selfcheck, no py_compile, no python, no monid CLI, no git).

Judge `cosctl.py` as it is now. It has had seven fix passes since the last review.

Spec: `docs/briefs/2026-12-08-monid-primary-x-read.md` sections 2, 4, 6, 7.3, 12 and 9.5.
Reports: `docs/briefs/2026-12-08-monid-fix{B,B4,B5,E,F}-pi-report.md`.

## Must be true — the fallback table

| Situation | `auto` | `--source monid` |
|---|---|---|
| Monid succeeded, including 0 rows | payload, no burner | same |
| `not_installed`, `auth`, `transport`, `run_failed` with no output | one burner read | M11 / M4 |
| `money` (empty wallet) | one burner read | M12 |
| balance below floor | one burner read, M7B note | M7 |
| balance unreadable | M8 | M8 |
| `billed` true on any fallback class or `money` | M6 | M4 (or M12 for `money`), no spend either way |
| `timeout`, `empty_payload`, `bad_output`, `bad_rows`, `route_error` | M5 / M6 | same |

## Specific checks

1. **`_billed_true` fails closed.** `"true"`, `1`, `2.5`, `{"value": true}`, `[1]` all count as billed; only `False`,
   `None`, `0`, `"false"`, `""` and a missing key clear it. Trace each shape to the refusal.
2. **The bad-argument path cannot crash.** `x tweet abc --source monid` must print M4, take no Monid slot, and not
   touch the burner. Check the `text` binding covers every path that reaches `json.loads`.
3. **A truncated wrapper is success only for a list `result`.** A cut `tweet`/`profile` (dict result) must be
   `bad_output`. Confirm `_truncated_wrapper_is_list` reads the FIRST `"result"` key, so row text cannot flip it.
4. **`--source` handling**: stripped anywhere after the kind; a bare or unknown-value `--source` is dropped from the
   query but must not select a lane; `x search "getting --source right"` still searches the whole string; `--` ends
   flags and is itself dropped; `x search --source` must not search for literal `--source`.
> Note: under `--source monid` the `mode == "monid"` branch deliberately precedes the billed guard, so an explicit
> Monid-only request hears why the read failed (M4/M12) rather than M6. No burner slot is spent on either path, so
> the protection is identical; only the text differs.

5. **`monid_precheck(seen=...)` is required**, so a forgetful caller is a `TypeError`, not a silent policy change.
6. **The floor path writes no Monid slot** and never reaches `acquire_monid_slot`.
7. **Timeouts**: `MONID_READ_TIMEOUT_S = 150`; the comment must state the real sum `60 + 150 + 60 + 120 + 300 = 690`,
   matching `cold_hunt_helper.HELPER_READ_TIMEOUT_S = 720`.
8. **Frozen strings**: M1-M12 and M7B byte-identical to spec section 6 (M12/M7B/M2B are new; check their text against
   the fix briefs that defined them, since the spec table stops at M11). `usage:` string unchanged. `x status` with a
   `runner` returns the stub byte for byte.
9. **Selfcheck honesty**: (o), (q), (v), (w), (x1)-(x6), (y1)-(y4), (z) must each fail if their feature is deleted.
   Report any case that is a tautology, especially any that compares a constant to itself.
10. **No write path** and no new subprocess beyond `monidread.py`, `monid balance`, `xread.py`.

## Output

Every finding: `file:line`, severity, the concrete input that breaks. Unpinnable worries go in "unverified suspicions",
never in FAIL. End with exactly one line: `VERDICT: PASS` or `VERDICT: FAIL`. Cap at 30 lines, no preamble.
15-minute hard cap.
