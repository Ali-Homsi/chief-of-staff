# iii model picker for T3 Code, 2026-12-15

Expose the current ChatGPT catalog and route each ACP session's chosen model. Preserve the running iii workers, all T3 settings, aliases, manual choices, credentials and existing sessions. No other providers, installation, service restarts, model calls, test runs, scheduled jobs or Neon delegation. Chat and planning only.

## Evidence

The local T3 executable's ACP adapter reads session setup models, falls back to default when none exist and calls session/set_model for a listed noncurrent choice when no model config option exists. The local router returns {models:[{provider,id,display_name,...}]} with gpt-6.3-astra currently first. The installed provider has provider::openai-siwc::refresh_models to fetch /v1/models and reconcile the router. No hardcoded model list.

Upstream https://github.com/iii-hq/workers/blob/main/acp/src/handler.rs run_external_brain calls external_brain_payload with its process-wide brain_model. session/set_config_option only stores values. Setting customModels or intercepting the UI alone would silently misroute prompts. The existing harness-acp-bridge.mjs resolveModel honors explicit payload.model and runTurn routes it to harness::send. No bridge edit required.

## Implementation

One implementer per slice, Particle free then automatic Pi Command Code DeepSeek V4.1 Flash fallback on unavailability. Read AGENTS.md, rules/INDEX.md section 0 and its mandatory files, rules/RULES.md §18 and ~/Repos/agent-rules/README.md plus applicable files. Follow the parent brief's no-secret, loopback-only, no X and no settings rules. Read only the installed SDK's public declarations under ~/.local/share/iii-chatgpt/node_modules/iii-sdk for interface checks. Each writes one checkbox and deviations in docs/briefs/2026-12-15-iii-picker-SN-pi-report.md. No shell writes. No probes or test runs by agents. Preserve other files.

### S1 Pure session state in tools/iii-chatgpt/iii-picker-state.mjs

Export createPicker() returning {setCatalog(response), request(frame), response(frame), modelFor(sessionId)}. request(frame) returns a local JSON-RPC response for session/set_model or null to forward unchanged. response(frame) returns a possibly enriched child frame. modelFor returns the chosen slug string for the given session, undefined when not known. Use maps per process. Track only editor request IDs (strings or numbers) and corresponding session/new, session/load, session/resume and session/close. Use child result.sessionId or request params.sessionId. Preserve errors, async notifications and reverse calls. On successful setup add result.models = {currentModelId,availableModels:[{modelId:id,name:display_name||id}]}. Filter for provider openai-siwc, nonempty string IDs, deduplicate in router order. Current defaults to the first actual slug. Keep an existing selection for that session when valid. Do not invent choices. T3 reapplies saved model selections at setup. Do not announce a competing config option.

Intercept session/set_model locally, validate params.sessionId and params.modelId against the advertised catalog, return {jsonrpc:"2.0",id,result:{}} or -32602 without changing selection. Keep sessions isolated. Clear only a successfully closed session. Avoid remapping an explicit stale selection to a different slug. Empty discovery should preserve stock default behavior. Optional offline --selfcheck covers mixed IDs, parallel sessions, reordering, invalid choice, load, close, errors and raw passthrough. Do not run.

### S2 Process adapter in tools/iii-chatgpt/iii-picker.mjs

Import createPicker from ./iii-picker-state.mjs, node built-ins, and iii-sdk via createRequire anchored at the existing ~/.local/share/iii-chatgpt/package.json (or ESM import resolved there). Direct node entry point, no npm install. Bind only to ws://127.0.0.1:49134 with registerWorker, unique worker and function namespace e.g. iii_picker_<randomUUID without dashes>::run. Register before serving. Its handler forwards worker.call({function_id:"harness_acp::run",payload:{...input,model:chosen},timeoutMs:...}) where chosen = picker.modelFor(input.session_id). If none, leave original payload untouched. Preserve session_id, message shape, turn result, stop and event routes, and use timeoutMs in milliseconds based on input.timeout_ms plus a small margin. Never expose a general function proxy. SDK logs must not enter ACP stdout. No prompts, payloads, identifiers, auth or raw errors logged.

Use the existing provider's refresh_models function once at fresh ACP discovery, bounded to keep T3 responsive. Read router::models::list with {provider:"openai-siwc"} and pass to setCatalog. Prefer recently reconciled models, fall back to existing router list on refresh error or deadline. Ensure discovery on future ACP launches obtains new models, without refreshing per prompt. Initiate discovery on demand before returning setup responses, with a bounded shared promise. Do not block initialize, stop or unrelated frames. Preserve wire ordering and avoid racing a prompt against a preceding selection. No model calls.

Spawn ~/.local/bin/iii-acp without shell using original argv from process.argv.slice(2), replace only the launcher argument following --brain-fn (expected harness_acp::run) with the unique forwarding function. Keep --events-function harness_acp::on-agent-event and --brain-stop-fn harness_acp::stop. Interpose JSON-RPC newline-delimited frames via node:readline, write each line once. Parent requests -> picker.request, local reply to parent when present, otherwise original to child. Child responses -> picker.response then parent. Do not mutate arbitrary ACP messages. Cleanly terminate owned child and SDK on EOF/error/signals and exit when child exits. No orphan workers. Keep code small.

### S3 Launcher, after S1 and S2

Change only the last exec in tools/iii-chatgpt/iii-acp-launcher.sh to launch the existing "$HOME/.nvm/versions/node/v22.23.2/bin/node" "$SCRIPT_DIR/iii-picker.mjs" with the same "${args[@]}" "$@". Keep current paths, engine checks, permissions and launcher executable. Revert that exec for rollback. No setting writes. Existing sessions keep their old process until a new connection.

## Gates and handoff

Orchestrator runs node --check on both modules using Node 22.23.2, bash -n on the launcher and verifies executable mode. Two fresh independent read-only Pi DeepSeek reviewers inspect the same diff incl routing, bounded discovery and termination, then fixes until PASS. No --selfcheck runs, prompt tests, T3 restarts or settings edits. Inspect live iii router metadata and T3 provider catalog on rediscovery if permitted. Report discovery separately from any untested live selection. If cached, use T3 refresh or a new connection. Record through cosctl.py remember that the existing launcher now advertises ChatGPT models and forwards each session choice, with date, file paths and follow-up.
