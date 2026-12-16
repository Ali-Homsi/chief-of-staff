# Fix brief F: report (crash on the bad-argument path)

File touched: `/home/xcreation/cos-agent/cosctl.py` only. Nothing else edited, nothing run (no selfcheck, no
py_compile, per the brief), no git, no bash writes.

M1-M12, M7B and the `usage:` string are untouched, character for character. No existing assertion was relaxed; the new
checks are additive and hang off the existing `(x6)` marker, so the printed case count does not move (it is derived
from the one-letter markers, and `(x6)` already existed).

## F1 (blocker) `x tweet abc --source monid` no longer raises `UnboundLocalError`

- In `run_x`'s paid branch, `text = ""` is now bound immediately after `monid_limits()` and before
  `arg_bad = _monid_arg_refusal(kind, arg)`. `json.loads(text)` below runs on both the paid path and the free-refusal
  path, so on the refusal path it now parses an empty string, which fails cleanly: `_obj` stays `None` and `billed`
  stays `False`.
- Nothing else in the E4 block changed. The refusal path still takes no Monid slot, still never calls the paid
  runner, and still routes as `bad_output` with monidread's own reason, so `--source monid` prints M4 byte for byte
  and `auto` still prints M6.
- The redirect of the payload/`billed` block is unchanged: `payload, cls, msg = _monid_payload(text)` on the paid
  path, `(None, "bad_output", arg_bad)` on the refusal path.
- Note for the reviewer: the function already carried a `text = ""` default just above the whole Monid lane
  (`cosctl.py:716`), so the crash in the brief only bites a path that skips that default. The new binding sits next
  to the branch that consumes it, which is what makes the block locally safe and is what the brief asked for. The
  assertion below is what proves it either way, because it fails if any future edit moves the binding back inside the
  `if`.

## Selfcheck `(x6)`: the assertion that would have caught it

Three checks added right after the existing `(x6)` slot assertions, driving the REAL `run_x`:

- `run_x(["tweet", "abc"], source="monid", monid_runner=<stub>)` with its own `MONID_RL` temp file and its own call
  list. The call is wrapped in `except Exception`, and a raise is turned into the string
  `raised <Type>: <msg>` rather than escaping `selfcheck()` as a traceback. The first check then asserts the return
  value equals `MSG_M4.format(kind="tweet", reason="tweet read needs the numeric id or a status URL")`, so an
  `UnboundLocalError` fails by name.
- The stub that must never run records its call; the second check asserts that list is empty.
- The third check asserts the dedicated `x6c-monid-reads.json` slot file is absent or empty.

The stub returns a valid single-row wrapper (not a bare string) so the paid path would have looked successful had it
been reached, which makes the no-slot and no-call assertions meaningful.

## What I did not do

- Did not touch `monidread.py`, `xread.py`, `state/cold_hunt_helper.py`, docs or rules.
- Did not run anything, so `--selfcheck` and a compile check are for Ali's run.
- Did not reword, reorder or reformat any line fix E wrote, apart from the one added binding and its comment.
