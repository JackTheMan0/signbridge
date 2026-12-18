"""Sign -> text.

1. Template recogniser (DTW over MediaPipe landmarks): fast, cheap, accurate for the
   vocabulary we recorded.
2. ASL only, and only with ASL_MODEL=on: the MIT 250-sign model when a template misses
   (see recognizer/kaggle_asl.py and config.ASL_MODEL for why it is off by default).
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
from .spoken import compose_glosses


@dataclass
class Recognition:
    gloss: str | None
    confidence: float
    source: str  # "template" | "kaggle" | "grok" | "rest" | "none"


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


REST_GLOSSES = frozenset({"PAUSE"})


def recognise(
    rec: TemplateRecognizer, frames: Sequence[dict[str, Any]], keyframes: Sequence[str]
) -> Recognition:
    match = rec.recognise(frames)
    if match and match.gloss in REST_GLOSSES:
        # Recorded takes of resting hands. Matching one means "no sign": it must not reach the
        # sentence ("It's a pause."), and it keeps a rest from matching a real sign instead.
        return Recognition(None, match.confidence, "rest")
    if match:
        return Recognition(match.gloss, match.confidence, "template")
    if config.ASL_MODEL and config.SIGN_LANGUAGE.upper() == "ASL":
        from ..recognizer.kaggle_asl import recognise_asl

        guess = recognise_asl(frames)
        if guess:
            return Recognition(guess.gloss, guess.confidence, "kaggle")
    if not keyframes or not config.llm_provider():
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


def compose_without_grok(glosses: Sequence[str]) -> str:
    """Spoken English for any glosses, used when no xAI key is set."""
    return compose_glosses(list(glosses))
