# Demo runbook

How to start SignBridge for the café demo and check that both directions work. The flow is in
[`WORKFLOW.md`](WORKFLOW.md) and the endpoints are in [`API.md`](API.md).

You need three terminals: the API, the web page and the call agent. Start them in that order. If
the API code changed (for example after pulling `main`), restart the API before you test. A running
process keeps the old relay.

## 1. API on :8000

```bash
cd apps/server
cp .env.example .env        # first time only. XAI_API_KEY may stay empty
uv sync
uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000
```

Check it with `curl localhost:8000/api/health`. You want `"ok": true`. `"grok": false` is fine.
Without a key, glosses still become English sentences and English still becomes signs.
`vocabulary` lists the glosses that have recorded templates. If it is empty, the page cannot
recognise any sign yet.

## 2. Web page on :5173

```bash
cd apps/web
npm install                 # first time only
npm run dev
```

Open http://localhost:5173 in Chrome and allow the webcam. This is the signer's screen. The signer
is never in the LiveKit room.

## 3. Call agent (Percept-1 on LiveKit)

```bash
cd apps/call
cp .env.example .env.local  # first time only: Mazed key and LiveKit credentials
uv run python agent.py dev
```

`.env.local` holds `MAZED_API_KEY`, `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`,
`SIGNBRIDGE_API=http://localhost:8000` and `MAZED_VOICE=derek`. Percept-1 has only two voices, and
`sophie` sounded wrong. Never commit `.env.local` or `apps/server/.env`.

To join as the caller, open the LiveKit project console, choose **Launch Console**, then
**Start a session**. The worker has no cloud agent name, so it joins rooms with an empty
`agent_name`. The empty self-hosted row in the Agents list is expected.

Run only one call agent. Each signer sentence is handed out once, so a second agent, the MCP
server or a manual `curl` on `GET /api/relay/from-signer` would take sentences away from the call.

## Reset between runs

```bash
curl -X POST localhost:8000/api/relay/reset -H 'content-type: application/json' -d '{}'
```

## Test sentences

**Caller to signer.** In the call, say:

> One coffee, please.

The signer's page should play the signs for that sentence. Percept-1 should say "Got it." and
nothing else. It must not stay silent, reply as the café or describe a signer.

Then say:

> Sure, what name?

The page should show `WHAT NAME` style signs. A name the caller says later is fingerspelled.

**Signer to caller, without recorded signs.** Until templates are recorded, inject the signer's
glosses from a fourth terminal:

```bash
curl -X POST localhost:8000/api/relay/from-signer \
  -H 'content-type: application/json' \
  -d '{"glosses": ["HELLO", "ME", "WANT", "COFFEE", "TWO"]}'
```

The response text is `Hi! I'd like two coffees, please.` The caller should hear Percept-1 say
exactly that, once. Other useful lines: `["YOU", "COFFEE", "READY"]` gives
`Your coffee is ready.`, and `["THANK-YOU", "BYE"]` closes the order.

**Signer to caller, with recorded signs.** Once `data/signs/` has templates for the glosses in
[`VOCAB.md`](VOCAB.md), sign `HELLO ME WANT COFFEE TWO` at the webcam and pause. The caller should
hear the same sentence.

## What a good run looks like

- The caller's words arrive on the signer's page as signs, unchanged in meaning.
- Percept-1 says "Got it." after each caller line, and otherwise speaks only sentences the signer
  produced, word for word.
- Each signer sentence is spoken once.
- `GET /api/relay/transcript` shows alternating `Caller:` and `Signer:` lines.

## If something is off

| Symptom | Likely cause |
|---|---|
| Page says "Didn't catch that sign" | No templates recorded for that gloss yet (`vocabulary` is empty) |
| Percept-1 invents a signer or answers as the café | The call agent is still on the old contract, or not restarted |
| A signer sentence is never spoken | Another consumer drained `GET /api/relay/from-signer` |
| Percept-1 never joins | `LIVEKIT_URL` not reachable, or the worker is not running in `dev` mode |
| Old behaviour after pulling `main` | The API was not restarted |
