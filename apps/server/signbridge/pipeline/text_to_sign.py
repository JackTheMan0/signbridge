"""Text -> sign tokens.

Grok rewrites the sentence in sign-language gloss order, restricted to the signs we can
actually show (the clip library). Anything else (names, places) is fingerspelled.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .. import config, grok

SYSTEM = (
    "You translate spoken {spoken} into {lang} gloss order (topic-comment, time first, "
    "no articles or copulas). You may ONLY use glosses from this vocabulary: {vocab}. "
    "For names or words with no sign in the vocabulary, emit them for fingerspelling. "
    'Return JSON: {{"tokens": [{{"gloss": "ME", "fingerspell": false}}, ...]}}. '
    "Keep the meaning; drop filler words."
)


@dataclass
class SignToken:
    gloss: str
    fingerspell: bool


def available_glosses(clip_dir: Path, templates: Iterable[str] = ()) -> list[str]:
    """Signs we can render: every <GLOSS>.mp4 in the clip folder (plus recorded templates)."""
    clips = {p.stem.upper() for p in clip_dir.glob("*.mp4")} if clip_dir.exists() else set()
    return sorted(clips | {t.upper() for t in templates})


FILLER = {"A", "AN", "THE", "IS", "ARE", "AM", "BE", "TO", "OF", "DER", "DIE", "DAS", "EIN", "EINE", "IST"}


def translate(text: str, vocab: list[str]) -> list[SignToken]:
    """Grok translation. Without a key, or if Grok fails: café phrases, then word-by-word."""
    if config.XAI_API_KEY:
        try:
            raw = grok.complete_json(
                SYSTEM.format(spoken=config.SPOKEN_LANGUAGE, lang=config.SIGN_LANGUAGE, vocab=", ".join(vocab) or "(empty)"),
                text,
            )
            parsed = validate(raw, vocab)
            if parsed:
                return parsed
        except Exception:  # noqa: BLE001 - a live demo must never go blank
            pass
    return cafe_glosses(text, vocab) or word_by_word(text, vocab)


# Spoken English -> glosses for any sentence we can cover with the café vocabulary.
# A lowercase word we do not know ("table") keeps the word-by-word path. A capitalised
# unknown ("Anna") is fingerspelled, which is what a name should do.
_WORD = {
    "hi": "HELLO", "hello": "HELLO",
    "thanks": "THANK-YOU", "thank": "THANK-YOU",
    "please": "PLEASE",
    "yes": "YES", "yeah": "YES", "no": "NO", "not": "NO", "don't": "NO", "dont": "NO",
    "i": "ME", "i'm": "ME", "i'd": "ME", "me": "ME", "my": "ME",
    "you": "YOU", "your": "YOU", "you'd": "YOU",
    "want": "WANT", "like": "WANT", "wants": "WANT", "need": "NEED",
    "one": "ONE", "two": "TWO", "three": "THREE", "four": "FOUR", "five": "FIVE",
    "six": "SIX", "seven": "SEVEN", "eight": "EIGHT", "nine": "NINE", "ten": "TEN",
    "name": "NAME",
    "what": "WHAT", "what's": "WHAT",
    "where": "WHERE", "where's": "WHERE", "when": "WHEN", "how's": "HOW", "how": "HOW",
    "ready": "READY", "wait": "WAIT", "good": "GOOD",
    "hurt": "HURT", "hurts": "HURT", "pain": "PAIN", "sick": "SICK",
    "bye": "BYE", "goodbye": "BYE",
}
_SKIP = {w.lower() for w in FILLER} | {
    "sure", "okay", "ok", "well", "just", "so", "would", "can", "get",
    "it's", "it", "that's", "that", "do", "does", "about", "for", "and",
    "have", "has", "had", "feel", "feels", "am", "was", "were", "with", "in", "on", "some",
}


def _content_gloss(word: str) -> str:
    """A word that is not grammar: strip a plural so 'coffees' and 'doctors' stay one sign."""
    if len(word) > 4 and word.endswith("ies"):
        return (word[:-3] + "y").upper()
    if len(word) > 4 and (word.endswith(("ches", "shes", "sses", "xes"))):
        return word[:-2].upper()
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1].upper()
    return word.upper()


def cafe_glosses(text: str, vocab: list[str]) -> list[SignToken] | None:
    """English -> glosses. None when a lowercase word falls outside the vocabulary."""
    raw_words = re.findall(r"[A-Za-z']+", text)
    if not raw_words:
        return None
    lowered = [w.lower() for w in raw_words]
    # "thank you" and "how much" are one sign each.
    folded: list[tuple[str, str]] = []
    i = 0
    while i < len(lowered):
        pair = " ".join(lowered[i:i + 2])
        if pair in {"thank you", "how much"}:
            folded.append((pair, raw_words[i]))
            i += 2
            continue
        folded.append((lowered[i], raw_words[i]))
        i += 1

    found: list[str] = []
    for word, original in folded:
        if word in _SKIP:
            continue
        if word in {"thank you", "how much"}:
            found.append("THANK-YOU" if word == "thank you" else "HOW-MUCH")
            continue
        if word in _WORD:
            found.append(_WORD[word])
            continue
        # Any other word is a gloss. A capitalised word keeps its spelling (Anna, not ANN).
        found.append(original.upper() if original[:1].isupper() else _content_gloss(word))
    if not found:
        return None

    known = set(vocab)

    def tok(gloss: str) -> SignToken:
        return SignToken(gloss, gloss not in known)

    return [tok(g) for g in found]


def word_by_word(text: str, vocab: list[str]) -> list[SignToken]:
    """No-LLM fallback: known words become signs, filler is dropped, the rest is fingerspelled."""
    known = set(vocab)
    words = [w.strip(".,!?;:'\"").upper() for w in text.split()]
    return [SignToken(w, w not in known) for w in words if w and w not in FILLER]


def validate(raw: object, vocab: list[str]) -> list[SignToken]:
    """Never trust the LLM blindly: anything not in the vocabulary becomes fingerspelling."""
    known = set(vocab)
    items = raw.get("tokens", []) if isinstance(raw, dict) else raw if isinstance(raw, list) else []
    out: list[SignToken] = []
    for it in items:
        gloss = str(it.get("gloss", "") if isinstance(it, dict) else it).strip().upper()
        if not gloss:
            continue
        out.append(SignToken(gloss, gloss not in known))
    return out
