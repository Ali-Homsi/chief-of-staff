# Report: fix B5, an empty Monid wallet falls back to the burners

Date: 2026-12-08. Implementer: fixer B5 (implementation sub-agent).
File edited: `/home/xcreation/cos-agent/cosctl.py` ONLY. No other file, no docs, no rules, no `monidread.py`, no
`xread.py`, no helper, no git. Nothing was run: no selfcheck, no py_compile, no monid CLI (Ali tests). One static
read-back only (`ast.parse` in a throwaway python call) to confirm the file still parses.

## B5.1 Floor under the floor (M7) is now a fallback-eligible outcome under `auto`

`monid_precheck` keeps its exact returned text but gained an optional out-param, `seen: dict | None`, in the same
style as `burner_precheck`'s `seen`. It records which refusal this was:

```python
{"class": "floor", "bal": 0.02, "floor": 0.10}     # M7
{"class": "unreadable", "bal": None, "floor": 0.10} # M8
```

It stays empty on a pass. Callers that only read the returned string are unaffected (case (q) is untouched).

`run_x` then routes on that class, not on the text:

- `mode == "monid"` -> return the refusal unchanged (M7), exactly as before.
- `class != "floor"` (i.e. M8, an unreadable balance) -> return the refusal unchanged, in BOTH modes. This is the
  fail-closed rule kept: a floor we could not check could overdraw the wallet, so it is never a fallback.
- `mode == "auto"` + `class == "floor"` -> set `floor_hit`, and synthesise `(None, "money", msg)` where `msg` names
  the balance and the floor. That class then travels the existing single burner path: `burner_precheck` ->
  `acquire_xread_slot` -> `_burner_read` -> `_tag_source(..., "burners-fallback")` -> M9 on a burner refusal.

So exactly one burner read, one burner slot, and the labelled payload, identical to a transport fallback. Nothing
duplicates the fallback code: the floor case joins it.

## B5.2 The floor check itself is unchanged and still free

`monid_precheck()` still runs `monid balance --json` once per paid read, before any slot. The floor outcome leaves
the `else:` branch that owns `acquire_monid_slot`, so a floor refusal records **zero** Monid slots (asserted in the
new case (y1)). The Monid 60/240 limiter file is never written on that path.

## B5.3 An unreadable balance (M8) stays terminal everywhere

Both `auto` and `monid` return M8 with zero burner calls and zero slots (new case (y3) loops both modes). No fallback
is ever taken on a floor that could not be read.

## B5.4 The monidread `money` class follows the same rule

Routing order in `run_x` is now: success -> `timeout` (M5) -> `mode == "monid"` (M12 for `money`, M11 for
`not_installed`, M4 otherwise) -> `billed: true` guard (M6) -> terminal classes (M6) -> one burner read.

`money` is no longer refused in `auto`: it falls through to the same single burner read as the floor case, with the
M2/M2B note (it is a real monidread failure, so the budget line still belongs there). M12 is now printed only for an
explicit monid source. The `billed: true` guard was widened to `cls in FALLBACK_CLASSES or cls == "money"`, so a
wallet failure that somehow carries a run receipt still refuses with M6 instead of spending a burner read.

## B5.5 New constant `MSG_M7B`

```python
MSG_M7B = ('note: Monid balance is ${bal:.2f}, below the ${floor:.2f} floor (COS_MONID_MIN_BALANCE), so this read '
           'used one burner read instead of spending Monid. Top up Monid to use the paid lane again.')
```

`note:` prefix, single-quoted implicit concatenation, no em dashes, no hashtags, 2dp amounts. `MSG_M7`, `MSG_M8`,
`MSG_M12` and M1-M11 are character for character unchanged (monidread's m11, which cross-checks every reference
template against this file, still finds all of them). Because it is a `note:` and not a `refused:`, `main()` exits 0
for a successful floor fallback: the read answered the question, which is the whole point of the decision.

The note is chosen at the print site: `floor_hit is not None` -> M7B, else the unchanged M2/M2B choice.

## Selfcheck

New case group `(y)`, sequential after `(x)`, with `(y1)`-`(y4)` sub-comments (the marker scan
`^\s*#\s*\(([a-z])\)` therefore counts one new letter, no duplicate):

- `(y1)` `auto` + balance 0.02 (floor 0.10, stubbed `monidread.balance_usd`): one burner call, one burner stamp,
  **zero** Monid slots (`MONID_RL` file absent/empty), stderr is exactly `MSG_M7B.format(bal=0.02, floor=0.10)`,
  it starts with `note:` and contains no `refused:`, both amounts at 2dp, payload labelled `burners-fallback`.
  The real `monid_precheck` is left in place on purpose and only the wallet read under it is stubbed, so this tests
  the real routing decision rather than a stubbed one. `monid_runner` asserts it is never called.
- `(y2)` the same balance with `source="monid"`: output equals `MSG_M7.format(bal=0.02, floor=0.10)` exactly, zero
  burner calls, no burner history file, no Monid slot.
- `(y3)` an unreadable balance (`None`) under BOTH `auto` and `monid`: output equals `MSG_M8.format(floor=0.10)`,
  zero burner calls, no burner stamp, no Monid slot.
- `(y4)` a monidread `money` payload (`billed: false`): under `auto` one burner read + one stamp + the
  `burners-fallback` label; under `monid` exactly `MSG_M12.format(reason="no balance")` with zero burner calls.

Every patch (`monid_cli_missing`, `MONID_RL`, `monidread.balance_usd`, `min_balance`, `MONID_READS`) is restored in a
`finally:`, and each sub-case uses its own temp history file, so nothing leaks into other cases.

## Case (r) / the M12 expectation, and what changed

The brief says case (r) pins M7 as terminal under `auto`. In the current file (post-B4) case (r) never exercises the
floor: it stubs `min_balance` to 0.10 and `balance_usd` to 5.0, so its five cases stay on transport/timeout/monid
paths. I left (r1)-(r6) byte-identical and did not weaken any assertion there.

The expectation that really encoded "the wallet is terminal under auto" was the `(x2)` sub-case, which asserted
`out_x2 == MSG_M12.format(reason="no balance")` with zero burner calls. That is the one expectation this brief
overturns, so it is the one I updated: under `auto` the money class now spends exactly one burner read and is
labelled `burners-fallback`, records one burner slot, never prints M12 or M6/M4 wording, and prints the M2-style note.
The `--source monid` half of (x2) still asserts exact M12, unchanged. Nothing else in (x1), (x3), (x4), (x5) was
weakened or removed.

Care taken so no other assertion breaks:

- case (q) calls `monid_precheck` without `seen`, so its returns are byte-identical;
- case (s) pins M7 -> exit 2 by patching `run_x`, so the text and exit mapping are still proven;
- case (w) (missing CLI) and (v) (truncated paid wrapper) are untouched and still pass through the same routing;
- `MONID_ERROR_CLASSES` / `FALLBACK_CLASSES` are unchanged; `money` still is not a transport class, it is routed
  explicitly. Only its comment above `MONID_ERROR_CLASSES` was updated to describe the new routing.

## Deviations

None from the brief's rules. Two implementation notes:

1. The floor decision uses an out-param on `monid_precheck` rather than parsing M7's text in `run_x`, in the same
   style as `burner_precheck(seen=...)`. It keeps one source of truth for the refusal text and avoids a string match
   that a future reword could break.
2. The floor path prints `MSG_M7B` instead of the M2/M2B budget note. Brief item 5 defines M7B as the note for the
   `auto` floor path and gives its exact text (which does not carry the burner budget numbers), so M7B is
   authoritative there; M2/M2B still serve every real monidread failure. Brief item 1's mention of "the M2 note, with
   the reason naming the floor" is satisfied in substance: the reason passed into the fallback names the balance and
   the floor, and it is what a burner refusal would echo in M9.
