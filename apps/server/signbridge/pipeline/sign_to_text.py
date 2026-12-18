"""Sign -> text.

1. Template recogniser (DTW over MediaPipe landmarks): fast, cheap, accurate for the
   vocabulary we recorded.
2. Grok vision fallback on sampled keyframes when the recogniser rejects a clip.
3. Grok composes the gloss stream into a fluent spoken-language sentence. Sign languages
   have their own grammar (topic-comment order, no articles, tense by time markers), so a
   word-for-word gloss would sound broken; the LLM does the grammar.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from .. import config, grok
from ..recognizer import TemplateRecognizer


@dataclass
class Recognition:
    gloss: str | None
    confidence: float
    source: str  # "template" | "grok" | "none"


VISION_SYSTEM = (
    "You are an expert {lang} interpreter. You see keyframes, in order, of one person "
    "producing ONE isolated sign. Reply with the single English gloss in CAPS (e.g. HELLO), "
    "or UNKNOWN if you cannot tell. If the vocabulary list is non-empty, prefer a gloss from it."
)

COMPOSE_SYSTEM = (
    "You convert a stream of {lang} glosses into one natural {spoken} sentence spoken by the "
    "signer in the first person. Sign grammar differs from spoken grammar: reorder, add "
    "articles, infer tense and questions. Do not add facts that are not in the glosses. "
    "Reply with the sentence only."
)


def recognise(
    rec: TemplateRecognizer, frames: Sequence[dict[str, Any]], keyframes: Sequence[str]
) -> Recognition:
    match = rec.recognise(frames)
    if match:
        return Recognition(match.gloss, match.confidence, "template")
    if not keyframes or not config.XAI_API_KEY:
        return Recognition(None, 0.0, "none")
    answer = grok.see(
        VISION_SYSTEM.format(lang=config.SIGN_LANGUAGE),
        f"Vocabulary: {', '.join(rec.vocabulary) or '(none)'}",
        list(keyframes)[:6],
    )
    gloss = answer.strip().split()[0].strip(".,").upper() if answer.strip() else "UNKNOWN"
    if gloss == "UNKNOWN":
        return Recognition(None, 0.0, "none")
    return Recognition(gloss, 0.5, "grok")


def compose(glosses: Sequence[str], context: str = "") -> str:
    user = " ".join(glosses)
    if context:
        user = f"Conversation so far:\n{context}\n\nGlosses: {user}"
    return grok.complete(COMPOSE_SYSTEM.format(lang=config.SIGN_LANGUAGE, spoken=config.SPOKEN_LANGUAGE), user)


# Any mix of the café glosses becomes a spoken sentence when Grok is unavailable.
# Sign order does not matter. A gloss outside the list is a name or a word we keep.
_LEXICON = {
    "HELLO", "THANK-YOU", "PLEASE", "YES", "NO", "ME", "YOU", "WANT",
    "COFFEE", "TEA", "WATER", "ONE", "TWO", "THREE", "HOW-MUCH", "NAME",
    "WHAT", "READY", "WAIT", "GOOD", "BYE",
}
_DRINKS = ("COFFEE", "TEA", "WATER")
_DRINK_WORD = {"COFFEE": "coffee", "TEA": "tea", "WATER": "water"}
_NUMBERS = ("ONE", "TWO", "THREE")


def compose_without_grok(glosses: Sequence[str]) -> str:
    """Natural English for any combination of the café glosses, plus names."""
    items = [g.strip().upper().replace(" ", "-") for g in glosses if g.strip()]
    if not items:
        return ""
    present = set(items)
    names = [_spoken_word(g) for g in items if g not in _LEXICON]
    if not (present & _LEXICON):
        phrase = " ".join(word if i == 0 else word.lower() for i, word in enumerate(names))
        return phrase if phrase.endswith(".") else phrase + "."

    parts: list[str] = []
    if "HELLO" in present:
        parts.append("Hi!")
    if "YES" in present:
        parts.append("Yes.")
    clause = _main_clause(present, names)
    if clause:
        parts.append(clause)
    elif "NO" in present:
        parts.append("No.")
    elif "ME" in present and "YOU" not in present and "NAME" not in present:
        parts.append("It's me.")
    if "THANK-YOU" in present:
        if parts and parts[-1] == "No.":
            parts[-1] = "No, thank you."
        else:
            parts.append("Thank you.")
    if "BYE" in present:
        parts.append("Bye.")
    return " ".join(parts)


def _main_clause(present: set[str], names: list[str]) -> str:
    drinks = [d for d in _DRINKS if d in present]
    number = next((n for n in _NUMBERS if n in present), None)
    you = "YOU" in present and "ME" not in present
    called = _name_phrase(names)

    if "HOW-MUCH" in present:
        thing = _price(drinks, number)
        return f"How much is {thing}?"
    if "WHAT" in present and "NAME" in present:
        if called:
            owner = "your" if you else "my"
            return f"Is {owner} name {called}?"
        return "What's your name?" if you or "ME" not in present else "What's my name?"
    if "WHAT" in present and ("WANT" in present or drinks):
        return "What would you like?" if you or "ME" not in present else "What would I like?"
    if "WHAT" in present:
        return "What?"
    if "WANT" in present or (drinks and number is not None):
        listed = _noun_list(drinks, number) if drinks else (called or "something")
        if drinks and called:
            listed = f"{listed} for {called}"
        if "NO" in present:
            return f"You don't want {listed}." if you else f"I don't want {listed}."
        core = f"You'd like {listed}" if you else f"I'd like {listed}"
        return f"{core}, please."
    if "READY" in present:
        if drinks:
            whose = "Your" if you else "My" if "ME" in present else "The"
            extra = f" for {called}" if called else ""
            return f"{whose} {_DRINK_WORD[drinks[0]]} is ready{extra}."
        return "It's ready."
    if "WAIT" in present:
        return "Please wait."
    if "GOOD" in present:
        if drinks:
            return f"The {_DRINK_WORD[drinks[0]]} is good."
        return "That's good."
    if "NAME" in present:
        if you:
            return f"Your name is {called}." if called else "What's your name?"
        return f"My name is {called}." if called else "My name is…"
    if drinks or number is not None:
        listed = _noun_list(drinks, number) if drinks else number.lower()
        text = listed[0].upper() + listed[1:]
        return f"{text}, please." if "PLEASE" in present else f"{text}."
    if called:
        return f"I mean {called}." if not you else f"You mean {called}."
    return ""


def _noun_list(drinks: list[str], number: str | None) -> str:
    if not drinks:
        return "something"
    bits = [_noun(drink, number if i == 0 else None) for i, drink in enumerate(drinks)]
    if len(bits) == 1:
        return bits[0]
    return ", ".join(bits[:-1]) + " and " + bits[-1]


def _price(drinks: list[str], number: str | None) -> str:
    if not drinks:
        return "that"
    if number not in (None, "ONE"):
        return _noun(drinks[0], number)
    return f"the {_DRINK_WORD[drinks[0]]}"


def _noun(drink: str, number: str | None) -> str:
    word = _DRINK_WORD[drink]
    if drink == "WATER":
        if number in (None, "ONE"):
            return "some water"
        return f"{number.lower()} waters"
    if number in (None, "ONE"):
        return f"a {word}"
    return f"{number.lower()} {word}s"


def _spoken_word(gloss: str) -> str:
    return gloss.replace("-", " ").title()


def _name_phrase(words: list[str]) -> str:
    if not words:
        return ""
    if len(words) == 1:
        return words[0]
    return ", ".join(words[:-1]) + " and " + words[-1]
