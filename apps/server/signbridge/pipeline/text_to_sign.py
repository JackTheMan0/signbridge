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
    "want": "WANT", "like": "WANT", "wants": "WANT",
    "coffee": "COFFEE", "coffees": "COFFEE",
    "tea": "TEA", "teas": "TEA",
    "water": "WATER",
    "one": "ONE", "two": "TWO", "three": "THREE",
    "name": "NAME",
    "what": "WHAT", "what's": "WHAT",
    "ready": "READY", "wait": "WAIT", "good": "GOOD",
    "bye": "BYE", "goodbye": "BYE",
}
_GLOSS_ORDER = [
    "HELLO", "YES", "NO", "ME", "YOU", "WHAT", "HOW-MUCH", "WANT",
    "ONE", "TWO", "THREE", "COFFEE", "TEA", "WATER", "NAME",
    "READY", "WAIT", "GOOD", "PLEASE", "THANK-YOU", "BYE",
]
_SKIP = {w.lower() for w in FILLER} | {
    "sure", "okay", "ok", "well", "just", "so", "would", "can", "get",
    "it's", "it", "that's", "that", "do", "does", "about", "for", "and",
}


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

    glosses: list[str] = []
    names: list[str] = []
    for word, original in folded:
        if word in _SKIP:
            continue
        if word in {"thank you", "how much"}:
            glosses.append("THANK-YOU" if word == "thank you" else "HOW-MUCH")
            continue
        mapped = _WORD.get(word)
        if mapped:
            glosses.append(mapped)
            continue
        if original[:1].isupper() and word not in _WORD:
            names.append(original.upper())
            continue
        return None
    if not glosses and not names:
        return None

    known = set(vocab)

    def tok(gloss: str) -> SignToken:
        return SignToken(gloss, gloss not in known)

    ordered = [g for g in _GLOSS_ORDER if g in set(glosses)]
    return [tok(g) for g in ordered] + [tok(n) for n in names]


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
