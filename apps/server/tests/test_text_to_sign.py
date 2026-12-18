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
    assert compose_without_grok(["ME", "NO", "WANT", "TEA"]) == "I don't want tea."
    assert compose_without_grok(["WHAT", "YOU", "WANT"]) == "What would you like?"
    assert compose_without_grok(["ME", "NAME", "ANNA"]) == "My name is Anna."
    assert compose_without_grok(["NO", "THANK-YOU"]) == "No, thank you."
    assert compose_without_grok(["SOMETHING", "ELSE"]) == "Something else."
    assert compose_without_grok(["ME", "HEAD", "HURT"]) == "My head hurts."
    assert compose_without_grok(["ME", "NEED", "DOCTOR"]) == "I need a doctor, please."
    assert compose_without_grok(["YOU", "SICK"]) == "You're sick."
    assert compose_without_grok(["WHERE", "PHARMACY"]) == "Where's the pharmacy?"


def test_any_sentence_is_spoken_english_without_grok():
    """A person should be able to say these. Not a word list, and not only the café."""
    from signbridge.pipeline.sign_to_text import compose_without_grok

    samples = {
        ("YOU", "SCORE", "GOAL"): "You scored a goal.",
        ("ME", "PLAY", "FOOTBALL"): "I'm playing football.",
        ("WHERE", "STADIUM"): "Where's the stadium?",
        ("WHEN", "MATCH"): "When's the match?",
        ("ME", "GO", "HOME"): "I'm going home.",
        ("YESTERDAY", "ME", "GO", "DOCTOR"): "I went to the doctor yesterday.",
        ("WE", "FINISH", "WIN", "MATCH"): "We won the match.",
        ("HOW", "YOU"): "How are you?",
        ("ME", "NO", "UNDERSTAND"): "I don't understand.",
        ("CAN", "YOU", "HELP", "ME"): "Can you help me?",
        ("COFFEE", "GOOD"): "The coffee is good.",
        ("ME", "WANT", "GO", "HOME"): "I want to go home.",
        ("THEY", "PLAY", "FOOTBALL", "NOW"): "They're playing football now.",
        ("WHY", "YOU", "LATE"): "Why are you late?",
        ("ME", "FROM", "VIENNA"): "I'm from Vienna.",
        ("WHAT", "YOU", "NAME"): "What's your name?",
        ("ME", "FEEL", "SICK"): "I feel sick.",
        ("MATCH", "START"): "The match is starting.",
        ("ME", "BUY", "TICKET"): "I bought a ticket.",
        ("WILL", "YOU", "COME"): "Will you come?",
        ("ME", "WILL", "COME"): "I'll come.",
        ("FOOTBALL", "GOAL"): "It's a football goal.",
        ("YOU", "TABLE", "READY", "JACK"): "Your table is ready, Jack.",
        ("ME", "LIKE", "COFFEE"): "I like coffee.",
        ("WHAT", "YOU", "PLAY"): "What are you playing?",
        ("WHERE", "YOU", "GO"): "Where are you going?",
        ("ME", "DOCTOR"): "I'm a doctor.",
        ("WHAT", "HAPPEN"): "What happened?",
        ("ME", "FINISH", "VISIT", "MUSEUM"): "I visited the museum.",
        ("ME", "VERY", "TIRED"): "I'm very tired.",
        ("WHAT", "SCORE"): "What's the score?",
        ("SORRY", "ME", "LATE"): "Sorry. I'm late.",
    }
    for glosses, sentence in samples.items():
        assert compose_without_grok(list(glosses)) == sentence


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
    assert [t.gloss for t in translate("We scored a goal.", vocab)] == ["WE", "FINISH", "SCORE", "GOAL"]
    assert [t.gloss for t in translate("Where is the stadium?", vocab)] == ["WHERE", "STADIUM"]
    assert [t.gloss for t in translate("Can you help me?", vocab)] == ["CAN", "YOU", "HELP", "ME"]


def test_word_by_word_fallback_without_grok(monkeypatch):
    from signbridge import config
    from signbridge.pipeline.text_to_sign import translate

    monkeypatch.setattr(config, "XAI_API_KEY", "")
    toks = translate("Your table is ready, Jack!", ["YOUR", "TABLE", "READY"])
    assert [(t.gloss, t.fingerspell) for t in toks] == [
        ("YOU", True), ("TABLE", False), ("READY", False), ("JACK", True)
    ]
