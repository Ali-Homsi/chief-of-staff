# Fix brief A: monidread.py (adversarial FAIL)

Read-only reference: `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-primary-x-read.md` sections 3.1, 4, 7.2.
File to edit: `/home/xcreation/cos-agent/monidread.py` ONLY. 15-minute hard cap.

The adversarial reviewer FAILED the change on these, all in this file. Fix exactly these, nothing else.

## B1 (blocker) A failed-but-billed run must never be worth a burner read

Spec section 4: `run_failed` means "a receipt with status in FAILED|ERROR|CANCELLED **and no output**".
Today a receipt `{"runId":"r1","status":"FAILED","output":{"data":{"items":[...]}},"cost":{"value":0.0004}}`
becomes class `run_failed`, which cosctl puts in the fallback group, so `auto` spends a burner read on a run that
was already billed.

Fix: the error payload every failure prints gains one boolean, `"billed"`, meaning "a monid run receipt existed, so
this may already have been charged". Exact shape after the fix:

```json
{"error": "<message>", "error_class": "<class>", "billed": true|false}
```

Rules for it:
- `billed: true` whenever a receipt exists for the run (any status), i.e. whenever `receipt is not None` on the
  failure path. A failed run with `output` and/or `cost` is still `billed: true`.
- `billed: false` only for the no-receipt path (`_classify_no_receipt`) and for `not_installed`.

Keep `error_class` values from section 7.2 unchanged except where this brief says otherwise.

## B2 (blocker) In-flight statuses must not fall back

`STARTED`, `RUNNING`, `PENDING`, `QUEUED` (what `monid run -w 10` prints while the run is still in flight) currently
become class `run_failed` and fall back. A run still in flight may complete and bill.

Fix: classify those four as `timeout` (terminal, and its message already says the run may still be billed), with
`billed: true`.

## S3 (should-fix) Insufficient balance is money, not transport

`_classify_no_receipt` maps `_BALANCE_MARKERS` to `run_failed`, which falls back and spends a burner read. Spec
section 4: balance trouble is terminal.

Fix: add a new error class `money` to `ERROR_CLASSES` and return it for the balance-marker branch, with
`billed: false` and a message that names the problem plainly (`monid has no balance for this read` plus the short
stderr). Terminal, never a fallback.

## N9 (nit) A post with `id: 0`

`str(item.get("id") or "")` turns `0` into `""` and drops the row. Spec 3.1 says `str()`. Fix by testing against
`None`/`""` explicitly rather than using `or`, in `row_search`, `row_tweet` and `row_user_post`.

## N10 (nit) `_items_of` list branch passes junk through

The `items`/`tweets`/`results` branch returns `list(holder[key])` unfiltered while its other branches check the item
type. Filter to `dict` items there too, so `bad_rows` counts real rows.

## Also update `selfcheck()`

- m11 (or a new case, your call, keep the letters sequential) must assert that every failure payload carries the
  `billed` key and that `money` is one of `ERROR_CLASSES`.
- Keep every existing case passing. Do not weaken an assertion.

## Rules

- Edit ONLY `monidread.py`. Do not touch `cosctl.py`; a parallel slice handles it. Do not touch docs or rules.
- Edit/write tools only, no bash writes, no git. Do NOT run anything: no selfcheck, no py_compile, no monid CLI.
- If a fix conflicts with a frozen string from brief section 6, the string wins for its wording and the class/billed
  change is still applied.

When done write `/home/xcreation/cos-agent/docs/briefs/2026-12-08-monid-fixA-pi-report.md` (each finding letter, the
exact change, and any deviation). Reply with at most 12 lines.
