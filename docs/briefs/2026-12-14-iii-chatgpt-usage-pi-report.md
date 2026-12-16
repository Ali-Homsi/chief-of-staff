# Implementer report: usage normalization fix | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent. Brief: `docs/briefs/2026-12-14-iii-chatgpt.md` (usage fix only).

- [x] Fixed `tools/iii-chatgpt/lib/siwc-responses.mjs` usage normalization and offline assertions

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-responses.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-usage-pi-report.md`

## Changes

- `emptyUsage()` now returns llm-router Usage keys `input`, `output`, `cache_read`, `cache_write`, `reasoning` at 0, with no `cost_usd` and no `total_tokens`.
- `mapUsage()` reads OpenAI `input_tokens`, `output_tokens`, `input_tokens_details.cached_tokens`, `output_tokens_details.reasoning_tokens`, emits `input`, `output`, `cache_read`, `cache_write` (0 when absent), and `reasoning`, includes `cost_usd` only when a valid non-negative number is present, and drops the unused `total_tokens` computation.
- Offline assertions at the SSE translator check now verify both the `usage` frame and `done.message.usage` use the llm-router keys, default absent cache_write/reasoning/cache_read to 0, omit `cost_usd`, and contain no `total_tokens`.

## Deviations

None. Static checks were not run per implementer instructions. No other files or changes.
