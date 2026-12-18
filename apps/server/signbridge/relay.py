"""In-memory message relay between the call and the signer's screen.

Grok translates in both directions. The call agent only speaks and listens
(docs/WORKFLOW.md: Percept-1 on LiveKit; the Mazed Canvas + MCP server is the fallback).

    caller speaks -> call agent -> POST /api/relay/to-signer {text}
        -> Grok: English -> glosses -> to_signer message (payload.tokens)
        -> SSE /api/relay/stream -> SignBridge page plays the signs

    signer signs -> SignBridge page -> POST /api/relay/from-signer {glosses}
        -> Grok: glosses -> English sentence -> outbox + from_signer message
        -> call agent: GET /api/relay/from-signer?wait=20 -> speaks the sentence verbatim

All methods must run on the event loop (async endpoints): asyncio queues are not thread-safe.
One process, one conversation: fine for a hackathon demo.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import asdict, dataclass, field
from typing import Any

POLL_INTERVAL_S = 0.05


@dataclass
class Message:
    text: str  # always plain English: what the caller said, or what the signer meant
    direction: str  # "to_signer" | "from_signer"
    ts: float = field(default_factory=time.time)
    # to_signer: {"tokens": [{"gloss", "fingerspell"}]}
    # from_signer: {"glosses": [...], "source": "grok" | "fallback" | "text"}
    payload: dict[str, Any] = field(default_factory=dict)


class Relay:
    def __init__(self) -> None:
        self.history: list[Message] = []
        self._outbox: list[Message] = []  # signer sentences the call agent has not spoken yet
        self._subscribers: set[asyncio.Queue[Message]] = set()

    def _publish(self, msg: Message) -> Message:
        self.history.append(msg)
        for q in list(self._subscribers):
            q.put_nowait(msg)
        return msg

    # caller -> signer
    def to_signer(self, text: str, tokens: list[dict[str, Any]]) -> Message:
        return self._publish(Message(text, "to_signer", payload={"tokens": tokens}))

    # signer -> caller
    def from_signer(self, text: str, glosses: list[str], source: str) -> Message:
        msg = self._publish(Message(text, "from_signer", payload={"glosses": glosses, "source": source}))
        self._outbox.append(msg)
        return msg

    def drain_outbox(self) -> list[Message]:
        out, self._outbox = self._outbox, []
        return out

    async def wait_outbox(self, timeout: float) -> list[Message]:
        """Long-poll: return as soon as there is something to speak, or [] after `timeout` s."""
        deadline = time.monotonic() + timeout
        while not self._outbox and time.monotonic() < deadline:
            await asyncio.sleep(POLL_INTERVAL_S)
        return self.drain_outbox()

    # live feed for the web UI
    def subscribe(self) -> asyncio.Queue[Message]:
        q: asyncio.Queue[Message] = asyncio.Queue()
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue[Message]) -> None:
        self._subscribers.discard(q)

    def transcript(self, last: int = 20) -> str:
        who = {"to_signer": "Caller", "from_signer": "Signer"}
        return "\n".join(f"{who[m.direction]}: {m.text}" for m in self.history[-last:])

    def reset(self) -> None:
        self.history.clear()
        self._outbox.clear()

    @staticmethod
    def as_dict(m: Message) -> dict[str, Any]:
        return asdict(m)


relay = Relay()
