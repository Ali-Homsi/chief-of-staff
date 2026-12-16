# Slice S5 report: user-local iii stack config, installer, runner and ACP launcher | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (Particle free 404 fallback). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S5 only, with orchestrator overrides.

- [x] S5 `tools/iii-chatgpt/engine.yaml`, `tools/iii-chatgpt/install-user-local.sh`, `tools/iii-chatgpt/run-stack.sh`, `tools/iii-chatgpt/iii-acp-launcher.sh`, `tools/iii-chatgpt/README.md`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/engine.yaml`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/install-user-local.sh`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/run-stack.sh`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/iii-acp-launcher.sh`
- `/home/xcreation/cos-agent/tools/iii-chatgpt/README.md`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s5-pi-report.md`

No other file touched. No settings, runtime files, credentials, home config, services, network, installs, commits or pushes.

## What was implemented

`engine.yaml`: replaces the compose template. Declares `iii-worker-manager` with `config.host: 127.0.0.1` and `config.port: 49134` (never the default external bind), and `configuration` with `config.adapter.name: fs` and `config.adapter.config.directory: ./config`. No other engines, services or ports.

`install-user-local.sh`: user-local, no downloads and no compose. Preflights the existing node binary, `~/.local/bin/iii`, `~/.local/bin/iii-acp` and preinstalled `iii-sdk`. Creates private `0700` directories (`~/.local/share/iii-chatgpt`, `~/.config/iii-chatgpt`, `~/.local/state/iii-chatgpt/{logs,pids,run,run/config}`). Stages only the project mjs files (`siwc-cli.mjs`, `provider-openai-siwc.mjs`, `harness-acp-bridge.mjs`, `lib/siwc-auth.mjs`, `lib/siwc-responses.mjs`) into `~/.local/share/iii-chatgpt/` with mode `0600`, leaving preinstalled `node_modules`, `package.json` and binaries untouched. Runs `node siwc-cli.mjs init-host` for this host's non-secret host id. Does not start services or log in.

`run-stack.sh`: user-local `start|stop|status`. `start` preflights, ensures private dirs, enters the private isolated cwd `~/.local/state/iii-chatgpt/run`, runs `~/.local/bin/iii -c <absolute engine.yaml>`, waits for TCP readiness on `127.0.0.1:49134`, then starts pinned `~/.local/share/iii-chatgpt/bin/{state,queue,secrets,session-manager,llm-router,context-manager,harness}` each with `--url ws://127.0.0.1:49134`, then the two Node workers with explicit `~/.nvm/versions/node/v22.23.2/bin/node`. Uses `umask 077`, `III_TELEMETRY_ENABLED=false`, fixed `III_URL=ws://127.0.0.1:49134`, logs under `~/.local/state/iii-chatgpt/logs`. Pid files store `pid starttime`; every check compares `/proc/<pid>/stat` start time and expected cmdline marker to protect against PID reuse. Any startup error runs `fail_start`, stopping all processes started so far and exiting non-zero with a visible failure line. `stop` terminates in reverse order with TERM then KILL only for matching identity and removes stale pid files. `status` prints a visible per-process and summary line.

`iii-acp-launcher.sh`: executable T3 `commandPath`. Sets `PATH`, checks `~/.local/bin/iii-acp`, runs a fast TCP preflight to fixed `127.0.0.1:49134` and fails with a clear message pointing to `run-stack.sh start`, then `exec`s stock `~/.local/bin/iii-acp` with fixed `--engine-url ws://127.0.0.1:49134`, `--brain-fn harness_acp::run`, `--brain-stop-fn harness_acp::stop`, `--events-function harness_acp::on-agent-event`, `--provider openai-siwc`, optional `--model` from `III_CHATGPT_DEFAULT_MODEL`, and passes through `"$@"`. No `III_URL` or other loopback override is read.

`README.md`: operator runbook covering staging on xvps, personal-device-only SIWC sign-in, transferring only `credentials.json` via `scp` with `chmod 600` and not overwriting `host-id`, non-secret `status` verification, manual `run-stack.sh` start/status/stop, additive-only T3 provider registration, and troubleshooting. States clearly never to paste credentials or tokens into chat, logs or agents, and no tunneling.

## Overrides applied as brief update

- Compose template and compose install/run dropped: replaced by `engine.yaml`, bare engine `~/.local/bin/iii -c <absolute config>`, and pinned local worker binaries plus Node workers from the installed runtime tree.
- Installer performs no downloads and no compose; it only stages project mjs files, sets permissions, initialises empty config directories and runs `siwc-cli.mjs init-host`.
- Launcher uses fixed loopback engine URL and stock `~/.local/bin/iii-acp` exact args; no environment override of the engine URL.
- Runner uses private isolated cwd, `umask 077`, telemetry disabled, explicit Node path, fixed URLs, PID-reuse protection and partial-startup cleanup. No systemd and no auto-start.
- README covers personal-device-only sign-in and forbids pasting credentials.

## Static checks and selfcheck

Not run by this implementer per instruction. Orchestrator runs:

- `bash -n tools/iii-chatgpt/install-user-local.sh`
- `bash -n tools/iii-chatgpt/run-stack.sh`
- `bash -n tools/iii-chatgpt/iii-acp-launcher.sh`
- YAML parse check of `tools/iii-chatgpt/engine.yaml`
- `chmod +x` on the three shell scripts (implementer does not chmod)

No tests, no selfcheck, no live stack start, no network, no installs.

## Deviations

None beyond the orchestrator overrides above.

## Unresolved risks

- `install-user-local.sh` expects the other slice files (`provider-openai-siwc.mjs`, `harness-acp-bridge.mjs`, `lib/siwc-responses.mjs`) to exist before it runs; it fails early with a clear missing-file message otherwise.
- `run-stack.sh` assumes the pinned worker binaries accept `--url ws://127.0.0.1:49134`, as specified in the overrides.
- `engine.yaml` uses the `workers:` block names specified in the overrides; if the preinstalled `iii` v0.28.0 binary rejects inline `workers:` on this build, the orchestrator probe will surface it before Ali starts the stack.
- Shell scripts are not executable yet; orchestrator handles `chmod +x`.
