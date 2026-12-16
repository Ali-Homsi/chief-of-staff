# iii (ChatGPT) local provider for T3 Code

User-local, loopback-only iii Harness stack backed by official OpenAI Sign in with ChatGPT (SIWC) token sharing.
No system service, no auto-start, no tunnels, no existing T3 providers changed.

## Choosing a model

Select **iii (ChatGPT)** in a new T3 thread and choose a model from the list. The launcher runs `iii-picker.mjs` and `iii-picker-state.mjs` from this directory. Keep both files beside the launcher. Each new adapter process asks the signed-in provider to refresh the model catalog during session setup. The first model in the returned list is the initial choice. Changing it affects that session only.

T3 can cache a successful provider lookup for 15 minutes. If a thread opened before the change still shows **Default**, refresh the provider list and open a fresh thread. If discovery fails, the adapter uses the router's existing list when available. With no catalog it keeps the original default behavior.

Runtime paths:

- Binaries: `~/.local/bin/iii`, `~/.local/bin/iii-acp`
- Staged project mjs files, stock worker binaries, `iii-sdk`: `~/.local/share/iii-chatgpt/`
- Credentials and host identity: `~/.config/iii-chatgpt/` (`0700`; `host-id` and `credentials.json` are `0600`)
- Runtime cwd, config adapter directory, logs and pid files: `~/.local/state/iii-chatgpt/`
- Engine config: `tools/iii-chatgpt/engine.yaml` (binds `127.0.0.1:49134`, config adapter `fs` at `./config`)

## 1. Stage on xvps

Assumes the preinstalled binaries and `iii-sdk` are already in the runtime tree. This script does not download anything, does not use compose, does not start services, and does not sign in.

```bash
bash ~/cos-agent/tools/iii-chatgpt/install-user-local.sh
```

It stages only `siwc-cli.mjs`, `provider-openai-siwc.mjs`, `harness-acp-bridge.mjs`, `lib/siwc-auth.mjs` and `lib/siwc-responses.mjs`, sets permissions, creates the empty config directories, and runs `init-host` for this host's non-secret host id.

## 2. Sign in on your personal device

Sign-in happens only on your personal computer with a browser. Do not run login on xvps, do not tunnel xvps, and never paste credentials or tokens into chat, logs, notes or any agent.

On your computer, use Node.js 22 or newer and your SSH alias for the VPS. The following commands assume `xvps` connects as `xcreation`. Only the two sign-in files are needed.

```bash
mkdir -p ~/iii-login/lib
cd ~/iii-login
scp xvps:cos-agent/tools/iii-chatgpt/siwc-cli.mjs .
scp xvps:cos-agent/tools/iii-chatgpt/lib/siwc-auth.mjs lib/
node siwc-cli.mjs login
```

Complete the official ChatGPT sign-in in the browser on the loopback callback (`http://127.0.0.1:<port>/auth/callback`). It writes `~/.config/iii-chatgpt/credentials.json` with mode `0600` and prints only non-secret metadata.

## 3. Transfer the credentials file only

From your personal device:

```bash
scp -p ~/.config/iii-chatgpt/credentials.json xvps:.config/iii-chatgpt/credentials.json
```

On xvps:

```bash
chmod 600 ~/.config/iii-chatgpt/credentials.json
```

Keep each device's own `host-id`. After transfer, only the VPS should refresh this registration. See [OpenAI's self-hosted VM guide](https://developers.openai.com/siwc/token-sharing-open-source/self-hosted-vms).

## 4. Verify metadata on xvps

```bash
~/.nvm/versions/node/v22.23.2/bin/node ~/.local/share/iii-chatgpt/siwc-cli.mjs status
```

Expected: `credentials_present: true`, `has_direct_scope: true`, `host_id_present: true`. `status` never prints tokens or raw file contents.

## 5. Start or stop the loopback stack

```bash
bash ~/cos-agent/tools/iii-chatgpt/run-stack.sh start
bash ~/cos-agent/tools/iii-chatgpt/run-stack.sh status
```

`start` launches `iii -c <absolute engine.yaml>`, waits for `127.0.0.1:49134`, then starts the pinned worker binaries with `--url ws://127.0.0.1:49134` and the two Node workers. Logs and pid files stay under `~/.local/state/iii-chatgpt/`. The runner uses a private cwd, `umask 077`, disables telemetry, verifies PID identity before stop, and stops partial startup on any error. There is no systemd unit and no auto-start.

To stop it later, run `bash ~/cos-agent/tools/iii-chatgpt/run-stack.sh stop`.

## 6. Register the new T3 Code provider

The `--stage` option adds the provider in a disabled state before consent. Use `--apply` after consent and startup.

```bash
~/.nvm/versions/node/v22.23.2/bin/node ~/cos-agent/tools/iii-chatgpt/register-t3-provider.mjs --dry-run
~/.nvm/versions/node/v22.23.2/bin/node ~/cos-agent/tools/iii-chatgpt/register-t3-provider.mjs --apply
```

Then reload T3 Code to see `iii (ChatGPT)` (`providerInstances.iiiChatgpt`). Only that key is added, existing providers are untouched, and a `0600` backup is written first. Rollback with `--remove`.

## Troubleshooting

- Launcher reports the engine is not listening: run `run-stack.sh start`.
- Worker failures: check `~/.local/state/iii-chatgpt/logs/<name>.log`.
- `status` reports `reauth_required`: repeat the personal-device sign-in and `scp` steps.
- Model tool calls are disabled. This version supports chat and planning only.
- Never print or copy `credentials.json` contents into chat, reports or logs.
