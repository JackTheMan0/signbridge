"""FastAPI app. Run: `uv run uvicorn signbridge.main:app --reload --port 8000`.

Routes mirror apps/web/src/lib/api.ts: change both together.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel

from . import config, grok
from .pipeline import sign_to_text, text_to_sign
from .recognizer import TemplateRecognizer
from .relay import relay

app = FastAPI(title="SignBridge")
recogniser = TemplateRecognizer(reject_distance=config.REJECT_DISTANCE)
recogniser.load_dir(config.TEMPLATE_DIR)


class Clip(BaseModel):
    frames: list[dict[str, Any]]
    keyframes: list[str] = []


class Template(BaseModel):
    gloss: str
    frames: list[dict[str, Any]]


class Glosses(BaseModel):
    glosses: list[str]
    context: str = ""


class Text(BaseModel):
    text: str


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "sign_language": config.SIGN_LANGUAGE,
        "vocabulary": recogniser.vocabulary,
        "translator": "mazed",
        "grok": bool(config.XAI_API_KEY),
    }


@app.get("/api/sign/vocabulary")
def vocabulary() -> dict[str, list[str]]:
    return {"glosses": recogniser.vocabulary}


@app.post("/api/sign/templates")
def add_template(t: Template) -> dict[str, Any]:
    gloss = t.gloss.strip().upper()
    try:
        recogniser.add(gloss, t.frames)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    folder = config.TEMPLATE_DIR / gloss
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{int(time.time() * 1000)}.json").write_text(json.dumps(t.frames))
    return {"gloss": gloss, "count": len(recogniser.templates[gloss])}


@app.post("/api/sign/recognise")
def recognise(c: Clip) -> dict[str, Any]:
    r = sign_to_text.recognise(recogniser, c.frames, c.keyframes)
    return {"gloss": r.gloss, "confidence": r.confidence, "source": r.source}


@app.post("/api/compose")
def compose(g: Glosses) -> dict[str, str]:
    """Queue glosses for the Mazed agent. Mazed translates them and speaks the sentence."""
    line = " ".join(g.glosses)
    relay.from_signer(line)
    return {"text": line, "translator": "mazed"}


@app.post("/api/text-to-sign")
def to_sign(t: Text) -> dict[str, Any]:
    """Local preview only. On a call, Mazed translates and pushes signs through the relay."""
    vocab = text_to_sign.available_glosses(config.SIGN_CLIP_DIR, recogniser.vocabulary)
    tokens = text_to_sign.word_by_word(t.text, vocab)
    return {"tokens": [tok.__dict__ for tok in tokens]}


# --- relay: the bridge between the call (Mazed agent via MCP) and the signer's UI -------


@app.post("/api/relay/to-signer")
def relay_to_signer(t: Text) -> dict[str, Any]:
    """Mazed already translated the caller's words into glosses. Show those signs."""
    vocab = text_to_sign.available_glosses(config.SIGN_CLIP_DIR, recogniser.vocabulary)
    tokens = [tok.__dict__ for tok in text_to_sign.word_by_word(t.text, vocab)]
    relay.to_signer(t.text, {"tokens": tokens})
    return {"tokens": tokens}


@app.post("/api/relay/awaiting-translation")
def relay_awaiting(t: Text) -> dict[str, bool]:
    """Spoken text from the demo screen, waiting for Mazed to translate it into signs."""
    relay.await_translation(t.text)
    return {"ok": True}


@app.get("/api/relay/awaiting-translation")
def relay_awaiting_drain() -> dict[str, list[str]]:
    return {"lines": relay.drain_to_translate()}


@app.post("/api/relay/translation")
def relay_translation(t: Text) -> dict[str, bool]:
    """The sentence Mazed spoke after translating the signer's glosses."""
    relay.note_translation(t.text)
    return {"ok": True}


@app.post("/api/relay/from-signer")
def relay_from_signer(t: Text) -> dict[str, bool]:
    """The web UI composed a sentence from the signer: queue it for the call agent to speak."""
    relay.from_signer(t.text)
    return {"ok": True}


@app.get("/api/relay/from-signer")
def relay_drain() -> dict[str, Any]:
    return {"messages": [relay.as_dict(m) for m in relay.drain_outbox()]}


@app.get("/api/relay/transcript")
def relay_transcript() -> dict[str, str]:
    return {"transcript": relay.transcript()}


@app.get("/api/relay/stream")
async def relay_stream(request: Request) -> StreamingResponse:
    """Server-sent events: every relay message, for the web UI."""
    q = relay.subscribe()

    async def events():
        try:
            while not await request.is_disconnected():
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15)
                    yield f"data: {json.dumps(relay.as_dict(msg))}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            relay.unsubscribe(q)

    return StreamingResponse(events(), media_type="text/event-stream")


@app.post("/api/tts")
def tts(t: Text) -> Response:
    return Response(grok.tts(t.text), media_type="audio/mpeg")


@app.post("/api/stt")
async def stt(audio: UploadFile = File(...)) -> dict[str, str]:
    return {"text": grok.stt(await audio.read(), audio.filename or "speech.webm")}
