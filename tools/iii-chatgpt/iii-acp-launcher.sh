#!/usr/bin/env bash
# T3 Code local ACP commandPath for the iii ChatGPT provider.
# Fixed loopback engine URL; no environment override.
set -euo pipefail
umask 077

export III_TELEMETRY_ENABLED=false
export PATH="${HOME}/.local/bin:${PATH}"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
ENGINE_URL="ws://127.0.0.1:49134"
ACP_BIN="${HOME}/.local/bin/iii-acp"

if [[ ! -x "${ACP_BIN}" ]]; then
  printf 'iii-acp not found or not executable: %s\n' "${ACP_BIN}" >&2
  exit 1
fi

if ! timeout 1 bash -c 'exec 3<>/dev/tcp/127.0.0.1/49134' 2>/dev/null; then
  printf 'iii engine is not listening on 127.0.0.1:49134. Start it with %s/run-stack.sh start\n' "${SCRIPT_DIR}" >&2
  exit 1
fi

args=(
  --engine-url "${ENGINE_URL}"
  --brain-fn harness_acp::run
  --brain-stop-fn harness_acp::stop
  --events-function harness_acp::on-agent-event
  --provider openai-siwc
)
if [[ -n "${III_CHATGPT_DEFAULT_MODEL:-}" ]]; then
  args+=(--model "${III_CHATGPT_DEFAULT_MODEL}")
fi

exec "${HOME}/.nvm/versions/node/v22.23.2/bin/node" "$SCRIPT_DIR/iii-picker.mjs" "${args[@]}" "$@"
