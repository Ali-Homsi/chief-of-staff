# Fix brief B: cosctl.py (adversarial FAIL)

File to edit: `/home/xcreation/cos-agent/cosctl.py` ONLY. 15-minute hard cap.

A parallel fixer is editing `monidread.py` right now. Do not touch it. Its error payload is gaining one key,
`"billed": true|false`, and it is gaining a new class `money`. Your side must tolerate both immediately.

Read: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` sections 2.3, 4, 7.3 and 12.11, then
the cosctl.py functions named below.

## F1 (should-fix) `source` must always be tagged

`_tag_source` runs only when `flag is not None` (`cosctl.py:~540`), so
`COS_XREAD_SOURCE=burners python3 cosctl.py x search q` returns a payload with no `source` key and the helper prints
`source: unknown`. Spec 2.3.1 says every read carries `source`.

Fix: in the burners branch, always `_tag_source(text, "burners")` regardless of how the mode was chosen. Keep the
`_tag_source` rules unchanged: never overwrite an existing `source`, never touch an `{"error": ...}` payload, never
touch non-JSON text.

## F2 (should-fix) a truncated-but-paid Monid payload must not become a refusal

`monidread.py` cuts its stdout wrapper at 12000 chars and `monid_call` cuts again, so a 20-row search can be cut
mid-JSON. `_monid_payload` then returns `bad_output`, cosctl refuses with M6 and exits 2, throwing away a paid read
whose FULL rows are already sitting in `state/last-xread.json`.

Fix: in `_monid_payload`, when `json.loads` fails on text that clearly starts a Monid read wrapper (it begins with
`{"` and contains both `"source"` and `"result":`), treat it as a SUCCESS, not a failure: return a payload value that
`run_x` accepts as success (the existing success test is `payload is not None and not cls`) while leaving the text
returned to the caller untouched, because `cold_hunt_helper.load_last_xread(nonce)` will read the full file. Do not
invent rows. A truncated payload that does NOT look like the wrapper stays `bad_output`.

Add a selfcheck case for it (next free letter after (u), say (v)): a truncated wrapper string must come back as
success-with-no-class, and a truncated `{"error": ...}` must still be a refusal.

## F3 (should-fix) `--source` must not hijack a query

`cosctl.py:~514-517` strips `--source <v>` from the TAIL of any argument list, so
`x search "getting --source right"` becomes flag `right` and query `getting`, then refuses with M1. Never let a
legitimate query be eaten by a flag parser.

Fix: strip a trailing `--source <v>` only when `<v>` (lowercased, stripped) is one of `monid`, `burners`, `auto`.
Anything else is left in the query text and reaches the read unchanged. `--source=<v>` follows the same rule.
Keep M1: `resolve_source` still refuses an unknown value when the value actually came from the env or from the
`source=` parameter. Do not change M1's wording.

Extend case (o) with: `run_x(["search", "getting --source right"], monid_runner=<ok stub>, source="monid")` must send
the stub the FULL string `getting --source right`.

## F4 (should-fix) the timeout stack must fit under the helper's 600s

Worst case today: balance probe 60s + `MONID_READ_TIMEOUT_S` 240s + burner precheck 60s + xread 300s = 660s, over
`cold_hunt_helper.HELPER_READ_TIMEOUT_S = 600`, so the helper can kill cosctl with a burner slot already recorded.

Fix: bring the sum to 540s or less. Recommended: `MONID_READ_TIMEOUT_S = 150`, the balance probe timeout 30s, and
stop typing an inner 60s precheck where it is not needed. Verify your own arithmetic in a comment at the constant
(`probe 30 + monid 150 + burner precheck 60 + xread 300 = 540 < 600`). Do not change `xread.py`'s own 300s.

## F5 (nit) the M2 note prints a false budget when the probe fails

`cosctl.py:~577` prints `0/0` when `_burner_status_probe` returns nothing. Fix: when the probe has no
`spent_today`/`cap`, omit those two numbers from the note and say the budget is unknown. The note's other fields stay.

## F6 (nit) `x status --source monid`

`status_merged` ignores the flag and reports `source_mode` from env. Fix so `x status --source monid` reports
`source_mode: "monid"` (the flag wins over env, like every other read). Case (c) must still hold: when `runner` is not
None, `run_x(["status"], runner=stub)` returns the stub text untouched.

## F7 (cheap) do not burn a Monid slot when the CLI is absent

`acquire_monid_slot` runs before `monidread.py` does, so a `not_installed` attempt costs one of the 60/240 slots with
nothing billable. Fix: in `monid_precheck` (or immediately before the slot is taken), if the `monid` executable is not
on PATH, return the `not_installed` outcome without recording a slot. Keep M11 for `--source monid`.

## Rules

- Edit ONLY `cosctl.py`. Do not touch `monidread.py`, docs or rules.
- Edit/write tools only, no bash writes, no git.
- Do NOT run anything: no selfcheck, no py_compile, no monid CLI.
- Cases (a)-(n) keep their bodies. Adding `(v)` is expected; the printed count derives from the markers.
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixB-pi-report.md` (finding, change, deviation).
Reply with at most 12 lines.
