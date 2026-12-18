"""Grok (xAI) client: text, vision, text-to-speech, speech-to-text.

Text and vision go through the OpenAI SDK pointed at xAI (Responses API).
TTS and STT are xAI-specific endpoints (/v1/tts, /v1/stt), so they use httpx directly.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

import httpx
from openai import OpenAI

from . import claude_llm, config


@lru_cache(maxsize=1)
def client() -> OpenAI:
    if not config.XAI_API_KEY:
        raise RuntimeError("XAI_API_KEY is not set: copy apps/server/.env.example to .env")
    return OpenAI(api_key=config.XAI_API_KEY, base_url=config.XAI_BASE_URL, timeout=30)


def complete(system: str, user: str, *, model: str | None = None) -> str:
    if config.llm_provider() == "claude":
        return claude_llm.complete(system, user)
    resp = client().responses.create(
        model=model or config.GROK_TEXT_MODEL,
        input=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return resp.output_text.strip()


def complete_json(system: str, user: str, *, model: str | None = None) -> Any:
    """Ask for JSON and parse it, tolerating ```json fences."""
    return parse_json(complete(system + "\nRespond with JSON only.", user, model=model))


def see(system: str, prompt: str, images: list[str], *, model: str | None = None) -> str:
    """Vision call. `images` are data URLs (data:image/jpeg;base64,...) or https URLs."""
    if config.llm_provider() == "claude":
        return claude_llm.see(system, prompt, images)
    content: list[dict[str, Any]] = [{"type": "input_text", "text": prompt}]
    content += [{"type": "input_image", "image_url": url, "detail": "high"} for url in images]
    resp = client().responses.create(
        model=model or config.GROK_VISION_MODEL,
        input=[{"role": "system", "content": system}, {"role": "user", "content": content}],
    )
    return resp.output_text.strip()


def tts(text: str, *, voice: str | None = None, language: str | None = None) -> bytes:
    """xAI text-to-speech -> MP3 bytes. https://docs.grok.com/developers/model-capabilities/audio/text-to-speech"""
    r = httpx.post(
        f"{config.XAI_BASE_URL}/tts",
        headers={"Authorization": f"Bearer {config.XAI_API_KEY}"},
        json={
            "text": text,
            "voice_id": voice or config.GROK_TTS_VOICE,
            "language": language or config.SPOKEN_LANGUAGE,
            "output_format": {"codec": "mp3"},  # xAI expects an object here; a bare string is a 422
        },
        timeout=30,
    )
    r.raise_for_status()
    return r.content


def stt(audio: bytes, filename: str = "speech.webm", *, language: str | None = None) -> str:
    """xAI batch speech-to-text. The `file` field must come last in the multipart form."""
    r = httpx.post(
        f"{config.XAI_BASE_URL}/stt",
        headers={"Authorization": f"Bearer {config.XAI_API_KEY}"},
        data={"model": "grok-voice-transcribe-2.0", "language": language or config.SPOKEN_LANGUAGE},
        files={"file": (filename, audio)},
        timeout=60,
    )
    r.raise_for_status()
    body = r.json()
    return body.get("text") or body.get("transcript") or ""


def parse_json(text: str) -> Any:
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    return json.loads(m.group(1) if m else text)
