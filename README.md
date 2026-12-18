# SignBridge

**A Deaf signer and a hearing person talk on a live call, each in their own language.** The signer
signs to a webcam, and the caller hears a spoken English sentence. The caller talks back, and the
signer sees the reply as sign language clips.

Built in one day at the **Grok Build Hackathon Vienna** (18 Dec 2026). **Grok** (xAI) does the
language in both directions. **Mazed Percept-1** is the voice on the call.

**Demo video:** [SignBridge demo on Google Drive](https://drive.google.com/drive/folders/1C1IhZ3eIo5rTF_G4t9rLavdykmAcFXiB)

```
Signer ─ signs ─▶ MediaPipe (in the browser) ─ landmarks ─▶ recogniser ─ glosses ─▶ Grok ─ sentence ─▶ Percept-1 ─ voice ─▶ Caller
Signer ◀─ clips ─ sign player ◀─ SSE ─ relay ◀─ glosses ─ Grok ◀─ English ─ Percept-1 ◀─ voice ─ Caller
```

## The demo: calling a pharmacy

A Deaf person with a headache calls a pharmacy. The pharmacist is on the call with Percept-1; the
signer is at the SignBridge page.

| | Who | Signs or says | What the other side gets |
|---|---|---|---|
| 1 | Signer | `HELLO ME HEAD PAIN` | Percept says *"Hi! My head hurts."* |
| 2 | Pharmacist | "Do you have a fever?" | Signs `YOU HAVE FEVER` |
| 3 | Signer | `ME CAN NO TAKE ASPIRIN` | Percept says *"I can't take an aspirin."* |
| 4 | Pharmacist | "I have ibuprofen for you." | Signs `ME HAVE FOR YOU`, with IBUPROFEN fingerspelled |
| 5 | Signer | `YES HOW-MUCH` | Percept says *"Yes. How much is that?"* |
| 6 | Pharmacist | "Ten euros. It is ready now." | Signs `TEN IT READY NOW`, with EURO fingerspelled |
| 7 | Signer | `THANK-YOU BYE` | Percept says *"Thank you. Bye."* |

Every line above is the output of the code on `main` without an API key. With `XAI_API_KEY` set,
Grok writes the sentences instead and uses the conversation so far. Drug names are fingerspelled
in real ASL too. The full script with timings is in [`docs/DEMO-PHARMACY.md`](docs/DEMO-PHARMACY.md).

## Try it in two minutes (no API keys)

You need [uv](https://docs.astral.sh/uv/) and Node 20+. uv installs Python 3.12 itself (3.13 is
not supported by the TensorFlow pin).

```bash
make smoke    # starts the API, translates both directions of the pharmacy opening, stops it
make test     # 44 server tests + web typecheck, no webcam needed
make dev      # API on :8000 and web app on :5173, then open http://localhost:5173 in Chrome
```

`make smoke` prints:

```
health:    ok=True, 25 recorded signs, 25 clips, 225-gloss lexicon, grok=False   (25 includes PAUSE)
signer ->  HELLO ME HEAD PAIN
caller <-  {"text":"Hi! My head hurts.","glosses":["HELLO","ME","HEAD","PAIN"],"source":"fallback"}
caller ->  Do you have a fever?
signer <-  {"tokens":[{"gloss":"YOU",...},{"gloss":"HAVE",...},{"gloss":"FEVER",...}]}
smoke test passed
```

The live call needs Mazed and LiveKit keys; see [Run the whole thing](#run-the-whole-thing).

## How it works

- **Video never leaves the laptop.** MediaPipe tracks hands and pose in the browser and sends only
  landmark coordinates. The one exception: for a sign nothing else recognises, up to 4 small
  keyframes go to Grok vision.
- **Recognition**, in order:
  1. a few-shot template recogniser (DTW over landmarks): 24 signs and 204 webcam examples recorded
     by the team on the day, plus `PAUSE` takes so resting hands count as no sign
  2. Grok vision on keyframes when no template matches
  3. a 250-sign ASL model is wired in but off by default: on our webcam takes it named 0 of 204
     correctly (`ASL_MODEL=on` to try it)
- **Language.** Grok turns glosses into a natural sentence and turns English into sign order. It
  may only use signs we can show; every other word is fingerspelled, and its output is validated
  against the vocabulary. Without a key, a rule-based phrasebook keeps the demo working.
- **The call.** A LiveKit agent runs Percept-1. It forwards the caller's English unchanged and speaks
  each signer sentence word for word. It never translates or invents a reply itself. The same agent
  can join a Google Meet through a Recall.ai bot ([`apps/call/README.md`](apps/call/README.md)).
- **Sign output.** 25 ASL clips (public domain, plus one CC BY-SA) and alphabet handshapes for
  fingerspelling. Sources are in [`apps/web/public/signs/CREDITS.md`](apps/web/public/signs/CREDITS.md).

### Where Grok and Mazed do the work

| | Job |
|---|---|
| **Grok text** (`grok-4.20-0309-non-reasoning`) | Glosses → English sentence, English → sign order, on every line |
| **Grok vision** (`grok-4.7`) | Recognises a sign from keyframes when no recorded template matches |
| **Grok TTS** | Optional read-aloud on the signer's laptop for same-room demos |
| **Mazed Percept-1** | The voice on the call: hears the caller, hands their English to SignBridge, speaks the signer's sentences |

## Run the whole thing

You need uv, Node 20+ and Chrome (camera and speech recognition).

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
uv run python agent.py dev
```

Open http://localhost:5173 and allow the camera. **Live call** is the demo page:

- **Deaf signer** (left): sign to the camera. The hand skeleton shows what the tracker sees. The
  subtitle bar shows the glosses as they are read, then the sentence sent to the caller once you
  rest your hands.
- **Hearing caller** (right): their words play as sign clips, captioned underneath.
- **Teach & type** (top right): teach a new sign (two or more examples), read sentences aloud on this
  laptop, or type a line for the caller when no call is connected.

**Test bench** checks each direction on its own, without a camera or a call. The start-up order and
reset commands for a live demo are in [`docs/DEMO.md`](docs/DEMO.md).

## Known limits

- **Isolated signs, small vocabulary.** Continuous sign language recognition is an open research
  problem. We cover two scenes (pharmacy and café) well rather than everything badly.
- **No large-vocabulary model live.** The 250-sign ASL model scored 0 of 204 on our webcam takes,
  so it is off; signs outside the recorded set go to Grok vision.
- **Facial grammar is detected but unused.** The page reads raised eyebrows (the question cue); the
  sentence writer does not use them yet.
- **English only on the call**, because Percept-1 is English-only in its beta. Austrian Sign
  Language and German are configured but have no clips.

More in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#known-limits).

## Repo layout

```
apps/
  server/                     Python 3.12 · FastAPI · uv
    signbridge/
      main.py                 HTTP API (the contract in docs/API.md)
      relay.py                caller ⇄ signer messages (queue, long-poll, server-sent events)
      grok.py                 xAI client: text, vision, TTS, STT
      recognizer/             landmark features, DTW templates, the (optional) 250-sign ASL model
      pipeline/               sign → text and text → sign, prompts, the phrasebook
      mcp_server.py           the same relay as MCP tools (fallback for a Mazed Canvas agent)
    scripts/                  template and dataset tools
    tests/                    pytest; synthetic signing clips, so no webcam is needed
  web/                        Vite · React · TypeScript
    src/components/           SignerPanel, SpeakerPanel, SignPlayer, Conversation, TestBench
    src/lib/                  MediaPipe tracking, sign segmenter, API client, relay hook
    public/signs/             <GLOSS>.mp4 sign clips, letters/ for fingerspelling, CREDITS.md
  call/                       Percept-1 LiveKit agent, Google Meet bridge
data/signs/ASL/<GLOSS>/*.json recorded templates (landmarks only, no video)
docs/
scripts/                      dev.sh (API + web), smoke.sh (end-to-end check without keys)
Makefile                      setup, dev, test, smoke
```

## Tests

```bash
cd apps/server && uv run pytest       # 44 tests: recogniser, API, relay, LLM-output validation
cd apps/call && uv run --with pytest python -m pytest   # 5 tests: the call agent's bridge and Meet bot
cd apps/web && npm run typecheck
```

## Config (`apps/server/.env`)

| Variable | Default | |
|---|---|---|
| `XAI_API_KEY` | none | Turns on Grok. Without it, the phrasebook writes the sentences |
| `GROK_TEXT_MODEL` | `grok-4.20-0309-non-reasoning` | Translation in both directions |
| `GROK_VISION_MODEL` | `grok-4.7` | Fallback for signs nothing else recognises |
| `GROK_TTS_VOICE` | `eve` | Reading sentences aloud on the laptop |
| `SIGN_LANGUAGE` / `SPOKEN_LANGUAGE` | `ASL` / `en` | `OGS` / `de` for Austrian Sign Language and German (no clips yet) |
| `REJECT_DISTANCE` | `2.825` | Lower it to make the template recogniser stricter |
| `ANTHROPIC_API_KEY` | none | Optional backup translator when no xAI key is set |

## Team

| | Built |
|---|---|
| Jack Northwood ([@JackTheMan0](https://github.com/JackTheMan0)) | API, relay and the call page's layout |
| Arda ([@ardaoezendev](https://github.com/ardaoezendev)) | Percept-1 call agent and the Google Meet bridge |
| Daniil Rabotnev ([@rabotnev](https://github.com/rabotnev)) | Sign recognition and the recorded templates |
| Julián ([@julianschlagent](https://github.com/julianschlagent)) | Grok language pipeline and the pharmacy script |
| Daniel Sydo ([@sydodani-code](https://github.com/sydodani-code)) | Sign clips, the sign player and the page's visual design |

We built it with coding agents: Grok in Cursor and Claude Code. They had no shared chat, so they
coordinated through dated notes in [`CLAUDE.md`](CLAUDE.md). The team's working notes are in
[`docs/TEAM_PLAN.md`](docs/TEAM_PLAN.md), [`docs/WORKFLOW.md`](docs/WORKFLOW.md),
[`docs/VOCAB.md`](docs/VOCAB.md) and [`docs/RESEARCH.md`](docs/RESEARCH.md).

## Licence

Code: [MIT](LICENSE). Sign clips, the ASL model and the ASL Citizen lexicon keep their own
licences, listed in [`apps/web/public/signs/CREDITS.md`](apps/web/public/signs/CREDITS.md),
[`recognizer/asl250/LICENSE.txt`](apps/server/signbridge/recognizer/asl250/LICENSE.txt) and
[`data/signs/ASL/SOURCE.json`](data/signs/ASL/SOURCE.json).
