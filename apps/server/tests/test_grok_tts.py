"""The xAI TTS request body, checked without calling xAI."""

import httpx

from signbridge import grok


def test_tts_sends_output_format_as_an_object(monkeypatch) -> None:
    sent = {}

    def fake_post(url, *, headers, json, timeout):
        sent.update(url=url, json=json)
        return httpx.Response(200, content=b"mp3", request=httpx.Request("POST", url))

    monkeypatch.setattr(grok.httpx, "post", fake_post)
    assert grok.tts("Hi!") == b"mp3"
    assert sent["url"].endswith("/tts")
    # A bare "mp3" string is rejected by xAI with 422.
    assert sent["json"]["output_format"] == {"codec": "mp3"}
