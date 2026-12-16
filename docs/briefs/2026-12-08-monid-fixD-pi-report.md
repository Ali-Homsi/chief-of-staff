# Fix D pi report: helper timeout covers the whole Monid-first stack

File touched: `/home/xcreation/cos-agent/state/cold_hunt_helper.py` only. Nothing run (no selfcheck, no
py_compile per the brief), no git, no bash writes.

## D1 done: `HELPER_READ_TIMEOUT_S` 600 -> 720

Line 73 is now `HELPER_READ_TIMEOUT_S = 720`. The comment block above it (lines 60-72) was rewritten to carry the
full seven-hop table in the brief's style:

- Monid balance probe (`monid balance --json`, monidread.py timeout=60) 60
- the monidread.py subprocess (cosctl `MONID_READ_TIMEOUT_S`) 150
- burner precheck (`xread.py status`) 60
- the pacing sleep inside `acquire_xread_slot` (`COS_XREAD_MIN_GAP_S`, clamp 0..120) 120
- the xread.py read (browser lock wait + fetch) 300
- total 690

It states plainly that 690 < 720 so every documented setting finishes with headroom, that the pre-Monid stack was
gap 120 + xread 300 + 60 = 480 under a 600 cap (which is why 600 was enough then) and that Monid added 210s of hops
in front of the same burner stack, and that the number must be re-checked whenever a hop is added because cosctl now
owns four of the hops (Monid probe budget, Monid read, burner reserve check, pacing sleep) while this file sees none
of them move.

## D2 done: selfcheck case 9 asserts the real stack

Case 9 (now lines 1645-1648) keeps its position and now reads:

```python
        # 9. the helper's read timeout clears the whole Monid-first stack's worst case, hop by hop:
        #    Monid balance probe 60 + monidread 150 + burner precheck 60 + pacing gap 120 + xread 300 = 690
        assert HELPER_READ_TIMEOUT_S >= 60 + 150 + 60 + 120 + 300, HELPER_READ_TIMEOUT_S
```

The case is not deleted and the old burner-only model (`120 + 300 + 60`) is gone.

## Scope check

Only the constant, its comment block and case 9 changed. The three other `HELPER_READ_TIMEOUT_S` uses (the two
`subprocess.run` timeouts at lines 428 and 761 and their two timeout messages at 432 and 763) read the constant and
needed no edit, so nothing else in the file moved. No other constant was changed.

## Reading notes, not changed (as instructed)

- The two timeout messages still say the read "timed out" and name the budget slot; they read fine at 720 and are
  constant-driven, so no drift.
- Nothing else in the file looked wrong for this change. No other constant is flagged.
