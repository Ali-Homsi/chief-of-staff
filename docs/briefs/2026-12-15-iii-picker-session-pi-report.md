# iii picker session pi report

- [x] Session correction: `tools/iii-chatgpt/iii-picker-state.mjs` now rejects unknown or closed session ids in `session/set_model`, records the advertised first actual catalog slug on every successful setup so `modelFor` returns it until explicit selection or close, filters `default`/`acp-default` placeholders, and keeps explicit choices, session isolation and empty-catalog passthrough. Inline selfcheck updated; not run.

## What changed

- `catalogFrom` skips model ids `default` and `acp-default` after deriving `id` (or `slug`), before dedupe.
- `request` rejects `session/set_model` unless the session is known (present in `selections`, which successful setups now populate) and the model is in the advertised catalog. Unknown and closed ids get `-32602`; explicit choices are unchanged.
- `response` records `catalog[0].modelId` for a successful `session/new|load|resume` when the session has no existing selection, so `modelFor` returns the advertised default. Existing selections, including stale explicit ones, are not remapped. An empty catalog still returns the frame untouched.
- A successful `session/close` still deletes only that session's selection; a failed close leaves it.
- Selfcheck now covers placeholder filtering, setup-default recording, unknown session rejection, closed session rejection, and empty-catalog non-recording.

## Gates

- No `node --check`, no `--selfcheck` run, no commands, network, probes or test runs. The orchestrator gates both modules and the independent reviews.

## Deviations

- None from the scoped correction. Known-session state reuses the `selections` map populated by successful setups rather than adding a second set.
