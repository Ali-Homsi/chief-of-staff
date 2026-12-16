# Router binding and error-frame fix report | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task).

- [x] `tools/iii-chatgpt/provider-openai-siwc.mjs` router/error fixes and this report

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/provider-openai-siwc.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-router-pi-report.md`

No other file touched. No secrets, settings, live auth files, network, installs, delegates, tests or `--selfcheck` runs. Only `node --check tools/iii-chatgpt/provider-openai-siwc.mjs` was run and passed.

## What changed

- `buildRegisterPayload` now sends the stored binding as `token` for re-register; the first declare omits it. The response field `registration_token` is read and persisted.
- Added dedicated user-local binding persistence at `~/.config/iii-chatgpt/provider-openai-siwc.router-binding.json` (or `III_CHATGPT_CONFIG_DIR`), mode `0600`, inside the private `0700` config dir via atomic temp file + `fsync` + `chmod` + `rename`. The token is only used in the fixed local router `router::provider::register` / `router::models::reconcile` payloads through the SDK; it is never logged, returned, or sent anywhere else.
- Binding load fails closed on symlink/non-regular file, unreadable file, wrong schema/version/provider, or invalid token. Missing binding tries first declare; router binding rejection (mismatch or already bound) fails closed without retrying and logs fixed safe messages only. Persist failure fails closed. Router/registration errors are logged as fixed text plus a sanitized error code, never raw error messages.
- `resolveAbortKey` uses `input.request_id` first, then `input.resolution_key`, then `input.session_id`; abort registration and release use that key.
- `makeErrorFrame` now emits a full valid assistant message: `{ type: "error", error: { role: "assistant", content: [], stop_reason: "error", model, provider, timestamp, error_kind, error_message, error_details? } }`. `normalizeErrorFrame` upgrades translator-originated error frames on the provider writer boundary so all emitted error frames carry `model`, `provider`, timestamp, role, empty content, and `stop_reason`.
- Offline `--selfcheck` assertions were updated for the `token` register field, binding path/parser validation, abort-key precedence, full error frame shape, and error-frame normalization. Not run.

## Deviations

- `lib/siwc-responses.mjs` is out of scope, so its translator error frames are normalized at the provider send boundary instead of editing S2.
- Binding file name chosen as `provider-openai-siwc.router-binding.json` under `resolveConfigPaths().configDir`.
