"""FastAPI app. Run: `uv run uvicorn signbridge.main:app --reload --timeout-graceful-shutdown 2 --port 8000`.

--timeout-graceful-shutdown matters: open /api/relay/stream connections otherwise block --reload forever.

Routes mirror apps/web/src/lib/api.ts: change both together.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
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


class SignerLine(BaseModel):
    glosses: list[str] = []
    text: str | None = None


@app.get("/api/health")
def health() -> dict[str, Any]:
    from .recognizer.kaggle_asl import available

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
        "translator": "grok",
        "grok": bool(config.XAI_API_KEY),
        "llm": config.llm_provider() or None,  # "grok", "claude", or none (rule-based)
        "mazed": bool(config.MAZED_API_KEY),
        "text_model": config.GROK_TEXT_MODEL,
        "asl_model": config.ASL_MODEL and available(),  # off unless ASL_MODEL=on, see config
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


# --- translation helpers: Grok first, never blank ------------------------------------------


def _sign_tokens(text: str) -> list[dict[str, Any]]:
    """English -> sign tokens. text_to_sign.translate already falls back to word-by-word."""
    vocab = text_to_sign.available_glosses(
        config.SIGN_CLIP_DIR, recogniser.vocabulary, config.TEMPLATE_DIR / "lexicon.txt"
    )
    return [tok.__dict__ for tok in text_to_sign.translate(text, vocab)]


def _sentence(glosses: list[str], context: str) -> tuple[str, str]:
    """Glosses -> (English sentence, source). Falls back to the glosses read as words."""
    if config.llm_provider():
        try:
            text = sign_to_text.compose(glosses, context).strip()
            if text:
                return text, "grok"
        except Exception:  # noqa: BLE001 - a live call must never go silent
            pass
    # Café vocabulary speaks as a normal sentence with no xAI key. Anything outside
    # that list is still read out as words, so the call never goes silent.
    spoken = sign_to_text.compose_without_grok(glosses)
    if spoken:
        return spoken, "fallback"
    words = " ".join(g.replace("-", " ").lower() for g in glosses).strip()
    return (words[:1].upper() + words[1:] + "." if words else ""), "fallback"


@app.post("/api/compose")
async def compose(g: Glosses) -> dict[str, str]:
    """Preview: glosses -> English sentence. Does not touch the call."""
    text, source = await run_in_threadpool(_sentence, g.glosses, g.context or relay.transcript())
    return {"text": text, "source": source}


@app.post("/api/text-to-sign")
async def to_sign(t: Text) -> dict[str, Any]:
    """Preview: English -> sign tokens. Does not touch the call."""
    return {"tokens": await run_in_threadpool(_sign_tokens, t.text)}


# --- relay: the call agent <-> the signer's screen (docs/API.md) ---------------------------


@app.post("/api/relay/to-signer")
async def relay_to_signer(t: Text) -> dict[str, Any]:
    """The caller said `text` (plain English). Grok turns it into signs for the signer's screen."""
    text = t.text.strip()
    if not text:
        raise HTTPException(400, "text is empty")
    tokens = await run_in_threadpool(_sign_tokens, text)
    relay.to_signer(text, tokens)
    return {"tokens": tokens}


@app.post("/api/relay/from-signer")
async def relay_from_signer(s: SignerLine) -> dict[str, Any]:
    """The signer finished signing. Grok turns the glosses into the sentence the call agent speaks.

    Send `glosses` (normal path) or `text` (an already-written English sentence, queued as is).
    """
    glosses = [g.strip().upper() for g in s.glosses if g.strip()]
    if s.text and s.text.strip():
        text, source = s.text.strip(), "text"
    elif glosses:
        text, source = await run_in_threadpool(_sentence, glosses, relay.transcript())
    else:
        raise HTTPException(400, "send glosses or text")
    relay.from_signer(text, glosses, source)
    return {"text": text, "glosses": glosses, "source": source}


@app.get("/api/relay/from-signer")
async def relay_drain(wait: float = Query(0, ge=0, le=25)) -> dict[str, Any]:
    """Signer sentences not yet spoken, oldest first. Each is returned once.

    `wait` > 0 long-polls: the call returns as soon as a sentence is ready, or empty after `wait` s.
    """
    msgs = await relay.wait_outbox(wait) if wait else relay.drain_outbox()
    return {"messages": [relay.as_dict(m) for m in msgs]}


@app.post("/api/relay/reset")
def relay_reset() -> dict[str, bool]:
    """Clear the conversation between demo runs."""
    relay.reset()
    return {"ok": True}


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
