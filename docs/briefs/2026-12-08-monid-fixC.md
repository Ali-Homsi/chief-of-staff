# Fix brief C: the `source` key in the shared handoff (slice ii should-fix + nit)

Two files, both small. 15-minute hard cap. Edit ONLY these two files:
`/home/xcreation/cos-agent/xread.py` and `/home/xcreation/cos-agent/state/cold_hunt_helper.py`.

## C1 (should-fix) `xread.py` must write `source` into the handoff

`xread.py:96` writes `{left_before, result, nonce}` with no `source`. `cosctl.py` only re-tags the STDOUT text, so the
helper, which reads the FILE, prints `source: unknown` for every burner read, and the `burners-fallback` tag can never
appear. Brief section 2.3 assumed the key was already in the file.

Fix: add `"source": "burners"` to the payload `xread.py` writes to `state/last-xread.json`, next to `left_before` and
`nonce`. Do not change the nonce logic, the pruning, or the stdout shape.

## C2 (nit) a 0-row read must still name its lane

`state/cold_hunt_helper.py:437` prints `source: unknown` for a 0-row Monid answer, because `load_last_xread`
(`:354`) rejects a payload whose `result` is an empty list. Per D9 / M10 a 0-row answer IS data, and it is the one
case where naming the lane matters most.

Fix: make `load_last_xread(nonce, allow_empty=False)` take that keyword. With `allow_empty=True` it still requires a
matching nonce, a non-future mtime and a list `result`, but accepts the empty list. Then in `run_search_and_filter`,
call it with `allow_empty=True`.

Keep the default `False` so every other caller behaves exactly as today. Do not change the nonce check, the mtime
check, or the rejection of a dict `result` (a `tweet`/`profile` read must still be refused).

Note the expected result: with a matching nonce and `result: []`, the helper prints
`read: 0 rows, source: monid` instead of `source: unknown`.

## Rules

- Edit ONLY `xread.py` and `state/cold_hunt_helper.py`.
- `monidread.py` and `cosctl.py` are owned by parallel fixers. Do not touch them, or docs, or rules.
- Edit/write tools only, no bash writes, no git.
- Do NOT run anything: no selfcheck, no py_compile, no monid CLI, no xread.
- `HELPER_READ_TIMEOUT_S` (600), `COSCTL`, `LAST_XREAD`, `new_nonce`, `group_reply_rows`, `read_error`, `push_cold` and
  the tone-read logic must not change.
- If `cold_hunt_helper.py` has a selfcheck group, add one case for `allow_empty=True` (accepts `[]`, still rejects a
  wrong nonce). Do not weaken an existing assert.
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixC-pi-report.md`. Reply with at most 10 lines.
