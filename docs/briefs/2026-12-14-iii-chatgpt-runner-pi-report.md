# Runner fix report: `run-stack.sh` listener checks and `--config` | 2026-12-14

Implementer: Pi `commandcode/deepseek/deepseek-v4.1-flash` sub-agent (Particle free offline fallback). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, fix review round only, with orchestrator overrides.

- [x] `tools/iii-chatgpt/run-stack.sh` runner fix and `docs/briefs/2026-12-14-iii-chatgpt-runner-pi-report.md`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/run-stack.sh`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-runner-pi-report.md`

No other file touched. No settings, runtime, credentials, home config, network, installs, commits, pushes, delegates or tests. No commands run.

## Changes

- Engine launch now uses `--config "${ENGINE_CONFIG}"` instead of `-c`.
- Added `/usr/bin/ss` as fixed `SS_BIN`; `preflight` fails closed if `/usr/bin/ss` is not executable.
- `port_in_use` runs `/usr/bin/ss -H -ltnp` and matches any listener whose local port is `49134`; `ss` failure fails closed. `start_cmd` refuses to start before creating run dirs or launching any process when the port is already in use.
- `proc_pids_only` extracts every `pid=` value from `ss` process output and requires all of them to equal the started engine PID; missing process info fails closed.
- `verify_engine_listener` runs `/usr/bin/ss -H -ltnp`, requires at least one listener on port `49134`, rejects any listener where local address is not exactly `127.0.0.1:49134`, and requires every listener on that port to be held only by the started engine PID.
- `start_cmd` reads the started engine PID after `wait_for_engine` and runs `verify_engine_listener` immediately before starting any worker binary or Node worker. It runs the same check again before printing the stack-running success line. Both checks call `fail_start`, which stops only this runner's PID/start-time/cmdline-matched processes.

## Deviations

None. Worker `--url` flags and `engine.yaml` left unchanged per override.

## Static checks and tests

Not run by this implementer per instruction. Orchestrator handles static checks.
