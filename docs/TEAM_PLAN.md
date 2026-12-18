# Team plan: build day (12:00 – 18:00)

There are four workstreams. Each one owns its files, so nobody blocks anybody else. The contract between them is
`apps/web/src/lib/api.ts` on the web side and `apps/server/signbridge/main.py` on the server side. If you change one, change both.

## Before 12:00

- [ ] Everyone: clone, run the quickstart in the README, and check that `/api/health` responds.
- [ ] Collect credits: the xAI key goes in `apps/server/.env`, and set up a Mazed account (app.mazed.ai).
- [ ] **Decide the scenario and the sign language** (see `RESEARCH.md`). Default: ordering at a café, ASL or ÖGS.
- [ ] Write down the vocabulary in `docs/VOCAB.md`: 20 to 30 signs that cover the scenario script.
- [ ] Ask the Mazed team the four questions in `ARCHITECTURE.md`.

## Workstreams

### A. Sign recognition (signer to text): owns `apps/web/src/lib/*`, `apps/server/signbridge/recognizer/*`
1. 12:00 Open the web app and use Record mode to capture 3 to 5 examples of each vocabulary sign, with at least 2 different people.
2. 13:00 Tune the segmenter (`restMs`, `motionThreshold`) and `REJECT_DISTANCE` on live signing. Measure accuracy on a held-out take.
3. 14:30 Stretch goals: add FaceLandmarker features for question facial expressions, or swap in the Kaggle 250-sign model for ASL.

### B. Grok language layer: owns `apps/server/signbridge/pipeline/*`, `grok.py`
1. 12:00 Check the model names and endpoints work with our key (`/api/compose`, `/api/text-to-sign`, `/api/tts`).
2. 12:30 Tune prompts on 20 scenario sentences in both directions. Keep them as a regression list in `tests/`.
3. 14:00 Measure latency. Target under 1.5 s from end of sign to spoken sentence. Try streaming TTS if it's slow.

### C. Mazed call agent: owns `apps/server/signbridge/mcp_server.py`, Mazed Canvas config
1. 12:00 Build the agent on the Mazed Canvas. The system prompt is the `instructions` string in `mcp_server.py`.
2. 12:30 Run `cloudflared tunnel --url http://localhost:8001` and add the MCP URL in Mazed. Check that the tools show up.
3. 13:30 Run an end-to-end call: phone or widget, then caller speech, then signs on the screen.
4. Get the agent to speak signer messages promptly. That means polling cadence, or text injection if Mazed supports it.
5. Plan B, if MCP doesn't work: Grok realtime voice (`wss://api.x.ai/v1/realtime`) with the same tools as functions.

### D. Sign output and demo: owns `apps/web/src/components/SignPlayer.tsx`, `apps/web/public/signs/`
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
