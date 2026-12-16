# iii picker S3 pi report

- [x] S3: `tools/iii-chatgpt/iii-acp-launcher.sh` last exec now launches the existing `"$HOME/.nvm/versions/node/v22.23.2/bin/node" "$SCRIPT_DIR/iii-picker.mjs"` with the same `"${args[@]}" "$@"`. All earlier paths, engine checks, permissions and executable mode stay unchanged.

## Deviations

None. Only the single final `exec` line changed; no settings, installer, staging, or other files touched. No shell writes, probes, tests or network calls.
