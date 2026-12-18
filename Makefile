# SignBridge. Needs uv, Node 20+ and Chrome. No API keys needed for any target here.
.PHONY: setup dev test smoke

setup:  ## install the server (Python 3.12) and the web app
	cd apps/server && uv sync --python 3.12
	cd apps/web && npm install

dev:    ## API on :8000 and web app on :5173
	./scripts/dev.sh

test:   ## server tests and web typecheck
	cd apps/server && uv run --python 3.12 pytest -q
	cd apps/web && npm run typecheck

smoke:  ## both translation directions end to end, no camera, call or key
	./scripts/smoke.sh
