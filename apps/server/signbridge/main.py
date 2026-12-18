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
    clip_dir = config.SIGN_CLIP_DIR
    clips = sorted(p.stem.upper() for p in clip_dir.glob("*.mp4")) if clip_dir.exists() else []
    lexicon = text_to_sign.available_glosses(clip_dir, recogniser.vocabulary, config.TEMPLATE_DIR / "lexicon.txt")
    return {
        "ok": True,
        "sign_language": config.SIGN_LANGUAGE,
        "spoken_language": config.SPOKEN_LANGUAGE,
        "vocabulary": recogniser.vocabulary,
        "lexicon": lexicon,
        "clips": clips,
        "grok": bool(config.XAI_API_KEY),
        "mazed": bool(config.MAZED_API_KEY),
        "text_model": config.GROK_TEXT_MODEL,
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
    if not config.XAI_API_KEY:
        raise HTTPException(503, "XAI_API_KEY is not set. Add it to apps/server/.env to turn glosses into a sentence.")
    try:
        return {"text": sign_to_text.compose(g.glosses, g.context or relay.transcript())}
    except Exception as e:
        raise HTTPException(502, f"Grok compose failed: {e}") from e


@app.post("/api/text-to-sign")
def to_sign(t: Text) -> dict[str, Any]:
    vocab = text_to_sign.available_glosses(config.SIGN_CLIP_DIR, recogniser.vocabulary, config.TEMPLATE_DIR / "lexicon.txt")
    tokens = text_to_sign.translate(t.text, vocab)
    return {"tokens": [tok.__dict__ for tok in tokens]}


# --- relay: the bridge between the call (Mazed agent via MCP) and the signer's UI -------


@app.post("/api/relay/to-signer")
def relay_to_signer(t: Text) -> dict[str, Any]:
    """Caller said something: translate to signs and push to the signer's screen."""
    vocab = text_to_sign.available_glosses(config.SIGN_CLIP_DIR, recogniser.vocabulary, config.TEMPLATE_DIR / "lexicon.txt")
    tokens = [tok.__dict__ for tok in text_to_sign.translate(t.text, vocab)]
    relay.to_signer(t.text, {"tokens": tokens})
    return {"tokens": tokens}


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
    if not config.XAI_API_KEY:
        raise HTTPException(503, "XAI_API_KEY is not set. Add it to apps/server/.env to speak sentences.")
    try:
        return Response(grok.tts(t.text), media_type="audio/mpeg")
    except Exception as e:
        raise HTTPException(502, f"TTS failed: {e}") from e


@app.post("/api/stt")
async def stt(audio: UploadFile = File(...)) -> dict[str, str]:
    return {"text": grok.stt(await audio.read(), audio.filename or "speech.webm")}
