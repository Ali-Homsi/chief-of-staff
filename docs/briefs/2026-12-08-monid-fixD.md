# Fix brief D: the helper timeout must cover the whole Monid-first stack

File: `/home/xcreation/cos-agent/state/cold_hunt_helper.py` ONLY. 15-minute cap.

## D1 (blocker, found by the adversarial re-review) `HELPER_READ_TIMEOUT_S` is too small

One helper read is one `cosctl.py x search`, and its true worst case now has SEVEN hops, not four:

| hop | worst case |
|---|---|
| Monid balance probe (`monid balance --json`, monidread.py:740 `timeout=60`) | 60 |
| the monidread.py subprocess (cosctl `MONID_READ_TIMEOUT_S`) | 150 |
| burner precheck (`xread.py status`) | 60 |
| **the pacing sleep inside `acquire_xread_slot`** (`COS_XREAD_MIN_GAP_S`, clamp 0..120) | **120** |
| the xread.py read | 300 |
| **total** | **690** |

`HELPER_READ_TIMEOUT_S` is 600, so a documented `COS_XREAD_MIN_GAP_S=120` plus one burner stamp 1s old plus a Monid
`transport` failure kills the read at 600s with a burner slot already recorded. That is exactly the harm the timeout
exists to prevent.

The pacing sleep was always in the burner path, but before this change the stack was `gap 120 + xread 300 + 60 = 480`
under a 600 cap, which is why 600 was enough. Monid added 210s of hops in front of it.

Fix: raise `HELPER_READ_TIMEOUT_S` to **720**. `690 < 720`, so every documented setting fits with headroom.
Rewrite the comment block above it to show the full seven-hop table (the numbers above, in the same style), and say
plainly that the number must be re-checked whenever a hop is added, because cosctl now owns four of them.

## D2 Update selfcheck case 9

`state/cold_hunt_helper.py:1637` asserts `HELPER_READ_TIMEOUT_S >= 120 + 300 + 60`, which models only the burner lane.
Change it to the real stack and make it name every hop:

```python
assert HELPER_READ_TIMEOUT_S >= 60 + 150 + 60 + 120 + 300, HELPER_READ_TIMEOUT_S
```

with a comment listing the five terms. Do not delete the case.

## Rules

- Edit ONLY `state/cold_hunt_helper.py`.
- Do not touch `cosctl.py`, `monidread.py`, `xread.py`, docs or rules. The other two files are being edited in parallel.
- Edit/write tools only, no bash writes, no git. Do NOT run anything (no selfcheck, no py_compile).
- Nothing else in this file may move. If you believe another constant is wrong, report it, do not change it.
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixD-pi-report.md`. Reply with at most 8 lines.
