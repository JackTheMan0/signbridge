# SignBridge HTTP API: the contract

Owner: Jack (`JackTheMan0`). The server is `apps/server/signbridge/main.py` and the web client is `apps/web/src/lib/api.ts`.
Any change to an endpoint updates both files and this doc in the same commit.

**Grok translates in both directions. The call agent never translates.** It forwards what the
caller said and speaks what it is given, word for word. See [`WORKFLOW.md`](WORKFLOW.md).

## For the call agent (`apps/call/`, Percept-1 on LiveKit)

You need two calls. Base URL: `SIGNBRIDGE_API`, default `http://localhost:8000`.

### Caller → signer: `POST /api/relay/to-signer`

Send each finished caller utterance as plain English, **exactly as said**.

```http
POST /api/relay/to-signer
{"text": "Sure, what name?"}

200 {"tokens": [{"gloss": "SURE", "fingerspell": false}, {"gloss": "NAME", "fingerspell": false}, ...]}
```

Grok turns it into sign tokens, and the signer's page plays them straight away (over the live stream). You can ignore the
response, or use it to log. Empty text returns 400. If Grok fails, the server falls back to
word-by-word, so this never comes back empty-handed.

Percept-1 tool to register: `show_in_sign_language(text: str)`, which posts `text` to this endpoint.

### Signer → caller: `GET /api/relay/from-signer?wait=20`

Long-poll in a loop. The request returns as soon as the signer finishes a sentence, or with an
empty list after `wait` seconds (maximum 25). **Each sentence is returned exactly once**, so run only one
consumer at a time: your agent *or* the MCP fallback, not both.

```http
GET /api/relay/from-signer?wait=20

200 {"messages": [
  {"text": "Hi! I'd like two coffees, please.",
   "direction": "from_signer",
   "ts": 1797592769.37,
   "payload": {"glosses": ["HELLO", "ME", "WANT", "COFFEE", "TWO"], "source": "grok"}}
]}
```

For each message, speak `text` verbatim: `generate_reply(instructions="Say exactly: <text>")`.
`payload.source` is `"grok"`, `"fallback"` (Grok was down, so it's the glosses read as words) or `"text"`.

Minimal loop:

```python
async with httpx.AsyncClient(base_url=API, timeout=30) as http:
    while True:
        r = await http.get("/api/relay/from-signer", params={"wait": 20})
        for m in r.json()["messages"]:
            await session.generate_reply(instructions=f"Say exactly, in the first person: {m['text']}")
```

## For the SignBridge page

| Method and path | Body | Returns | Notes |
|---|---|---|---|
| `POST /api/relay/from-signer` | `{"glosses": [...]}` or `{"text": "..."}` | `{text, glosses, source}` | Grok composes the sentence, using the conversation so far as context. `text` skips Grok |
| `GET /api/relay/stream` | none | Server-sent events: one JSON relay message per event | Every message in both directions, for the page |
| `GET /api/relay/transcript` | none | `{transcript}` | `Caller: …` / `Signer: …` lines |
| `POST /api/relay/reset` | `{}` | `{ok}` | Clears the conversation between demo runs |

A relay message (from the event stream, the long-poll and the history) looks like this:

```json
{"text": "plain English", "direction": "to_signer" | "from_signer", "ts": 1797592769.37,
 "payload": {"tokens": [...]} | {"glosses": [...], "source": "grok" | "fallback" | "text"}}
```

## Signs and Grok previews (no effect on the call)

| Method and path | Body | Returns |
|---|---|---|
| `POST /api/sign/recognise` | `{frames, keyframes}` | `{gloss, confidence, source: template\|grok\|none}` |
| `POST /api/sign/templates` | `{gloss, frames}` | `{gloss, count}` |
| `GET /api/sign/vocabulary` | none | `{glosses}` |
| `POST /api/compose` | `{glosses, context?}` | `{text, source}` |
| `POST /api/text-to-sign` | `{text}` | `{tokens}` |
| `POST /api/tts` | `{text}` | `audio/mpeg` |
| `POST /api/stt` | multipart `audio` | `{text}` |
| `GET /api/health` | none | `{ok, sign_language, vocabulary, translator: "grok", grok: bool}` |

## MCP fallback (Mazed Canvas)

`uv run python -m signbridge.mcp_server` serves the same two operations as tools:
`show_in_sign_language(text)` and `get_messages_from_signer()`, plus `conversation_so_far()`.
