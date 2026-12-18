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


def test_cafe_order_is_a_normal_sentence_without_grok():
    from signbridge.pipeline.sign_to_text import compose_without_grok

    assert compose_without_grok(["HELLO", "ME", "WANT", "COFFEE", "TWO"]) == "Hi! I'd like two coffees, please."
    assert compose_without_grok(["THANK-YOU", "BYE"]) == "Thank you. Bye."
    assert compose_without_grok(["HOW-MUCH", "TEA"]) == "How much is the tea?"
    assert compose_without_grok(["YOU", "COFFEE", "READY"]) == "Your coffee is ready."
    assert compose_without_grok(["ME", "NO", "WANT", "TEA"]) == "I don't want a tea."
    assert compose_without_grok(["WHAT", "YOU", "WANT"]) == "What would you like?"
    assert compose_without_grok(["ME", "NAME", "ANNA"]) == "My name is Anna."
    assert compose_without_grok(["NO", "THANK-YOU"]) == "No, thank you."
    assert compose_without_grok(["SOMETHING", "ELSE"]) == "I have something else."
    assert compose_without_grok(["ME", "HEAD", "HURT"]) == "My head hurts."
    assert compose_without_grok(["ME", "NEED", "DOCTOR"]) == "I need a doctor, please."
    assert compose_without_grok(["YOU", "SICK"]) == "You're sick."
    assert compose_without_grok(["WHERE", "PHARMACY"]) == "Where is the pharmacy?"


def test_cafe_reply_becomes_glosses_without_grok(monkeypatch):
    from signbridge import config
    from signbridge.pipeline.text_to_sign import translate

    monkeypatch.setattr(config, "XAI_API_KEY", "")
    vocab = ["WHAT", "NAME", "COFFEE", "TWO", "WANT", "ME"]
    assert [t.gloss for t in translate("Sure, what name?", vocab)] == ["WHAT", "NAME"]
    assert [t.gloss for t in translate("I'd like two coffees, please.", vocab)] == ["ME", "WANT", "TWO", "COFFEE", "PLEASE"]
    assert [t.gloss for t in translate("Your coffee is ready.", vocab + ["YOU", "READY"])] == ["YOU", "COFFEE", "READY"]
    assert [t.gloss for t in translate("I don't want tea.", vocab)] == ["ME", "NO", "WANT", "TEA"]
    assert [t.gloss for t in translate("My head hurts.", vocab)] == ["ME", "HEAD", "HURT"]
    assert [t.gloss for t in translate("I need a doctor, please.", vocab)] == ["ME", "NEED", "DOCTOR", "PLEASE"]


def test_word_by_word_fallback_without_grok(monkeypatch):
    from signbridge import config
    from signbridge.pipeline.text_to_sign import translate

    monkeypatch.setattr(config, "XAI_API_KEY", "")
    toks = translate("Your table is ready, Jack!", ["YOUR", "TABLE", "READY"])
    assert [(t.gloss, t.fingerspell) for t in toks] == [
        ("YOU", True), ("TABLE", False), ("READY", False), ("JACK", True)
    ]
