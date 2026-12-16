# Fix brief G: monidread.py, four findings from the half-1 re-review

File: `/home/xcreation/cos-agent/monidread.py` ONLY. 15-minute cap. Logic + comments, no new features.

## G1 (should-fix) `billed` must be derived from the receipt, not read off a key only `_fail` sets

`monidread.py:769-771` (`_meta`) does `"billed": bool(rec.get("billed"))`, but only `_fail` ever stamps that key. The
shape failures at `:819-826`, `:884-889` and `:912-916` build their meta through `_failed()`/`_meta()`, so a real,
possibly charged run can print `billed: false`.

Concrete: receipt `{"runId":"r9","status":"COMPLETED","cost":{"value":0.0004},"output":{"data":{}}}` on a `search`
yields `bad_output` with `billed: false`, though a receipt came back.

Fix: in `_meta`, compute `billed` as `True` whenever `rec` is a non-empty dict (a receipt exists, so it may have been
charged), and only `False` when there is no receipt at all. Keep `_fail`'s explicit stamp working; if both exist they
must agree. Do not change the printed shape (`{"error", "error_class", "billed"}`).

Extend m12 with the concrete case above: that receipt shape must produce `billed: true`.

## G2 (should-fix) `_BALANCE_MARKERS` has a bare number

`monidread.py:96` lists `"402"` while the comment two lines above says "Words only, never bare numbers". Input: `rc=1`
with stderr `run 4021 failed` classifies as `money`, so under `auto` a burner read is spent and under `--source monid`
Ali is told his wallet is empty when it is fine.

Fix: drop the bare `"402"` token and keep only the words. If a real HTTP-402 signal needs catching, it must come from a
distinct phrase (for example `"402 payment"`), never a bare substring. Add the `4021` case to the selfcheck.

## G3 (should-fix) the BLOCKED message contradicts its own `billed` flag

`monidread.py:713`: the message says "nothing charged", but the receipt path stamps `billed: true`, and cosctl then
appends `; the monid run was already billed` at its call site, so one line reads "…nothing charged; the monid run was
already billed".

Fix: remove the "nothing charged" claim from the BLOCKED message (the flag carries that information now). Keep the
class `run_failed` and the `(workspace control)` detail. Do not reword any other message.

## G4 (should-fix) m11's monidread half is a tautology and its comment lies

`monidread.py:1345-1347` searches for each `REFUSAL_TEMPLATES` value inside `inspect.getsource(monidread)`, which
contains the literal table itself, so any rewording still passes. Comments at `:69-71` and `:1330` still frame it as a
cross-file check.

Fix, in this order of preference:
1. Make it meaningful: compare the templates this file holds against the ones cosctl actually prints, by extracting the
   `MSG_M*` assignments from `cosctl.py` source and requiring each `REFUSAL_TEMPLATES` entry to appear there (the
   `missing_cos` half already does this, so the fix is to make that the real check and delete the self-comparison).
2. If dropping the self-comparison weakens coverage, keep it but retitle it honestly as "the table is internally
   consistent" and fix both comments to stop claiming a cross-file proof.

Whatever you choose, the comment must describe what the check actually proves. Note in your report which option you took.
Also note (do not necessarily fix) that `M2B`, `M7B` and `M12` live only in `cosctl.py` and are in no template table.

## G5 (nit) the unreachable 180s ceiling

`monidread.py:676`: `call_monid`'s internal default `wait = 120` gives `timeout=180 > 150` if a caller passes a
non-numeric `wait_s`. Unreachable today. Fix by clamping the fallback to 90 so the 150 ceiling holds structurally, or say
in the report why it is better left alone.

## G6 (nit) no slack at `COS_MONID_TIMEOUT=90`

`monidread.py:141-147`: at 90 the inner timeout is exactly 150, equal to cosctl's outer cap, so cosctl's kill always
wins and the CLI's own timeout classification never runs. Leave the clamp at 90 (it satisfies `<= 150`) but say so in
the docstring in one clause, so the next reader knows the outer cap wins at the margin.

## Rules

- Edit ONLY `monidread.py`.
- Edit/write tools only, no bash writes, no git. Do NOT run anything.
- Do not reword any refusal message other than the BLOCKED one in G3.
- `ERROR_CLASSES`, the clamp values, and the printed payload shape stay as they are.
- HARD 15-MINUTE CAP.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixG-pi-report.md`. Reply with at most 10 lines.
