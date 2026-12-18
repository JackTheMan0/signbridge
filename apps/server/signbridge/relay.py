"""In-memory message relay between the call (Mazed agent / hearing person) and the signer's UI.

    hearing person --speech--> Mazed agent --MCP: show_in_sign_language--> POST /api/relay/to-signer
        --> SSE /api/relay/stream --> web SpeakerPanel plays the signs

    signer --signs--> web SignerPanel --POST /api/relay/from-signer--> queue
        --> MCP: get_messages_from_signer --> Mazed agent speaks it on the call

One process, one conversation: fine for a hackathon demo. Swap for Redis if you need more.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Message:
    text: str
    direction: str  # "to_signer" | "from_signer"
    ts: float = field(default_factory=time.time)
    payload: dict[str, Any] = field(default_factory=dict)


class Relay:
    def __init__(self) -> None:
        self.history: list[Message] = []
        self._outbox: list[Message] = []  # from signer, waiting for the call agent
        self._subscribers: set[asyncio.Queue[Message]] = set()

    # call -> signer
    def to_signer(self, text: str, payload: dict[str, Any] | None = None) -> Message:
        msg = Message(text, "to_signer", payload=payload or {})
        self.history.append(msg)
        for q in list(self._subscribers):
            q.put_nowait(msg)
        return msg

    def subscribe(self) -> asyncio.Queue[Message]:
        q: asyncio.Queue[Message] = asyncio.Queue()
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[Message]) -> None:
        self._subscribers.discard(q)

    # signer -> call
    def from_signer(self, text: str) -> Message:
        msg = Message(text, "from_signer")
        self.history.append(msg)
        self._outbox.append(msg)
        for q in list(self._subscribers):
            q.put_nowait(msg)
        return msg

    def drain_outbox(self) -> list[Message]:
        out, self._outbox = self._outbox, []
        return out

    def transcript(self, last: int = 20) -> str:
        who = {"to_signer": "Caller", "from_signer": "Signer"}
        return "\n".join(f"{who[m.direction]}: {m.text}" for m in self.history[-last:])

    @staticmethod
    def as_dict(m: Message) -> dict[str, Any]:
        return asdict(m)


relay = Relay()
