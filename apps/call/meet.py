"""Send the SignBridge agent into a Google Meet call.

Recall.ai joins the meeting with a bot and connects it to this LiveKit project
(output_media.camera, kind "livekit"). Recall dispatches the agent by name, so
the worker must run with the same LIVEKIT_AGENT_NAME, and the LiveKit project
must be saved under Agents → LiveKit in the Recall region below.

    python meet.py https://meet.google.com/abc-defg-hij
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env.local")

AGENT_NAME = os.getenv("LIVEKIT_AGENT_NAME", "")
REGION = os.getenv("RECALL_REGION", "eu-central-1")


def bot_request(meeting_url: str, agent_name: str = AGENT_NAME) -> dict:
    if not meeting_url.startswith("https://meet.google.com/"):
        raise ValueError("Paste a Google Meet link, https://meet.google.com/...")
    if not agent_name:
        raise ValueError("Set LIVEKIT_AGENT_NAME in apps/call/.env.local and restart agent.py with it")
    return {
        "meeting_url": meeting_url,
        "bot_name": "SignBridge",
        # Recall recommends a 4-core bot when the bot outputs media.
        "variant": {"google_meet": "web_4_core"},
        "output_media": {
            "camera": {
                "kind": "livekit",
                "config": {"agent_name": agent_name},
            }
        },
    }


def join(meeting_url: str) -> dict:
    key = os.getenv("RECALL_API_KEY", "")
    if not key:
        raise RuntimeError("Set RECALL_API_KEY in apps/call/.env.local")
    body = bot_request(meeting_url)  # validate before any network call
    response = httpx.post(
        f"https://{REGION}.recall.ai/api/v1/bot/",
        headers={"Authorization": f"Token {key}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python meet.py https://meet.google.com/...")
    bot = join(sys.argv[1])
    print(f"bot {bot.get('id')} joining as SignBridge ({REGION}, agent {AGENT_NAME})")


if __name__ == "__main__":
    main()
