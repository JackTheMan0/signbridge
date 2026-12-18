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

## Demo script (2 minutes): calling the doctor

The scene: a Deaf patient calls their doctor's office on a video call. Every line below was run through the
API; the receptionist's lines spell at most one short word.

Two people: the **presenter** at the SignBridge laptop (the patient, signing), and the **receptionist** in the
Google Meet (or the LiveKit console), on a speaker the room can hear. Sign language is **ASL**, speech is
**English**. The page opens on **Live call**: the patient's camera on the left, the receptionist's words as
signs on the right, one shared conversation underneath. The **Bridge** in the middle says which model translates
(**Claude** with the Claude key, **Grok** with an xAI key). Keep **Capture controls** closed on stage.

**Before the demo, on the demo laptop:** teach the three new signs: **Capture controls** → **Teach a sign** →
type `SICK`, sign it 3 to 5 times, clear the name; the same for `HEAD` and `HOT`. Then close Capture controls.

| Time | Who | Does or says | Shows / hears |
|---|---|---|---|
| 0:00 | Presenter | "If you're Deaf, you can't just call your doctor. You book an interpreter days ahead, or you don't call. SignBridge fixes that." | |
| 0:12 | Presenter | Points: "Left is me, signing. Right is what I see. The receptionist is on a normal video call and only hears English." | |
| 0:22 | Patient (signs) | `HELLO` `ME` `SICK`, then hands down | Receptionist hears: *"Hi! I'm sick."* |
| 0:32 | Receptionist | "Oh no! What hurts?" | Patient sees `WHAT`, then `HURT` fingerspelled |
| 0:42 | Patient (signs) | `ME` `HEAD` `HOT`, then hands down | Receptionist hears something like *"My head hurts and I have a fever."* (Claude/Grok) |
| 0:55 | Receptionist | "Please wait." … "Is tomorrow good?" | `PLEASE` `WAIT`, then `TOMORROW` fingerspelled, `GOOD` |
| 1:10 | Patient (signs) | `YES` `THANK-YOU` `BYE` | Receptionist hears: *"Yes. Thank you. Bye."* |
| 1:20 | Presenter | "Signs the system has no clip for are fingerspelled, letter by letter. It never invents a sign." | |
| 1:30 | Presenter | "Hand tracking runs in the browser, so no video of me leaves the laptop. Claude or Grok turns signs into English and English into signs, and Percept-1 is the voice on the call." | |
| 1:50 | Presenter | "A doctor, a bank, a landlord: any call, no interpreter booking." | |
| 2:00 | | End. | |

Words to keep out of the receptionist's lines: "morning", "nothing", "something", "evening" (they come out as
wrong stems), and long words that are fingerspelled slowly ("appointment", "doctor"). Hands down between signs:
the recogniser can read a random hand movement as a word.

**Fallbacks.** Decide them before going on stage. Say one calm sentence and carry on.

- **Sign not recognised** (left panel says "Didn't catch that sign"): from a second terminal, send the line with
  `curl -X POST localhost:8000/api/relay/from-signer -H 'content-type: application/json' -d '{"glosses":["HELLO","ME","SICK"]}'`
  (then `["ME","HEAD","HOT"]` and `["YES","THANK-YOU","BYE"]`).
- **Call drops or Percept-1 is silent:** click **Capture controls** (top), type the caller's line into
  "Type what the caller says" ("Oh no! What hurts?") and press **Show in signs**. The signer's side works the same.
- **Grok slow or no key:** nothing to do. Without Grok, glosses still become a plain English sentence and
  English still becomes signs word by word.
- **A clip doesn't load:** the player fingerspells that word by itself after a moment.
- **Don't switch to Test bench during the demo:** coming back to Live call replays the last caller sentence
  from the start. If it happens, just let it finish, or press **Clear conversation**.
- **Webcam black:** close other apps using the camera and reload. On Windows only one app can use it at a time.

## Rehearsal checklist

1. Reset between runs (`curl -X POST localhost:8000/api/relay/reset -H 'content-type: application/json' -d '{}'`)
   and press **Clear conversation** at the top of the page.
2. Run the script twice with a stopwatch. Cut lines if it runs over 2:00.
3. Check the projector: captions readable from the back row in fullscreen, hands not covered, sound audible.
   Press Esc once to confirm it leaves fullscreen.
4. Record a backup screen video of one good run (with sound) and keep it on the laptop's desktop.
5. Agree who presses what: presenter signs and talks, caller speaks, a third person runs the `curl` fallback.
6. Ten minutes before going on stage: restart the API, reload the page, run the first line (`HELLO ME SICK`) once.
   Check that SICK, HEAD and HOT were taught on this laptop: Capture controls → Teach a sign shows "22 signs known".
7. The server needs Python 3.11 or 3.12 (TensorFlow has no 3.13 build yet). If `uv sync` fails, run
   `uv sync --python 3.12` in `apps/server`. See issue #15.
