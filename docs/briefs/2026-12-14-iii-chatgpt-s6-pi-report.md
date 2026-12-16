# Slice S6 report: additive-only T3 Code provider registration helper | 2026-12-14

Implementer: Pi DeepSeek V4.1 Flash sub-agent (Particle free returned 404 fallback). Brief: `docs/briefs/2026-12-14-iii-chatgpt.md`, Slice S6 only, with orchestrator overrides.

- [x] S6 `tools/iii-chatgpt/register-t3-provider.mjs`, `docs/briefs/2026-12-14-iii-chatgpt-s6-pi-report.md`

## Files touched

- `/home/xcreation/cos-agent/tools/iii-chatgpt/register-t3-provider.mjs`
- `/home/xcreation/cos-agent/docs/briefs/2026-12-14-iii-chatgpt-s6-pi-report.md`

No other file touched. No live settings read or changed, no home config touched, no network, no installs, no commits or pushes, no delegates, no shell writes.

## What was implemented

`register-t3-provider.mjs` (standalone ESM, Node.js v22 built-ins only, zero external dependencies):

- Default target `$HOME/.t3/userdata/settings.json`; `--settings-path <path>` override plus `--launcher-path <path>` for controlled testing. Default launcher path resolves to `tools/iii-chatgpt/iii-acp-launcher.sh` beside the script.
- Modes: `--dry-run` (default preview of an additive apply), `--stage` (writes exact `iiiChatgpt` entry with `enabled: false` and `config.enabled: false`), `--apply` (enables that same exact matching staged entry, or adds the enabled entry), `--remove` (deletes only `providerInstances.iiiChatgpt`), `--selfcheck` (offline temp-dir contract checks).
- Exact schema matches the brief (`driver: "acpRegistry"`, `displayName: "iii (ChatGPT)"`, local `source`, `commandPath`, empty `agentId`, `commandArgs`, `customModels`). Staged and enabled entries differ only in the two `enabled` flags, so `--apply` accepts the exact staged entry after consent.
- Strict conflict refusal: an existing `providerInstances.iiiChatgpt` that is neither the exact desired entry nor the exact staged entry causes a controlled error and no write. Arrays/null/non-object `providerInstances` and non-object roots are refused.
- Preserves semantics of all existing top-level keys, all other `providerInstances` entries and their nested values; only `providerInstances.iiiChatgpt` is added or removed. Object key order from JSON.parse is retained; output is 2-space JSON with trailing newline.
- Refuses symlinked settings path (`lstat` plus `O_NOFOLLOW` read) and symlinked launcher; refuses non-regular settings path.
- `--stage` and `--apply` verify the launcher exists, is a regular non-symlink file and is executable. `--remove` does not require the launcher.
- Backup-first: when changed and the original file exists, writes a timestamped `settings.json.bak.<timestamp>` beside the settings file with exclusive create, mode `0600`, fsync. Writes updated JSON to a unique temp file with `wx` and mode `0600`, fsyncs, then re-reads the original settings file and compares bytes (including existence) again before `rename`. Any external change aborts, removes the temp file and leaves the external content untouched. Renamed file is chmod `0600` and parent directory fsynced best-effort.
- Output hygiene: mutations print only `{ ok: true, instanceId: "iiiChatgpt", backupPath, changed }`; dry-run prints `{ ok: true, mode: "dry-run", action: "apply", instanceId: "iiiChatgpt", changed, backupPath: null }`. Never prints settings contents, existing provider entries, tokens or raw parse error text. Errors use controlled safe messages only.
- `--selfcheck` (offline, temp dir only): covers dry-run no-write/no-backup, stage exact disabled entry + backup `0600` + preservation of existing providers and other keys, idempotent restage, apply enabling the exact staged entry, idempotent re-apply, remove restoring only the new key removal, conflict refusal without writes, symlink refusal with target untouched, concurrent-change detection before rename with temp cleanup, invalid JSON and malformed `providerInstances` refusal, and missing/non-executable launcher refusal. Ends with a visible `register-t3-provider selfcheck ok: <n> checks` line or a non-zero failure.

## Overrides applied

- Particle free unavailable (404): used Pi `commandcode/deepseek/deepseek-v4.1-flash` per fallback rule.
- Standalone registration helper as specified; no integration with other slices.
- Added `--stage` disabled-until-consent plus `--apply` enable-only-exact-staged behavior.
- Strict refusal of conflicting existing `iiiChatgpt`, byte re-compare of original settings immediately before rename, symlink refusal, and preservation of all existing keys.

## Static checks and selfcheck

Not run by this implementer per instruction. Orchestrator runs:

- `node --check tools/iii-chatgpt/register-t3-provider.mjs`
- `node tools/iii-chatgpt/register-t3-provider.mjs --selfcheck`

Policy terms (banned Codex/backend paths, bind-all address, raw tokens) were not introduced; no external dependencies.

## Deviations

None beyond the orchestrator overrides above. Added optional `--launcher-path` flag for isolated selfcheck/operator selection; it defaults to the script-adjacent `iii-acp-launcher.sh`.

## Unresolved risks

- Existing settings file formatting is normalized to 2-space JSON on write (semantics preserved, byte layout not).
- The re-compare before rename narrows but does not eliminate a concurrent-writer race between the comparison and rename; no lockfile is used because T3 settings only change on explicit operator action.
- Backup creation happens before the pre-rename re-compare, so an aborted concurrent update can leave a timestamped backup of the file as originally read.
