"""HTTP calls from the LiveKit agent into the SignBridge API.

The server translates. This process only forwards the caller's English and
reads back the sentence the signer should hear. See docs/API.md.
"""

from __future__ import annotations

import os

import httpx

API = os.getenv("SIGNBRIDGE_API", "http://localhost:8000").rstrip("/")


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=API, timeout=30)


async def show_in_sign_language(text: str, http: httpx.AsyncClient | None = None) -> str:
    """Send the caller's words, exactly as said. The server turns them into signs."""
    own = http is None
    http = http or client()
    try:
        response = await http.post("/api/relay/to-signer", json={"text": text})
        response.raise_for_status()
        tokens = response.json().get("tokens", [])
        shown = " ".join(token["gloss"] for token in tokens)
        return f"Shown to the signer as: {shown or text}"
    finally:
        if own:
            await http.aclose()


async def drain_signer(http: httpx.AsyncClient | None = None, wait: float = 20) -> list[str]:
    """English sentences for the signer that have not been spoken yet. Each is returned once."""
    own = http is None
    http = http or client()
    try:
        response = await http.get("/api/relay/from-signer", params={"wait": wait})
        response.raise_for_status()
        return [message["text"] for message in response.json()["messages"]]
    finally:
        if own:
            await http.aclose()
