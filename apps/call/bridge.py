"""HTTP calls from the LiveKit agent into the SignBridge API.

The server owns the relay. This process only moves text across:
glosses the signer produced, spoken lines waiting to become signs, and the
signs or spoken sentence to show on the signer's screen.
"""

from __future__ import annotations

import os

import httpx

API = os.getenv("SIGNBRIDGE_API", "http://localhost:8000").rstrip("/")


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=API, timeout=30)


async def show_in_sign_language(glosses: str, http: httpx.AsyncClient | None = None) -> str:
    """Show glosses on the signer's screen. `glosses` is already translated."""
    own = http is None
    http = http or client()
    try:
        response = await http.post("/api/relay/to-signer", json={"text": glosses})
        response.raise_for_status()
        tokens = response.json().get("tokens", [])
        shown = " ".join(token["gloss"] for token in tokens)
        return f"Shown to signer as: {shown or glosses}"
    finally:
        if own:
            await http.aclose()


async def note_translation(sentence: str, http: httpx.AsyncClient | None = None) -> str:
    """Record the English sentence just spoken, so the signer's screen can show it."""
    own = http is None
    http = http or client()
    try:
        response = await http.post("/api/relay/translation", json={"text": sentence})
        response.raise_for_status()
        return "Shown to the signer."
    finally:
        if own:
            await http.aclose()


async def drain_signer(http: httpx.AsyncClient | None = None) -> list[str]:
    """Glosses the signer has produced since the last drain."""
    own = http is None
    http = http or client()
    try:
        response = await http.get("/api/relay/from-signer")
        response.raise_for_status()
        return [message["text"] for message in response.json()["messages"]]
    finally:
        if own:
            await http.aclose()


async def drain_to_sign(http: httpx.AsyncClient | None = None) -> list[str]:
    """Spoken lines typed on the demo screen that still need to become glosses."""
    own = http is None
    http = http or client()
    try:
        response = await http.get("/api/relay/awaiting-translation")
        response.raise_for_status()
        return list(response.json()["lines"])
    finally:
        if own:
            await http.aclose()
