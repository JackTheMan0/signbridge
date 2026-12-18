#!/usr/bin/env bash
# End-to-end check without a camera, a call or any API key:
# starts the API, translates both directions of the pharmacy demo, and stops it.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
port="${PORT:-8765}"
api="http://127.0.0.1:$port"

cd "$root/apps/server"
uv sync --python 3.12 -q
uv run uvicorn signbridge.main:app --port "$port" --log-level warning 2>/dev/null &
pid=$!
trap 'kill $pid 2>/dev/null' EXIT
for _ in $(seq 60); do curl -sf "$api/api/health" >/dev/null && break; sleep 1; done

curl -sf "$api/api/health" | python3 -c 'import json,sys; h=json.load(sys.stdin); print("health:    ok=%s, %d recorded signs, %d clips, %d-gloss lexicon, grok=%s" % (h["ok"], len(h["vocabulary"]), len(h["clips"]), len(h["lexicon"]), h["grok"]))'
curl -sf -X POST "$api/api/relay/reset" -H 'content-type: application/json' -d '{}' >/dev/null
echo "signer ->  HELLO ME HEAD PAIN"
echo "caller <-  $(curl -sf -X POST "$api/api/relay/from-signer" -H 'content-type: application/json' \
  -d '{"glosses":["HELLO","ME","HEAD","PAIN"]}')"
echo "caller ->  Do you have a fever?"
echo "signer <-  $(curl -sf -X POST "$api/api/relay/to-signer" -H 'content-type: application/json' \
  -d '{"text":"Do you have a fever?"}')"
echo "smoke test passed"
