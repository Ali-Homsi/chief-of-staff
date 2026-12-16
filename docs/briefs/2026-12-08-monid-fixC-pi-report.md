# Fix C report: the `source` key in the shared handoff

Both items done. Only `xread.py` and `state/cold_hunt_helper.py` were edited. `monidread.py`, `cosctl.py`, docs and
rules were not touched. Nothing was run (no selfcheck, no py_compile, no monid CLI, no xread).

## C1 (should-fix): `xread.py` now writes `source` into the handoff

`xread.py` main(), the `save_full(...)` call only. The payload is now:

```python
save_full({"left_before": left, "result": res, "source": "burners",
           "nonce": os.environ.get("COS_XREAD_NONCE")})
```

Everything else in the file is unchanged: the nonce logic, the pruning/reserve checks, `slim()`, the atomic write and
the capped 12000-char stdout shape (`{"left_before", "result"}`) all stay exactly as they were, so cos.py's parser is
untouched. The helper reads the FILE, so `source: burners` and the `burners-fallback` tag can now appear.

## C2 (nit): a 0-row read names its lane

`state/cold_hunt_helper.py`, `load_last_xread(nonce: str, allow_empty: bool = False)`:
- accepts `allow_empty=True` in the signature, default stays `False` so every other caller behaves as today
  (`cold_hunt_helper.py:760`, the replies/tone read, still uses the default and still refuses an empty read);
- the acceptance line is now `if not isinstance(rows, list) or (not rows and not allow_empty): return None`, so a
  non-list `result` (a `tweet`/`profile` read, i.e. a dict) is still refused in both modes;
- the nonce check, the future-mtime check, the dict check and the atomic-read path are unchanged;
- the docstring gained one sentence on the empty-list case (D9/M10).

`run_search_and_filter` now calls `load_last_xread(nonce, allow_empty=True)`. With a matching nonce and
`result: []` the helper keeps `full`, takes `rows = []` from the file and prints
`read: 0 rows, source: monid` (or `source: burners`) instead of `source: unknown`.

Selfcheck group 5 gained case 5c inside the same `LAST_XREAD` swap/finally: `allow_empty=True` accepts
`{"nonce": "n2", "source": "monid", "result": []}` with `result == []`; the same payload is refused by the default
call; a wrong nonce (`n1`) with `allow_empty=True` is refused; and a dict `result` under a matching nonce is refused
even with `allow_empty=True`. No existing assert was weakened.

## Verification

Not run, per the brief (Ali tests). All other strings, timeouts (`HELPER_READ_TIMEOUT_S` 600), `COSCTL`,
`LAST_XREAD`, `new_nonce`, `group_reply_rows`, `read_error`, `push_cold` and the tone-read logic are unchanged.

Expected gate output once Ali runs the selfcheck: group 5 passes, including 5c.
