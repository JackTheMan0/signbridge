import asyncio
import json

import httpx

import bridge


def api() -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/relay/to-signer":
            assert json.loads(request.content) == {"text": "HELLO ME WANT COFFEE"}
            return httpx.Response(200, json={"tokens": [{"gloss": "HELLO"}, {"gloss": "COFFEE"}]})
        if request.url.path == "/api/relay/translation":
            return httpx.Response(200, json={"ok": True})
        if request.url.path == "/api/relay/from-signer":
            return httpx.Response(200, json={"messages": [{"text": "HELLO ME"}]})
        if request.url.path == "/api/relay/awaiting-translation":
            return httpx.Response(200, json={"lines": ["What is your name?"]})
        return httpx.Response(404)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://signbridge.test")


def test_show_returns_the_glosses_the_server_will_play() -> None:
    shown = asyncio.run(bridge.show_in_sign_language("HELLO ME WANT COFFEE", http=api()))
    assert shown == "Shown to signer as: HELLO COFFEE"


def test_drain_reads_signer_glosses_and_typed_lines() -> None:
    http = api()

    async def run() -> None:
        assert await bridge.drain_signer(http) == ["HELLO ME"]
        assert await bridge.drain_to_sign(http) == ["What is your name?"]
        assert await bridge.note_translation("Hi! I'd like a coffee.", http) == "Shown to the signer."

    asyncio.run(run())
