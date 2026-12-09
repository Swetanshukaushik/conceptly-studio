#!/usr/bin/env bash
# Starts Conceptly Studio on this machine: web UI and API on http://localhost:8000 (and on the local network at your IP), with auto-reload for code changes.
# Usage: scripts/run_local.sh [port]      Stop with Ctrl+C. By default only this computer can reach it; LAN=1 scripts/run_local.sh shares it on your network. Needs ./venv (see README) and a .env with GEMINI_API_KEY.
set -euo pipefail
cd "$(dirname "$0")/.."
PORT="${1:-8000}"
if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Port $PORT is already in use. Something is already serving it:"; curl -s -m 3 "http://localhost:$PORT/api/health" || true; echo
  echo "Stop that process or run: scripts/run_local.sh <another port>"; exit 1
fi
HOST_ADDR="127.0.0.1"; [ "${LAN:-0}" = "1" ] && HOST_ADDR="0.0.0.0"
echo "Conceptly Studio: http://localhost:$PORT"; [ "$HOST_ADDR" = "0.0.0.0" ] && echo "Shared on your network: http://$(ipconfig getifaddr en0 2>/dev/null || hostname):$PORT (anyone on it can reach the login page)"
exec ./venv/bin/python -m uvicorn src.main:app --host "$HOST_ADDR" --port "$PORT" --reload
