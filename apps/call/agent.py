"""Percept-1 agent for the SignBridge call.

The hearing caller is the only person in the LiveKit room. The Deaf signer stays
on the SignBridge page. Percept-1 hears the caller and speaks English. This
process runs the tools and pushes signer glosses into the call.

Start the API first (apps/server), then from this directory:

    uv run python agent.py dev

Talk to it from the LiveKit Console, or send it into a Google Meet with meet.py
(see README.md). `console` mode has no room, so Percept-1 cannot join.
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli, function_tool
from livekit.plugins import mazed

import bridge

log = logging.getLogger("signbridge")

load_dotenv(Path(__file__).parent / ".env.local")

KEYTERMS = [
    "HELLO",
    "THANK-YOU",
    "PLEASE",
    "COFFEE",
    "TEA",
    "WATER",
    "HOW-MUCH",
    "NAME",
    "café",
    "coffee",
]

INSTRUCTIONS = """
You are the voice on a call. A Deaf signer is not in this room. You do not translate,
and you do not decide what the signer means.

When the customer finishes a sentence, call show_in_sign_language with their words
exactly as they said them. Then say only "Got it." Do not add a price, a name, or
anything about a signer. Do not check whether the customer is still there.

When you are told to say an exact sentence, say those words and nothing else.
That sentence is what the signer just signed. It is not a guess.
"""


class Interpreter(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=INSTRUCTIONS)

    @function_tool
    async def show_in_sign_language(self, text: str) -> str:
        """Pass the customer's words to the signer, exactly as spoken.

        Args:
            text: the customer's sentence, unchanged, for example "One coffee, please."
        """
        return await bridge.show_in_sign_language(text)


async def pump(session: AgentSession) -> None:
    """Speak each signer sentence once, word for word. The server already wrote the English."""
    while True:
        try:
            for sentence in await bridge.drain_signer():
                log.info("speaking signer sentence: %s", sentence)
                handle = session.generate_reply(
                    instructions=f"Say exactly these words and nothing else: {sentence}",
                )
                try:
                    await asyncio.wait_for(handle, timeout=25)
                except TimeoutError:
                    log.error("signer sentence was not spoken: timed out")
                    continue
                if error := handle.exception():
                    log.error("signer sentence was not spoken: %s", error)
                else:
                    log.info("signer sentence finished, interrupted=%s", handle.interrupted)
        except Exception as exc:  # noqa: BLE001 - keep the call up if the API blips
            log.error("relay poll failed: %s", exc)
            await asyncio.sleep(1.0)


server = AgentServer()

# Empty (the default): automatic dispatch, so LiveKit Console sessions reach the agent.
# Set it (e.g. "signbridge") for Google Meet: Recall dispatches the agent by this name,
# and a named worker no longer joins rooms by automatic dispatch.
AGENT_NAME = os.getenv("LIVEKIT_AGENT_NAME", "")


@server.rtc_session(**({"agent_name": AGENT_NAME} if AGENT_NAME else {}))
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    voice = os.getenv("MAZED_VOICE", "derek")
    model = mazed.realtime.RealtimeModel(voice=voice, keyterms=KEYTERMS)
    # A noisy room never goes quiet, and Percept will not let us disable its
    # turn detection. Without this, a signer sentence waits forever for silence.
    model.capabilities.supports_overlapping_speech = True
    session = AgentSession(llm=model)
    await session.start(room=ctx.room, agent=Interpreter())
    task = asyncio.create_task(pump(session))

    async def stop_pump() -> None:
        task.cancel()

    ctx.add_shutdown_callback(stop_pump)
    await session.generate_reply(
        instructions="Greet the customer in one short English sentence and ask what they would like."
    )


if __name__ == "__main__":
    cli.run_app(server)
