"""Claude stands in for Grok's text and vision when only ANTHROPIC_API_KEY is set. No network."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from signbridge import claude_llm, config, grok
from signbridge.pipeline import text_to_sign


class FakeMessages:
    def __init__(self, text: str = "Hi! I'd like two coffees, please.", stop_reason: str = "end_turn"):
        self.calls: list[dict] = []
        self.text, self.stop_reason = text, stop_reason

    def create(self, **kwargs):
        self.calls.append(kwargs)
        blocks = [SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=self.text)]
        return SimpleNamespace(content=blocks, stop_reason=self.stop_reason)


@pytest.fixture
def fake(monkeypatch):
    messages = FakeMessages()
    monkeypatch.setattr(claude_llm, "client", lambda: SimpleNamespace(beta=SimpleNamespace(messages=messages)))
    monkeypatch.setattr(config, "XAI_API_KEY", "")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "test-key")
    return messages


def test_grok_complete_routes_to_claude_without_xai_key(fake):
    assert grok.complete("system", "HELLO ME WANT COFFEE TWO") == "Hi! I'd like two coffees, please."
    call = fake.calls[0]
    assert call["model"] == config.CLAUDE_MODEL
    assert call["system"] == "system"
    assert call["messages"] == [{"role": "user", "content": "HELLO ME WANT COFFEE TWO"}]
    assert call["output_config"] == {"effort": config.CLAUDE_EFFORT}
    assert call["fallbacks"] == "default"
    assert "thinking" not in call  # Opus 5.5 always thinks; effort is the only control


def test_complete_json_parses_claude_output(fake):
    fake.text = '```json\n{"tokens": [{"gloss": "HELLO", "fingerspell": false}]}\n```'
    assert grok.complete_json("system", "hello") == {"tokens": [{"gloss": "HELLO", "fingerspell": False}]}


def test_see_sends_data_url_and_https_images(fake):
    grok.see("system", "Which sign?", ["data:image/jpeg;base64,QUJD", "https://example.com/a.png"])
    content = fake.calls[0]["messages"][0]["content"]
    assert content[0] == {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": "QUJD"}}
    assert content[1] == {"type": "image", "source": {"type": "url", "url": "https://example.com/a.png"}}
    assert content[2] == {"type": "text", "text": "Which sign?"}


def test_image_block_rejects_other_urls():
    with pytest.raises(ValueError):
        claude_llm.image_block("http://insecure.example.com/a.png")


def test_refusal_raises_so_callers_fall_back(fake):
    fake.stop_reason = "refusal"
    with pytest.raises(RuntimeError):
        grok.complete("system", "anything")


def test_translate_falls_back_when_claude_fails(fake):
    fake.text = "not json at all"
    tokens = text_to_sign.translate("hello coffee", ["HELLO", "COFFEE"])
    assert [t.gloss for t in tokens] == ["HELLO", "COFFEE"]
    assert not any(t.fingerspell for t in tokens)


def test_grok_stays_first_when_both_keys_are_set(monkeypatch):
    monkeypatch.setattr(config, "XAI_API_KEY", "xai-test")
    monkeypatch.setattr(config, "ANTHROPIC_API_KEY", "test-key")
    called = []
    monkeypatch.setattr(claude_llm, "complete", lambda *a: called.append(a) or "claude")
    monkeypatch.setattr(grok, "client", lambda: SimpleNamespace(responses=SimpleNamespace(
        create=lambda **kw: SimpleNamespace(output_text="grok"))))
    assert grok.complete("system", "hi") == "grok"
    assert called == []
