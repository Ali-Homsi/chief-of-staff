# Fix brief E: report (adversarial re-review findings 2, 3, 4, 7, 8, 9)

File touched: `/home/xcreation/cos-agent/cosctl.py` only. Nothing else edited, nothing run (no selfcheck, no
py_compile, per the brief), no git, no bash writes.

M1-M12, M7B and the `usage:` string are unchanged, character for character. No existing assertion was relaxed; the
new checks are additive.

## E1 (should-fix) `billed` now fails closed

- New small helper `_billed_true(value)`, placed next to the other payload helpers, holding the whole rule.
- Billed when the value is `True`, any non-zero number (`1`, `2.5`), a string that is not blank or `"false"`
  (case-insensitive, stripped, so `"true"`, `" TRUE "`), and any dict, list, tuple or set (fail closed, whatever it
  holds).
- Not billed only for `False`, `None`, `0`, `0.0`, `"false"`, `""`. A missing key is read as `None`, so an older
  payload that never had the key still falls back exactly as before.
- `run_x` now sets `billed = _billed_true(_obj.get("billed"))`, and the branch below reads `if billed and (...)`
  instead of `billed is True`. The M6 text and its "already billed" suffix are unchanged.
- Selfcheck: `(z)` asserts the helper's verdict for twelve shapes, then drives `run_x` with four billed-but-unclear
  failures (`"true"`, `1`, `{"value": true}`, `[1]`) on the fallback-eligible `transport` class and asserts zero
  burner calls, zero burner slots and M6 with "already billed" for each.

## E3 (should-fix) a truncated tweet/profile read is a refusal

- New helper `_truncated_wrapper_is_list(raw)`: reads the SHAPE from the text that is present. It finds the first
  `"result"` key (the wrapper's own, so the same bytes inside a row's text can never flip it), skips blanks, and
  checks whether the value starts with `[`.
- `_monid_payload` keeps the truncated-wrapper success for the list case only (search/posts, whose full rows are in
  `state/last-xread.json`). A cut wrapper with a dict `result` (a single `tweet` or `profile`) returns
  `bad_output` with the reason "monidread.py output was cut off mid-payload: the single row was not recoverable",
  so the user sees why instead of broken JSON with exit 0.
- Selfcheck: `(v)` keeps the old list-wrapper assertions and adds two: `_monid_payload` on a cut dict wrapper is
  `bad_output` with that reason, and `run_x(["tweet", "1234567890"])` with that payload returns a `refused:` line
  naming the kind and never returns the cut text.

## E2 (should-fix) a dangling `--source` is not the query

- In `run_x`'s flag loop, a `--source` token whose value is missing (it is last) or not in `SOURCES` is now dropped
  on its own (`i += 1`), so the token is never joined into the query and any following token stays as query text.
  The lane still comes from the `source=` parameter or the env, and an unknown value there is still M1.
- The hijack case is untouched: `x search "getting --source right"` is one token and still sends the whole string,
  because only a token equal to `--source` is ever considered.
- Selfcheck `(o)` adds both required shapes: `["search", "q", "--source"]` reaches Monid as `q`, and
  `["search", "--source", "q"]` also reaches it as `q`. Both assert the payload is returned untouched.

## E5 (nit) `--` as end-of-flags

- A bare `--` token now extends the kept list with everything after it and stops parsing, dropping the `--` itself.
  So `x search -- --source monid` searches for `--source monid` and does not switch lane on the user's text.
- Selfcheck `(o)` asserts that exact query, again with the payload proven untouched.

## E4 (nit) the Monid slot is no longer taken before monidread's free argument check

- Kept, because monidread's own rule for `tweet` is a one-line shape test I read in `do_tweet`: a numeric id, or
  anything containing `/status/`. New helper `_monid_arg_refusal(kind, arg)` returns monidread's own message
  ("tweet read needs the numeric id or a status URL") for a `tweet` argument that is neither, and `None` for
  everything else, including every other kind.
- In the paid branch, a non-`None` reason skips the slot and the paid call, and routes as `bad_output` with that
  exact reason. So `--source monid` still prints M4 (same text, same template), and `auto` still prints M6, with no
  Monid slot recorded. Nothing else about the order of the floor check, the slot and the read changed.
- Selfcheck `(x6)` proves it: `tweet abc` under `--source monid` gives exactly `MSG_M4.format(kind="tweet",
  reason=...)`, the paid runner is never called and no slot file is written. Two accepted shapes (`1234567890` and a
  status URL) still reach the paid read and still record exactly one slot, so the refusal cannot over-reach.

## E6 (nit) `seen` is mandatory

- `monid_precheck(*, status_runner=None, env: dict | None = None, seen: dict)`, keyword-only and required. The
  internal `if seen is not None` is gone. Docstring states why: a caller that forgets it now gets a `TypeError`
  instead of silently turning a below-floor `auto` read into an M7 refusal.
- Call sites in this file: only `run_x`, which already passes `pre_seen = {}`. Selfcheck `(q)` passes a dict and
  additionally asserts the `TypeError` on the forgetful call, plus that the out-param classifies `floor` versus
  `unreadable` with the right balance.

## What I did not do

- Did not touch `state/cold_hunt_helper.py` (the parallel slice owns the timeout arithmetic), `monidread.py`,
  `xread.py`, docs or rules.
- Did not run anything, so the selfcheck output and a compile check are for Ali's run. The added markers are `(z)`
  and `(x6)`; the printed count is derived from the `# (x)` markers and will move on its own.
- One deviation worth flagging: `_truncated_wrapper_is_list` keys off the FIRST `"result"` occurrence rather than a
  plain substring test, because a cut row's `text` can contain `"result": [` and would otherwise turn a lost
  tweet read back into a false success.
