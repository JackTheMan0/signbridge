# Team plan: build day (12:00 – 18:00)

There are four workstreams. Each person owns their files, so nobody blocks anybody else. The demo path is [`WORKFLOW.md`](WORKFLOW.md): Percept-1 speaks on the LiveKit call, SignBridge translates. The HTTP contract is `apps/web/src/lib/api.ts` and `apps/server/signbridge/main.py`. If you change one, change both.

## Who does what

Pull `main`, then work on a branch named `<github-login>/<task>`. Stay inside the files you own. Your Grok should read this section and `WORKFLOW.md` before editing.

| Person | Lane | Owns |
|---|---|---|
| Jack Northwood (`JackTheMan0`) | API contract and relay | `apps/server/signbridge/main.py`, `relay.py`, `mcp_server.py`, `apps/server/tests/test_api.py`, `apps/web/src/lib/api.ts`, `SignerPanel.tsx`, `SpeakerPanel.tsx` |
| Arda (`ardaoezendev`) | Percept-1 on LiveKit | new `apps/call/` only. Call the HTTP API. Do not edit the relay or `main.py` |
| Daniil Rabotnev (`rabotnev`) | Sign recognition | `apps/server/signbridge/recognizer/*`, `apps/web/src/lib/landmarks.ts`, `segmenter.ts`, `tests/test_recognizer.py`, `tests/synthetic.py`, `data/signs/` |
| Julián (`julianschlagent`) | Grok language | `apps/server/signbridge/pipeline/*`, `grok.py`, `tests/test_text_to_sign.py` |
| `sydodani-code` | Sign output and demo UI | `apps/web/src/components/SignPlayer.tsx`, `apps/web/public/signs/`, player and caption rules in `apps/web/src/styles.css` |

`docs/VOCAB.md` is the shared café list (English speech). Adding a gloss means editing that file and telling Daniil and `sydodani-code`.

### Jack Northwood (`JackTheMan0`)

Keep the HTTP contract stable for the other lanes. Signer sentences go out through the relay. Caller text comes in through `/api/relay/to-signer`. The MCP server stays the fallback from `WORKFLOW.md`. An endpoint change includes `api.ts` in the same commit.

### Arda (`ardaoezendev`)

Build the LiveKit agent in `apps/call/`. Percept-1 (`mazed.realtime.RealtimeModel`) is the voice in the caller's room. When a signer sentence is ready, `generate_reply` speaks it verbatim, in English, in the first person. The tool `show_in_sign_language` posts the caller's text to `/api/relay/to-signer`. Percept-1 understands and speaks English only. Do not pass a separate STT, TTS, or VAD. Docs: `WORKFLOW.md` and https://percept.mazed.ai/.

### Daniil Rabotnev (`rabotnev`)

Make recognition work on the café vocabulary. Record 3 to 5 examples of each gloss in `docs/VOCAB.md`, with at least two people. Tune `restMs`, `motionThreshold`, and `REJECT_DISTANCE` on live signing. Measure accuracy on a held-out take. Stretch: FaceLandmarker for questions, or the Kaggle 250-sign model if the team picks ASL.

### Julián (`julianschlagent`)

Make both directions sound like English café speech and stay inside the vocabulary. Check `/api/compose`, `/api/text-to-sign`, and `/api/tts` with the team key. Tune prompts on 20 scenario sentences and keep them as a regression list in `tests/`. Target under 1.5 s from the end of a sign to the spoken sentence. Unknown words are fingerspelled, not invented signs.

### `sydodani-code`

Split into three sub-lanes (daniel-mac, daniel-windows, daniel-grok) in [`DANIEL.md`](DANIEL.md), with Mac and Windows setup. One clip per gloss at `apps/web/public/signs/<GLOSS>.mp4`. Use clips you record, or a CC-licensed source named in `RESEARCH.md`. Replace fingerspelling letters with handshapes. For the demo, add a big caption and a clear "who is talking" indicator. A change to `SignerPanel.tsx` or `SpeakerPanel.tsx` goes through Jack.

## Before 12:00

- [ ] Everyone: clone, run the quickstart in the README, and check that `/api/health` responds.
- [ ] Collect credits: the xAI key goes in `apps/server/.env`, and set up a Mazed account (app.mazed.ai).
- [ ] **Decide the scenario and the sign language** (see `RESEARCH.md`). Default: ordering at a café, ASL or ÖGS.
- [ ] Write down the vocabulary in `docs/VOCAB.md`: 20 to 30 signs that cover the scenario script.
- [ ] Ask the Mazed team the four questions in `ARCHITECTURE.md`.

## Workstreams

### A. Sign recognition (signer to text): Daniil Rabotnev. `recognizer/*`, `landmarks.ts`, `segmenter.ts`, `data/signs/`
1. 12:00 Open the web app and use Record mode to capture 3 to 5 examples of each vocabulary sign, with at least 2 different people.
2. 13:00 Tune the segmenter (`restMs`, `motionThreshold`) and `REJECT_DISTANCE` on live signing. Measure accuracy on a held-out take.
3. 14:30 Stretch goals: add FaceLandmarker features for question facial expressions, or swap in the Kaggle 250-sign model for ASL.

### B. Grok language layer: Julián. `pipeline/*`, `grok.py`
1. 12:00 Check the model names and endpoints work with our key (`/api/compose`, `/api/text-to-sign`, `/api/tts`).
2. 12:30 Tune prompts on 20 scenario sentences in both directions. Keep them as a regression list in `tests/`.
3. 14:00 Measure latency. Target under 1.5 s from end of sign to spoken sentence. Try streaming TTS if it's slow.

### C. Percept-1 call agent: Arda, new `apps/call/`
1. Join the caller's LiveKit room with `mazed.realtime.RealtimeModel`. Speak signer sentences with `generate_reply`, verbatim.
2. Tool `show_in_sign_language` posts caller text to `/api/relay/to-signer`.
3. 13:30 End-to-end: caller speech becomes signs, a signed sentence is spoken in the room.
4. Fallback if the plugin is down: the MCP server Jack owns (`mcp_server.py` plus a tunnel).

### D. Sign output and demo: `sydodani-code`. `SignPlayer.tsx`, `public/signs/`
1. 12:00 Record or download (with a licence!) one clip per vocabulary sign as `public/signs/<GLOSS>.mp4`.
2. 13:00 Replace the fingerspelling letters with handshape images.
3. 15:00 Polish the UI for the demo: a big caption and a clear "who is talking" indicator.
4. 16:30 Write the demo script and rehearse it twice. Record a backup video of a good run.

## Timeline

| Time | Milestone |
|---|---|
| 13:30 | Each direction works on its own, with local TTS and typed text |
| 15:00 | A full call through Mazed works end to end |
| 16:30 | **Feature freeze.** Only bug fixes after this |
| 17:30 | Rehearse twice, record the backup video |
| 18:00 | Submit |

## Demo script (2 minutes)

1. The problem in one sentence: "Deaf people still can't just *call* a café, a doctor or a hotline."
2. A Deaf signer (or a teammate) calls the café's Mazed agent from the SignBridge screen.
3. They sign "HELLO ME WANT COFFEE TWO". The caller hears *"Hi! I'd like two coffees, please."*
4. The caller replies by voice: "Sure, what name?" The signer sees the signs, and the name is fingerspelled.
5. Close on the architecture diagram from ARCHITECTURE.md (no slides): Grok for the language, Mazed for the call, MediaPipe on-device for privacy.
