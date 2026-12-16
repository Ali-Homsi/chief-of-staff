# Fix report: run-stack.sh pidfile scope | 2026-12-15

Implementer: Pi sub-agent, `commandcode/deepseek/deepseek-v4.1-flash`. Brief: fix round for `docs/briefs/2026-12-14-iii-chatgpt.md` S5, `tools/iii-chatgpt/run-stack.sh` lines 79 and 87 only.

- [x] `tools/iii-chatgpt/run-stack.sh` lines 79 and 87: in `pidfile_live` and `stop_one`, `local` now declares `pf` without a value and `pf="${PID_DIR}/${name}.pid"` is assigned on the next line, so `${name}` resolves to this call's value instead of the caller's leftover `name` (`harness-acp-bridge.pid`). Executable bit `0755` unchanged. Nothing else touched.

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/run-stack.sh`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-15-iii-pid-pi-report.md`

No other file touched. No settings, runtime files, credentials, config, browser or runtime reads, no network, no commands, no launches, no tests, no installs, no commits, no delegation.

## Exact change

`pidfile_live` and `stop_one` now read:

```bash
  local name="$1" marker="$2" pf pid st      # pidfile_live (pf, pid, st)
  pf="${PID_DIR}/${name}.pid"
```

```bash
  local name="$1" marker="$2" pf pid st i    # stop_one
  pf="${PID_DIR}/${name}.pid"
```

`status_cmd` (line 301) already assigned `pf` on its own line and is untouched.

## Static checks

Not run by this implementer per instruction. Orchestrator runs `bash -n tools/iii-chatgpt/run-stack.sh`.

## Deviations

None. Only lines 79 and 87 changed, exactly as briefed.
