# Fix brief E: cosctl.py hardening (adversarial re-review findings 2, 3, 4, 7, 8, 9)

File: `/home/xcreation/cos-agent/cosctl.py` ONLY. 15-minute cap. Logic only, no wording changes to M1-M12 or M7B.

Read the findings in the adversarial re-review of the backend, then fix these six. Do not fix the timeout arithmetic
that lives in `cold_hunt_helper.py`; a parallel slice owns it.

## E1 (should-fix) `billed` must fail CLOSED

`cosctl.py:685` is `billed = _obj.get("billed") is True`. Only the literal JSON `true` trips the double-spend guard:
`"billed": "true"`, `"billed": 1`, `"billed": {"value": true}` all reach `_burner_read`. monidread prints a real bool
today, so this is a hole for older or future payloads, not a live bug.

Fix: treat as billed anything that is not clearly false. Concretely, `billed = _obj.get("billed")` must be true when it
is `True`, the string `"true"` (case-insensitive, stripped), or a non-zero number; and false only for `False`, `None`,
`0`, `"false"`, `""`, or a missing key. A dict or list value counts as billed (fail closed). Keep it a small named
helper so the rule is readable, and add one selfcheck case per shape.

## E2 (should-fix) a dangling `--source` must not become the query

`cosctl.py:604-611`: `x search --source` searches for the literal text `--source` and spends a paid read on noise;
`x profile --source` spends one on the handle `--source`.

Fix: if a `--source` token appears with no value after it, or with a value that is not in `SOURCES`, strip the token
itself from the query and let `resolve_source` handle the rest as it does today (the env or the `source=` parameter
still decides the lane; an unknown value there is still M1). Rationale: `--source` is never a legitimate X search term
the user means to pay for, and the trailing-value form is already the documented syntax.

Careful with the existing hijack case: `x search "getting --source right"` must STILL send the whole string, because
`right` is not in `SOURCES` but the token has a following token. Only strip a `--source` that is (a) last, or (b)
followed by a token not in `SOURCES`. Update case (o) with both shapes.

## E3 (should-fix) a truncated `tweet`/`profile` read must not look like success

`cosctl.py:441-452,466`: `_looks_like_truncated_wrapper` is shape-only and applies to the non-list wrapper too. A
`tweet` read whose single row exceeds ~11.9k after escaping is cut mid-JSON, `_monid_payload` calls it success,
`run_x` returns broken JSON with exit 0, and `load_last_xread` refuses a dict `result`, so the caller gets no rows AND
no error.

Fix: keep the truncated-wrapper success ONLY for a payload whose `result` is a LIST (the search/posts case, where the
full rows are in `state/last-xread.json`). For the dict-result shape (a single `tweet` or `profile`), a truncated
payload must still be a refusal: return `bad_output` so the user sees why. Detect the shape before deciding, from the
text that IS present (`"result": [` means list). Add a selfcheck case: a truncated list wrapper succeeds, a truncated
dict wrapper refuses.

## E4 (nit) the Monid slot is taken before monidread's free pre-flight validation

`cosctl.py:673`: `x tweet abc --source monid` records one of the 60/240 reads and then refuses M4, because monidread
rejects the argument before spending money (`monidread.py:904`). Fix: for `tweet` only, when the argument is plainly
not a tweet id (not all digits after stripping a URL wrapper or whitespace), refuse with M4 and take no slot. Keep the
message identical; only the slot recording changes. If you judge this too fragile to do safely, say so in the report and
leave it: it is a nit, not a blocker.

## E5 (nit) `--` as end-of-flags

`cosctl.py:604-613`: `x search -- --source monid` searches for `--` and switches to the monid lane. Fix: everything
after a bare `--` is query text, never a flag, and the bare `--` itself is dropped from the query. One selfcheck case.

## E6 (nit) the `auto` floor fallback depends on an optional out-param

`cosctl.py:376-379`: any future `monid_precheck()` caller that forgets `seen=` turns a below-floor `auto` read into an
M7 refusal. Fix without changing behaviour: make the `seen` parameter mandatory (`*, status_runner=None, env=None,
seen: dict)`) so a forgetful caller is a `TypeError` at import/call time rather than a silent policy change. Update the
call sites in this file and the selfcheck (case (q) calls it).

## Rules

- Edit ONLY `cosctl.py`. `state/cold_hunt_helper.py` is being edited by a parallel slice; do not touch it,
  `monidread.py`, `xread.py`, docs or rules.
- Edit/write tools only, no bash writes, no git. Do NOT run anything.
- M1-M12, M7B and the `usage:` string must stay byte-identical. The `x status` stub passthrough must still hold.
- Do not weaken any existing assertion, including B's hijack case and B4's (x1)-(x5).
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixE-pi-report.md`. Reply with at most 12 lines.
