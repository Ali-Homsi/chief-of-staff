# Fix brief F: a crash on the bad-argument path in cosctl.py

File: `/home/xcreation/cos-agent/cosctl.py` ONLY. This is SMALL. 10-minute cap.

## F1 (blocker) `x tweet abc` raises `UnboundLocalError`

`cosctl.py:745-768` (fix E, item E4):

```python
            arg_bad = _monid_arg_refusal(kind, arg)
            if arg_bad is None:
                ok, err = acquire_monid_slot(...)
                ...
                text = monid_call(kind, arg, runner=monid_runner)
            if arg_bad is not None:
                payload, cls, msg = (None, "bad_output", arg_bad)
            else:
                payload, cls, msg = _monid_payload(text)
            # ...
            try:
                _obj = json.loads(text)          # <-- runs on BOTH paths, but `text` is only bound on one
            except (TypeError, ValueError):
                _obj = None
```

`text` is assigned only inside `if arg_bad is None`. On the bad-argument path it is unbound, so `json.loads(text)`
raises `UnboundLocalError` and `x tweet abc --source monid` crashes with a traceback instead of printing the M4
refusal. E4's own selfcheck case (x6) cannot catch this because it stubs `run_x`'s collaborator, not `text`.

Fix: bind `text = ""` at the top of the block (before the `if arg_bad is None:`), so the parse is always safe and an
empty string simply yields `_obj = None` with `billed` staying False. Keep every other line of E4 as it is: the
bad-argument path must still take no slot and still print M4 byte-identically.

Add to selfcheck case (x6): call the REAL `run_x(["tweet", "abc"], source="monid", monid_runner=<stub that must never
be called>)` and assert it returns the M4 text, records no Monid slot, and does not raise. That is the assertion that
would have caught this.

## Rules

- Edit ONLY `cosctl.py`.
- Edit/write tools only, no bash writes, no git. Do NOT run anything.
- M1-M12, M7B and the `usage:` string must stay byte-identical. Do not touch anything E just wrote apart from the
  binding and the added assertion.
- HARD 10-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixF-pi-report.md`. Reply with at most 6 lines.
