# SignBridge call agent

Percept-1 joins the hearing caller's LiveKit room and speaks English. The Deaf signer stays on the SignBridge page and is not in the room. This agent does not translate. The server on `apps/server` does. The agent only moves English text in both directions. The contract is in [`docs/API.md`](../../docs/API.md).

## What it does

- **Caller → signer.** When the caller finishes a sentence, Percept calls `show_in_sign_language(text)`, which posts the caller's English **unchanged** to `POST /api/relay/to-signer`. The server makes the sign tokens and the signer's page plays them. Then Percept says only "Got it."
- **Signer → caller.** The agent long-polls `GET /api/relay/from-signer?wait=20`. Each message carries an English sentence the server has already written. Percept speaks `message.text` verbatim. It does not translate again or add words, and it never invents what the signer said.

Each signer sentence is returned once. Run only one consumer at a time: this agent or the MCP fallback, not both.

## Run

Start the API first.

```bash
# terminal 1, from apps/server
uv run uvicorn signbridge.main:app --reload --port 8000
```

Then start the agent from `apps/call`.

```bash
cp .env.example .env.local   # Mazed key and LiveKit Cloud credentials; never commit it
uv run python agent.py dev
```

Run only one `agent.py dev` at a time. Join a session from the LiveKit Console (**Launch Console**, then **Start a session**) and allow the browser's microphone.

Settings in `.env.local`:

- `MAZED_VOICE`: Percept voice, default `derek`.
- `SIGNBRIDGE_API`: API base URL, default `http://localhost:8000`.
- `LIVEKIT_AGENT_NAME`: empty for LiveKit Console, a name for Google Meet. See below.

Percept-1 understands and speaks English only. Do not pass a separate STT, TTS, or VAD.

## Google Meet (optional)

The demo path is the LiveKit Console above. Google Meet is optional: a Recall.ai bot joins the Meet and connects to this LiveKit project, and Recall dispatches our agent into it by name.

Before you start:

1. Put `RECALL_API_KEY` in `.env.local`. `RECALL_REGION` defaults to `eu-central-1` and must be the region of that key.
2. In the Recall dashboard for that region, open **Agents → LiveKit**. Save the URL, API key and secret of the same LiveKit project the worker uses (`LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`).
3. Set `LIVEKIT_AGENT_NAME=signbridge` in `.env.local` and restart `uv run python agent.py dev`. The name tells Recall which agent to dispatch.

Then send the bot in:

```bash
python meet.py https://meet.google.com/abc-defg-hij
```

Which setting is for which route:

- `LIVEKIT_AGENT_NAME` empty (the default): automatic dispatch. LiveKit Console sessions reach the agent, but Meet does not. `meet.py` refuses to run.
- `LIVEKIT_AGENT_NAME` set: Recall can dispatch the agent into Meet. LiveKit Console sessions no longer get it automatically.

To fall back to the Console, empty `LIVEKIT_AGENT_NAME` and restart `agent.py`. In a Meet, the caller is a Meet participant. Everything else stays the same: the caller's English goes to the signer unchanged, Percept says "Got it.", and it speaks signer sentences verbatim.

## Test

```bash
python -m pytest
```
