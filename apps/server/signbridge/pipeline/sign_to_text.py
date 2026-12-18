"""Sign -> text.

1. Template recogniser (DTW over MediaPipe landmarks): fast, cheap, accurate for the
   vocabulary we recorded.
2. ASL only: the MIT 250-sign model when a template misses (see recognizer/kaggle_asl.py).
3. Grok vision fallback on sampled keyframes when nothing else recognises the clip.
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
    source: str  # "template" | "kaggle" | "grok" | "none"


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
    if config.SIGN_LANGUAGE.upper() == "ASL":
        from ..recognizer.kaggle_asl import recognise_asl

        guess = recognise_asl(frames)
        if guess:
            return Recognition(guess.gloss, guess.confidence, "kaggle")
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


# Grammar signs work in any situation. Every other gloss is a word: COFFEE in a café,
# HEAD or DOCTOR in a clinic. Hyphens become spaces (STOMACH-ACHE → stomach ache).
_GRAMMAR = {
    "HELLO", "THANK-YOU", "PLEASE", "YES", "NO", "BYE", "ME", "YOU",
    "WANT", "NEED", "WHAT", "WHERE", "WHEN", "HOW", "HOW-MUCH", "NAME",
    "READY", "WAIT", "GOOD", "HURT", "PAIN", "SICK",
}
_NUMBER = {
    "ONE": "one", "TWO": "two", "THREE": "three", "FOUR": "four", "FIVE": "five",
    "SIX": "six", "SEVEN": "seven", "EIGHT": "eight", "NINE": "nine", "TEN": "ten",
}


def compose_without_grok(glosses: Sequence[str]) -> str:
    """Natural English for any glosses. Grammar signs build the sentence; the rest are words."""
    items = [g.strip().upper().replace(" ", "-") for g in glosses if g.strip()]
    if not items:
        return ""
    present = set(items)
    words = [g.replace("-", " ").lower() for g in items if g not in _GRAMMAR and g not in _NUMBER]
    number = next((g for g in items if g in _NUMBER), None)
    you = "YOU" in present and "ME" not in present

    parts: list[str] = []
    if "HELLO" in present:
        parts.append("Hi!")
    if "YES" in present:
        parts.append("Yes.")
    clause = _main_clause(present, words, number, you)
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
    if not parts and words:
        parts.append(_sentence(_have(words, number, you)))
    return " ".join(parts)


def _main_clause(present: set[str], words: list[str], number: str | None, you: bool) -> str:
    phrase = " ".join(words)
    if "HOW-MUCH" in present:
        thing = _priced(words, number)
        return f"How much is {thing}?"
    if "WHERE" in present:
        return f"Where is {('the ' + phrase) if phrase else 'it'}?"
    if "WHEN" in present:
        return f"When is {('the ' + phrase) if phrase else 'it'}?"
    if "HOW" in present:
        if you and not phrase:
            return "How are you?"
        return f"How is {phrase}?" if phrase else "How?"
    if "WHAT" in present and "NAME" in present:
        who = "your" if you else "my"
        return f"What's {who} name?" if not phrase else f"Is {who} name {phrase.title()}?"
    if "WHAT" in present and ("WANT" in present or "NEED" in present):
        return "What would you like?" if you or "ME" not in present else "What would I like?"
    if "WHAT" in present:
        if phrase:
            who = "you" if you or "ME" not in present else "I"
            return f"What do {who} {phrase}?"
        return "What?"
    if "HURT" in present:
        if "NO" in present:
            return f"Your {phrase} doesn't hurt." if you and phrase else f"My {phrase} doesn't hurt." if phrase else "It doesn't hurt."
        if phrase:
            return f"Your {phrase} hurts." if you else f"My {phrase} hurts."
        return "It hurts."
    if "PAIN" in present:
        owner = "You have" if you else "I have"
        if "NO" in present:
            owner = "You don't have" if you else "I don't have"
        return f"{owner} {phrase + ' ' if phrase else ''}pain."
    if "SICK" in present:
        if you:
            return "You're not sick." if "NO" in present else "You're sick."
        return "I'm not sick." if "NO" in present else "I'm sick."
    if "WANT" in present or "NEED" in present or (words and number is not None):
        listed = _noun_phrase(words, number) or "something"
        if "NO" in present:
            verb = "need" if "NEED" in present and "WANT" not in present else "want"
            return f"You don't {verb} {listed}." if you else f"I don't {verb} {listed}."
        if "NEED" in present and "WANT" not in present:
            core = f"You need {listed}" if you else f"I need {listed}"
        elif "WANT" in present:
            core = f"You'd like {listed}" if you else f"I'd like {listed}"
        else:
            return _have(words, number, you)
        return f"{core}, please."
    if "READY" in present:
        if phrase:
            whose = "Your" if you else "My" if "ME" in present else "The"
            return f"{whose} {phrase} is ready."
        return "It's ready."
    if "WAIT" in present:
        return "Please wait."
    if "GOOD" in present:
        return f"The {phrase} is good." if phrase else "That's good."
    if "NAME" in present:
        shown = " ".join(w.title() for w in words)
        if you:
            return f"Your name is {shown}." if shown else "What's your name?"
        return f"My name is {shown}." if shown else "My name is…"
    if words or number is not None:
        return _have(words, number, you)
    return ""


def _have(words: list[str], number: str | None, you: bool) -> str:
    listed = _noun_phrase(words, number) or "something"
    return f"You have {listed}." if you else f"I have {listed}."


def _priced(words: list[str], number: str | None) -> str:
    if not words:
        return "that"
    if number not in (None, "ONE"):
        return _noun_phrase(words, number)
    return "the " + " ".join(words)


def _noun_phrase(words: list[str], number: str | None) -> str:
    if not words:
        return ""
    if number in (None, "ONE"):
        if len(words) == 1:
            return f"{_article(words[0])} {words[0]}"
        return " ".join(words)
    last = _plural(words[-1])
    head = " ".join(words[:-1])
    amount = _NUMBER[number]
    return f"{amount} {head} {last}".replace("  ", " ").strip()


def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def _plural(word: str) -> str:
    if word.endswith("y") and len(word) > 1 and word[-2].lower() not in "aeiou":
        return word[:-1] + "ies"
    if word.endswith(("s", "x", "ch", "sh")):
        return word + "es"
    return word + "s"
