"""Claude (Anthropic) as the language model when no xAI key is set.

Only text and vision: Claude has no text-to-speech or speech-to-text endpoint, so /api/tts and
/api/stt stay xAI-only (the call agent and the browser speak instead). `grok.complete` and
`grok.see` route here when XAI_API_KEY is empty and ANTHROPIC_API_KEY is set, so callers keep
their existing fallbacks: any exception here drops them back to the no-LLM path.
"""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Any

import anthropic

from . import config

# Declined requests are re-run on a fallback model chosen by the API (refusal category routing).
_FALLBACK_BETA = "server-side-fallback-2026-07-01"
_DATA_URL = re.compile(r"^data:(?P<media>image/[\w.+-]+);base64,(?P<data>.+)$", re.DOTALL)


@lru_cache(maxsize=1)
def client() -> anthropic.Anthropic:
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY is not set: add it to apps/server/.env")
    # Live translation: fail fast and let the caller fall back rather than hold the call open.
    return anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY, timeout=20.0, max_retries=1)


def _ask(system: str, content: str | list[dict[str, Any]]) -> str:
    response = client().beta.messages.create(
        model=config.CLAUDE_MODEL,
        max_tokens=2048,  # glosses or one sentence; never long
        system=system,
        messages=[{"role": "user", "content": content}],
        output_config={"effort": config.CLAUDE_EFFORT},  # low: these are short, latency-bound calls
        betas=[_FALLBACK_BETA],
        fallbacks="default",
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined the request")
    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if not text:
        raise RuntimeError(f"Claude returned no text (stop_reason={response.stop_reason})")
    return text


def complete(system: str, user: str) -> str:
    return _ask(system, user)


def image_block(url: str) -> dict[str, Any]:
    """A data URL (data:image/jpeg;base64,...) or an https URL as a Claude image block."""
    m = _DATA_URL.match(url)
    if m:
        return {"type": "image", "source": {"type": "base64", "media_type": m["media"], "data": m["data"]}}
    if url.startswith("https://"):
        return {"type": "image", "source": {"type": "url", "url": url}}
    raise ValueError("image must be a base64 data URL or an https URL")


def see(system: str, prompt: str, images: list[str]) -> str:
    content = [image_block(url) for url in images] + [{"type": "text", "text": prompt}]
    return _ask(system, content)
