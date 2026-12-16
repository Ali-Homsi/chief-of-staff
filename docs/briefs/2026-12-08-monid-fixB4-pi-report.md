# Report: fix B4, `cosctl.py` (billed/money routing + `--source` anywhere)

Date: 2026-12-08. Implementer: fixer B4 (implementation sub-agent).
File edited: `/home/xcreation/cos-agent/cosctl.py` ONLY. No other file, no docs, no rules, no `monidread.py`, no
`xread.py`, no helper, no git. Nothing was run: no selfcheck, no py_compile, no monid CLI (Ali tests).

## B4.1 (blocker) `billed: true` never falls back

`run_x` now carries a `billed` local, initialised `False` (so a missing key means `False`: burner lane, older output,
non-JSON text) and set from the parsed payload after `monid_call`/`_monid_payload`:

```python
try:
    _obj = json.loads(text)
except (TypeError, ValueError):
    _obj = None
if isinstance(_obj, dict):
    billed = _obj.get("billed") is True
```

`_monid_payload`'s three-value contract is unchanged (no caller changed, no signature change), because the flag only
exists on a failure object and `run_x` already has the raw text.

Routing order after the parse is now: success -> `timeout` (M5) -> `money` (M12) -> `mode == "monid"` (M11/M4) ->
new billed check -> terminal check -> fallback. The new check sits exactly where the brief asks:

```python
if billed is True and cls in FALLBACK_CLASSES:
    return MSG_M6.format(kind=kind, reason=f"{msg}; the monid run was already billed")
```

`MSG_M6` itself is untouched character for character (monidread's m11 compares against it); the billing reason is
appended at the call site only. A `billed: true` payload therefore records zero burner slots. A `billed: false`
transport failure still falls through to the unchanged one-burner-read fallback.

## B4.2 (should-fix) `money` gets its own refusal

New `MSG_M12`, single-quoted implicit concatenation, `refused:` prefix, no em dashes:

```
refused: Monid has no balance for this read ({reason}). Nothing was charged; top up Monid, or set
COS_XREAD_SOURCE=burners on purpose.
```

It is routed before the `mode == "monid"` branch, so both `auto` and `--source monid` print M12 instead of M6/M4.
M1-M11 are unchanged. The old comment above `MONID_ERROR_CLASSES` said `money` "stays a truthful refusal" without
naming which one; it now says `run_x` routes it to M12 before the generic M6.

## B4.3 (should-fix) `--source` anywhere after the kind

The trailing-pair strip is replaced by a left-to-right scan of the whole argument list:

- `--source <v>` is dropped as a pair and `--source=<v>` as one token, wherever they sit;
- only when `<v>`.strip().lower() is in `SOURCES`, so `x search "getting --source right"` and
  `--source=bogus` still reach the read as literal query text (B's rule kept);
- the remaining tokens keep their original order and are joined with one space, so `search a --source monid b`
  sends `a b`;
- the first real flag wins; `resolve_source` is unchanged, so M1 still refuses an unknown value that came from
  `COS_XREAD_SOURCE` or the `source=` parameter.

`x status` goes through the same strip, so `x status --source=burners` reports that mode with an empty arg.

## Selfcheck: new case group (x), five letter-adjacent sub-cases

Marker letters stay sequential: the group is written `# (x) ...` with `(x1)`-`(x5)` sub-comments, so the derived
case count still comes out of the same `^\s*#\s*\(([a-z])\)` scan (no duplicate letter, no drift).

- `(x1)` monid stub `{"error":"x","error_class":"run_failed","billed":true}` under `auto`: output is M6 and contains
  `Monid search failed (x; the monid run was already billed)`; the burner stub was never called; the burner history
  file holds no stamp. Also asserts `"billed" not in MSG_M6`, so a future edit cannot move the reason into the
  shared template.
- `(x2)` `{"error":"no balance","error_class":"money","billed":false}` under `auto`: output equals
  `MSG_M12.format(reason="no balance")` exactly, contains neither M6's nor M4's wording, zero burner calls, no
  burner stamp; the same payload under `source="monid"` is also M12 (not M4).
- `(x3)` `{"error":"x","error_class":"transport","billed":false}` under `auto`: exactly one burner call, one burner
  stamp, and the payload is labelled `"source": "burners-fallback"` (behaviour identical to today).
- `(x4)` `["search","--source","burners","coding agent"]` reaches the burner stub with `arg == "coding agent"` and the
  payload carries `"source": "burners"`.
- `(x5)` `["search","a","--source","monid","b"]` reaches the Monid stub with `arg == "a b"`; `--source=bogus` mid
  query stays in the text (`a --source=bogus b`) and `auto` still runs, so an unknown value never silently switches
  the lane.

All of the group's `monid_precheck` / `monid_cli_missing` / `MONID_RL` patches are restored in a `finally:`, and each
sub-case uses its own temp history file, so no state leaks into other cases. Every existing assertion (including B's
hijack case in `(o)` and the `(w)` M11 case) is left as it was; nothing was weakened or removed.

## Deviations

None from the brief. Two implementation notes inside it:
1. `billed` is read by re-parsing the payload text in `run_x` rather than by widening `_monid_payload`, exactly as the
   brief prefers ("keep its three-value contract").
2. The `money` route sits after the `timeout` route and before the source branch; a future `timeout` payload can
   never be reclassified as money because the classes are disjoint.
