#!/usr/bin/env bash
# User-local loopback runner for the iii ChatGPT stack. Starts only on demand.
set -euo pipefail
umask 077

export III_TELEMETRY_ENABLED=false
export III_URL="ws://127.0.0.1:49134"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
INSTALL_DIR="${HOME}/.local/share/iii-chatgpt"
BIN_DIR="${HOME}/.local/bin"
STATE_DIR="${HOME}/.local/state/iii-chatgpt"
RUN_CWD="${STATE_DIR}/run"
CONFIG_DIR="${RUN_CWD}/config"
LOG_DIR="${STATE_DIR}/logs"
PID_DIR="${STATE_DIR}/pids"
ENGINE_CONFIG="${SCRIPT_DIR}/engine.yaml"
NODE_BIN="${HOME}/.nvm/versions/node/v22.23.2/bin/node"
ENGINE_HOST="127.0.0.1"
ENGINE_PORT="49134"
ENGINE_URL="ws://127.0.0.1:49134"
ENGINE_BIN="${BIN_DIR}/iii"
SS_BIN="/usr/bin/ss"

# name|expected cmdline marker
PROCESSES=(
  "engine|${ENGINE_BIN}"
  "state|${INSTALL_DIR}/bin/state"
  "queue|${INSTALL_DIR}/bin/queue"
  "secrets|${INSTALL_DIR}/bin/secrets"
  "session-manager|${INSTALL_DIR}/bin/session-manager"
  "llm-router|${INSTALL_DIR}/bin/llm-router"
  "context-manager|${INSTALL_DIR}/bin/context-manager"
  "harness|${INSTALL_DIR}/bin/harness"
  "provider-openai-siwc|${INSTALL_DIR}/provider-openai-siwc.mjs"
  "harness-acp-bridge|${INSTALL_DIR}/harness-acp-bridge.mjs"
)

STARTED=()

usage() {
  printf 'usage: %s start|stop|status\n' "$0" >&2
  exit 2
}

marker_for() {
  local want="$1" spec
  for spec in "${PROCESSES[@]}"; do
    if [[ "${spec%%|*}" == "${want}" ]]; then
      printf '%s\n' "${spec#*|}"
      return 0
    fi
  done
  return 1
}

proc_starttime() {
  local pid="$1" stat rest
  local -a fields
  [[ -r "/proc/${pid}/stat" ]] || return 1
  stat="$(<"/proc/${pid}/stat")" || return 1
  rest="${stat##*) }"
  read -r -a fields <<< "${rest}"
  [[ -n "${fields[19]:-}" ]] || return 1
  printf '%s\n' "${fields[19]}"
}

pid_matches() {
  local pid="$1" saved_start="$2" marker="$3" now_start cmd
  [[ "${pid}" =~ ^[0-9]+$ ]] || return 1
  now_start="$(proc_starttime "${pid}" 2>/dev/null || true)"
  [[ -n "${now_start}" && "${now_start}" == "${saved_start}" ]] || return 1
  [[ -r "/proc/${pid}/cmdline" ]] || return 1
  cmd="$(tr '\0' ' ' < "/proc/${pid}/cmdline" 2>/dev/null || true)"
  [[ "${cmd}" == *"${marker}"* ]]
}

pidfile_live() {
  local name="$1" marker="$2" pf pid st
  pf="${PID_DIR}/${name}.pid"
  [[ -f "${pf}" ]] || return 1
  read -r pid st < "${pf}" || return 1
  [[ -n "${pid:-}" && -n "${st:-}" ]] || return 1
  pid_matches "${pid}" "${st}" "${marker}"
}

stop_one() {
  local name="$1" marker="$2" pf pid st i
  pf="${PID_DIR}/${name}.pid"
  if [[ ! -f "${pf}" ]]; then
    printf '%s: stopped\n' "${name}"
    return 0
  fi
  if ! read -r pid st < "${pf}"; then
    rm -f -- "${pf}"
    printf '%s: stopped\n' "${name}"
    return 0
  fi
  if ! pid_matches "${pid}" "${st}" "${marker}"; then
    rm -f -- "${pf}"
    printf '%s: stale pid file removed\n' "${name}"
    return 0
  fi
  kill -TERM "${pid}" 2>/dev/null || true
  for ((i = 0; i < 50; i++)); do
    pid_matches "${pid}" "${st}" "${marker}" || break
    sleep 0.1
  done
  if pid_matches "${pid}" "${st}" "${marker}"; then
    kill -KILL "${pid}" 2>/dev/null || true
    sleep 0.1
  fi
  if pid_matches "${pid}" "${st}" "${marker}"; then
    printf '%s: failed to stop pid %s\n' "${name}" "${pid}" >&2
    return 1
  fi
  rm -f -- "${pf}"
  printf '%s: stopped (pid %s)\n' "${name}" "${pid}"
}

fail_start() {
  local msg="$1" i name marker
  printf 'start failed: %s\n' "${msg}" >&2
  for ((i = ${#STARTED[@]} - 1; i >= 0; i--)); do
    name="${STARTED[$i]}"
    marker="$(marker_for "${name}" || true)"
    if [[ -n "${marker}" ]]; then
      stop_one "${name}" "${marker}" >/dev/null 2>&1 || true
    fi
  done
  exit 1
}

start_process() {
  local name="$1" marker="$2" log pid st
  shift 2
  log="${LOG_DIR}/${name}.log"
  nohup "$@" >> "${log}" 2>&1 < /dev/null &
  pid=$!
  st="$(proc_starttime "${pid}" 2>/dev/null || true)"
  if [[ -z "${st}" ]]; then
    fail_start "process ${name} exited immediately (see ${log})"
  fi
  printf '%s %s\n' "${pid}" "${st}" > "${PID_DIR}/${name}.pid"
  chmod 600 "${PID_DIR}/${name}.pid"
  STARTED+=("${name}")
}

engine_ready() {
  timeout 1 bash -c "exec 3<>/dev/tcp/${ENGINE_HOST}/${ENGINE_PORT}" 2>/dev/null
}

port_in_use() {
  local out state recvq sendq local_addr peer proc
  if ! out="$("${SS_BIN}" -H -ltnp 2>/dev/null)"; then
    printf 'start failed: could not inspect listening sockets with %s\n' "${SS_BIN}" >&2
    return 2
  fi
  while read -r state recvq sendq local_addr peer proc; do
    [[ -n "${local_addr:-}" ]] || continue
    if [[ "${local_addr##*:}" == "${ENGINE_PORT}" ]]; then
      return 0
    fi
  done <<< "${out}"
  return 1
}

proc_pids_only() {
  local proc="$1" want="$2" rest="$1" found=0 p
  while [[ "${rest}" =~ pid=([0-9]+) ]]; do
    p="${BASH_REMATCH[1]}"
    [[ "${p}" == "${want}" ]] || return 1
    found=1
    rest="${rest#*pid=${p}}"
  done
  [[ "${found}" -eq 1 ]]
}

verify_engine_listener() {
  local want_pid="$1" out state recvq sendq local_addr peer proc count=0
  if [[ ! "${want_pid}" =~ ^[0-9]+$ ]]; then
    return 1
  fi
  if ! out="$("${SS_BIN}" -H -ltnp 2>/dev/null)"; then
    return 1
  fi
  while read -r state recvq sendq local_addr peer proc; do
    [[ -n "${local_addr:-}" ]] || continue
    [[ "${local_addr##*:}" == "${ENGINE_PORT}" ]] || continue
    count=$((count + 1))
    [[ "${local_addr}" == "${ENGINE_HOST}:${ENGINE_PORT}" ]] || return 1
    proc_pids_only "${proc:-}" "${want_pid}" || return 1
  done <<< "${out}"
  [[ "${count}" -gt 0 ]]
}

wait_for_engine() {
  local i
  for ((i = 0; i < 100; i++)); do
    if ! pidfile_live engine "${ENGINE_BIN}"; then
      return 1
    fi
    if engine_ready; then
      return 0
    fi
    sleep 0.1
  done
  return 1
}

preflight() {
  local f
  [[ -x "${NODE_BIN}" ]] || { printf 'start failed: node missing: %s\n' "${NODE_BIN}" >&2; exit 1; }
  [[ -x "${SS_BIN}" ]] || { printf 'start failed: ss missing: %s\n' "${SS_BIN}" >&2; exit 1; }
  [[ -f "${ENGINE_CONFIG}" ]] || { printf 'start failed: engine config missing: %s\n' "${ENGINE_CONFIG}" >&2; exit 1; }
  [[ -x "${ENGINE_BIN}" ]] || { printf 'start failed: iii binary missing: %s\n' "${ENGINE_BIN}" >&2; exit 1; }
  for f in state queue secrets session-manager llm-router context-manager harness; do
    [[ -x "${INSTALL_DIR}/bin/${f}" ]] || { printf 'start failed: worker binary missing: %s\n' "${INSTALL_DIR}/bin/${f}" >&2; exit 1; }
  done
  [[ -f "${INSTALL_DIR}/provider-openai-siwc.mjs" ]] || { printf 'start failed: missing %s\n' "${INSTALL_DIR}/provider-openai-siwc.mjs" >&2; exit 1; }
  [[ -f "${INSTALL_DIR}/harness-acp-bridge.mjs" ]] || { printf 'start failed: missing %s\n' "${INSTALL_DIR}/harness-acp-bridge.mjs" >&2; exit 1; }
}

start_cmd() {
  local spec name marker w engine_pid rc=0
  preflight

  for spec in "${PROCESSES[@]}"; do
    name="${spec%%|*}"
    marker="${spec#*|}"
    if pidfile_live "${name}" "${marker}"; then
      printf 'start failed: %s is already running; run stop first\n' "${name}" >&2
      exit 1
    fi
  done

  rc=0
  port_in_use || rc=$?
  if [[ "${rc}" -eq 0 ]]; then
    printf 'start failed: port %s is already in use; refusing to start\n' "${ENGINE_PORT}" >&2
    exit 1
  fi
  if [[ "${rc}" -ne 1 ]]; then
    exit 1
  fi

  mkdir -p "${LOG_DIR}" "${PID_DIR}" "${RUN_CWD}" "${CONFIG_DIR}"
  chmod 700 "${LOG_DIR}" "${PID_DIR}" "${RUN_CWD}" "${CONFIG_DIR}" 2>/dev/null || true
  cd "${RUN_CWD}"

  start_process engine "${ENGINE_BIN}" "${ENGINE_BIN}" --config "${ENGINE_CONFIG}"
  if ! wait_for_engine; then
    fail_start "iii engine did not become ready on ${ENGINE_HOST}:${ENGINE_PORT}"
  fi
  read -r engine_pid _ < "${PID_DIR}/engine.pid"
  if ! verify_engine_listener "${engine_pid}"; then
    fail_start "engine listener is not exclusively ${ENGINE_HOST}:${ENGINE_PORT} held by pid ${engine_pid}"
  fi

  for w in state queue secrets session-manager llm-router context-manager harness; do
    start_process "${w}" "${INSTALL_DIR}/bin/${w}" "${INSTALL_DIR}/bin/${w}" --url "${ENGINE_URL}"
  done
  start_process provider-openai-siwc "${INSTALL_DIR}/provider-openai-siwc.mjs" \
    "${NODE_BIN}" "${INSTALL_DIR}/provider-openai-siwc.mjs"
  start_process harness-acp-bridge "${INSTALL_DIR}/harness-acp-bridge.mjs" \
    "${NODE_BIN}" "${INSTALL_DIR}/harness-acp-bridge.mjs"

  sleep 0.5
  for spec in "${PROCESSES[@]}"; do
    name="${spec%%|*}"
    marker="${spec#*|}"
    if ! pidfile_live "${name}" "${marker}"; then
      fail_start "process ${name} exited during startup (see ${LOG_DIR}/${name}.log)"
    fi
  done

  if ! verify_engine_listener "${engine_pid}"; then
    fail_start "engine listener check failed before reporting success: expected only ${ENGINE_HOST}:${ENGINE_PORT} held by pid ${engine_pid}"
  fi

  printf 'iii-chatgpt stack running on %s (engine pid %s); logs in %s\n' \
    "${ENGINE_URL}" "${engine_pid}" "${LOG_DIR}"
}

stop_cmd() {
  local i spec name marker failed=0
  for ((i = ${#PROCESSES[@]} - 1; i >= 0; i--)); do
    spec="${PROCESSES[$i]}"
    name="${spec%%|*}"
    marker="${spec#*|}"
    if ! stop_one "${name}" "${marker}"; then
      failed=1
    fi
  done
  if (( failed )); then
    printf 'iii-chatgpt stack: stop finished with errors\n' >&2
    exit 1
  fi
  printf 'iii-chatgpt stack: stopped\n'
}

status_cmd() {
  local spec name marker pf pid st failed=0
  for spec in "${PROCESSES[@]}"; do
    name="${spec%%|*}"
    marker="${spec#*|}"
    pf="${PID_DIR}/${name}.pid"
    if [[ -f "${pf}" ]] && read -r pid st < "${pf}" && \
      pid_matches "${pid:-}" "${st:-}" "${marker}"; then
      printf '%s: running (pid %s)\n' "${name}" "${pid}"
    else
      if [[ -f "${pf}" ]]; then
        printf '%s: not running (stale pid file)\n' "${name}"
      else
        printf '%s: stopped\n' "${name}"
      fi
      failed=1
    fi
  done
  if (( failed )); then
    printf 'iii-chatgpt stack: not all processes running\n'
  else
    printf 'iii-chatgpt stack: running on %s\n' "${ENGINE_URL}"
  fi
}

case "${1:-}" in
  start)
    [[ $# -eq 1 ]] || usage
    start_cmd
    ;;
  stop)
    [[ $# -eq 1 ]] || usage
    stop_cmd
    ;;
  status)
    [[ $# -eq 1 ]] || usage
    status_cmd
    ;;
  *)
    usage
    ;;
esac
