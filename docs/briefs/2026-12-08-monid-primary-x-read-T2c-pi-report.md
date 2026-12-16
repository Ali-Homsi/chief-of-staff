# T2c report: monid_call honours its runner seam

Finding fixed: `monid_call(kind, arg, *, runner=None)` accepted `runner` and ignored it, so any selfcheck stub still
spawned a real `monidread.py` process (a real paid Monid read). It now honours the seam the same way `_burner_read` does.

## Exact lines added

File: `/home/xcreation/cos-agent/cosctl.py`, inside `def monid_call`, immediately after the nested `_fake` helper and
immediately before the `try:` that calls `subprocess.run` (lines 366-369):

```python
    # The seam exists so an offline selfcheck (and only that) can never spawn a real paid read.
    if runner is not None:
        return str(runner(kind, arg))
```

Nothing else in `monid_call` changed: the docstring, `_fake`, the `subprocess.run` call, and the
`TimeoutExpired`, `OSError` and empty-stdout branches are byte for byte as they were.

## Redundant selfcheck monkeypatch: still there, left alone

Yes, T2b's selfcheck-only patch over `monid_call` is still in place and was not touched. It is at
`/home/xcreation/cos-agent/cosctl.py` lines ~960-989 in the routing matrix case:

- `real_monid_call = globals()["monid_call"]` (line ~960), restored by `globals()["monid_call"] = real_monid_call` at line ~1160.
- `globals()["monid_call"] = _monid_seam` (line ~984), where `_monid_seam` returns a loud diagnostic
  `{"error": "selfcheck: monid_call got no runner from run_x", "error_class": "bad_output"}` payload when the seam
  arrives as `None`, otherwise delegates to `str(runner(kind, arg))`.

It is now redundant twice over (the real seam works, and `_monid_seam` re-implements it), but it is harmless: the
returned payload still proves `run_x` passes `monid_runner` down, and nothing can spawn a real process either way. No
selfcheck case body was edited, per the brief. Reviewers can decide whether to drop it in a later slice.

## Verification

Read-only review only, as instructed: nothing was run (no selfcheck, no py_compile, no python, no monid CLI).
