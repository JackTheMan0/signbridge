"""ASL isolated-sign model (Kaggle ASL Signs, 1st place, MIT).

The weights live next to this package in `asl250/`. Input is the MediaPipe
Holistic layout, one row per frame:

    face 0:468, left hand 468:489, pose 489:522, right hand 522:543

Missing points are NaN, which is what that model was trained on. TensorFlow
2.16 is the last release that still ships TFLite and has an Intel macOS wheel.
Later TensorFlow builds dropped that wheel, and LiteRT has none for this Mac.

Recorded café templates still win when dynamic time warping matches. This
model runs only after that miss. A person still has to sign on camera for a
real accuracy check. Signs that are not in the 250 (COFFEE, for example) need
those recordings.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Sequence

import numpy as np

_DIR = Path(__file__).resolve().parent / "asl250"
MODEL_PATH = _DIR / "model.tflite"
LABEL_PATH = _DIR / "sign_to_prediction_index_map.json"

FACE, LEFT, POSE, RIGHT = 468, 21, 33, 21
ROWS = FACE + LEFT + POSE + RIGHT

# An all-missing clip scores about 0.007 after softmax. Stay above that.
MIN_CONFIDENCE = 0.05

# Café glosses the language layer already knows under a hyphenated name.
_ALIASES = {"thankyou": "THANK-YOU", "tv": "TV"}

_lock = threading.Lock()


@dataclass(frozen=True)
class AslGuess:
    gloss: str
    confidence: float


def available() -> bool:
    """True when the MIT weights are on disk and TensorFlow can load them."""
    return MODEL_PATH.is_file() and LABEL_PATH.is_file() and _tensorflow() is not None


def frames_to_input(frames: Sequence[dict[str, Any]]) -> np.ndarray:
    """(T, 543, 3) float32. Frames with no finite landmark are dropped."""
    rows: list[np.ndarray] = []
    for frame in frames:
        if not isinstance(frame, dict):
            continue
        block = np.full((ROWS, 3), np.nan, np.float32)
        block[0:FACE] = _xyz(frame.get("face"), FACE)
        block[FACE : FACE + LEFT] = _xyz(frame.get("left"), LEFT)
        block[FACE + LEFT : FACE + LEFT + POSE] = _xyz(frame.get("pose"), POSE)
        block[FACE + LEFT + POSE : ROWS] = _xyz(frame.get("right"), RIGHT)
        if np.isfinite(block).any():
            rows.append(block)
    if not rows:
        return np.zeros((0, ROWS, 3), np.float32)
    return np.stack(rows)


def recognise_asl(frames: Sequence[dict[str, Any]]) -> AslGuess | None:
    """Top gloss from the 250-sign model, or None when it is not confident."""
    data = frames_to_input(frames)
    if len(data) < 4 or not available():
        return None
    with _lock:
        runner = _runner()
        if runner is None:
            return None
        logits = np.asarray(runner(inputs=data)["outputs"], dtype=np.float32)
    if logits.shape != (len(_labels()),):
        return None
    probs = _softmax(logits)
    index = int(probs.argmax())
    confidence = float(probs[index])
    if confidence < MIN_CONFIDENCE:
        return None
    return AslGuess(_gloss_name(index), confidence)


def _xyz(points: Any, count: int) -> np.ndarray:
    out = np.full((count, 3), np.nan, np.float32)
    if points is None:
        return out
    try:
        arr = np.asarray(points, dtype=np.float32)
    except (TypeError, ValueError):
        return out
    if arr.ndim != 2 or arr.shape[1] < 3:
        return out
    take = min(count, arr.shape[0])
    out[:take] = arr[:take, :3]
    return out


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    weights = np.exp(shifted)
    return weights / weights.sum()


@lru_cache(maxsize=1)
def _labels() -> dict[int, str]:
    raw = json.loads(LABEL_PATH.read_text())
    return {int(index): _ALIASES.get(name.lower(), name.upper()) for name, index in raw.items()}


def _gloss_name(index: int) -> str:
    return _labels().get(index, f"SIGN-{index}")


def _tensorflow():
    try:
        import tensorflow as tf
    except ImportError:
        return None
    return tf


@lru_cache(maxsize=1)
def _runner():
    tf = _tensorflow()
    if tf is None or not MODEL_PATH.is_file():
        return None
    interpreter = tf.lite.Interpreter(model_path=str(MODEL_PATH))
    return interpreter.get_signature_runner("serving_default")
