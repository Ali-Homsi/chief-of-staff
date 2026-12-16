# iii picker S1 pi report

- [x] S1: `tools/iii-chatgpt/iii-picker-state.mjs` written as pure synchronous state. `createPicker()` returns `{setCatalog, request, response, modelFor}` with per-process maps only, no async, no I/O.

## What the file does

- `setCatalog(raw)` accepts a router response object (`{models:[...]}`, also `data`/`items`) or a bare array. Keeps only entries whose `provider` is exactly `openai-siwc`, with a nonempty string `id` (falls back to `slug` only when `id` is absent), deduplicated in router order, and maps each to `{modelId, name}` with `name = display_name || id`. Returns the kept count. No placeholder or invented entries.
- `request(frame)` handles editor requests only (id is a string or number). `session/new`, `session/load`, `session/resume` and `session/close` are recorded in a pending map keyed by `${typeof id}:${String(id)}` and forwarded (`null`). `session/set_model` is answered locally: valid `params.sessionId` and `params.modelId` (both nonempty, model advertised in the catalog) set the selection and return `{jsonrpc:"2.0",id,result:{}}`; anything else returns `-32602` and leaves the selection untouched. Every other frame returns `null` unchanged.
- `response(frame)` only touches responses whose id matches a pending editor request (strings and numbers never collide). It clears the pending entry, passes errors through untouched, clears a session's selection only when `session/close` succeeded, and otherwise resolves the session id from `result.sessionId` or the request's `params.sessionId` (migrating a saved selection when a `load`/`resume` child id differs), then adds `result.models = {currentModelId, availableModels:[{modelId,name}]}` in router order with `currentModelId` = the session's kept selection, else the first advertised slug. With an empty catalog nothing is added, so stock default behavior stays. Errors, notifications, reverse calls and untracked frames pass through by identity.
- `modelFor(sessionId)` returns `undefined` for unknown sessions. After the session fix it stores and forwards the first advertised model until the user picks another.

## Gates

- No `node --check`, no `--selfcheck` run, no probes, no network, no shell writes: only read-only reads of the existing adapter, bridge and installed SDK tree. Orchestrator runs the gate.
- Optional offline `--selfcheck` (`node iii-picker-state.mjs --selfcheck`, guarded by the module-entry check) covers `{models}` and array catalogs, filtering/dedupe/order, mixed string and number ids, reordered responses, parallel session isolation, valid and invalid `set_model`, load with a saved selection, `params.sessionId` fallback, successful close vs failed close, error/notification/reverse-call passthrough and empty-catalog passthrough. Not run.

## Deviations

1. Catalog parsing also accepts `data` and `items` keys (same list shape) and falls back to `slug` when `id` is missing. Both are one-expression aliases of the brief's `{models:[...]}` / array requirement and keep strict provider filtering; no other field is invented.
2. `setCatalog` returns the kept count (unused by S2) purely so the selfcheck can assert filtering; no behavior depends on it.

## Notes for review (no change made)

- S2's `picker.response(frame) ?? frame` and `picker.request(frame)` call shapes match this module exactly. S2 passes the raw `router::models::list` result straight to `setCatalog`.
- The installed launcher must stage both `iii-picker.mjs` and `iii-picker-state.mjs` (S2 handoff note); S1 adds nothing to that list.
- Swapping the launcher's `exec` remains S3; this slice touches no launcher, setting, credential or config file.
