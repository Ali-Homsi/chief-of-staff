# Slice S3 report: custom local iii provider worker (provider-openai-siwc) | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S3 only.

- [x] S3 `tools/iii-chatgpt/provider-openai-siwc.mjs` and this report

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/provider-openai-siwc.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s3-pi-report.md`

No other file touched. No settings, runtime files, credentials, or home config read or written. No shell writes, network, installs, commits, pushes, delegates, or test runs. No `--selfcheck` run.

## What was implemented

`provider-openai-siwc.mjs` is an ESM Node.js v22 iii worker for provider id `openai-siwc`, importing only S1 `lib/siwc-auth.mjs`, S2 `lib/siwc-responses.mjs`, Node built-ins, and lazy `iii-sdk` at runtime so `--selfcheck` stays offline and engine-free.

- Engine URL: fixed `ws://127.0.0.1:49134` only; any other `III_URL` is rejected.
- Exports for selfcheck: `resolveEngineUrl`, `buildProviderDeclaration`, `buildRegisterPayload`, `createAbortRegistry`, `createFrameChannel`, `sendFrames`.
- Registers four functions:
  - `provider::openai-siwc::stream`: builds the strict SIWC body with S2, obtains the access token only through S1 `refreshAccessToken`, posts to the fixed official `https://api.openai.com/v1/responses` with `redirect: "error"`, retries at most once after a forced refresh on HTTP 401, streams every S2 `AssistantMessageEvent` as JSON text frames through the SDK `OutputStream` `send`, guarantees one terminal `done` or `error` frame, returns `{ ok: true }`, and always releases abort tracking and closes the writer in `finally`.
  - `provider::openai-siwc::refresh_models`: fetches `https://api.openai.com/v1/models` with `redirect: "error"`, retries once on 401, parses via S2 `parseSiwcModelsCatalog`, reconciles through `router::models::reconcile { provider, token, models }`, returns `{ ok: true, count }` on success and `{ ok: true, count: 0 }` after reconciling `[]` when credentials are missing or reauth is required.
  - `provider::openai-siwc::abort`: aborts the matching in-memory controller and returns `{ aborted: boolean }`.
  - `provider::openai-siwc::on_router_ready`: re-registers with `router::provider::register`, refreshes models, returns `{ ok: true }`.
- Declares `router::provider::register` with `id: "openai-siwc"`, `display_name: "ChatGPT (Official SIWC)"`, `credential_env_var: null`, `credential_optional: true`, `supports_model_listing: true`, fixed official `defaults.api_url`, and `default_models: ["gpt-5.4", "gpt-5.2", "gpt-5.1", "gpt-5"]`; keeps the registration token in memory only.
- Observes `router::on-ready` to the ready handler and runs initial registration with bounded backoff.
- All log lines go through `redactSecrets`; no Authorization header, credential content, raw response body, or token is logged, returned, or placed in error frames. HTTP error frames carry generic sanitized messages, with `error_kind` and `error_details` from S2 classification.
- `--selfcheck`: offline checks for the provider declaration payload, fixed loopback engine URL guard (rejects localhost, non-loopback, wrong scheme, and wrong port), mock channel writer frame ordering and close, and abort registry register/abort/release lifecycle. Zero network I/O, zero engine connection, zero credential reads.

## Overrides applied

- Fixed `ws://127.0.0.1:49134` only, no engine URL override.
- Strict official HTTPS endpoints from S2 constants with `redirect: "error"`; no endpoint overrides.
- No manual credential access; only S1 `refreshAccessToken` on the dedicated official flow.
- Registration token is private in-memory only; no credential or session content is returned or printed.
- Used the actual installed `iii-sdk` v0.28.0 `InitOptions` (`workerName`, `workerDescription`) since `metadata` is not part of that declaration.

## Static checks and selfcheck

Not run by this implementer per instruction. Orchestrator runs:

- `node --check tools/iii-chatgpt/provider-openai-siwc.mjs`
- `node tools/iii-chatgpt/provider-openai-siwc.mjs --selfcheck`

Policy grep terms were checked by reading the written file: no banned backend path, codex reference, bind-all address, or raw token literals are present in `tools/iii-chatgpt/`.

## Deviations

- Brief specified `registerWorker(url, { metadata: { name, runtime, version } })`; actual installed `iii-sdk` v0.28.0 `InitOptions` has no `metadata` field, so the worker uses `{ workerName: "provider-openai-siwc", workerDescription: "..." }` per the real declaration. No other slice files created; no test run, no `--selfcheck` run, no install, no commit, no push.
