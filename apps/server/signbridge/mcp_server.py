"""MCP server: the fallback call path (docs/WORKFLOW.md) for a Mazed Canvas agent or any MCP client.

The main path is Percept-1 on LiveKit (apps/call/), which calls the HTTP API directly.
Either way Grok does the translating; the call agent only listens and speaks:

  show_in_sign_language(text)  -> pass the caller's words verbatim; the signer sees them as signs
  get_messages_from_signer()   -> English sentences the signer meant; say each one aloud, verbatim
  conversation_so_far()        -> transcript, for context

Run:    uv run python -m signbridge.mcp_server            (serves http://0.0.0.0:8001/mcp)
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
        "You are the voice of a Deaf signer on this call. SignBridge does all translation. "
        "Whenever the caller speaks, call show_in_sign_language with their exact words. "
        "Do not translate or paraphrase them. Call get_messages_from_signer often. Say each "
        "returned sentence aloud, word for word, in the first person, in English. Do not add "
        "anything of your own."
    ),
)


@mcp.tool()
def show_in_sign_language(text: str) -> str:
    """Show the caller's words to the Deaf signer as signs. Pass exactly what the caller said."""
    r = httpx.post(f"{API}/api/relay/to-signer", json={"text": text}, timeout=30)
    r.raise_for_status()
    glosses = " ".join(t["gloss"] for t in r.json().get("tokens", []))
    return f"Shown to the signer as: {glosses or text}"


@mcp.tool()
def get_messages_from_signer() -> list[str]:
    """Sentences the signer has signed since the last call. Say each one aloud, verbatim."""
    r = httpx.get(f"{API}/api/relay/from-signer", params={"wait": 2}, timeout=10)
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
