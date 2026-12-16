# Review brief: slice (ii), the cold-reply helper

Read-only review. Do NOT edit any file. Do NOT run anything (no selfcheck, no py_compile, no python, no git).

## What to review

`/home/xcreation/cos-agent/state/cold_hunt_helper.py` (1,963 lines). Only the changed places matter, but judge them in
their real context:

1. `run_search_and_filter`: its timeout message now says `X read timed out after {HELPER_READ_TIMEOUT_S}s` instead of
   `burner read timed out after`, and one line was added right after the full-file load:
   `print(f"[{source_tag}] read: {len(rows)} rows, source: {(full or {}).get('source') or 'unknown'}")`.
2. `replies_check`: its timeout message now says `stopped: X read timed out after ...`.
3. The module docstring: one sentence saying the full read now comes from `monidread.py` or `xread.py` and both write
   `state/last-xread.json` with the same nonce.
4. A new self-check case `5b.` in the file's last selfcheck group: a payload
   `{"nonce": "n1", "source": "monid", "kind": "search", "result": [<one mapped row>]}` written to a temp `LAST_XREAD`
   must be accepted by `load_last_xread("n1")`, and the same payload with `nonce: "n0"` must be rejected.

Spec: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` section 9 (the exact T3 scope) and
section 3.2 (the payload shape). Rules: `rules/RULES.md` sections 18-19, `rules/cold-reply-search.md` sections 7, 13
and 14.

## What to check, in priority order

1. **Nothing else changed.** T3 was explicitly scoped to those four things. `HELPER_READ_TIMEOUT_S` (600), `COSCTL`,
   `LAST_XREAD`, `new_nonce`, `group_reply_rows`, `read_error`, `push_cold`, the tone-read logic and every other message
   string must be untouched. Any drift is a FAIL.
2. **The new print cannot crash.** It runs after `full = load_last_xread(nonce)` and after `rows` is bound. Check the
   exact order: an exception there would kill a read that was already paid for. Also check it cannot print a secret or a
   full post body.
3. **The nonce assert is real.** It must monkeypatch `LAST_XREAD` through `globals()`, restore it in a `finally:`, use a
   temp path, and actually assert both directions (accept n1, reject n0). A test that would pass with the check
   removed is a FAIL.
4. **The helper still consumes the shared handoff correctly.** `load_last_xread` requires a nonce match, a non-future
   mtime and a non-empty list `result`. Monid writes `{"left_before": None, "source": "monid", "kind": ..., "nonce":
   ..., "cost_usd": ..., "run_id": ..., "result": [...]}`. Confirm every field it now reads exists on that shape, and
   that a `tweet`/`profile` read (a dict result, not a list) is correctly NOT accepted as a full-list handoff.
5. **Wording honesty.** The strings must not still claim "burner" on a path Monid may have served, and must not claim a
   read happened when it did not.
6. **The tone-read path still works on the Monid lane**: `replies_check` builds
   `(conversation_id:A OR conversation_id:B ...) filter:replies`. That operator is verified to work on Monid's
   `/twitter.search` (do not dispute it), so check the code passes it through unchanged.

## Output

Every finding: `file:line`, severity (blocker / should-fix / nit), and the concrete input or state that breaks. Anything
you cannot pin to a concrete case goes in "unverified suspicions", never in FAIL. End with exactly one line:
`VERDICT: PASS` or `VERDICT: FAIL`. Cap the answer at 30 lines, no preamble. 15-minute hard cap.
