"""Question brows from the blendshapes captured in the browser.

`landmarks.ts` stores five MediaPipe brow weights on each frame. Raised brows
and furrowed brows are both question cues in the sign languages still under
discussion, so this reports each one and does not choose a language. Hand
features and `REJECT_DISTANCE` are untouched.

A brow counts as marked when its median weight over the clip is at least
`QUESTION_BROW_SCORE` (half of the 0..1 blendshape range: a clearly posed brow,
not a live-tuned recogniser threshold). No face on the clip returns None.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

QUESTION_BROW_SCORE = 0.5

_RAISED = ("innerUp", "outerUpLeft", "outerUpRight")
_FURROWED = ("downLeft", "downRight")


@dataclass(frozen=True)
class BrowExpression:
    """Median brow weights for one clip. `marked` is None when no face was seen."""

    raised: float | None
    furrowed: float | None

    @property
    def marked(self) -> bool | None:
        if self.raised is None or self.furrowed is None:
            return None
        return self.raised >= QUESTION_BROW_SCORE or self.furrowed >= QUESTION_BROW_SCORE


def _weights(brows: Any) -> tuple[float, float] | None:
    if not isinstance(brows, dict):
        return None
    try:
        raised = sum(float(brows[name]) for name in _RAISED) / len(_RAISED)
        furrowed = sum(float(brows[name]) for name in _FURROWED) / len(_FURROWED)
    except (KeyError, TypeError, ValueError):
        return None
    if not np.isfinite(raised) or not np.isfinite(furrowed):
        return None
    return raised, furrowed


def question_brows(frames: Sequence[dict[str, Any]]) -> BrowExpression:
    """Median raised and furrowed brow weights for a segmented clip."""
    raised: list[float] = []
    furrowed: list[float] = []
    for frame in frames:
        weights = _weights(frame.get("brows")) if isinstance(frame, dict) else None
        if weights is None:
            continue
        raised.append(weights[0])
        furrowed.append(weights[1])
    if not raised:
        return BrowExpression(None, None)
    return BrowExpression(float(np.median(raised)), float(np.median(furrowed)))
