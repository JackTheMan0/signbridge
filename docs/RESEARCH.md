# Research notes (2026-12-18)

These were collected at the start of the hackathon. Anything marked **unconfirmed** should be checked before you rely on it.

## Event: Grok Build Hackathon Vienna

The event page is https://luma.com/spacexai-vienna and the venue is the WU Library & Learning Center.

- **Schedule:** build from 12:00 to 18:00. Judging runs 18:00 to 19:30, then demos and winners from 19:30 to 20:30.
- **Teams:** up to 4 people. Teams lock at 12:00.
- **Pitch:** the page says "No pitch decks. No slideware. Just agents that work." Show the live thing.
- **Credits:** handed out on-site for all Grok models, Grok Build, Grok Bot and Mazed.
- **Prizes we target:**
  - **1st place overall, by SpaceXSI:** €1,500 for the best overall AI agent.
  - **Mazed challenge:** €1,000 plus €500 in Mazed credits for "the best project with a voice or video call agent powered by Mazed".
- **Judging criteria:** not published as of this morning.

## xAI / Grok

- **Docs:** https://docs.grok.com. The old docs.x.ai address redirects there.
- **API base:** `https://api.x.ai/v1` and `https://api.grok.com/v1` both work. Authenticate with a `Bearer $XAI_API_KEY` header.
- **SDKs:** OpenAI-SDK compatible. The docs use the Responses API (`client.responses.create`).
- **Models:** https://docs.grok.com/docs/models
  - `grok-4.7` is the flagship and handles vision.
  - `grok-4.20-0309-non-reasoning` and `grok-4.3` are the fast text models.
- **Vision:**
  - Input format: `{"type": "input_image", "image_url": "data:image/jpeg;base64,...", "detail": "high"}`.
  - Images only, no video input.
  - Up to 25 MiB per image.
- **Text to speech (TTS):** `POST /v1/tts` with body `{text, voice_id, language, output_format}`.
  - A streaming version runs over a WebSocket at `/v1/tts`.
  - `GET /v1/tts/voices` lists the voices.
- **Speech to text (STT):** `POST /v1/stt` as a multipart upload, with the `file` field last. Model `grok-voice-transcribe-2.0`. Supports German (`de`).
- **Realtime voice:** `wss://api.x.ai/v1/realtime?model=grok-voice-latest`.
  - Events follow the OpenAI Realtime API style.
  - Browser auth uses an ephemeral token passed as a subprotocol. The token endpoint path is **unconfirmed**.
- **Grok Imagine video:** `POST /v1/videos/generations`, then poll for the result. It takes minutes, so it can't work live.
- **Rate limits (tier T0):** about 10 concurrent voice sessions and 10 STT requests per second.
- **Grok Build:** xAI's coding-agent CLI (`grok`), installed with `curl -fsSL https://x.ai/cli/unified/install.sh | bash`.
  - Supports MCP, subagents and headless mode (`grok -p`).
  - Docs: https://docs.grok.com/build/overview.md

## Mazed

Website https://mazed.ai, app https://app.mazed.ai. Mazed Labs has offices in San Francisco and Vienna.

- **What it is:** a no-code builder for multimodal agents that work over voice and video calls. You build agents on the Agent Canvas, which supports knowledge bases, memory, tools, **MCP servers**, human handoff and multi-agent setups.
- **How it deploys:** as a web widget (WebRTC), a phone number, call forwarding or a SIP trunk.
- **Developer access:** there is no public API, SDK or developer docs. The docs at https://mazed.ai/docs are "under construction", and no npm or PyPI packages exist. The "App SDK" and "WebRTC SDK" are Enterprise only.
- **Vision:** marketing pages say agents can see a **screen share**. Whether they can see the camera is **unconfirmed**. No avatar output was found.
- **Models:** "Bring any LLM (OpenAI, Anthropic, Gemini, open-source)". Grok or a custom base URL is **unconfirmed**.
- **Free plan:** €6 of credit (about 1 hour of calls), then €0.10 per minute. Includes up to 2 MCP servers.
- **Our plan:** integrate through MCP. See ARCHITECTURE.md for the questions to ask the Mazed team on-site.

## Sign-language tooling

### Recognition

- **MediaPipe** `@mediapipe/tasks-vision` (Apache-2.0): we use HandLandmarker and PoseLandmarker. HolisticLandmarker gives the 543 points that Kaggle models expect.
- **Pretrained isolated-sign models**, ASL only, 250 signs (Kaggle GISLR):
  - 1st place, MIT licence: https://huggingface.co/sign/kaggle-asl-signs-1st-place
  - 2nd place, with a TFLite version, Apache-2.0: https://github.com/ffs333/2nd_place_GISLR
  - Stretch goal: swap them in for the DTW recogniser if we go with ASL.
- **Datasets:**
  - WLASL, 2,000 ASL signs, non-commercial licence: https://github.com/dxli94/WLASL
  - How2Sign, continuous ASL: https://how2sign.github.io

### Production

- **`spoken-to-signed`** (pip, MIT): https://github.com/sign-language-processing/spoken-to-signed-translation. It goes from text to gloss to pose to video, and fingerspells anything missing from its lexicon. You can plug in your own lexicon.
- **`pose-format`** (pip, MIT): reads and renders `.pose` files.
- **sign.mt** (https://github.com/sign/translate): free for non-profit and educational use; companies need a licence.

### ÖGS (Austrian Sign Language), relevant because we're in Vienna

- **HandsUp (equalizent):** 1,600+ ÖGS signs as avatar videos and GIFs, licensed **CC BY-SA 4.0** according to Kulturpool. You download clips one at a time: https://kulturpool.at/en/content/equalizent, https://handsup.wien
- **LedaSila** (Uni Klagenfurt) lexical database: https://ledasila.aau.at. Licence unclear.
- **SpreadTheSign** has ÖGS clips, but there's no reuse licence. View them, don't redistribute.
- No open ÖGS recognition model or dataset exists, which is why we recognise with few-shot DTW on signs we record ourselves.

## Pick: ASL or ÖGS?

| | ASL + English | ÖGS + German |
|---|---|---|
| Pretrained models | Yes (Kaggle, 250 signs) | None |
| Clip sources | Many, mostly non-commercial | HandsUp, CC BY-SA |
| Judges in Vienna | Neutral | **Local story, stronger** |
| Our pipeline | Works | Works: set `SIGN_LANGUAGE=OGS SPOKEN_LANGUAGE=de` |

Either way the team records its own templates. Decide by whether anyone on the team, or a Deaf
community contact, can sign the vocabulary correctly. **Ask a signer to check the demo signs.**
