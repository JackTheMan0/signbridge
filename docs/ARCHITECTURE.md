# Architecture

SignBridge puts a Deaf signer and a hearing caller on one call. The signer signs to a webcam on the
SignBridge page. The caller is in a LiveKit room with **Mazed Percept-1**, which is the voice on the
call. **Grok** does the language work in between. The signer never joins the LiveKit room, and
Percept-1 never looks at signs.

```mermaid
flowchart LR
  subgraph Page["SignBridge page (apps/web)"]
    CAM[Webcam] --> MP[MediaPipe hands + pose<br/>in the browser]
    MP --> SEG[Sign segmenter<br/>motion, then rest]
    PLAYER[Sign player<br/>clips + fingerspelling]
  end

  subgraph API["SignBridge API (apps/server)"]
    TPL[Templates<br/>DTW, 24 recorded signs]
    ASL[ASL model<br/>250 signs, off by default]
    VIS[Grok vision<br/>keyframes]
    COMP[Grok: glosses → sentence]
    T2S[Grok: English → glosses<br/>only signs we can show]
    RELAY[(Relay<br/>long-poll + SSE)]
  end

  subgraph Call["LiveKit room"]
    AGENT[Call agent<br/>apps/call]
    PERCEPT[Percept-1 voice]
    CALLER((Hearing caller))
  end

  SEG -- landmarks --> TPL
  TPL -- no match --> ASL
  ASL -- no match --> VIS
  TPL -- gloss --> COMP
  ASL -- gloss --> COMP
  VIS -- gloss --> COMP
  COMP -- sentence --> RELAY
  RELAY -- "GET /api/relay/from-signer" --> AGENT
  AGENT -- speak verbatim --> PERCEPT
  PERCEPT <-- voice --> CALLER
  PERCEPT -- "show_in_sign_language(text)" --> AGENT
  AGENT -- "POST /api/relay/to-signer" --> T2S
  T2S --> RELAY
  RELAY -- SSE --> PLAYER
```

## Sign → speech (signer to caller)

| Step | Where | What | Why this way |
|---|---|---|---|
| 1. Landmarks | browser, `lib/landmarks.ts` | MediaPipe HandLandmarker and PoseLandmarker in VIDEO mode | Runs at camera speed on a laptop. Only a few KB/s of coordinates leave the machine, never the video |
| 2. Segment | browser, `lib/segmenter.ts` | A sign starts when a hand moves and ends after about 450 ms of stillness | Turns a continuous stream into one clip per sign |
| 3. Recognise | server, `recognizer/dtw.py` | Hand shape relative to the wrist (scaled by palm size) and hand position relative to the shoulders, matched to recorded templates by DTW | Few-shot: two or more examples per sign, no training, CPU only |
| 4. Fallbacks | server, `recognizer/kaggle_asl.py`, then `pipeline/sign_to_text.py` | Up to 4 keyframes to Grok vision when no template matches. A 250-sign ASL model sits before it but is off by default (`ASL_MODEL=on`) | Grok takes images, not video, so we sample frames |
| 5. Compose | server, `pipeline/sign_to_text.py` | When the signer rests for 1.8 s, Grok turns the glosses (`ME CAN NO TAKE ASPIRIN`) into a sentence (*"I can't take an aspirin."*), using the conversation so far | Sign languages have their own grammar, so word-for-word glosses sound broken. Without a key, a rule-based phrasebook (`pipeline/spoken.py`) writes the sentence |
| 6. Speak | call agent, `apps/call` | The agent long-polls `GET /api/relay/from-signer?wait=20` and has Percept-1 say each sentence word for word, in the first person | Each sentence is handed out once, so the agent never repeats or invents one |

## Speech → sign (caller to signer)

| Step | Where | What |
|---|---|---|
| 1. Hear | Percept-1 | It listens to the caller in the LiveKit room |
| 2. Hand off | `show_in_sign_language(text)` tool in `apps/call` | Posts the caller's English **unchanged** to `POST /api/relay/to-signer`. Percept then says only "Got it." |
| 3. Translate | server, `pipeline/text_to_sign.py` | Grok rewrites the sentence in sign order, **limited to signs we can show**. Names and other unknown words are fingerspelled. The output is validated against the vocabulary, never trusted blindly |
| 4. Show | browser, `SignPlayer.tsx` over SSE | Plays `public/signs/<GLOSS>.mp4` per token, fingerspells the rest with letter handshapes, and captions the caller's sentence |

Without a call, the caller box under **Teach & type** (typed text or the browser's speech
recognition) drives the same path.

## Grok, by job

| Job | Model or endpoint | Notes |
|---|---|---|
| Glosses → sentence, English → glosses | `grok-4.20-0309-non-reasoning` (`GROK_TEXT_MODEL`) | Fast; runs on every utterance |
| Signs nothing else recognises | `grok-4.7` vision (`GROK_VISION_MODEL`) | Images only, sent as data URLs |
| Reading a sentence aloud on the laptop | `POST /v1/tts`, voice `eve` | Optional, for same-room demos |

The language step also runs on Claude when only `ANTHROPIC_API_KEY` is set, and on the rule-based
phrasebook when neither key is set, so the demo never goes blank.

## Fallback: Mazed Canvas over MCP

If the Percept-1 LiveKit plugin is unavailable, `apps/server/signbridge/mcp_server.py` exposes the
same relay as MCP tools (`show_in_sign_language`, `get_messages_from_signer`,
`conversation_so_far`) for a no-code Mazed Canvas agent. Run only one consumer of
`/api/relay/from-signer` at a time: the call agent or the MCP server, not both.

## Data and privacy

- Video stays in the signer's browser. The only exception is up to 4 low-resolution keyframes per
  *unrecognised* sign, sent to Grok vision.
- Templates (`data/signs/ASL/<GLOSS>/*.json`) are landmark coordinates only, with no images.
- The output clips are public domain (Georgia Tech ASL dictionary via the Internet Archive), except
  HELLO (CC BY-SA 3.0). The 200-gloss ASL Citizen lexicon is CC BY-NC-SA 4.0. See
  [`apps/web/public/signs/CREDITS.md`](../apps/web/public/signs/CREDITS.md) and
  [`data/signs/ASL/SOURCE.json`](../data/signs/ASL/SOURCE.json).

## Known limits

- **Isolated signs, small vocabulary.** Continuous sign language recognition is an open research
  problem. We cover two scenarios, a pharmacy call and a café order, with 24 recorded signs (204
  webcam examples). Several signs have only two examples, so a different signer or lighting
  lowers accuracy.
- **No large-vocabulary model live.** We measured the MIT 250-sign ASL model on our own 204 webcam
  takes: it named 0 correctly and accepted a wrong sign for 185 of them, so it is off by default
  (`apps/server/scripts/eval_asl_model.py`). A 200-sign model we trained on ASL Citizen reaches 28%
  on held-out clips (chance is 0.5%); it is measured but not used live either.
- **Resting hands are a recorded class.** `PAUSE` takes match a rest, which then counts as no sign
  rather than the nearest real one.
- **Facial grammar is not used yet.** The page detects raised eyebrows (the question cue), but the
  sentence writer does not use it.
- **English only on the call.** Percept-1 speaks and understands English during its beta. Austrian
  Sign Language and German are configured but have no clips.
