#!/usr/bin/env bash
# Stage the project runtime mjs files into the preinstalled user-local tree.
# No downloads, no compose, no service start, no login, no secrets printed.
set -euo pipefail
umask 077

export III_TELEMETRY_ENABLED=false

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
INSTALL_DIR="${HOME}/.local/share/iii-chatgpt"
CONFIG_DIR="${HOME}/.config/iii-chatgpt"
STATE_DIR="${HOME}/.local/state/iii-chatgpt"
RUN_CWD="${STATE_DIR}/run"
ENGINE_CONFIG_DIR="${RUN_CWD}/config"
NODE_BIN="${HOME}/.nvm/versions/node/v22.23.2/bin/node"

fail() {
  printf 'install failed: %s\n' "$*" >&2
  exit 1
}

[[ -x "${NODE_BIN}" ]] || fail "node binary missing: ${NODE_BIN}"
[[ -x "${HOME}/.local/bin/iii" ]] || fail "iii binary missing: ${HOME}/.local/bin/iii"
[[ -x "${HOME}/.local/bin/iii-acp" ]] || fail "iii-acp binary missing: ${HOME}/.local/bin/iii-acp"
[[ -f "${INSTALL_DIR}/node_modules/iii-sdk/package.json" ]] || fail "iii-sdk is not preinstalled in ${INSTALL_DIR}/node_modules"

MAIN_FILES=(siwc-cli.mjs provider-openai-siwc.mjs harness-acp-bridge.mjs)
LIB_FILES=(lib/siwc-auth.mjs lib/siwc-responses.mjs)

for f in "${MAIN_FILES[@]}" "${LIB_FILES[@]}"; do
  [[ -f "${SCRIPT_DIR}/${f}" ]] || fail "missing project file: ${SCRIPT_DIR}/${f}"
done

mkdir -p \
  "${INSTALL_DIR}/lib" \
  "${CONFIG_DIR}" \
  "${STATE_DIR}/logs" \
  "${STATE_DIR}/pids" \
  "${RUN_CWD}" \
  "${ENGINE_CONFIG_DIR}"
chmod 700 \
  "${INSTALL_DIR}" \
  "${INSTALL_DIR}/lib" \
  "${CONFIG_DIR}" \
  "${STATE_DIR}" \
  "${STATE_DIR}/logs" \
  "${STATE_DIR}/pids" \
  "${RUN_CWD}" \
  "${ENGINE_CONFIG_DIR}"

# Stage only the project mjs files. Leave preinstalled node_modules, package.json
# and binaries untouched.
for f in "${MAIN_FILES[@]}"; do
  install -m 0600 -- "${SCRIPT_DIR}/${f}" "${INSTALL_DIR}/${f}"
done
for f in "${LIB_FILES[@]}"; do
  install -m 0600 -- "${SCRIPT_DIR}/${f}" "${INSTALL_DIR}/${f}"
done

# Generate this host's stable non-secret ext_agent_host_id if absent.
III_CHATGPT_CONFIG_DIR="${CONFIG_DIR}" \
  "${NODE_BIN}" "${INSTALL_DIR}/siwc-cli.mjs" init-host

printf 'install complete: staged %d mjs files in %s, config directories ready, host-id initialised\n' \
  "$(( ${#MAIN_FILES[@]} + ${#LIB_FILES[@]} ))" "${INSTALL_DIR}"
