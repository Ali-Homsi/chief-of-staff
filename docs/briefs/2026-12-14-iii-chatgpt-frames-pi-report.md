# Frames wire fix report | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task).

- [x] `tools/iii-chatgpt/lib/siwc-responses.mjs` llm-router 1.7.1 frame fixes and this report

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-responses.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-frames-pi-report.md`

No other file touched. No secrets, live auth files, settings, network, installs, delegates, tests or `--selfcheck` runs.

## What changed

- Snapshots now always carry a valid `stop_reason` enum string: the translator initializes `stop_reason` to `"end"` and only switches to `"function_call"`, `"length"`, `"aborted"`, or `"error"` on the terminal frame.
- Thinking content blocks now use `{ type: "thinking", text }` (not `thinking`) for streaming deltas and finalized snapshots.
- Function call content blocks now use `{ type: "function_call", id, function_id, arguments }` (not `name`). `functioncall_start` and `functioncall_end` frames carry only the schema `partial` snapshot; `functioncall_delta` keeps `{ type, id, delta }`. OpenAI Responses outgoing request items still use the API-specific `name` field, encoded through the tool name map.
- Outgoing message mapper reads `function_id`/`functionId` on function call blocks and emits OpenAI `name`, recognizes function call blocks carrying `function_id` without a type tag, and skips `thinking`/`redacted_thinking` blocks so their `text` is not replayed as visible `output_text`.
- Error frames now emit a full llm-router `AssistantMessage` under `error`: `{ role: "assistant", content: [], stop_reason: "error", model, provider, timestamp, error_kind, error_message, error_details? }`, with model, provider, and timestamp from the translator context.
- Offline `--selfcheck` assertions updated: mapper reads `function_id` and skips thinking blocks; start snapshot uses `"end"`; function call blocks carry `function_id` and no `name`; start/end frames use schema fields; thinking blocks use `text`; error frames carry the full assistant message shape. Not run.

## Deviations

- The named report file did not exist yet, so it was created with the single progress checkbox.
- `lib/siwc-responses.mjs` was the only source file edited per scope. No other source file was changed.
