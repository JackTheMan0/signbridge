# SignBridge

**A Deaf signer and a hearing caller talk on a live call, each in their own language.** The signer
signs to a webcam, and the caller hears a spoken English sentence. The caller talks back, and the
signer sees the reply as sign clips.

Built in one afternoon at the **Grok Build Hackathon Vienna** (18 Dec 2026). **Grok** (xAI) does
the language in both directions. **Mazed Percept-1** is the voice on the call.

```
Signer ─ signs ─▶ MediaPipe (in the browser) ─ landmarks ─▶ recogniser ─ glosses ─▶ Grok ─ sentence ─▶ Percept-1 ─ voice ─▶ Caller
Signer ◀─ clips ─ sign player ◀─ SSE ─ relay ◀─ glosses ─ Grok ◀─ English ─ Percept-1 ◀─ voice ─ Caller
```

The demo is a café order. The signer signs `HELLO ME WANT COFFEE TWO`, and Percept says *"Hi! I'd like
two coffees, please."* The caller asks *"Sure, what is your name?"*, and the signer sees `WHAT YOU NAME`.

## Try it in two minutes (no API keys)

Everything below runs without an xAI, Mazed or LiveKit key. You need [uv](https://docs.astral.sh/uv/)
and Node 20+. uv installs Python 3.12 itself (3.13 is not supported by the TensorFlow pin).

```bash
make smoke    # starts the API, translates both directions of the café demo, stops it
make test     # 42 server tests + web typecheck, no webcam needed
make dev      # API on :8000 and web app on :5173, then open http://localhost:5173 in Chrome
```

`make smoke` prints the whole demo conversation:

```
health:    ok=True, 19 recorded signs, 19 clips, 214-sign ASL model, grok=False
signer ->  HELLO ME WANT COFFEE TWO
caller <-  {"text":"Hi! I'd like two coffees, please.", ..., "source":"fallback"}
caller ->  Sure, what is your name?
signer <-  {"tokens":[{"gloss":"WHAT"},{"gloss":"YOU"},{"gloss":"NAME"}]}
smoke test passed
```

With `XAI_API_KEY` in `apps/server/.env`, Grok writes the sentences instead of the phrasebook
(`"source":"grok"`). The live phone call needs Mazed and LiveKit keys; see [Run it](#run-it).

## How it works

- **Video never leaves the laptop.** MediaPipe tracks hands and pose in the browser and sends only
  landmark coordinates. Unrecognised signs are the exception: then up to 4 small keyframes go to
  Grok vision.
- **Recognition**, in order:
  1. a few-shot template recogniser (DTW over landmarks) with 19 café signs recorded by the team
  2. a 250-sign ASL model (MIT-licensed TFLite) when no template matches
  3. Grok vision on keyframes when neither recognises the sign
- **Language.** Grok turns glosses into a natural sentence, using the conversation so far, and turns
  English into sign order. It only uses signs we can show; every other word is fingerspelled.
  Without a key, a rule-based café phrasebook keeps the demo working.
- **The call.** A LiveKit agent runs Percept-1. It forwards the caller's English unchanged and speaks
  each signer sentence word for word. It never translates or invents a reply itself.
- **Sign output.** 19 public-domain ASL clips, plus alphabet handshapes for fingerspelling.
  Sources are in [`apps/web/public/signs/CREDITS.md`](apps/web/public/signs/CREDITS.md).

More detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (design and limits),
[`docs/API.md`](docs/API.md) (HTTP contract), [`docs/DEMO.md`](docs/DEMO.md) (the 2-minute demo
script), [`apps/call/README.md`](apps/call/README.md) (the call agent).

## Run it

You need [uv](https://docs.astral.sh/uv/), Node 20+, and Chrome (camera and speech recognition).
The server is pinned to Python 3.12, which uv installs for you.

```bash
# 1. API on :8000
cd apps/server
cp .env.example .env              # XAI_API_KEY is optional
uv sync --python 3.12
uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000
```

```bash
# 2. Web app on :5173 (proxies /api to :8000; set API_URL to change that)
cd apps/web
npm install
npm run dev
```

```bash
# 3. The call agent (Percept-1 on LiveKit). Needs Mazed and LiveKit credentials.
cd apps/call
cp .env.example .env.local
python agent.py dev
```

Open http://localhost:5173 and allow the camera. **Live call** is the demo page:

- **Deaf signer** (left): sign to the camera. The subtitle bar shows the glosses as they are read,
  then the sentence sent to the caller once you rest your hands.
- **Hearing caller** (right): their words play as sign clips, captioned underneath.
- **Capture controls** (top right): teach a new sign (3 to 5 examples), read sentences aloud on this
  laptop, or type a line for the caller when no call is connected.

**Test bench** checks each direction on its own, without a camera or a call.

## Repo layout

```
apps/
  server/                     Python 3.12 · FastAPI · uv
    signbridge/
      main.py                 HTTP API (the contract in docs/API.md)
      relay.py                caller ⇄ signer messages (queue, long-poll, server-sent events)
      grok.py                 xAI client: text, vision, TTS, STT
      recognizer/             landmark features, DTW templates, the 250-sign ASL model
      pipeline/               sign → text and text → sign, prompts, the café phrasebook
      mcp_server.py           the same relay as MCP tools (fallback for a Mazed Canvas agent)
    scripts/                  template and dataset tools
    tests/                    pytest; synthetic signing clips, so no webcam is needed
  web/                        Vite · React · TypeScript
    src/components/           SignerPanel, SpeakerPanel, SignPlayer, Conversation, TestBench
    src/lib/                  MediaPipe tracking, sign segmenter, API client, relay hook
    public/signs/             <GLOSS>.mp4 sign clips, letters/ for fingerspelling, CREDITS.md
  call/                       Percept-1 LiveKit agent
data/signs/ASL/<GLOSS>/*.json recorded templates (landmarks only, no video)
docs/
scripts/                      dev.sh (API + web), smoke.sh (end-to-end check without keys)
Makefile                      setup, dev, test, smoke
```

## Tests

`make test` runs the first and last line. Server: 42 tests, about 20 seconds.

```bash
cd apps/server && uv run pytest       # recogniser, API, relay, LLM-output validation
cd apps/call && python -m pytest      # the call agent's bridge to the API
cd apps/web && npm run typecheck
```

## Config (`apps/server/.env`)

| Variable | Default | |
|---|---|---|
| `XAI_API_KEY` | none | Turns on Grok. Without it, the café phrasebook writes the sentences |
| `GROK_TEXT_MODEL` | `grok-4.20-0309-non-reasoning` | Translation in both directions |
| `GROK_VISION_MODEL` | `grok-4.7` | Fallback for signs nothing else recognises |
| `GROK_TTS_VOICE` | `eve` | Reading sentences aloud on the laptop |
| `SIGN_LANGUAGE` / `SPOKEN_LANGUAGE` | `ASL` / `en` | `OGS` / `de` for Austrian Sign Language and German (no clips yet) |
| `REJECT_DISTANCE` | `2.825` | Lower it to make the template recogniser stricter. Set so the recorded TWO and HOW-MUCH takes are accepted, with no new false accepts on the café templates |
| `ANTHROPIC_API_KEY` | none | Optional backup translator when no xAI key is set |
