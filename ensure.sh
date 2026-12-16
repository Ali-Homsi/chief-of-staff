#!/bin/bash
# Keeps the VPS Chief of Staff web chat running (cron every 5 min + @reboot). Tailnet IP only.
cd "$(dirname "$0")"
if curl -s -m 5 http://100.64.0.3:3095/health >/dev/null 2>&1; then exit 0; fi
[ -f state/serve.pid ] && kill "$(cat state/serve.pid)" 2>/dev/null
mkdir -p state logs
setsid nohup python3 cos.py serve >>logs/serve.log 2>&1 < /dev/null &
echo $! > state/serve.pid
