# Fixer G report: monidread.py, four should-fix findings plus two nits

File touched: `/home/xcreation/cos-agent/monidread.py` only. Nothing else edited, nothing run (no selfcheck, no
py_compile, no monid CLI, no git).

## G1 `billed` is now derived from the receipt (should-fix, done)

`_meta` no longer reads `rec.get("billed")` alone. It is now:

```python
billed = rec.get("billed") if isinstance(rec.get("billed"), bool) else bool(rec)
```

- `_fail`'s explicit stamp still wins and still agrees (it sets a real bool), so the `_fail` path is unchanged.
- A raw receipt that never went through `_fail` (the shape failures at `do_search`/`do_posts`/`do_tweet` and the
  `_failed()` callers) now prints `billed: true`, because a non-empty receipt dict means the run existed and may have
  been charged.
- `False` only when there is no receipt at all (`receipt=None`, or `{}`).
- Printed payload shape unchanged: `{"error", "error_class", "billed"}`. `ERROR_CLASSES` unchanged.

Docstring of `_meta` restated in those terms so the next reader does not think the key is authority.

m12 additions (the brief's concrete case is the one under test):

- `{"runId":"r9","status":"COMPLETED","cost":{"value":0.0004},"output":{"data":{}}}` through `_meta` directly must be
  `billed: true`.
- Same receipt through `do_search("q", env={}, runner=<stub>)` must be `("bad_output", True)`.
- `_meta` with no receipt and with `receipt={}` must both stay `False`.
- The printed-payload check at the end of m12 still runs, and it still exercises `_main`, so the stdout contract is
  covered as before.

## G2 bare `"402"` dropped from `_BALANCE_MARKERS` (should-fix, done)

Marker list is now `("insufficient balance", "payment required", "wallet balance", "top up", "topup",
"402 payment")`, matching the "words only, never bare numbers" comment directly above it. A distinct phrase keeps the
real HTTP-402 signal catchable without a bare substring match.

m12 additions: `rc=1` with stderr `run 4021 failed` must classify `transport` / `billed False`; `HTTP 402 payment
required` must still classify `money` / `billed False`. The comment on the `money` branch (nothing charged, so no
burner read spent) is still accurate for this path.

## G3 BLOCKED message no longer claims nothing was charged (should-fix, done)

`call_monid`'s BLOCKED branch now returns
`f"monid run was BLOCKED ({which or 'workspace control'})"`, class still `run_failed`, control detail still named, and
a short comment explains why the claim was removed (the receipt path stamps `billed: true` and cosctl appends its own
"already billed" note on the same line). No other refusal message was reworded.

m12 addition: a BLOCKED receipt with `controls[0].controlType = "workspace"` must produce a reason that does not
contain "nothing charged" and does still contain "workspace".

## G4 m11: took option 1, the self-comparison is gone (should-fix, done)

The `missing_here` check (each template searched for inside this module's own source, which contains the table) is
deleted. That check could never fail, so it was pure tautology.

What replaces it: cosctl.py's source is parsed with `ast` (`ast` is now imported at module top, alongside the stdlib
block) and every top-level `MSG_M*` string assignment is collected into `msg_table` by its lowercased suffix. Each
`REFUSAL_TEMPLATES` entry except `M10` is then required to appear inside the matching cosctl entry, both sides passed
through `_norm` so quoting, wrapping and `f"` prefixes cannot hide a reword. That is a real cross-file check: the file
that actually prints the text is the one being held to the reference copy. Two guards: `msg_table` must be non-empty
(so a cosctl that cannot be parsed fails instead of passing vacuously), and the existing placeholder-name table plus
the "a refusal id appeared or vanished" check still run unchanged.

Option 1's risk noted in the brief (dropping the self-comparison weakens coverage) does not apply: the self-comparison
proved nothing. Option 2 was therefore not needed.

Both comments are fixed to describe what is actually proven: the header comment on `REFUSAL_TEMPLATES` and the check's
own comment in `selfcheck` now say m11 compares the table against cosctl's printed assignments, that it is not a
source-vs-itself check, and that `M10` is this module's own note while `M2B`, `M7B` and `M12` live only in cosctl.py
and are covered by no template table here (noted, per the brief, not fixed).

## G5 the 180s ceiling: clamped the fallback to 90 (nit, done)

`call_monid`'s non-numeric-`wait_s` fallback changed from `120` to `90`, with a comment: `timeout` is `wait + 60`, so
90 gives exactly 150 and the cosctl ceiling now holds structurally instead of by luck of callers. All four real
callers already pass `monid_wait_s(env)`; this only closes the unreachable branch.

## G6 the 90 margin is documented (nit, done)

`monid_wait_s`'s docstring keeps the 10..90 clamp and gains one clause: at 90 the inner timeout is exactly 150, equal
to cosctl's outer cap, so at that margin cosctl's kill always wins and the CLI's own timeout classification never runs.
Clamp values unchanged.

## Not changed, on purpose

- `ERROR_CLASSES`, the clamp values, and the printed payload shape.
- Every other refusal message, verbatim (only the BLOCKED one changed, as instructed).
- `cosctl.py` was not touched, including its `MSG_M2B` / `MSG_M7B` / `MSG_M12` strings.
- Nothing was run, so the verification below is by inspection of the edit sites only. Ali runs the selfcheck.

## Risk for the reviewer

- The new m11 depends on cosctl's `MSG_M*` values being plain string literals (they are today: single-quoted and
  implicit-concatenated only). If cosctl ever builds one with a `.format()` or a computed value, m11 fails loudly with
  "no MSG_M* assignment could be parsed", which is the safe direction.
- The new m12 `do_search` case relies on `_empty_payload({"data": {}})` being False so the read reaches the item-shape
  branch; that is how the code reads today.
