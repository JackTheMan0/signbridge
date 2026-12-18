"""API tests. Grok is faked, so no xAI key or network is needed."""

import asyncio
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from signbridge import config, main

from .synthetic import SHAPES, make_clip


def test_record_then_recognise_and_relay(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "TEMPLATE_DIR", tmp_path)
    monkeypatch.setattr(config, "XAI_API_KEY", "")
    main.recogniser.templates.clear()
    c = TestClient(main.app)

    for sign in SHAPES:
        for _ in range(3):
            r = c.post("/api/sign/templates", json={"gloss": sign.lower(), "frames": make_clip(sign)})
            assert r.status_code == 200
    assert c.get("/api/sign/vocabulary").json()["glosses"] == sorted(SHAPES)
    assert len(list((tmp_path / "HELLO").glob("*.json"))) == 3  # persisted for next restart

    r = c.post("/api/sign/recognise", json={"frames": make_clip("YES"), "keyframes": []}).json()
    assert r["gloss"] == "YES" and r["source"] == "template"

    # signer -> call queue drains exactly once
    c.post("/api/relay/from-signer", json={"text": "I would like a coffee."})
    assert [m["text"] for m in c.get("/api/relay/from-signer").json()["messages"]] == ["I would like a coffee."]
    assert c.get("/api/relay/from-signer").json()["messages"] == []
    assert "Signer: I would like a coffee." in c.get("/api/relay/transcript").json()["transcript"]


@pytest.fixture
def grok_on(monkeypatch):
    """Pretend Grok is configured; each test decides what it answers."""
    monkeypatch.setattr(config, "XAI_API_KEY", "test-key")
    main.relay.reset()
    yield
    main.relay.reset()


def test_relay_grok_translates_both_ways(grok_on, monkeypatch):
    seen = {}

    def fake_json(system, user, **_):
        seen["to_sign"] = user
        return {"tokens": [{"gloss": "SURE"}, {"gloss": "NAME"}, {"gloss": "WHAT"}]}

    def fake_complete(system, user, **_):
        seen["compose"] = user
        return "Hi! I'd like two coffees, please."

    monkeypatch.setattr("signbridge.grok.complete_json", fake_json)
    monkeypatch.setattr("signbridge.grok.complete", fake_complete)
    c = TestClient(main.app)

    # caller -> signer: the call agent sends plain English, Grok makes the glosses
    tokens = c.post("/api/relay/to-signer", json={"text": "Sure, what name?"}).json()["tokens"]
    assert seen["to_sign"] == "Sure, what name?"
    assert [t["gloss"] for t in tokens] == ["SURE", "NAME", "WHAT"]

    # signer -> caller: the page sends glosses, Grok writes the sentence, with the conversation as context
    r = c.post("/api/relay/from-signer", json={"glosses": ["hello", "ME", "WANT", "COFFEE", "TWO"]}).json()
    assert r == {"text": "Hi! I'd like two coffees, please.", "glosses": ["HELLO", "ME", "WANT", "COFFEE", "TWO"], "source": "grok"}
    assert "Caller: Sure, what name?" in seen["compose"] and "HELLO ME WANT COFFEE TWO" in seen["compose"]

    # the call agent picks each sentence up exactly once
    msgs = c.get("/api/relay/from-signer").json()["messages"]
    assert [m["text"] for m in msgs] == ["Hi! I'd like two coffees, please."]
    assert msgs[0]["payload"]["glosses"] == ["HELLO", "ME", "WANT", "COFFEE", "TWO"]
    assert c.get("/api/relay/from-signer").json()["messages"] == []
    assert c.get("/api/health").json()["translator"] == "grok"


def test_relay_never_goes_blank_when_grok_fails(grok_on, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("xAI is down")

    monkeypatch.setattr("signbridge.grok.complete_json", boom)
    monkeypatch.setattr("signbridge.grok.complete", boom)
    c = TestClient(main.app)

    tokens = c.post("/api/relay/to-signer", json={"text": "Your table is ready"}).json()["tokens"]
    assert [t["gloss"] for t in tokens] == ["YOU", "TABLE", "READY"]

    r = c.post("/api/relay/from-signer", json={"glosses": ["THANK-YOU", "BYE"]}).json()
    assert r["text"] == "Thank you. Bye." and r["source"] == "fallback"


def test_relay_rejects_empty_lines(grok_on):
    c = TestClient(main.app)
    assert c.post("/api/relay/to-signer", json={"text": "  "}).status_code == 400
    assert c.post("/api/relay/from-signer", json={"glosses": []}).status_code == 400
    # A body with neither glosses nor text is the same empty line, not a validation 422.
    assert c.post("/api/relay/from-signer", json={}).status_code == 400


def test_from_signer_accepts_glosses_without_text(monkeypatch):
    """The camera posts glosses and no text. That must not 422, and it must come back as a sentence."""
    monkeypatch.setattr(config, "XAI_API_KEY", "")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "")
    c = TestClient(main.app)
    for glosses, sentence in ((["HOW-MUCH"], "How much is that?"), (["TWO"], "Two.")):
        response = c.post("/api/relay/from-signer", json={"glosses": glosses})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["text"] == sentence
        assert body["glosses"] == glosses
        assert body["source"] == "fallback"


def test_long_poll_returns_as_soon_as_a_sentence_is_ready(grok_on):
    transport = httpx.ASGITransport(app=main.app)

    async def scenario():
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            t0 = time.monotonic()
            empty = await c.get("/api/relay/from-signer", params={"wait": 0.3})
            assert empty.json()["messages"] == [] and time.monotonic() - t0 >= 0.3

            async def speak_later():
                await asyncio.sleep(0.2)
                await c.post("/api/relay/from-signer", json={"text": "One moment, please."})

            t0 = time.monotonic()
            poll, _ = await asyncio.gather(c.get("/api/relay/from-signer", params={"wait": 10}), speak_later())
            assert [m["text"] for m in poll.json()["messages"]] == ["One moment, please."]
            assert time.monotonic() - t0 < 2

    asyncio.run(scenario())


def test_template_with_no_hands_is_rejected():
    c = TestClient(main.app)
    r = c.post("/api/sign/templates", json={"gloss": "X", "frames": [{"t": 0, "left": None, "right": None}]})
    assert r.status_code == 400
