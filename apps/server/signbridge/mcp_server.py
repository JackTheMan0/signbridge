"""MCP server that lets a Mazed call agent translate for SignBridge.

Mazed is the interpreter. Its own model turns caller speech into sign glosses and
signer glosses into a spoken sentence. This server only carries those results:

  take_lines_to_sign()         -> spoken lines from the demo screen, not yet translated
  show_in_sign_language(glosses) -> glosses Mazed already translated; the signer sees them
  get_messages_from_signer()   -> glosses the signer produced; Mazed translates and speaks them
  note_translation(sentence)   -> the sentence Mazed just spoke, shown on the signer's screen
  conversation_so_far()        -> transcript, for context

Run:   uv run python -m signbridge.mcp_server            (serves http://0.0.0.0:8001/mcp)
Expose: cloudflared tunnel --url http://localhost:8001   (Mazed needs a public https URL)
Needs the main API running on SIGNBRIDGE_API (default http://localhost:8000).
"""

from __future__ import annotations

import os

import httpx
import uvicorn
from mcp.server.mcpserver import MCPServer

API = os.getenv("SIGNBRIDGE_API", "http://localhost:8000")

mcp = MCPServer(
    "signbridge",
    instructions=(
        "You are the sign-language interpreter on this call. You do the translation. "
        "When the caller speaks, translate their words into sign-language glosses "
        "(CAPS, space-separated, topic-comment order, no articles) and call "
        "show_in_sign_language with those glosses only, not the original sentence. "
        "Also poll take_lines_to_sign and translate each returned line the same way. "
        "Poll get_messages_from_signer: each line is glosses the Deaf signer produced. "
        "Translate each line into one natural spoken sentence in the first person, say "
        "that sentence aloud, then call note_translation with the exact sentence you spoke."
    ),
)


@mcp.tool()
def take_lines_to_sign() -> list[str]:
    """Spoken lines from the signer's screen that you have not translated yet.

    Translate each line into sign glosses and call show_in_sign_language with them.
    """
    r = httpx.get(f"{API}/api/relay/awaiting-translation", timeout=10)
    r.raise_for_status()
    return r.json()["lines"]


@mcp.tool()
def show_in_sign_language(glosses: str) -> str:
    """Show signs the signer should see. `glosses` is your translation, already in gloss form.

    Example: "HELLO ME NAME ANNA". Do not pass the caller's original sentence.
    """
    r = httpx.post(f"{API}/api/relay/to-signer", json={"text": glosses}, timeout=30)
    r.raise_for_status()
    shown = " ".join(t["gloss"] for t in r.json().get("tokens", []))
    return f"Shown to signer as: {shown or glosses}"


@mcp.tool()
def get_messages_from_signer() -> list[str]:
    """Glosses the signer has produced since the last call.

    Translate each line into one natural spoken sentence, say it aloud, then call note_translation.
    """
    r = httpx.get(f"{API}/api/relay/from-signer", timeout=10)
    r.raise_for_status()
    return [m["text"] for m in r.json()["messages"]]


@mcp.tool()
def note_translation(sentence: str) -> str:
    """Record the spoken sentence you just said for the signer, so their screen can show it."""
    r = httpx.post(f"{API}/api/relay/translation", json={"text": sentence}, timeout=10)
    r.raise_for_status()
    return "Shown to the signer."


@mcp.tool()
def conversation_so_far() -> str:
    """Transcript of the conversation between the caller and the signer."""
    r = httpx.get(f"{API}/api/relay/transcript", timeout=10)
    r.raise_for_status()
    return r.json()["transcript"]


def main() -> None:
    port = int(os.getenv("MCP_PORT", "8001"))
    # host="0.0.0.0" so requests arriving through a tunnel aren't rejected as DNS rebinding.
    app = mcp.streamable_http_app(host="0.0.0.0", stateless_http=True, json_response=True)
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
