# ACP bridge fix report | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (Particle free unavailable 404 fallback). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, scoped ACP bridge fix only.

- [x] `tools/iii-chatgpt/harness-acp-bridge.mjs` fixes and this report

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/harness-acp-bridge.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-acp-pi-report.md`

No other file touched. No live auth files, settings, runtime state, network, installs, builds, or delegates.

## Changes

- Thinking content now reads `block.text` first and falls back to `block.thinking` for `type: "thinking"` blocks.
- Function call blocks now handle `function_id` (also `functionId` and `name` fallback, with empty-string fallback) and call ids from `id`, `function_call_id`, or `call_id`; blocks carrying `function_id`/`functionId` without a type tag are also treated as function calls.
- `emitAssistantEvent` now adds stable `event_id` = `<session_id>-<epoch>-<seq padded to 6 digits>` alongside `session_id`, `seq`, `epoch`, `source`, and `event`.
- T3 model placeholders `default` and `acp-default` (case-insensitive, trimmed) are ignored in `configuredModel`, so model resolution falls through `III_CHATGPT_DEFAULT_MODEL` and then `router::models::list` discovery.
- Offline `--selfcheck` updated (not run) for thinking `block.text` preference and `block.thinking` fallback, function_id frame output, stable `event_id` values, and placeholder-model router discovery assertions via a stub `iii.call`.

## Checks

Not run by this implementer per instruction ("no tests, selfchecks, builds"; orchestrator handles syntax gates). Static review of the edited file only.

## Deviations

- Chose 6-digit zero padding for the `event_id` sequence because the brief specified only `<seq_padded>` with no fixed width.
- No other deviations.
