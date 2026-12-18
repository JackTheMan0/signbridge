from signbridge.grok import parse_json
from signbridge.pipeline.text_to_sign import validate


def test_unknown_glosses_become_fingerspelling():
    toks = validate({"tokens": [{"gloss": "me"}, {"gloss": "COFFEE"}, {"gloss": "Jack"}]}, ["ME", "COFFEE"])
    assert [(t.gloss, t.fingerspell) for t in toks] == [("ME", False), ("COFFEE", False), ("JACK", True)]


def test_validate_tolerates_bare_lists_and_junk():
    assert [t.gloss for t in validate(["hello", {"gloss": ""}], ["HELLO"])] == ["HELLO"]
    assert validate("not json", ["HELLO"]) == []


def test_parse_json_strips_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('{"a": 2}') == {"a": 2}


def test_word_by_word_fallback_without_grok(monkeypatch):
    from signbridge import config
    from signbridge.pipeline.text_to_sign import translate

    monkeypatch.setattr(config, "XAI_API_KEY", "")
    toks = translate("Your table is ready, Jack!", ["YOUR", "TABLE", "READY"])
    assert [(t.gloss, t.fingerspell) for t in toks] == [
        ("YOUR", False), ("TABLE", False), ("READY", False), ("JACK", True)
    ]
