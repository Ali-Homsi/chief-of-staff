# Fix A2 report: monidread.py timeout ceiling

File touched: `/home/xcreation/cos-agent/monidread.py` only. No other file edited, nothing run (no selfcheck, no
`py_compile`, no `monid` CLI), no git, no bash writes.

## A2.1 The wait now fits the outer cap

`monid_wait_s`:

- before: `_env_int(env, "COS_MONID_TIMEOUT", 120, 10, 600)`
- after: `_env_int(env, "COS_MONID_TIMEOUT", 60, 10, 90)`

`monid_run_timeout_s` is still `monid_wait_s(env) + 60`, and the 60s of slack was kept (it is the same slack the
call path at `_exec(argv, timeout=wait + 60, ...)` and the `monid run timed out after {wait + 60}s` message use). So
the outer timeout is now default 120 and hard maximum 150 for every env value, including `COS_MONID_TIMEOUT=9999`.

No other constant changed. `COS_MONID_MAX_HOUR` (60, clamp 1..600) and `COS_MONID_MAX_DAY` are untouched.

## A2.2 m7 updated

New expectations:

- `(monid_wait_s({}), monid_run_timeout_s({})) == (60, 120)` (was `(120, 180)`)
- junk / blank / float cases fall back to `60` (was `120`)
- `-5 -> 10` unchanged
- `9999 -> 90` (was `600`)
- `45 -> 45` and run timeout `105` unchanged
- added ceiling assertions: `monid_run_timeout_s({"COS_MONID_TIMEOUT": "9999"}) <= 150` and
  `monid_run_timeout_s({}) <= 150`, both with a message that prints the actual value on failure

No case was deleted and no non-timeout m7 case was touched.

## A2.3 Docstrings

Both docstrings now carry the default, the clamp and the outer cap with the reason:

- `monid_wait_s`: default 60, clamp 10..90, because the run timeout is wait + 60 and cosctl.py caps the read at 150s
  (`MONID_READ_TIMEOUT_S`), and a bigger wait would be killed and misreported as a `timeout`. Says to raise the
  ceiling only together with the outer cap.
- `monid_run_timeout_s`: default 120, max 150, names the 30 + 150 + 60 + 300 = 540 budget under the helper's 600s, and
  says not to raise the plus-60 slack without lowering the wait clamp by the same amount.

## Notes for the reviewer

- `m12` still feeds the literal string `"monid timed out after 180s"` to the failure classifier. It is only an input
  string proving the class is `timeout` with `billed: False`, not a number the module produces, so it was left alone.
  Renaming it to 120s is cosmetic and outside this brief.
- `monid_run_timeout_s` is not referenced by `cosctl.py`; the 150s outer cap lives there and is unchanged here.
