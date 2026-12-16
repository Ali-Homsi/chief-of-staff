# Slice S2 report: strict SIWC Responses wire mapper and SSE translator | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (this task). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S2 only.

- [x] S2 `tools/iii-chatgpt/lib/siwc-responses.mjs` and this report

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/lib/siwc-responses.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s2-pi-report.md`

No other file touched. No settings, runtime files, credentials, or home config read or written. No network, installs, commits, push, shell writes, or delegates.

## What was implemented

`lib/siwc-responses.mjs` is pure ESM with Node.js v22 built-ins only (`node:url` for main detection). Zero external imports, zero network I/O, zero credential reads.

- Constants: `SIWC_RESPONSES_URL`, `SIWC_MODELS_URL`, frozen `FORBIDDEN_RESPONSE_FIELDS` (all 16 preview-rejected fields), and a strict top-level allowlist (`model`, `input`, `instructions`, `tools`, `reasoning`, `text`, `prompt_cache_key`, `stream`, `store`).
- Tool names: `encodeToolName` maps `::` to `__`; `decodeToolName` resolves through a wire-to-original map (Map or plain object) with `__` to `::` fallback; `buildToolNameMap` builds a collision-free exact round-trip lookup.
- `reorderDisplacedResults`: moves matching `function_result` messages directly after the assistant message that emitted their `function_call`, preserving relative order and leaving orphan results in place. Does not mutate input.
- `buildSiwcResponsesBody`: maps user text and images (`input_text`, `input_image`), assistant text (`output_text`) and `function_call` items, `function_result` to `function_call_output` with stringified output, developer messages, custom messages/items, and system messages or custom system items into top-level `instructions` only. Always emits `store: false` and `stream: true`. Maps tools to `{ type: "function", name, description, parameters, strict: false }`, maps `thinking_level` (`low`/`medium`/`high`/`xhigh`) to `reasoning.effort`, maps `response_format` to sanitized `text.format`, sets `prompt_cache_key` from `session_id`, and ignores `max_output_tokens` and provider options.
- `assertSiwcBodyCompliant`: enforces `store: false`, `stream: true`, the strict top-level allowlist, the forbidden-field denylist, and rejects any `input[]` item with `role: "system"`.
- `parseSiwcModelsCatalog`: reads SIWC `.models[]`, keeps entries with a non-empty `slug` and `visibility === "list"` (or omitted), maps to llm-router `Model` objects, and ignores API-key-shaped catalogs.
- `classifySiwcHttpError`: parses both `{"detail": ...}` and `{"error": {"code", "type", "message"}}`; maps 401 to `auth_expired` (`retryable: false`, `needsRefresh: true`), usage-limit admission or 429 usage-limit detail to `rate_limited` with `error_details.usage_limit`, `subscription_sharing_usage_unavailable` to `transient`, `context_length_exceeded` to `context_overflow`, 408/429/5xx to `transient`, and other 4xx to `permanent`.
- `createSseEventTranslator`: stateful SSE line parser (`pushChunk` and `finish`) with cross-chunk buffering, multi-line data joins, CRLF handling, comments, and `[DONE]` handling. Emits ordered `AssistantMessageEvent` frames: `start`, `text_start`/`text_delta`/`text_end`, `thinking_start`/`thinking_delta`/`thinking_end`, `functioncall_start`/`functioncall_delta` (`{ type, delta, id }`)/`functioncall_end`, `usage`, and one terminal `done` or `error`. Decodes wire tool names through `toolNameMap`, parses `function_call_arguments.done` JSON into an object with `{ _raw }` fallback when malformed or non-object, maps `response.completed` to `done` (`stop_reason: "function_call"` when a tool call exists, else `"end"`), maps `response.incomplete` to `stop_reason: "length"` on `max_output_tokens` and `"end"` otherwise, maps `response.failed` `subscription_sharing_usage_limit_exceeded` to an `error` frame whose `error` object carries `error_kind: "rate_limited"` and `error_details: { usage_limit: true }`, and emits a `transient` error if the stream ends before a terminal event. Error text is sanitized and capped; no tokens or raw bodies are included in frames or errors.
- `--selfcheck` main entry: offline assertions covering forbidden-field rejection and stripping, no `role: "system"` in `input`, displaced `function_result` reordering, system section joining, `.models[].slug` parsing, detail and error-body HTTP classification, full text plus tool-call plus `response.completed` SSE replay fed in 11-character chunks, malformed arguments fallback, `response.incomplete` length mapping, and mid-stream `response.failed` usage-limit mapping. It uses no network, no engine connection, and no secret files.

## Overrides applied

- Only official Responses API documented fields are emitted: strict top-level allowlist plus denylist, `store: false`, `stream: true`, no top-level `max_output_tokens`, and no `role: "system"` input items.
- System prompts and system input messages go into top-level `instructions`; custom items with `role: "system"` are converted to instructions text before mapping.
- SSE error and usage-limit frames carry sanitized messages, never raw response bodies or token strings.

## Static checks and selfcheck

Not run by this implementer per instruction: implementer runs no shell static checks and no selfcheck, including `--selfcheck`. Orchestrator runs:

- `node --check tools/iii-chatgpt/lib/siwc-responses.mjs`
- `node tools/iii-chatgpt/lib/siwc-responses.mjs --selfcheck`

Policy grep terms were checked by reading the written file: no banned backend path, codex reference, bind-all address, or raw token literals present in `tools/iii-chatgpt/`.

## Deviations

None. No other slice files created; no test run, no `--selfcheck` run, no install, no commit, no push.
