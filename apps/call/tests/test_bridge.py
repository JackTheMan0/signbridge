import asyncio
import json

import httpx

import bridge


def api() -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/relay/to-signer":
            assert json.loads(request.content) == {"text": "One coffee, please."}
            return httpx.Response(200, json={"tokens": [{"gloss": "COFFEE"}, {"gloss": "ONE"}]})
        if request.url.path == "/api/relay/from-signer":
            assert request.url.params["wait"] == "20"
            return httpx.Response(
                200,
                json={"messages": [{"text": "Hi! I'd like two coffees, please."}]},
            )
        return httpx.Response(404)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="http://signbridge.test")


def test_forwards_the_callers_english_unchanged() -> None:
    shown = asyncio.run(bridge.show_in_sign_language("One coffee, please.", http=api()))
    assert shown == "Shown to the signer as: COFFEE ONE"


def test_drain_returns_the_sentence_to_speak() -> None:
    heard = asyncio.run(bridge.drain_signer(api()))
    assert heard == ["Hi! I'd like two coffees, please."]
