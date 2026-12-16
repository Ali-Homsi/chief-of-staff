# Planner Brief: Add `iii` Native Harness as a New T3 Code ACP Provider Backed by Official OpenAI SIWC (ChatGPT Subscription)

Date: 2026-12-14 (Damascus)
Planner: `gemini-4-neon` (read-only research + planning)
Target host: `xvps` (Debian Linux `x86_64`, user `xcreation`, uid `1001`, headless VPS)
Scope authorization: One-time exception approved by Ali for user-local `iii` installation, official OpenAI Sign in with ChatGPT (SIWC) open-source token-sharing integration, required briefs, and adding ONLY a new T3 Code provider.
Out of scope: X work, changes to existing T3 Code providers, system-wide root/OS changes, service exposure or SSH/port tunneling, test runs, live service launches during implementation, or secret handling by agents.

---

## 1. Executive Decision & Feasibility Assessment

### 1.1 Minimum Viable Official Architecture
The minimum viable, 100% official route is a user-local `iii` stack on `127.0.0.1` running the **native `iii` Harness** (`harness` + `session-manager` + `context-manager` + `llm-router` + `state` + `queue` + `configuration` + `secrets`), paired with:
1. A small, local Node.js v22 `iii-sdk` provider worker (`provider-openai-siwc`) implementing the official **OpenAI Sign in with ChatGPT (SIWC) open-source token-sharing protocol** against `https://auth.openai.com` and `https://api.openai.com/v1/responses` (`store: false`, `stream: true`).
2. A thin, local Node.js v22 `iii-sdk` bridge worker (`harness-acp-bridge`) adapting `iii-acp`'s external-brain contract (`<ns>::run`, `<ns>::stop`, `<ns>::on-agent-event`) onto native `harness::send`, `harness::stop`, `harness::status`, `session::on-message-updated`, and `harness::on-turn-completed`.
3. Stock prebuilt `iii-acp` (stdio JSON-RPC server) registered in T3 Code v0.1.7 as a **single new local ACP provider instance** (`providerInstances.iiiChatgpt`) using T3 Code's built-in `driver: "acpRegistry"` with `config.source: "local"`.

### 1.2 Hard Exclusions (Why Stock `provider-openai` and `provider-openai-codex` Are NOT Used)
- **Banned: `provider-openai-codex` / Codex CLI / `~/.codex/auth.json`:** Explicitly excluded by Ali and by policy. Uses undocumented Codex backend endpoints / device flow / borrowed Codex credentials. Never install, reference, or wrap it.
- **Unsuitable for SIWC: stock `iii-hq/workers/provider-openai`:** Verified from `provider-openai/src/request.rs` and `provider-openai/src/discovery.rs`:
  - Sends `prompt_cache_retention: "24h"` and `max_output_tokens` on Responses requests, both of which OpenAI's official SIWC Preview Limitations explicitly reject on `POST https://api.openai.com/v1/responses`.
  - Parses `GET /v1/models` expecting API-key shape `.data[].id`, whereas SIWC bearer tokens return `.models[].slug` + `visibility: "list"`.
  - Explicitly documents that v1 performs no OAuth refresh-token rotation.
  - Therefore, a dedicated local `provider-openai-siwc` worker (Node.js v22 + `iii-sdk`, since `node` v22.23.2 is installed on `xvps` and `cargo`/`rustc` are not) is the smallest clean official implementation.

### 1.3 Verified Blocker / Prerequisite Check (Zero Hidden Blockers)
1. **T3 Code v0.1.7 local ACP support: NOT BLOCKED (Verified in `/home/xcreation/.t3/runtime/versions/0.1.7/t3`).**
   - T3 Code v0.1.7 ships `driver: "acpRegistry"` (`packages/provider-acp-registry/src/client.ts` and `server/driver.ts`) with native `source: "local"`, `commandPath`, `commandArgs`, and `customModels`.
   - When `iii-acp`'s `session/new` returns `{ "sessionId": "..." }` without an ACP `models` array, `modelsFromDiscovery()` in T3 Code falls back cleanly to a `default` model entry plus any `customModels` entries. No T3 Code upgrade or fork is required.
2. **Toolchain on `xvps`: NOT BLOCKED.**
   - Verified installed: `node` v22.23.2 (`/home/xcreation/.nvm/versions/node/v22.23.2/bin/node`), `npm`, `python3`, `git`, `jq`, `curl`, `sha256sum`, `tar`.
   - Official `iii` v0.28.0 (`https://iii.dev/registry/install/iii/latest.sh`) and stock `iii-hq/workers` (including `iii-acp`, `harness`, `llm-router`, `session-manager`, `context-manager`, `state`, `queue`, `configuration`, `secrets`) ship prebuilt Linux `x86_64` binaries with SHA-256 verification and user-local install (`BIN_DIR=$HOME/.local/bin`, `III_NON_INTERACTIVE=1`). No Rust toolchain or root permissions needed.
   - Official `iii-sdk` v0.28.0 is published on npm for Node.js.
3. **Headless VPS SIWC OAuth Login: EXPLICIT OPERATOR PREREQUISITE (No Tunnels, No Agent Secret Handling).**
   - Verified from OpenAI's official docs (`https://developers.openai.com/siwc/token-sharing-open-source/sign-in` and `self-hosted-vms`):
     - SIWC open-source token sharing has **no device-code flow** and strictly requires a browser loopback redirect to `http://127.0.0.1:<port>/auth/callback` (never `localhost`).
     - Because `xvps` is headless and SSH port forwarding / tunneling is forbidden, Ali MUST complete the one-time interactive sign-in on his **local computer** using the zero-dependency CLI helper (`siwc-cli.mjs login`) and copy ONLY the resulting `0600` `credentials.json` to `xvps:~/.config/iii-chatgpt/credentials.json` via `scp` over SSH (never through chat, logs, or an agent).
     - `xvps` keeps its own distinct persisted `ext_agent_host_id` (`~/.config/iii-chatgpt/host-id`, mode `0600`) and then owns all subsequent rotating refresh-token updates autonomously.
   - **Implementation can proceed cleanly through code, static checks, offline `--selfcheck`, and independent reviews before Ali runs the local login + `scp` step.** Live end-to-end activation happens only after review PASS and Ali's manual credential transfer.

---

## 2. Verified External Contracts

### 2.1 Official OpenAI SIWC Open-Source Token-Sharing Contract
Source: `https://developers.openai.com/siwc/token-sharing-open-source` (`sign-in`, `self-hosted-vms`, `models-and-inference`, `profiles-and-sessions`, `errors-and-recovery`, `preview-limitations`).

- **OIDC / OAuth endpoints:**
  - Discovery: `https://auth.openai.com/.well-known/openid-configuration`
  - Authorization: `https://auth.openai.com/api/accounts/authorize`
  - Token: `https://auth.openai.com/api/accounts/oauth/token`
  - JWKS: `https://auth.openai.com/.well-known/jwks.json`
  - Revocation: from discovery document (`revocation_endpoint`).
- **Dynamic agent client registration & authorization parameters:**
  - Initial `client_id`: `dynamic_agent_client` (or previously issued `oaiapp_...` on re-auth).
  - `ext_agent_host_id`: stable per-host UUID URN (`urn:uuid:<uuidv4>`), generated once per host and persisted at `~/.config/iii-chatgpt/host-id` (`0600`).
  - `agent_name_hint`: consistent human-readable identifier (`iii-chatgpt`).
  - `response_type=code`, PKCE `code_challenge` (`S256`) + `code_verifier`, random `state`, random `nonce`.
  - `scope`: `openid profile email offline_access resource.invoke chatgpt.tokens.use.direct`
  - `resource`: `https://api.openai.com/v1`
  - `redirect_uri`: `http://127.0.0.1:<ephemeral_port>/auth/callback` (strict IPv4 loopback `127.0.0.1`, never `localhost`).
- **Callback & token exchange:**
  - Validate returned `state` strictly against stored `state`.
  - Capture issued `client_id` (`oaiapp_...`) from callback query parameters; persist it and use it for token exchange, all future refreshes, and future sign-ins.
  - POST `application/x-www-form-urlencoded` to token endpoint: `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id=<issued>`, `code_verifier` (no `client_secret`).
- **ID token & scope validation (mandatory before persisting):**
  - Verify JWT signature against `https://auth.openai.com/.well-known/jwks.json` using Node v22 `node:crypto` (`createPublicKey({ key: jwk, format: 'jwk' })` + `crypto.verify`).
  - Verify claims: `iss === "https://auth.openai.com"`, `aud === issued_client_id` (or array containing it), `exp > now`, `nonce === expected_nonce`.
  - Verify `chatgpt.tokens.use.direct` is present in granted `scope`.
- **Credential file & refresh-token rotation:**
  - Stored strictly outside git at `~/.config/iii-chatgpt/credentials.json` (directory `0700`, file `0600`, written atomically via temp file + `fsync` + `chmod 0600` + `rename`).
  - Schema: `{ version: 1, client_id, access_token, refresh_token, id_token, scopes, token_type, saved_at_ms, expires_at_ms, subject, email, status }`.
  - Access token TTL ~1h; refresh token TTL ~30d and **rotates on every refresh**.
  - Refresh request: POST `application/x-www-form-urlencoded` with `grant_type=refresh_token`, `client_id=<issued>`, `refresh_token`, `resource=https://api.openai.com/v1` (**omit `scope`**).
  - **Concurrency invariant:** Serialize all refreshes via an in-process single-flight promise AND an exclusive lockfile (`~/.config/iii-chatgpt/.refresh.lock` with `O_CREAT | O_EXCL` + stale-lock recovery). Always persist the rotated `refresh_token` atomically before resolving callers.
  - If refresh returns `invalid_grant` (400/401), mark status `reauth_required` and fail fast without retrying in a loop.
- **Model catalog (`GET https://api.openai.com/v1/models`):**
  - Header: `Authorization: Bearer <access_token>`.
  - Official SIWC response shape: `{ "models": [ { "visibility": "list", "slug": "gpt-...", "display_name": "..." }, ... ] }`.
  - Keep entries where `visibility === "list"` (or `slug` is a non-empty string if `visibility` is omitted) and map `slug` -> `Model.id`, `display_name` -> `Model.display_name`.
- **Responses API (`POST https://api.openai.com/v1/responses`):**
  - Headers: `Authorization: Bearer <access_token>`, `Content-Type: application/json`, `Accept: text/event-stream`.
  - Mandatory fields: `model`, `input`, `store: false`, `stream: true`.
  - System prompt: pass via top-level `instructions` (or `role: "developer"` items), **NEVER** as `{ type: "message", role: "system" }` (explicitly rejected by SIWC preview).
  - **Explicitly forbidden fields (MUST NEVER BE SENT; enforced by a strict allowlist + denylist assertion in `siwc-responses.mjs`):**
    `background`, `conversation`, `max_output_tokens`, `max_tool_calls`, `metadata`, `moderation`, `multi_agent`, `prompt`, `prompt_cache_retention`, `safety_identifier`, `temperature`, `top_logprobs`, `top_p`, `truncation`, `user`, `previous_response_id`.
  - **Allowed top-level fields:** `model`, `input`, `instructions`, `tools`, `reasoning`, `text`, `prompt_cache_key`, `stream`, `store`.
  - **SSE & error handling:**
    - Pre-stream admission errors may return JSON `{"detail": "..."}` with HTTP 400/403/429 (not standard `{"error": ...}`). Parse both `detail` and `error.message` / `error.code`.
    - Mid-stream SSE may terminate with `response.failed` carrying `subscription_sharing_usage_limit_exceeded` (map to `ErrorKind: "rate_limited"` + `error_details: { usage_limit: true }` so `llm-router` does NOT retry) or `subscription_sharing_usage_unavailable` (map to `ErrorKind: "transient"`), or `response.incomplete` (map to `stop_reason: "length"` or `"end"`).

### 2.2 Verified `llm-router` Provider Protocol (`iii-hq/workers/llm-router`)
- Provider id: `openai-siwc`.
- Registration call: `router::provider::register` with:
  - `id: "openai-siwc"`
  - `display_name: "ChatGPT (Official SIWC)"`
  - `credential_env_var: null`
  - `credential_optional: true` (credentials stay strictly in `0600` `~/.config/iii-chatgpt/credentials.json` owned by this worker; never copied into `llm-router` or `configuration` state)
  - `supports_model_listing: true`
  - `defaults: { api_url: "https://api.openai.com/v1/responses" }`
  - `default_models: ["gpt-5.4", "gpt-5.2", "gpt-5.1", "gpt-5"]` (resolved against live reconciled catalog)
- Functions registered by `provider-openai-siwc`:
  - `provider::openai-siwc::stream`: accepts `ProviderStreamInput` (`writer_ref`, `session_id?`, `system_prompt?`, `system_sections?`, `model`, `messages`, `tools?`, `response_format?`, `thinking_level?`, `max_output_tokens?` [ignored on SIWC wire], `provider_options?`, `resolution_key?`), streams JSON text frames of `AssistantMessageEvent` to `writer_ref` via `iii-sdk` `OutputStream` / `ChannelWriter`, closes cleanly, and returns `{ ok: true }`.
  - `provider::openai-siwc::refresh_models`: fetches SIWC `/v1/models`, calls `router::models::reconcile { provider: "openai-siwc", token: registration_token, models }`, returns `{ ok: true, count }`.
  - `provider::openai-siwc::abort`: accepts `{ request_id }`, aborts matching in-flight `AbortController` keyed by `resolution_key`, returns `{ aborted: boolean }`.
  - `provider::openai-siwc::on_router_ready`: observes `router::on-ready`; re-registers and triggers model refresh; returns `{ ok: true }`.
- `AssistantMessageEvent` wire tags (verified from `llm-router/src/types/events.rs`):
  - `start` (`{ type: "start", partial }`), `text_start` (`{ type: "text_start", partial }`), `text_delta` (`{ type: "text_delta", delta }`), `text_end` (`{ type: "text_end", partial }`), `thinking_start`, `thinking_delta`, `thinking_end`, `functioncall_start`, `functioncall_delta` (`{ type: "functioncall_delta", delta, id }`), `functioncall_end`, `usage` (`{ type: "usage", usage }`), `done` (`{ type: "done", message }`), `error` (`{ type: "error", error }`).
  - `StopReason`: `"end" | "length" | "function_call" | "aborted" | "error"`.
  - `ErrorKind`: `"auth_expired" | "rate_limited" | "context_overflow" | "transient" | "permanent"`.

### 2.3 Verified Native `harness` <-> `iii-acp` Bridge Contract
Verified from `acp/src/main.rs`, `acp/src/handler.rs`, `acp/src/agent_feed.rs`, `harness/src/functions/send.rs`, `harness/src/functions/stop.rs`, `harness/src/events.rs`, and `session-manager/README.md`:
- `iii-acp` CLI flags:
  - `--engine-url ws://127.0.0.1:49134`
  - `--brain-fn harness_acp::run`
  - `--brain-stop-fn harness_acp::stop`
  - `--events-function harness_acp::on-agent-event`
  - `--provider openai-siwc`
  - `--model <default-or-env-model>`
- `harness_acp::on-agent-event`:
  - Registered with `private: true`, `args_format: { type: "object", required: ["session_id"], properties: { session_id: { type: "string", minLength: 1 } }, additionalProperties: false }`.
  - `onObservationMatch`: matches `obs.args.session_id === call.input.session_id` (using `iii-sdk` key matcher `{ observer: (obs) => obs.args.session_id, call: (call) => call.input.session_id }`).
  - Frame shape emitted via `iii.call({ function_id: "harness_acp::on-agent-event", payload: frame, action: CallAction.Void() })`:
    ```json
    {
      "session_id": "<acp_session_id>",
      "event_id": "<session_id>-<epoch>-<seq_padded>",
      "seq": 0,
      "epoch": "<turn_id>",
      "source": "harness_acp",
      "event": { ... }
    }
    ```
  - `event` payloads understood by `acp/src/handler.rs::translate_agent_event`:
    - `{ type: "message_update", llm_event: { type: "text_delta", delta: "..." } }` -> ACP `agent_message_chunk`
    - `{ type: "message_update", llm_event: { type: "thinking_delta", delta: "..." } }` -> ACP `agent_thought_chunk`
    - `{ type: "function_execution_start", function_call_id, function_id, args }` -> ACP `tool_call` (`in_progress`)
    - `{ type: "function_execution_end", function_call_id, is_error, result }` -> ACP `tool_call_update` (`completed` / `failed`)
- `harness_acp::run`:
  - Input from `iii-acp`: `{ session_id, cwd, messages: [{ role: "user", content: [...], timestamp }], model?, provider?, system_prompt?, timeout_ms? }`.
  - Extracts user message text, resolves model (request `model` -> `III_CHATGPT_DEFAULT_MODEL` -> first model from `router::models::list { provider: "openai-siwc" }`), calls `harness::send`:
    ```json
    {
      "session_id": "<session_id>",
      "message": "<text>",
      "provider": "openai-siwc",
      "model": "<resolved_model>",
      "options": {
        "system_prompt": "<optional>",
        "functions": { "allow": [] }
      }
    }
    ```
    Note: `functions: { allow: [] }` is fail-closed by default for Phase 1 MVP (pure chat / reasoning via native `harness` turn loop without granting arbitrary host shell tools until explicitly enabled via env allowlist `III_CHATGPT_ALLOW_FUNCTIONS`).
  - Observes `session::on-message-added` and `session::on-message-updated` (filtered on `input.session_id`), tracks per-entry cumulative text/thinking lengths, and emits incremental `text_delta` / `thinking_delta` + `function_execution_start`/`end` frames onto `harness_acp::on-agent-event` with monotonic `seq` starting at `0` per `turn_id` epoch.
  - Observes `harness::on-turn-completed` (filtered on `input.session_id` and `input.turn_id`, waiting until `terminal === true`).
  - Returns `{ session_id, status, stop_reason, result }` (where `stop_reason` is `"end"`, `"aborted"`, or `"error"`, and `result` carries the final assistant text as fallback in case any live frame was missed during reconnect).
- `harness_acp::stop`:
  - Input from `iii-acp`: `{ session_id }`.
  - Calls `harness::stop { session_id, quiet_deadlines: true }` and `harness::status { session_id }`.
  - Returns `{ stopped: Boolean(stopResp.stopping), terminal: <true when turn status is terminal or no active turn>, status: <UPPERCASE lifecycle status> }` matching `acp/src/handler.rs::stop_was_accepted` and `stop_reports_terminal`.

### 2.4 Verified T3 Code v0.1.7 New Provider Registration Contract
Verified from `/home/xcreation/.t3/runtime/versions/0.1.7/t3` (`AcpRegistrySettings`, `AcpRegistryCatalog.inspect`, `modelsFromDiscovery`):
- File: `/home/xcreation/.t3/userdata/settings.json` -> `providerInstances` object.
- Add ONLY one new key: `iiiChatgpt`. Never modify, reorder, or print any existing provider instance or other setting key.
- Exact JSON entry:
  ```json
  {
    "driver": "acpRegistry",
    "displayName": "iii (ChatGPT)",
    "enabled": true,
    "config": {
      "enabled": true,
      "source": "local",
      "agentId": "",
      "commandPath": "/home/xcreation/cos-agent/tools/iii-chatgpt/iii-acp-launcher.sh",
      "commandArgs": [],
      "customModels": []
    }
  }
  ```

---

## 3. Repository & Runtime Layout (Strict Secret Separation)

### Tracked Source Files (Git-Tracked, Zero Secrets)
All new code lives under `/home/xcreation/cos-agent/tools/iii-chatgpt/`:
- `tools/iii-chatgpt/package.json` (ESM `"type": "module"`, single runtime dependency `"iii-sdk": "0.28.0"`, Node `>=22.0.0`)
- `tools/iii-chatgpt/lib/siwc-auth.mjs` (SIWC OAuth/PKCE/JWKS/atomic `0600` store/serialized refresh)
- `tools/iii-chatgpt/siwc-cli.mjs` (zero-dependency CLI: `init-host`, `login`, `status`, `refresh`, `revoke`, `--selfcheck`)
- `tools/iii-chatgpt/lib/siwc-responses.mjs` (pure Responses request builder, forbidden-field guard, SIWC `/v1/models` parser, SSE -> `AssistantMessageEvent` translator, `--selfcheck`)
- `tools/iii-chatgpt/provider-openai-siwc.mjs` (`iii-sdk` worker for `provider::openai-siwc::*`, `--selfcheck`)
- `tools/iii-chatgpt/harness-acp-bridge.mjs` (`iii-sdk` worker for `harness_acp::run|stop|on-agent-event`, `--selfcheck`)
- `tools/iii-chatgpt/worker-compose.template.yaml` (user-local `iii` compose definition, loopback `127.0.0.1` only)
- `tools/iii-chatgpt/install-user-local.sh` (user-local installer for `iii` v0.28.0 + `iii-acp` + stock compose workers into `~/.local/bin` and `~/.local/share/iii-chatgpt`)
- `tools/iii-chatgpt/run-stack.sh` (loopback-only user-local runner managing `iii compose --up` + custom Node workers with PID/log files under `~/.local/state/iii-chatgpt/`)
- `tools/iii-chatgpt/iii-acp-launcher.sh` (executable `commandPath` for T3 Code: preflight TCP check to `127.0.0.1:49134` + `exec ~/.local/bin/iii-acp ...`)
- `tools/iii-chatgpt/register-t3-provider.mjs` (backup-first, additive-only patcher for `~/.t3/userdata/settings.json` adding ONLY `providerInstances.iiiChatgpt`; never prints existing settings)
- `tools/iii-chatgpt/README.md` (operator runbook: local-machine SIWC login + `scp` transfer + activation + troubleshooting)

### Untracked Runtime & Credential Paths (Outside Git, User-Local Only)
- Binaries: `~/.local/bin/iii`, `~/.local/bin/iii-acp`
- Compose project & worker binaries/data: `~/.local/share/iii-chatgpt/` (mode `0700`)
- Runtime logs & PIDs: `~/.local/state/iii-chatgpt/` (mode `0700`)
- Credentials & host identity:
  - `~/.config/iii-chatgpt/` (mode `0700`)
  - `~/.config/iii-chatgpt/host-id` (mode `0600`, contains only `urn:uuid:<v4>`)
  - `~/.config/iii-chatgpt/credentials.json` (mode `0600`, populated manually by Ali via `scp` from local machine; never read/printed by agents)

---

## 4. Implementation Loop, Model Routing & Verification Gates

Per `rules/RULES.md` §18 and `~/Repos/agent-rules/`:
- **Role separation:** Fresh agent per slice. Orchestrator never writes code directly.
- **Implementer model:** Start with `openrouter/particle-ai/particle-1:free`. Per `RULES.md` §18 Automatic Particle Fallback (Ali, Dec 14, 2026), if Particle is unavailable, errors, rate-limits, stalls, or yields unusable output, immediately switch to Pi (`providerInstanceId: "pi"`, model `commandcode/deepseek/deepseek-v4.1-flash`) and note the fallback in the report.
- **Reviewers (every slice or wave):**
  1. Independent read-only correctness reviewer on Pi (`commandcode/deepseek/deepseek-v4.1-flash`).
  2. Independent read-only adversarial reviewer on Pi (`commandcode/deepseek/deepseek-v4.1-flash`) specifically auditing: SIWC Preview Limitations compliance (no forbidden fields, no `role: "system"`), zero credential leaks in logs/errors/stdout, atomic `0600` writes & refresh-token race safety, loopback-only bindings (no tunnels / `0.0.0.0`), zero modifications to existing T3 providers, and zero banned `provider-openai-codex` references.
- **Gates (NO test runs, NO live service launches during implementation):**
  - Static syntax checks: `node --check <file.mjs>`, `bash -n <file.sh>`, `jq empty <file.json>`.
  - Offline pure contract self-checks: `node <file.mjs> --selfcheck` (zero network I/O, zero engine connection, zero secret file reads, exits 0 on pass).
  - Secret/policy grep gate across `tools/iii-chatgpt/`: zero matches for `backend-api`, `provider-openai-codex`, `.codex/auth`, `0.0.0.0`, or raw tokens.
  - Per-slice report file: `docs/briefs/2026-12-14-iii-chatgpt-s<N>-pi-report.md` documenting files touched, static checks run, `--selfcheck` output, and every deviation (expected: none).

---

## 5. Implementation Slices (Dependency Waves)

### Wave 1 (Parallelizable: S1 and S2 have disjoint files)

#### Slice S1: Official SIWC Auth Core & Standalone Local/VPS CLI
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/package.json`
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-auth.mjs`
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/siwc-cli.mjs`
- **Dependencies:** Node.js v22 built-ins ONLY inside `lib/siwc-auth.mjs` and `siwc-cli.mjs` (`node:crypto`, `node:fs`, `node:fs/promises`, `node:http`, `node:os`, `node:path`, `node:url`, global `fetch`). Do NOT import `iii-sdk` in S1 so Ali can copy `siwc-cli.mjs` + `lib/siwc-auth.mjs` to his local machine and run `login` with zero `npm install`. `package.json` declares `"type": "module"`, `"engines": { "node": ">=22.0.0" }`, and `"dependencies": { "iii-sdk": "0.28.0" }` (do not run `npm install` in S1 if offline/deferred, or only install in S5; note explicitly in report).
- **Required exports in `lib/siwc-auth.mjs`:**
  - `SIWC_ISSUER = "https://auth.openai.com"`, `SIWC_RESOURCE = "https://api.openai.com/v1"`, `SIWC_SCOPES = ["openid", "profile", "email", "offline_access", "resource.invoke", "chatgpt.tokens.use.direct"]`, `DYNAMIC_CLIENT_ID = "dynamic_agent_client"`.
  - `resolveConfigPaths(env?)`: resolves `~/.config/iii-chatgpt` (or `III_CHATGPT_CONFIG_DIR`) -> `{ configDir, hostIdPath, credentialsPath, lockPath }`.
  - `ensureHostId(hostIdPath)`: reads existing `urn:uuid:<v4>` or generates + writes atomically mode `0600` inside `0700` dir.
  - `createPkcePair()`: 32 random bytes base64url `verifier` + SHA-256 base64url `challenge` (`S256`).
  - `buildAuthorizeUrl({ authorizeEndpoint, clientId, hostId, agentNameHint, redirectUri, state, nonce, codeChallenge })`: validates `redirectUri` host is strictly `127.0.0.1` (throws on `localhost` or non-loopback).
  - `verifyIdToken({ idToken, jwks, expectedIssuer, expectedAudience, expectedNonce, nowSec? })`: decodes JWT header/payload, selects matching JWK by `kid`/`kty`, verifies signature via `crypto.verify` (supporting RS256 and ES256), enforces `iss`, `aud`, `exp`, `nonce`; returns `{ sub, email, exp }`.
  - `validateGrantedScopes(scopeString)`: asserts `chatgpt.tokens.use.direct` is present.
  - `readCredentials(credentialsPath)` / `writeCredentialsAtomic(credentialsPath, record)`: enforces `0700` dir, writes tmp file mode `0600` + `fsync` + `rename`.
  - `refreshAccessToken({ credentialsPath, fetchImpl?, nowMs?, skewMs? })`: single-flight in-process mutex + exclusive lockfile (`lockPath`, stale timeout 30s) -> re-reads `credentials.json` inside lock (another process may have already rotated!) -> if valid beyond `skewMs` (default 300_000 ms), returns current token -> else POSTs `grant_type=refresh_token` with `client_id`, `refresh_token`, `resource=https://api.openai.com/v1` (omitting `scope`) -> atomically writes rotated `refresh_token` + new `access_token` + `expires_at_ms` BEFORE returning. On `invalid_grant`, marks `status: "reauth_required"` atomically and throws typed `SiwcReauthRequiredError` without including any token string.
  - `runInteractiveLogin({ configPaths, agentNameHint? })`: starts ephemeral `http.createServer` bound strictly to `127.0.0.1:0` at `/auth/callback`, prints authorize URL (no tokens), validates `state`, captures issued `client_id`, exchanges code, verifies ID token via live JWKS + granted scopes, persists atomically `0600`, prints ONLY non-secret summary (`client_id`, `subject`, `expires_at`, `credentials_path`).
  - `redactSecrets(text)`: strips Bearer tokens, JWTs (`eyJ...`), and refresh/access token patterns from error messages.
- **Required CLI subcommands in `siwc-cli.mjs`:**
  - `init-host`: creates/confirms `~/.config/iii-chatgpt/host-id` (`0600`), prints `host_id` (UUID URN, non-secret).
  - `login`: runs `runInteractiveLogin` (intended for Ali's local computer with browser).
  - `status`: prints JSON metadata ONLY (`host_id_present`, `credentials_present`, `credentials_mode`, `status`, `client_id`, `expires_at_iso`, `seconds_remaining`, `has_direct_scope`); NEVER prints tokens, `id_token`, or raw file contents.
  - `refresh`: forces one serialized refresh and prints non-secret new `expires_at_iso`.
  - `revoke`: calls OIDC revocation endpoint if configured and removes local `credentials.json`.
  - `--selfcheck`: runs offline assertions (PKCE S256 vector, `127.0.0.1` vs `localhost` rejection, local ephemeral RSA keypair JWK signing + `verifyIdToken` pass/fail on bad nonce/aud/exp, scope check, `redactSecrets`, temp-dir atomic `0600` write + re-read inside lockfile). Zero network calls.
- **Static checks:** `node --check tools/iii-chatgpt/lib/siwc-auth.mjs`, `node --check tools/iii-chatgpt/siwc-cli.mjs`, `jq empty tools/iii-chatgpt/package.json`, `node tools/iii-chatgpt/siwc-cli.mjs --selfcheck`.
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s1-pi-report.md`.

#### Slice S2: Strict SIWC Responses Wire Mapper & SSE Frame Translator
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-responses.mjs`
- **Dependencies:** Pure ESM Node.js v22 built-ins only (zero external imports, zero network I/O).
- **Required exports in `lib/siwc-responses.mjs`:**
  - `SIWC_RESPONSES_URL = "https://api.openai.com/v1/responses"`, `SIWC_MODELS_URL = "https://api.openai.com/v1/models"`.
  - `FORBIDDEN_RESPONSE_FIELDS`: frozen `Set` containing all 16 explicitly rejected SIWC preview fields (`background`, `conversation`, `max_output_tokens`, `max_tool_calls`, `metadata`, `moderation`, `multi_agent`, `prompt`, `prompt_cache_retention`, `safety_identifier`, `temperature`, `top_logprobs`, `top_p`, `truncation`, `user`, `previous_response_id`).
  - `encodeToolName(fnId)` / `decodeToolName(wireName, toolNameMap)`: maps `::` <-> `__` cleanly (matching `provider-openai` convention) while preserving exact round-trip lookup table.
  - `reorderDisplacedResults(messages)`: ports `llm-router/src/types/messages.rs::reorder_displaced_results` so `function_result` entries immediately follow their emitting `assistant` `function_call` message.
  - `buildSiwcResponsesBody(streamInput)`:
    - Converts `ProviderStreamInput` (`model`, `system_prompt`, `system_sections`, `messages`, `tools`, `response_format`, `thinking_level`, `session_id`) into a strict SIWC Responses payload.
    - Always sets `store: false`, `stream: true`.
    - Sets `instructions` from `system_prompt` (or `system_sections` joined by `\n\n`); NEVER emits any input item with `role: "system"`.
    - Maps `user` (`input_text` / `input_image`), `assistant` (`output_text` + `function_call` items), `function_result` (`function_call_output` items with `call_id` and stringified `output`), and `custom` messages cleanly.
    - Maps `tools` (`type: "function"`, `name`, `description`, `parameters`, `strict: false`).
    - Maps `thinking_level` (`low`/`medium`/`high`/`xhigh` -> `reasoning: { effort }`, omitting when `off` or unset).
    - Maps `response_format` (`text: { format: ... }`) when requested.
    - Sets `prompt_cache_key` from `session_id` if present.
    - Runs `assertSiwcBodyCompliant(body)` before returning: throws if `store !== false`, `stream !== true`, any key in `FORBIDDEN_RESPONSE_FIELDS` is present, or any `input[]` element has `role === "system"`.
  - `parseSiwcModelsCatalog(json, providerId = "openai-siwc")`:
    - Reads `json.models` array; filters entries with non-empty `slug` and (`visibility === undefined || visibility === "list"`).
    - Produces `llm-router` `Model` objects: `{ id: slug, provider: providerId, display_name: entry.display_name || slug, context_window: entry.context_window || 272000, max_output_tokens: entry.max_output_tokens || 32768, supports_thinking: true, supports_tools: true, supports_vision: true, supports_cache: true, supports_structured_output: true }`.
  - `classifySiwcHttpError(status, bodyText)`:
    - Parses both `{"detail": "..."}` and `{"error": { "code", "type", "message" }}`.
    - Maps 401 -> `{ kind: "auth_expired", retryable: false, needsRefresh: true }`.
    - Maps `subscription_sharing_usage_limit_exceeded` or 429 usage-limit admission -> `{ kind: "rate_limited", error_details: { usage_limit: true } }`.
    - Maps `subscription_sharing_usage_unavailable` or 5xx/408/429 transient -> `{ kind: "transient" }`.
    - Maps `context_length_exceeded` -> `{ kind: "context_overflow" }`.
    - Maps other 4xx -> `{ kind: "permanent" }`.
  - `createSseEventTranslator({ model, provider, toolNameMap, nowMs? })`:
    - Stateful parser fed SSE `event` + `data` chunks via `pushChunk(utf8Text)` and `finish()`, returning ordered `AssistantMessageEvent[]` frames (`start`, `text_start`/`text_delta`/`text_end`, `thinking_start`/`thinking_delta`/`thinking_end`, `functioncall_start`/`functioncall_delta`/`functioncall_end`, `usage`, terminal `done` or `error`).
    - Properly parses JSON arguments on `function_call_arguments.done` with safe object fallback (`{ _raw }` if malformed, matching `llm-router` contract).
    - Handles mid-stream `response.failed` (`subscription_sharing_usage_limit_exceeded` -> `error` frame with `error_kind: "rate_limited"`, `error_details: { usage_limit: true }`) and `response.incomplete` (`stop_reason: "length"` when `incomplete_details.reason === "max_output_tokens"`, else `"end"`).
- **Offline self-check:** `node tools/iii-chatgpt/lib/siwc-responses.mjs --selfcheck` validates: forbidden-field stripping/rejection, no `role: "system"` in `input`, displaced `function_result` reordering, SIWC `.models[].slug` parsing, pre-stream `{"detail":"..."}` classification, full text + tool-call + `response.completed` SSE replay, and mid-stream `response.failed` `subscription_sharing_usage_limit_exceeded` mapping.
- **Static checks:** `node --check tools/iii-chatgpt/lib/siwc-responses.mjs`, `node tools/iii-chatgpt/lib/siwc-responses.mjs --selfcheck`.
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s2-pi-report.md`.

---

### Wave 2 (Depends on Wave 1; S3 and S4 are parallelizable)

#### Slice S3: Custom Local `iii` Provider Worker (`provider-openai-siwc`)
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/provider-openai-siwc.mjs`
- **Dependencies:** Imports `./lib/siwc-auth.mjs`, `./lib/siwc-responses.mjs`, and `iii-sdk` (lazy/runtime import when not running `--selfcheck`, or top-level import if `iii-sdk` is installed). Using dynamic import or `--selfcheck` guard before `iii-sdk` connect ensures `--selfcheck` runs purely offline without an `iii` engine.
- **Behavior:**
  - Connects to `process.env.III_URL || "ws://127.0.0.1:49134"` via `registerWorker(url, { metadata: { name: "provider-openai-siwc", runtime: "node", version: "0.1.0" } })`. Validates that `III_URL` targets loopback (`127.0.0.1` or `localhost`) unless explicitly overridden.
  - Registers four functions:
    1. `provider::openai-siwc::stream`:
       - Extracts `writer_ref`, `resolution_key` (for abort tracking), builds SIWC body via `buildSiwcResponsesBody`.
       - Acquires valid `access_token` via `refreshAccessToken`.
       - Registers `AbortController` in `inFlightAborts` map keyed by `resolution_key`.
       - Calls `POST https://api.openai.com/v1/responses` with `signal: controller.signal`.
       - On HTTP 401 before streaming starts: performs **at most one** forced `refreshAccessToken({ force: true })` and retries once; if still 401 or `SiwcReauthRequiredError`, emits terminal `AssistantMessageEvent` `error` (`error_kind: "auth_expired"`) to `writer_ref`.
       - Streams every `AssistantMessageEvent` as a UTF-8 JSON text frame via `OutputStream` / `ChannelWriter` bound to `writer_ref`, guarantees a terminal `done` or `error` frame before `close()`, cleans up `inFlightAborts` in `finally`, and returns `{ ok: true }`.
    2. `provider::openai-siwc::refresh_models`:
       - Acquires valid `access_token` (if credentials file is absent or `reauth_required`, reconciles `[]` cleanly and returns `{ ok: true, count: 0 }` without crashing).
       - Fetches `GET https://api.openai.com/v1/models` (with 1 forced-refresh retry on 401), parses via `parseSiwcModelsCatalog`, calls `router::models::reconcile { provider: "openai-siwc", token: registrationToken, models }`, returns `{ ok: true, count: models.length }`.
    3. `provider::openai-siwc::abort`:
       - Looks up `request_id` in `inFlightAborts`, calls `controller.abort("cancelled")`, returns `{ aborted: true/false }`.
    4. `provider::openai-siwc::on_router_ready`:
       - Re-runs `registerWithRouter()` + `refreshModels()` and returns `{ ok: true }`.
  - Observes `router::on-ready` -> `provider::openai-siwc::on_router_ready` and performs initial registration on boot (with bounded backoff if `llm-router` is still booting).
  - Logging hygiene: every log line passes through `redactSecrets()`; never logs Authorization headers, raw responses containing tokens, or credential file contents.
- **Static checks:** `node --check tools/iii-chatgpt/provider-openai-siwc.mjs`, `node tools/iii-chatgpt/provider-openai-siwc.mjs --selfcheck` (verifies provider declaration payload, loopback URL guard, mock channel writer frame sequence, and abort registry lifecycle without connecting to an engine).
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s3-pi-report.md`.

#### Slice S4: Native `harness` <-> `iii-acp` Bridge Worker
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/harness-acp-bridge.mjs`
- **Behavior:**
  - Connects to `process.env.III_URL || "ws://127.0.0.1:49134"` via `registerWorker(url, { metadata: { name: "harness-acp-bridge", runtime: "node", version: "0.1.0" } })`.
  - Registers private observable feed `harness_acp::on-agent-event` with:
    - `private: true`
    - `args_format: { type: "object", required: ["session_id"], properties: { session_id: { type: "string", minLength: 1 } }, additionalProperties: false }`
    - `onObserverAdded`: validates `typeof obs.args?.session_id === "string" && obs.args.session_id.length > 0`, else throws `ObserveRejection("INVALID_ARGS", "session_id is required")`.
    - `onObservationMatch`: `{ observer: (obs) => obs.args.session_id, call: (call) => call.input.session_id }`.
  - Registers internal observer targets `harness_acp::__on_session_msg_added`, `harness_acp::__on_session_msg_updated`, `harness_acp::__on_turn_completed` and observes:
    - `session::on-message-added` -> `harness_acp::__on_session_msg_added`
    - `session::on-message-updated` -> `harness_acp::__on_session_msg_updated`
    - `harness::on-turn-completed` -> `harness_acp::__on_turn_completed`
  - Registers `harness_acp::run`:
    - Accepts `iii-acp` brain payload `{ session_id, cwd, messages, model?, provider?, system_prompt?, timeout_ms? }`.
    - Extracts user text from `messages` (joining text blocks).
    - Resolves `provider = payload.provider || "openai-siwc"` and `model` (explicit `payload.model` -> `process.env.III_CHATGPT_DEFAULT_MODEL` -> first listed model from `router::models::list { provider }`; returns clear error if provider has no models because SIWC login has not been completed yet).
    - Registers an in-flight turn tracker in memory (`activeTurns.get(session_id)`) BEFORE calling `harness::send` so no early streaming event or fast completion is missed.
    - Builds fail-closed `functions` policy: `{ allow: [] }` by default, or comma-separated allowlist from `process.env.III_CHATGPT_ALLOW_FUNCTIONS`.
    - Calls `harness::send { session_id, message: userText, provider, model, options: { ...(system_prompt ? { system_prompt } : {}), functions } }` and records returned `turn_id`.
    - As `session::on-message-added` / `session::on-message-updated` arrive for `session_id`:
      - Tracks highest `revision` per `entry_id` (ignoring stale revisions).
      - Computes incremental suffix deltas for assistant `text` and `thinking` content blocks and emits `message_update` (`text_delta` / `thinking_delta`) frames on `harness_acp::on-agent-event` with monotonic `seq` starting at `0` for `epoch = turn_id`.
      - Emits `function_execution_start` when a new `function_call` block appears and `function_execution_end` when a `function_result` message arrives.
    - Waits for terminal `harness::on-turn-completed` (`terminal === true` matching `session_id` + `turn_id`, bounded by `timeout_ms || 600_000`).
    - Resolves with `{ session_id, turn_id, status: mappedLifecycleStatus, stop_reason: mappedStopReason, result: finalAssistantText }`.
  - Registers `harness_acp::stop`:
    - Calls `harness::stop { session_id, quiet_deadlines: true }` and `harness::status { session_id }`.
    - Maps status to `iii-acp` expectations: returns `{ stopped, terminal, status }` where `terminal` is `true` iff `harness::status` reports a terminal turn (`completed`/`cancelled`/`failed`) or no active turn (and if no active turn exists, returns `{ stopped: false, terminal: true, status: "FINISHED", reason: "no cancellable run id" }` so `iii-acp`'s `stop_reports_terminal` handles stale recovery cleanly).
- **Static checks:** `node --check tools/iii-chatgpt/harness-acp-bridge.mjs`, `node tools/iii-chatgpt/harness-acp-bridge.mjs --selfcheck` (verifies pure revision-ordered text/thinking delta differ, function call/result frame translation, monotonic `seq` numbering, and `stop` status mapping without connecting to an engine).
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s4-pi-report.md`.

---

### Wave 3 (Depends on Wave 2; S5 and S6 are parallelizable)

#### Slice S5: User-Local `iii` Stack Config, Installer Script, Runner & ACP Launcher
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/worker-compose.template.yaml`
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/install-user-local.sh` (chmod `+x`)
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/run-stack.sh` (chmod `+x`)
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/iii-acp-launcher.sh` (chmod `+x`)
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/README.md`
- **Hard security & isolation requirements:**
  - `install-user-local.sh`:
    - Strictly user-local: installs `iii` v0.28.0 into `$HOME/.local/bin` via `https://iii.dev/registry/install/iii/0.28.0.sh` with `III_NON_INTERACTIVE=1 BIN_DIR="$HOME/.local/bin"`. Never uses `sudo`, never writes outside `$HOME`.
    - Installs `iii-sdk@0.28.0` inside `/home/xcreation/cos-agent/tools/iii-chatgpt` via `npm ci`/`npm install --omit=dev --no-audit --no-fund`.
    - Initializes `~/.local/share/iii-chatgpt` (`chmod 0700`) and `~/.config/iii-chatgpt` (`chmod 0700`) and `~/.local/state/iii-chatgpt` (`chmod 0700`).
    - Downloads/installs ONLY the official stock workers needed by native `harness` + `acp` (`state`, `queue`, `configuration`, `secrets`, `session-manager`, `context-manager`, `llm-router`, `harness`, `acp`) via `iii` compose/registry. Explicitly NEVER installs `provider-openai-codex`.
    - Runs `node tools/iii-chatgpt/siwc-cli.mjs init-host` to generate `xvps`'s distinct `ext_agent_host_id`.
    - **Does NOT start background daemons automatically** (install-only; operator starts stack explicitly with `run-stack.sh start`).
  - `worker-compose.template.yaml`:
    - Engine binds strictly to `127.0.0.1:49134` (no `0.0.0.0`, no public HTTP/console port exposed outside `127.0.0.1`).
  - `run-stack.sh`:
    - Subcommands: `start`, `stop`, `status` (user-local PID/log management under `~/.local/state/iii-chatgpt/`).
    - Starts `iii compose --up` (bound to `127.0.0.1:49134`), waits for TCP readiness on `127.0.0.1:49134`, then starts `provider-openai-siwc.mjs` and `harness-acp-bridge.mjs` with `III_URL=ws://127.0.0.1:49134`.
    - Never passes tokens in environment variables or CLI arguments (workers read `0600` `~/.config/iii-chatgpt/credentials.json` directly).
  - `iii-acp-launcher.sh`:
    - Executable entrypoint configured in T3 Code `providerInstances.iiiChatgpt.config.commandPath`.
    - Sets `PATH="$HOME/.local/bin:$PATH"`, checks that `127.0.0.1:49134` is listening (fast fail with clear stderr message pointing to `run-stack.sh start` if down), and executes:
      ```bash
      exec "$HOME/.local/bin/iii-acp" \
        --engine-url "${III_URL:-ws://127.0.0.1:49134}" \
        --brain-fn harness_acp::run \
        --brain-stop-fn harness_acp::stop \
        --events-function harness_acp::on-agent-event \
        --provider openai-siwc \
        ${III_CHATGPT_DEFAULT_MODEL:+--model "$III_CHATGPT_DEFAULT_MODEL"} \
        "$@"
      ```
  - `README.md`:
    - Clear step-by-step operator runbook: (1) run `install-user-local.sh` on `xvps`, (2) copy `siwc-cli.mjs` + `lib/siwc-auth.mjs` to local computer and run `node siwc-cli.mjs login`, (3) `scp` local `~/.config/iii-chatgpt/credentials.json` to `xvps:~/.config/iii-chatgpt/credentials.json` and `chmod 600` (without overwriting `host-id`, without tunneling, without pasting in chat), (4) verify `node siwc-cli.mjs status` on `xvps`, (5) run `run-stack.sh start`, (6) run `register-t3-provider.mjs --apply` to register `iiiChatgpt` in T3 Code.
- **Static checks:** `bash -n tools/iii-chatgpt/install-user-local.sh`, `bash -n tools/iii-chatgpt/run-stack.sh`, `bash -n tools/iii-chatgpt/iii-acp-launcher.sh`.
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s5-pi-report.md`.

#### Slice S6: Additive-Only T3 Code New Provider Registration Helper
- **Files to create:**
  - `/home/xcreation/cos-agent/tools/iii-chatgpt/register-t3-provider.mjs`
- **Hard safety requirements:**
  - Target default: `$HOME/.t3/userdata/settings.json` (overridable via `--settings-path` for `--selfcheck` temp-file verification).
  - **NEVER prints the contents of `settings.json` or any existing provider entry** (in stdout, stderr, `--dry-run`, or errors).
  - Supports `--dry-run` (default when no mode flag given), `--apply`, `--remove` (clean rollback removing ONLY `providerInstances.iiiChatgpt`), and `--selfcheck` (runs on a scratch JSON fixture in `os.tmpdir()`, verifying existing providers remain byte-for-byte semantically identical, `iiiChatgpt` is added with exact `acpRegistry` local schema, backup file is created `0600`, and `--remove` restores cleanly).
  - On `--apply`:
    - Verifies `iii-acp-launcher.sh` exists and is executable (`0755`).
    - Reads existing JSON, asserts `providerInstances` is an object (or initializes it if absent), refuses to overwrite any key other than `iiiChatgpt`, writes a `0600` timestamped backup (`settings.json.bak.<timestamp>`) beside the settings file, writes updated JSON atomically (`tmp` + `chmod 0600` + `rename`), and prints ONLY `{ ok: true, instanceId: "iiiChatgpt", backupPath, changed: true|false }`.
- **Static checks:** `node --check tools/iii-chatgpt/register-t3-provider.mjs`, `node tools/iii-chatgpt/register-t3-provider.mjs --selfcheck`.
- **Report:** `docs/briefs/2026-12-14-iii-chatgpt-s6-pi-report.md`.

---

## 6. Explicit Prerequisites & Activation Sequence (Post-Implementation, Operator-Run)

After all 6 slices pass static checks, offline `--selfcheck`, independent correctness review, and independent adversarial review:
1. **User-local install (on `xvps`):** Run `tools/iii-chatgpt/install-user-local.sh` (installs `iii` v0.28.0 + stock `iii-acp` and native `harness` workers under `~/.local/`, generates `xvps` `host-id`).
2. **Official SIWC sign-in (on Ali's local computer with browser, zero tunnels):**
   - Copy `tools/iii-chatgpt/siwc-cli.mjs` and `tools/iii-chatgpt/lib/siwc-auth.mjs` to local machine (Node >=22, zero `npm install`).
   - Run `node siwc-cli.mjs login`, complete Sign in with ChatGPT in browser (`http://127.0.0.1:<port>/auth/callback`).
   - Copy ONLY `~/.config/iii-chatgpt/credentials.json` to `xvps:~/.config/iii-chatgpt/credentials.json` via `scp` and verify `chmod 600 ~/.config/iii-chatgpt/credentials.json`. Do NOT overwrite `xvps`'s `~/.config/iii-chatgpt/host-id`.
3. **Non-secret verification (on `xvps`):** Run `node tools/iii-chatgpt/siwc-cli.mjs status` (confirms `credentials_present: true`, `has_direct_scope: true`, `host_id_present: true`).
4. **Start user-local loopback stack (on `xvps`):** Run `tools/iii-chatgpt/run-stack.sh start` and confirm `tools/iii-chatgpt/run-stack.sh status`.
5. **Register ONLY the new T3 Code provider (on `xvps`):** Run `node tools/iii-chatgpt/register-t3-provider.mjs --apply` and reload/restart T3 Code to see **iii (ChatGPT)** (`iiiChatgpt`) alongside existing providers (all existing providers untouched).

---

## 7. Open Decisions & Recommended Defaults

1. **Tool execution scope inside native `harness` for Phase 1 MVP:**
   - **Recommended default:** Fail-closed (`functions: { allow: [] }` in `harness_acp::run`) for Phase 1 so the new `iii (ChatGPT)` provider is immediately usable for coding chat, planning, and reasoning without adding a second overlapping host-shell execution layer; allow opting into specific `iii` functions later via `III_CHATGPT_ALLOW_FUNCTIONS`.
2. **Model picker granularity in T3 Code:**
   - **Recommended default:** Phase 1 uses `iii-acp` stock binary directly, which surfaces `"Default"` in T3 Code (routed to `III_CHATGPT_DEFAULT_MODEL` or the top model from live SIWC `/v1/models` discovery). If per-thread model switching in T3 Code's dropdown is wanted later, Phase 2 can populate `customModels` or add a small stdio ACP `session/new` model-list wrapper without changing the `iii` backend.
3. **Process persistence across reboots:**
   - **Recommended default:** Start with `tools/iii-chatgpt/run-stack.sh` (user-local PID/log supervision, zero systemd unit writes). Optionally add a user-level `~/.config/systemd/user/iii-chatgpt.service` in a later follow-up once Ali confirms `run-stack.sh` works smoothly.

---

## 8. Draft CHANGELOG Entry (For `state/memory.md` After Merge)

```markdown
- 2026-12-14: Added user-local `iii` native Harness + official OpenAI SIWC (ChatGPT subscription) integration under `tools/iii-chatgpt/` (`siwc-auth.mjs`, `siwc-cli.mjs`, `siwc-responses.mjs`, `provider-openai-siwc.mjs`, `harness-acp-bridge.mjs`, user-local installer/launcher, and additive-only T3 Code `acpRegistry` local provider helper for `iiiChatgpt`). No existing T3 providers modified, no `provider-openai-codex` or borrowed credentials used, localhost-only bindings, awaiting Ali's local SIWC login + `scp` credential transfer for live activation.
```
