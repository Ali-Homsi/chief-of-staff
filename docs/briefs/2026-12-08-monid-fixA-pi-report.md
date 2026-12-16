# Report: fix A, `monidread.py` (adversarial FAIL round)

Date: 2026-12-08. Implementer: fixer A (implementation sub-agent).
File edited: `/home/xcreation/cos-agent/monidread.py` ONLY. No other file, no docs, no rules, no cosctl.py, no git.
Nothing was run: no selfcheck, no py_compile, no monid CLI (Ali tests).

## B1 (blocker): a failed-but-billed run is never worth a burner read

`_fail()` now stamps the error receipt with `"billed"`: `rec["billed"] = receipt is not None`. So every failure with a
run receipt (any status, with or without `output` and `cost`) is `billed: true`, and only the no-receipt paths
(`_classify_no_receipt` and `not_installed`) are `billed: false`.

Plumbing so the printed payload carries it:
- `_meta()` gains `"billed": bool(rec.get("billed"))` next to `error_class`, so `_failed()` propagates it for free.
- `_main()` prints `{"error": ..., "error_class": ..., "billed": <bool>}` on the failure path, reading it from `meta`;
  the unknown-read refusal and `main()`'s exception handler print `"billed": false` explicitly.
- Success payloads are unchanged (no `billed` key), so the read wrapper is untouched.

`error_class` values are unchanged by B1: a `FAILED` receipt with output still returns `run_failed`, now `billed: true`
(cosctl decides the fallback from `billed`, per the parallel slice).

## B2 (blocker): in-flight statuses are terminal `timeout`

`call_monid` gains a branch before the catch-all: `STARTED`, `RUNNING`, `PENDING`, `QUEUED` return class `timeout`
with `billed: true` and the message
`monid run still <status> after <wait>s, so it may still complete and be billed`. They no longer fall into
`run_failed`, so they never fall back.

## S3 (should-fix): `money` is a terminal class

`ERROR_CLASSES` gains `"money"`. The `_BALANCE_MARKERS` branch of `_classify_no_receipt` now returns
`"money"`, with the message `monid has no balance for this read: <short stderr>` and (no receipt) `billed: false`.
The old comment that said the balance case stays in the fallback group on purpose was wrong and is replaced.
The module docstring's class list now includes `money` and the new `billed` key.

## N9 (nit): a post with `id: 0`

New helper `_tweet_id_of(d)`: `"" if raw is None else str(raw).strip()`, i.e. only `None` and `""` count as missing.
`row_search`, `row_tweet` and `row_user_post` all use it, so `id: 0` maps to the row `"0"` instead of being dropped.

## N10 (nit): `_items_of` list branch

The `items`/`tweets`/`results` branch now returns `[item for item in holder[key] if isinstance(item, dict)]`, matching
the other branches, so junk list entries no longer inflate `bad_rows`.

## selfcheck: new case m12 (letters stay sequential; m11 keeps the refusal-text check)

`m12` asserts:
- `"money" in ERROR_CLASSES`;
- every failure triple carries a known `error_class` AND a `billed` key (checked in one helper, so no failure path can
  drop it);
- no-receipt paths are `billed is False`: `not_installed` (127), `timeout` (124), `auth`, `route_error`, `transport`,
  `bad_output` (rc 0, not a receipt), and `money` from a balance-marker stderr;
- receipt paths are `billed is True` with the expected class: `FAILED` with no output, `FAILED` with output and cost,
  `FAILED` with cost only, `ERROR`, `CANCELLED`, `TIMED_OUT`, `STOPPED`, `BLOCKED`, `COMPLETED` with no output
  (`empty_payload`), provider 500, provider 404 (`route_error`);
- all four in-flight statuses are `("timeout", True)`, so a future edit cannot move them back into the fallback group;
- the PRINTED stdout payload carries `billed: true` and the class (a real `_main(["search", "q"])` run with
  `do_search` temporarily patched and stdout redirected, restored in `finally`).

No existing assertion was weakened or removed.

## Deviations

None from the brief. Two judgement calls inside it:
1. `billed` also travels into `meta` (and therefore into the failure meta dict), because that is the only path from
   `_fail` to the printed payload; it is additive and the success path never prints it.
2. In-flight runs are `timeout` with `billed: true`, exactly as B2 says, and keep the class name `timeout` rather than a
   new class, so cosctl's routing table does not grow.
