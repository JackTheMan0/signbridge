"""MCP server that lets a Mazed call agent (or Grok Build, or any MCP client) use SignBridge.

Mazed has no public API/SDK (checked 2026-12-18) but its agents can call MCP servers
(free plan: up to 2). So the Mazed agent is the voice on the call, and these tools are
its bridge to the signer:

  show_in_sign_language(text)  -> the signer sees the caller's words as signs
  get_messages_from_signer()   -> what the signer signed, as sentences to speak aloud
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
        "You are a sign-language interpreter on a call between a hearing caller and a Deaf "
        "signer. Whenever the caller says something, call show_in_sign_language with it. "
        "Regularly call get_messages_from_signer and say each returned sentence aloud, "
        "word for word, in the first person (you are the signer's voice)."
    ),
)


@mcp.tool()
def show_in_sign_language(text: str) -> str:
    """Show the caller's words to the Deaf signer as sign language on their screen."""
    r = httpx.post(f"{API}/api/relay/to-signer", json={"text": text}, timeout=30)
    r.raise_for_status()
    glosses = " ".join(t["gloss"] for t in r.json().get("tokens", []))
    return f"Shown to signer as: {glosses or text}"


@mcp.tool()
def get_messages_from_signer() -> list[str]:
    """Sentences the signer has signed since the last call. Speak each one aloud, verbatim."""
    r = httpx.get(f"{API}/api/relay/from-signer", timeout=10)
    r.raise_for_status()
    return [m["text"] for m in r.json()["messages"]]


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
