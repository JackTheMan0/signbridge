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
python agent.py dev
```

Run only one `agent.py dev` at a time. Join a session from the LiveKit Console (**Launch Console**, then **Start a session**) and allow the browser's microphone.

Settings in `.env.local`:

- `MAZED_VOICE`: Percept voice, default `derek`.
- `SIGNBRIDGE_API`: API base URL, default `http://localhost:8000`.

Percept-1 understands and speaks English only. Do not pass a separate STT, TTS, or VAD.

## Test

```bash
python -m pytest
```
