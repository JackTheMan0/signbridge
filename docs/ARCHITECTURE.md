# Architecture

SignBridge puts a Deaf signer and a hearing caller on the same call. Each talks in their own
language: the signer signs to a webcam, the caller speaks. A **Mazed** call agent is the voice
on the call, and **Grok** does the language work in between.

```mermaid
flowchart LR
  subgraph Signer["Signer's browser (apps/web)"]
    CAM[Webcam] --> MP[MediaPipe hands + pose<br/>in-browser, 30 fps]
    MP --> SEG[Sign segmenter<br/>motion / rest]
    PLAYER[Sign player<br/>clips + fingerspelling]
  end

  subgraph Server["SignBridge API (apps/server, FastAPI)"]
    REC[Template recogniser<br/>DTW over landmarks]
    VIS[Grok vision fallback<br/>keyframes → gloss]
    COMP[Grok: gloss → sentence]
    T2S[Grok: sentence → gloss<br/>vocab-constrained]
    RELAY[(Relay<br/>queue + SSE)]
    TTS[Grok TTS]
  end

  subgraph Call["Call (Mazed)"]
    MZ[Mazed voice/video agent<br/>web widget or phone line]
    MCP[SignBridge MCP server<br/>apps/server/signbridge/mcp_server.py]
    CALLER((Hearing caller))
  end

  SEG -- landmarks --> REC
  REC -- reject --> VIS
  REC -- gloss --> COMP
  VIS -- gloss --> COMP
  COMP -- sentence --> RELAY
  COMP -. demo in same room .-> TTS

  CALLER <-- voice --> MZ
  MZ <-- tool calls --> MCP
  MCP -- show_in_sign_language --> T2S
  T2S --> RELAY
  RELAY -- SSE --> PLAYER
  MCP -- get_messages_from_signer --> RELAY
```

## The two directions

### Sign → speech (signer to caller)

| Step | Where | What | Why this way |
|---|---|---|---|
| 1. Landmarks | browser | `@mediapipe/tasks-vision` HandLandmarker + PoseLandmarker, VIDEO mode | Runs at 30 fps on a laptop, and only a few KB/s of numbers leave the machine, never the video |
| 2. Segment | browser `segmenter.ts` | A sign starts when a hand moves and ends after ~450 ms of stillness or hands down | Turns a continuous stream into one clip per sign |
| 3. Recognise | server `recognizer/dtw.py` | Features: hand shape relative to the wrist, scaled by palm size, plus hand position relative to the shoulders. Nearest template by DTW | Few-shot: record 3–5 examples per sign and it works. No training, CPU only. 100% on the synthetic tests; tune `REJECT_DISTANCE` on real signers |
| 4. Fallback | server `pipeline/sign_to_text.py` | If DTW rejects the clip, send 4–6 keyframes to Grok vision (`grok-4.7`) | **Grok cannot take video input**, only images, so we sample frames |
| 5. Compose | server | Grok turns the gloss stream (`ME COFFEE WANT`) into a sentence (*"I'd like a coffee."*), using the conversation so far as context | Sign languages have their own grammar; word-for-word gloss sounds broken |
| 6. Speak | Mazed agent | The agent calls MCP `get_messages_from_signer` and says the sentence on the call. A local Grok TTS checkbox is there for same-room demos | Mazed owns the call audio |

### Speech → sign (caller to signer)

| Step | Where | What |
|---|---|---|
| 1. Hear | Mazed agent | It transcribes the caller as part of the call |
| 2. Hand off | MCP `show_in_sign_language(text)` | The agent forwards each caller utterance |
| 3. Translate | Grok `pipeline/text_to_sign.py` | Rewrites the sentence in gloss order, **constrained to signs we can show**. Unknown words (names, places) are fingerspelled. LLM output is validated, never trusted blindly. No key or no Grok? It falls back word by word |
| 4. Show | browser `SignPlayer.tsx` via SSE | Plays `public/signs/<GLOSS>.mp4` per token and fingerspells the rest |

Without Mazed, the right panel's mic (browser speech recognition) or text box drives the same path.

## Why Mazed sits where it does

Findings as of 2026-12-18, so confirm with the Mazed team on-site:

- Mazed is a **no-code** multimodal agent builder (Agent Canvas). It deploys as a **web widget (WebRTC)**, a phone number, call forwarding or a SIP trunk.
- There is **no public API or SDK**. "App SDK" and "WebRTC SDK" are Enterprise-only.
- Agents **can call MCP servers**: the free plan allows up to 2. That makes MCP our integration point. Expose `mcp_server.py` through a tunnel and add its URL in the Canvas.
- Mazed lets you "bring any LLM". Ask whether a custom OpenAI-compatible base URL works, so the agent itself runs on Grok (`https://api.x.ai/v1`).

Questions to ask the Mazed team:

1. Can our agent receive the caller's **camera frames**, or only screen share? If camera frames, the signer could sign straight into the Mazed video call.
2. Can we **inject text** into a live call for the agent to speak, instead of having it poll `get_messages_from_signer`?
3. Can the agent use a **custom LLM endpoint** (Grok)?
4. Can we get hackathon access to the WebRTC/App SDK?

If the answers to 1 and 2 are yes, the signer's browser becomes the Mazed widget itself. The rest of the architecture stays the same.

## Grok, by job

| Job | Model or endpoint | Notes |
|---|---|---|
| Gloss → sentence, sentence → gloss | `grok-4.20-0309-non-reasoning` (`GROK_TEXT_MODEL`) | Fast and cheap; runs on every utterance |
| Unknown-sign fallback | `grok-4.7` vision (`GROK_VISION_MODEL`) | Images only (JPEG/PNG/WebP), sent as data URLs |
| Local voice | `POST /v1/tts`, voices `eve` / `ara` / `rex` … | `language: "de"` for ÖGS mode |
| Server-side STT (optional) | `POST /v1/stt`, `grok-voice-transcribe-2.0` | The `file` field goes last in the multipart form |
| Realtime voice (plan B for Mazed) | `wss://api.x.ai/v1/realtime?model=grok-voice-latest` | OpenAI-Realtime-like events; supports function calling |
| **Not** for live output | Grok Imagine video | Clips take minutes to generate. Could pre-generate an avatar sign library offline (stretch goal) |

Also on the board: **Grok Build** (`grok` CLI) is xAI's coding agent. Use it to build this repo.
The MCP server works as a Grok Build tool too.

## Data and privacy

- Video never leaves the signer's browser, except up to 6 low-resolution keyframes per *unrecognised* sign (Grok fallback).
- Templates (`data/signs/<LANG>/<GLOSS>/*.json`) are landmark coordinates only, with no images.

## Known limits (say these out loud in the demo; judges respect it)

- **Isolated signs, small vocabulary.** Continuous sign language recognition is an open research problem. We pick a scenario (ordering at a café, or a doctor's reception) and cover its ~30 signs well.
- Facial grammar (eyebrows for questions, mouthing) is not captured. The FaceLandmarker is a stretch goal.
- The fingerspelling display currently shows letters, not handshapes. Swap in handshape images or clips.
- Sign clips must be recorded by the team, or taken from a CC-licensed source such as HandsUp for ÖGS (CC BY-SA 4.0). See `RESEARCH.md`.
