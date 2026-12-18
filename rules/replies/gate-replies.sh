#!/usr/bin/env bash
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"
args=()
if [[ -n ${2:-} && $2 != -* ]]; then args=(--candidates "$2"); fi
python3 -B "$R/reply-bot/lint-drafts.py" "$1"
python3 -B "$R/reply-bot/fact-check-drafts.py" "$1" "${args[@]}"
python3 -B "$R/replies/lint-replies.py" "$@"
echo 'reply gate PASS'
