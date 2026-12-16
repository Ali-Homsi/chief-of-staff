# Option B review fix 1 | bridge slice report

Date: 2026-12-14 (Damascus)

## Files

- `grok_bridge.py` (only implementation file)
- `docs/briefs/2026-12-14-option-b-cold-bundle-fix1-bridge-pi-report.md` (this report)

## Changed functions

- `_bundle_result_problem`: now requires exact `source == "grokbot-x-api"` and returns safe messages only; a failed run (`ok` not `True`) no longer echoes `res["error"]` or any raw exception/error text.
- Added pure `_bundle_parent_count`: counts normalized `parents` lists (including `[]`), raw `parents.data` lists, top-level `data` lists, and single data objects (singleton dicts) as one row. Rejects missing collections, non-list/non-object shapes, empty singleton objects, malformed `parents` envelopes, and ambiguous results that carry both `parents` and top-level `data`. Never calls `.get` on a list or `len(None)`.
- Added pure `_bundle_thread_count`: requires `threads` to be a JSON object (empty map allowed) instead of silently printing 0 for missing or malformed threads.
- `cold_bundle_cmd` `--wait` path: validates collections safely after the result problem check, prints a fixed safe refusal and returns 3 on bad collections, and prints counts from the helpers.
- `_cold_bundle_selfcheck`: kept the `ok_wait` fixture valid with exact source `grokbot-x-api`, `parents: []`, and `threads: {}`; added coverage for every supported parent collection shape (normalized list, empty list, raw `parents.data` list and empty list and singleton, top-level `data` list and empty list and singleton), missing/malformed/ambiguous collections, missing/malformed threads, exact source (missing, empty, wrong lane, trailing whitespace), id and kind mismatch, failed-run raw error suppression, and waiter error path. Corrected the wait selfcheck send counter to assert exactly one send per wait invocation (no resubmit).

## Assumptions

- "Reject missing or ambiguous collections safely" applies to the parents collection and the `threads` map in a `--wait` bundle result; both are required by the shared wire contract.
- A singleton top-level or `parents.data` object is a single parent row; an empty `{}` data object is treated as malformed rather than a row.
- Normalized `parents` with a sibling `includes` map remains valid; having both `parents` and top-level `data` is ambiguous and rejected.

## Deviations

None from the requested scope. No changes outside `grok_bridge.py` and this named report. No tests, selfchecks, live actions, X/dashboard operations, secrets, or git commands were run.

## Gate status

- Syntax check: `python3 -B` AST parse of `grok_bridge.py` passed.
- Offline selfcheck: not run by implementer, per rules. `python3 cosctl.py --selfcheck` remains for Ali/orchestrator and must not be claimed as passed.
- Entry-point routing: left to orchestrator per brief.

## Unresolved risks

- Selfcheck coverage is by inspection only until Ali/orchestrator runs `python3 cosctl.py --selfcheck`; this includes the broadened collection-shape cases and the corrected send-count assertion.
- If the Grok routine emits a valid normalized `parents` list alongside an unrelated top-level `data` key, the wait path will refuse it as ambiguous by design. The shared contract does not use that shape.
