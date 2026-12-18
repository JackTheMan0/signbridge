"""API tests that run without an xAI key (Grok calls are not exercised here)."""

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


def test_mazed_translates_and_grok_is_not_called(monkeypatch):
    monkeypatch.setattr(config, "XAI_API_KEY", "")

    def boom(*_a, **_k):
        raise AssertionError("Grok must not translate; Mazed does")

    monkeypatch.setattr("signbridge.grok.complete", boom)
    monkeypatch.setattr("signbridge.grok.complete_json", boom)
    c = TestClient(main.app)

    assert c.post("/api/relay/awaiting-translation", json={"text": "I would like a coffee"}).json()["ok"] is True
    assert c.get("/api/relay/awaiting-translation").json()["lines"] == ["I would like a coffee"]
    tokens = c.post("/api/relay/to-signer", json={"text": "ME COFFEE WANT"}).json()["tokens"]
    assert [t["gloss"] for t in tokens] == ["ME", "COFFEE", "WANT"]
    assert c.post("/api/relay/translation", json={"text": "I would like a coffee."}).json()["ok"] is True
    assert "Mazed: I would like a coffee." in c.get("/api/relay/transcript").json()["transcript"]
    assert c.get("/api/health").json()["translator"] == "mazed"


def test_template_with_no_hands_is_rejected():
    c = TestClient(main.app)
    r = c.post("/api/sign/templates", json={"gloss": "X", "frames": [{"t": 0, "left": None, "right": None}]})
    assert r.status_code == 400
