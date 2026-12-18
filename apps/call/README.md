# SignBridge call agent

Percept-1 joins the hearing caller's LiveKit room and speaks English. The Deaf signer stays on the SignBridge page. This agent is the bridge.

The API on `apps/server` already decides the contract: Mazed translates. Signer glosses arrive on `GET /api/relay/from-signer`. This agent asks Percept-1 to say the English sentence, then `note_translation` shows that sentence on the signer's screen. Caller speech, and lines typed on the demo screen, become glosses via `show_in_sign_language`.

## Run

```bash
# terminal 1, from apps/server
uv run uvicorn signbridge.main:app --reload --port 8000

# terminal 2, from apps/call
cp .env.example .env.local   # Mazed key and LiveKit Cloud credentials
uv run python agent.py dev
```

Open the LiveKit Agents Playground and join with the caller. `LIVEKIT_URL` must be reachable from the internet. Percept-1 understands and speaks English only. Do not pass a separate STT, TTS, or VAD.
