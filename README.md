# SignBridge

**Live sign language ⇄ speech on a real phone or video call.** A Deaf signer signs to their
webcam and the hearing caller hears a natural spoken sentence. The caller talks back, and the
signer sees it as signs.

Built at the **Grok Build Hackathon Vienna** (18 Dec 2026) with **Grok** (xAI) for the
language and **Mazed** for the call agent.

```
Signer ──signs──▶ MediaPipe (browser) ──landmarks──▶ recogniser ──gloss──▶ Grok ──sentence──▶ Mazed agent ──voice──▶ Caller
Signer ◀──signs── sign player ◀──SSE── Grok (text→gloss) ◀── MCP: show_in_sign_language ◀── Mazed agent ◀──voice── Caller
```

- [`docs/WORKFLOW.md`](docs/WORKFLOW.md): the demo path, Percept-1 on LiveKit plus SignBridge
- [`docs/API.md`](docs/API.md): the HTTP contract, including the two calls the LiveKit agent makes
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): how it fits together and why
- [`docs/TEAM_PLAN.md`](docs/TEAM_PLAN.md): who builds what, the timeline and the demo script
- [`docs/RESEARCH.md`](docs/RESEARCH.md): xAI and Mazed API facts, sign-language resources, ASL vs ÖGS

## Quickstart

You need Python 3.11+ with [uv](https://docs.astral.sh/uv/), Node 20+, and Chrome (for webcam and speech recognition).

```bash
# 1. API server (FastAPI) on :8000
cd apps/server
cp .env.example .env            # add XAI_API_KEY
uv sync
uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000
```

```bash
# 2. Web app on :5173 (proxies /api to :8000; set API_URL to change that)
cd apps/web
npm install
npm run dev
```

```bash
# 3. MCP server for the Mazed call agent on :8001, plus a public tunnel
cd apps/server
uv run python -m signbridge.mcp_server
cloudflared tunnel --url http://localhost:8001    # paste https://…/mcp into Mazed
```

Open http://localhost:5173:

1. **Teach it signs.** Type a gloss (e.g. `HELLO`) in *Record mode* and sign it 3 to 5 times. Clear the box when you're done.
2. **Sign.** Glosses show up live. After a short pause Grok turns them into a sentence, which goes to the call and is spoken locally.
3. **Speak or type** on the right. Grok rewrites your words into sign order and plays them. Words without a clip are fingerspelled.

No xAI key yet? Template recognition, the relay and word-by-word sign output all work without one.

## Repo layout

```
apps/
  server/                 Python 3.11 · FastAPI · uv
    signbridge/
      main.py             HTTP API (contract with web/src/lib/api.ts)
      mcp_server.py       MCP tools for the Mazed agent (or Grok Build / any MCP client)
      relay.py            call ⇄ signer message relay (queue + server-sent events)
      grok.py             xAI client: text, vision, TTS, STT
      recognizer/         landmark features + few-shot DTW sign recogniser
      pipeline/           sign→text and text→sign logic, prompts
    tests/                pytest; synthetic signing clips, so no webcam is needed
  web/                    Vite · React · TypeScript
    src/lib/              MediaPipe tracking, sign segmenter, API client
    src/components/       SignerPanel, SpeakerPanel, SignPlayer
    public/signs/         <GLOSS>.mp4 sign clips for output (add your own)
data/signs/<LANG>/<GLOSS>/*.json   recorded templates (landmarks only, no video)
docs/
```

## Tests

```bash
cd apps/server && uv run pytest     # recogniser accuracy, API, relay, LLM-output validation
cd apps/web && npm run typecheck
```

## Config (`apps/server/.env`)

| Var | Default | |
|---|---|---|
| `XAI_API_KEY` | none | Required for the Grok features |
| `SIGN_LANGUAGE` / `SPOKEN_LANGUAGE` | `ASL` / `en` | Use `OGS` / `de` for Austrian Sign Language ⇄ German |
| `GROK_TEXT_MODEL` | `grok-4.20-0309-non-reasoning` | Translation in both directions |
| `GROK_VISION_MODEL` | `grok-4.7` | Fallback for signs not in the template set |
| `GROK_TTS_VOICE` | `eve` | |
| `REJECT_DISTANCE` | `0.873` | Lower it to make the recogniser stricter (more Grok fallbacks). Set from the café template eval. |
