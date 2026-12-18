#!/usr/bin/env bash
# Start the SignBridge API (:8000) and web app (:5173). No API keys needed.
# Ctrl+C stops both. The call agent (apps/call) is separate: it needs Mazed and LiveKit keys.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"

[ -f "$root/apps/server/.env" ] || cp "$root/apps/server/.env.example" "$root/apps/server/.env"
(cd "$root/apps/server" && uv sync --python 3.12 -q)
(cd "$root/apps/web" && [ -d node_modules ] || npm install --silent)

trap 'kill 0' EXIT INT TERM
(cd "$root/apps/server" && uv run uvicorn signbridge.main:app --port 8000 --timeout-graceful-shutdown 2) &
(cd "$root/apps/web" && npm run dev -- --port 5173) &
echo "SignBridge: open http://localhost:5173 in Chrome and allow the camera."
wait
