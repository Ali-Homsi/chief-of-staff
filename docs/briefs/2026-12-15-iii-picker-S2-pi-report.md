# iii picker S2 pi report

- [x] S2: `tools/iii-chatgpt/iii-picker.mjs` written. Process adapter interposes newline-delimited ACP JSON-RPC frames, registers a per-process forwarding function, routes each session's chosen model into `harness_acp::run`, and owns bounded catalog discovery plus child/SDK lifecycle.

## What the file does

- `registerWorker("ws://127.0.0.1:49134", ...)` with a unique worker name (`iii-picker-<pid>`). Function id is `iii_picker_<randomUUID without dashes>::run`, registered before the child is spawned.
- The handler calls only `harness_acp::run`. It forwards the session's selected slug in `model` when known. It adds 15000 ms to a positive finite input timeout, using 600000 ms as the base when no valid timeout was supplied.
- Child is `~/.local/bin/iii-acp`, spawned without a shell from `process.argv.slice(2)`; only the token after `--brain-fn` is replaced by the forwarding id. `--brain-stop-fn`, `--events-function`, `--engine-url`, `--model` are untouched.
- Parent lines: `picker.request(frame)`; a returned local reply is written to the parent and the request is not forwarded, otherwise the original line goes to the child unchanged.
- Child lines: routed through `picker.response(frame)` and written back once. Ordering is serialized through a single promise chain. Non-JSON lines pass through raw; blank lines are dropped.
- Discovery: on a `session/new|load|resume` request, a shared `catalogInFlight` promise calls `provider::openai-siwc::refresh_models` (4s cap), then `router::models::list` with `{provider:"openai-siwc"}` (2s cap) and hands the raw response to `picker.setCatalog`. Refresh failure falls back to the existing router list; list failure keeps stock default behavior. Setup responses await the shared promise up to a 6s deadline and only then enrich, so no prompt can race a catalog. `initialize`, `stop`, notifications and turn responses never wait. Discovery runs once per process, retried only on a later setup request after a failed attempt.
- Lifecycle: stdin EOF ends child stdin and kills it after a 5s grace; `SIGINT|SIGTERM|SIGHUP` kill the child and shut the SDK down; child `close` drains the emit chain, shuts the SDK worker down, flushes stdout, exits with the child's code; child spawn `error` exits 1. `console.log|info|debug` are redirected to stderr so only ACP frames reach stdout; nothing logs prompts, payloads, identifiers, auth or raw error bodies.

## Interface assumptions taken from the brief (S1 not yet on disk)

`createPicker()` returns `{setCatalog, request, response, modelFor}`; `request` returns a local JSON-RPC response or `null`; `response` returns the frame (enriched or unchanged); `modelFor` returns the slug or `undefined`; `setCatalog` receives the raw `router::models::list` response. No other coupling to S1.

## Deviations

1. One read-only module-resolution check was run with `node -e` against the installed `iii-sdk` to confirm `createRequire(~/.local/share/iii-chatgpt/package.json)("iii-sdk").registerWorker` resolves through the CJS export. No writes, no network, no engine calls. Everything else was read-only inspection.
2. No `--selfcheck` was added to this file. The process adapter's behavior needs a spawned child and an engine, so the offline checks stay in S1; the gate here is the orchestrator's `node --check`.

## Handoff notes (outside this slice, no change made)

- `install-user-local.sh` stages only `siwc-cli.mjs`, `provider-openai-siwc.mjs`, `harness-acp-bridge.mjs` and the two `lib/` files. Once S3 points the installed launcher at `$SCRIPT_DIR/iii-picker.mjs`, both `iii-picker.mjs` and `iii-picker-state.mjs` must be staged into `~/.local/share/iii-chatgpt/`, or the installed launcher will fail on a missing import.
- S3 changes only the launcher's last `exec`; the launcher keeps passing `--engine-url`, `--brain-fn harness_acp::run`, `--brain-stop-fn`, `--events-function`. Any change to those tokens breaks the fixed routes assumed here.
- Registration lands on the existing loopback websocket at connect time, and the first prompt arrives only after ACP setup round trips. No connect barrier was added for that reason; if a first prompt ever reports a missing function, the cause is engine connectivity, not frame routing.
- Nothing was probed live: routing, discovery and termination are inspected, not executed. No test runs, no T3 restart, no settings or credential access.
