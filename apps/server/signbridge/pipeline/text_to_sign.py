"""Text -> sign tokens.

Grok rewrites the sentence in sign-language gloss order, restricted to the signs we can
actually show (the clip library). Anything else (names, places) is fingerspelled.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .. import config, grok
from .spoken import to_glosses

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


def available_glosses(clip_dir: Path, templates: Iterable[str] = (), lexicon: Path | None = None) -> list[str]:
    """Signs we can aim at: clip files, recorded templates, and an optional gloss list.

    A lexicon entry with no clip is still a real sign (fingerspelling is reserved for
    words that are not in the list). The player falls back when the mp4 is missing.
    """
    clips = {p.stem.upper() for p in clip_dir.glob("*.mp4")} if clip_dir.exists() else set()
    listed: set[str] = set()
    if lexicon is not None and lexicon.exists():
        listed = {ln.strip().upper() for ln in lexicon.read_text().splitlines() if ln.strip() and not ln.startswith("#")}
    return sorted(clips | listed | {t.upper() for t in templates})


FILLER = {"A", "AN", "THE", "IS", "ARE", "AM", "BE", "TO", "OF", "DER", "DIE", "DAS", "EIN", "EINE", "IST"}


def translate(text: str, vocab: list[str]) -> list[SignToken]:
    """Grok translation. Without a key, or if Grok fails: glosses for any sentence."""
    if config.llm_provider():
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
    glosses = to_glosses(text)
    if not glosses:
        return word_by_word(text, vocab)
    known = set(vocab)
    return [SignToken(g, g not in known) for g in glosses]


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
