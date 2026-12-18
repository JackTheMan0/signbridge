"""Percept-1 agent for the SignBridge call.

The hearing caller is the only person in the LiveKit room. The Deaf signer stays
on the SignBridge page. Percept-1 hears the caller and speaks English. This
process runs the tools and pushes signer glosses into the call.

Start the API first (apps/server), then from this directory:

    uv run python agent.py dev

Talk to it from the LiveKit Agents Playground. `console` mode has no room, so
Percept-1 cannot join.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, cli, function_tool
from livekit.plugins import mazed

import bridge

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
You are the English interpreter on a live call between a hearing café customer and a Deaf signer.
You speak only English. Keep every reply to one short sentence.

When the customer says something, translate it into sign-language glosses: CAPS, space-separated,
topic-comment order, no articles or copulas. Then call show_in_sign_language with those glosses
only, not the original sentence. Stay inside this vocabulary when you can:
HELLO THANK-YOU PLEASE YES NO ME YOU WANT COFFEE TEA WATER TWO HOW-MUCH NAME WHAT READY WAIT GOOD BYE.
Fingerspell names and any word that has no sign, as a single CAPS token.

When you are asked to speak glosses the signer produced, say one natural first-person sentence
and nothing else, then call note_translation with that exact sentence.
"""


class Interpreter(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=INSTRUCTIONS)

    @function_tool
    async def show_in_sign_language(self, glosses: str) -> str:
        """Show signs to the Deaf signer.

        Args:
            glosses: your translation, already in gloss form, for example "HELLO ME WANT COFFEE TWO"
        """
        return await bridge.show_in_sign_language(glosses)

    @function_tool
    async def note_translation(self, sentence: str) -> str:
        """Record the English sentence you just spoke for the signer.

        Args:
            sentence: the exact sentence you spoke
        """
        return await bridge.note_translation(sentence)


async def pump(session: AgentSession) -> None:
    """Push signer glosses and typed lines in. Percept-1 does not poll by itself."""
    while True:
        try:
            for glosses in await bridge.drain_signer():
                await session.generate_reply(
                    instructions=(
                        "The Deaf signer just signed these glosses: "
                        f"{glosses}. Say one natural English sentence in the first person "
                        "that means this, and nothing else. Then call note_translation "
                        "with that exact sentence."
                    )
                )
            for line in await bridge.drain_to_sign():
                await session.generate_reply(
                    instructions=(
                        "Translate this spoken English into sign glosses (CAPS, space-separated, "
                        "topic-comment order, no articles). Then call show_in_sign_language "
                        f"with the glosses only. Line: {line}"
                    )
                )
        except Exception as exc:  # noqa: BLE001 - keep the call up if the API blips
            print(f"[signbridge] relay poll failed: {exc}", flush=True)
        await asyncio.sleep(1.0)


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    await ctx.connect()
    voice = os.getenv("MAZED_VOICE", "derek")
    session = AgentSession(llm=mazed.realtime.RealtimeModel(voice=voice, keyterms=KEYTERMS))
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
