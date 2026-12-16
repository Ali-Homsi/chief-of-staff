# Slice S4 report: Native `harness` <-> `iii-acp` bridge worker | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S4 only.

- [x] S4 `tools/iii-chatgpt/harness-acp-bridge.mjs`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/harness-acp-bridge.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s4-pi-report.md`

No other file touched. No settings, credential, or home config files read or written. Only installed `iii-sdk` declarations and stock worker binaries under `~/.local/share/iii-chatgpt` were inspected read-only. No network, install, commit, push, or delegate.

## What was implemented

`tools/iii-chatgpt/harness-acp-bridge.mjs` (ESM, Node built-ins plus lazy runtime `iii-sdk` import only when not running `--selfcheck`):

- Connects only to fixed `ws://127.0.0.1:49134` using actual `iii-sdk` v0.28.0 `registerWorker(url, { workerName, workerDescription })` options.
- Registers private observable `harness_acp::on-agent-event` with required `session_id` args schema, `ObserveRejection("INVALID_ARGS", "session_id is required")` validation in `onObserverAdded`, and `onObservationMatch` keyed on `obs.args.session_id` / `call.input.session_id`.
- Registers `harness_acp::__on_session_msg_added`, `harness_acp::__on_session_msg_updated`, `harness_acp::__on_turn_completed`; observes `session::on-message-added`, `session::on-message-updated`, and `harness::on-turn-completed`.
- `harness_acp::run`:
  - Accepts ACP brain payload and extracts current-turn user text only from `messages` user text blocks (text blocks joined); no history is injected.
  - Rejects any non-`openai-siwc` provider; fixed provider is `openai-siwc`.
  - Resolves model from explicit payload model, then `III_CHATGPT_DEFAULT_MODEL`, then first `openai-siwc` row from `router::models::list { provider: "openai-siwc" }`; fails with a clear SIWC-login error when no model exists. No paid-provider fallback.
  - Registers in-memory `activeTurns` tracker before `harness::send`. Builds fail-closed `functions: { allow: [] }` always (ignores `III_CHATGPT_ALLOW_FUNCTIONS`), plus optional `system_prompt`.
  - Tracks highest revision per `entry_id`, ignores stale revisions, emits incremental suffix deltas for assistant `text`/`thinking`, and emits `function_execution_start` / `function_execution_end` frames. Handles early events before `turn_id` by buffering frames until send returns or using event `origin.turn_id` as epoch hint.
  - Emits `AgentEvent` frames with `session_id`, `seq` starting at `0` per turn, `epoch = turn_id`, `source`, and `event` using iii-acp's recognized JSON shapes: `message_update` with `llm_event { type: "text_delta"|"thinking_delta", delta }`, `function_execution_start` with `function_call_id`/`function_id`/`args`, and `function_execution_end` with `function_call_id`/`is_error`/`result`.
  - Waits for terminal `harness::on-turn-completed` matching session and turn id, bounded by `timeout_ms` or `600_000`; ignores non-terminal completions and stale turn ids; best-effort `harness::stop` on timeout; flushes emitted frames before returning.
  - Returns `{ session_id, turn_id, status, stop_reason, result }`; maps completed/cancelled/failed to `FINISHED`/`CANCELLED`/`FAILED` and `end`/`aborted`/`error`; setup/timeout errors return `FAILED`/`error` with a clear result message.
- `harness_acp::stop`: calls `harness::stop { session_id, quiet_deadlines: true }` and `harness::status { session_id }`; maps terminal status or missing active turn to `terminal: true` with iii-acp lifecycle statuses; returns `{ stopped: false, terminal: true, status: "FINISHED", reason: "no cancellable run id" }` when no active turn exists.
- `--selfcheck`: offline-only assertions covering fixed URL/provider, current-turn user text joining, explicit/list model selection, empty functions allowlist, revision-ordered text/thinking deltas, function start/result frame translation, monotonic `seq` and epoch/frame metadata, early buffering before turn id, early/stale turn completion handling, completed/cancelled/failed/timeout result mapping, and stop status mapping. No engine connection.

## Overrides applied

- Fixed engine URL `ws://127.0.0.1:49134`; ignores `III_URL` per task overlay.
- Provider fixed to `openai-siwc`; non-matching payload providers are rejected; no fallback to paid models.
- Functions policy is always `{ allow: [] }`; `III_CHATGPT_ALLOW_FUNCTIONS` is ignored per task overlay.
- `registerWorker` uses actual installed `iii-sdk` v0.28.0 `workerName` / `workerDescription` options instead of the brief's `metadata` object, which is not in `InitOptions`.
- ACP receives only current-turn user text extracted from `messages`; bridge does not append prior history.

## Static checks and selfcheck

Not run by this implementer per instruction: implementer runs no shell static checks and no selfcheck, including `--selfcheck`. Orchestrator runs:

- `node --check tools/iii-chatgpt/harness-acp-bridge.mjs`
- `node tools/iii-chatgpt/harness-acp-bridge.mjs --selfcheck`

Policy grep terms were checked by reading the written file: no banned backend path, codepath, bind-all address, shell/tool exposure, or secret values present in `tools/iii-chatgpt/`.

## Deviations

None from the task overlay. No other slice files created; no `npm install`; no test or live probe run.
