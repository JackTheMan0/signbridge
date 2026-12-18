"""Turn raw MediaPipe landmarks into position- and scale-invariant feature vectors.

The browser sends one `Frame` per video frame (see `apps/web/src/lib/landmarks.ts`):

    {
      "t": 1234.5,                       # ms timestamp
      "left":  [[x, y, z], ... 21] | null,  # MediaPipe hand landmarks (image-normalised)
      "right": [[x, y, z], ... 21] | null,
      "pose":  [[x, y, z, visibility], ... 33] | null,
      "brows": {"innerUp", "outerUpLeft", "outerUpRight", "downLeft", "downRight"} | null
    }

Brows are question cues (see recognizer/face.py). They are not part of this vector,
so a missing face does not change hand-sign distance or REJECT_DISTANCE.

Why these features: isolated-sign recognition with a small vocabulary works well on
hand shape (landmarks relative to the wrist, scaled by palm size) plus hand location
(wrist relative to the shoulders, scaled by shoulder width). That makes the recogniser
robust to where the signer sits in the frame and how far they are from the camera.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np

HAND_POINTS = 21
# Per hand: 21*3 shape coords + 3 location coords + 1 presence flag
HAND_DIM = HAND_POINTS * 3 + 3 + 1
FEATURE_DIM = HAND_DIM * 2

# MediaPipe pose indices
L_SHOULDER, R_SHOULDER = 11, 12
WRIST, MIDDLE_MCP = 0, 9


def _body_frame(pose: Sequence[Sequence[float]] | None) -> tuple[np.ndarray, float]:
    """Return (origin, scale) from the shoulders, or a neutral frame if pose is missing."""
    if pose is None or len(pose) <= R_SHOULDER:
        return np.array([0.5, 0.5, 0.0]), 0.3
    ls = np.asarray(pose[L_SHOULDER][:3], dtype=float)
    rs = np.asarray(pose[R_SHOULDER][:3], dtype=float)
    origin = (ls + rs) / 2
    scale = float(np.linalg.norm(ls[:2] - rs[:2])) or 0.3
    return origin, scale


def _hand_features(hand: Sequence[Sequence[float]] | None, origin: np.ndarray, scale: float) -> np.ndarray:
    if hand is None or len(hand) != HAND_POINTS:
        return np.zeros(HAND_DIM)
    pts = np.asarray(hand, dtype=float)[:, :3]
    wrist = pts[WRIST]
    palm = float(np.linalg.norm(pts[MIDDLE_MCP, :2] - wrist[:2])) or 1e-3
    shape = ((pts - wrist) / palm).ravel()
    location = (wrist - origin) / scale
    return np.concatenate([shape, location, [1.0]])


def frame_features(frame: dict[str, Any]) -> np.ndarray:
    origin, scale = _body_frame(frame.get("pose"))
    return np.concatenate(
        [
            _hand_features(frame.get("left"), origin, scale),
            _hand_features(frame.get("right"), origin, scale),
        ]
    )


def sequence_features(frames: Sequence[dict[str, Any]]) -> np.ndarray:
    """(T, FEATURE_DIM) matrix for a clip. Frames with no hands are dropped."""
    feats = [frame_features(f) for f in frames if f.get("left") is not None or f.get("right") is not None]
    if not feats:
        return np.zeros((0, FEATURE_DIM))
    return np.vstack(feats)


def resample(seq: np.ndarray, length: int = 32) -> np.ndarray:
    """Linearly resample a (T, D) sequence to a fixed length so signing speed matters less."""
    if len(seq) == 0:
        return np.zeros((length, seq.shape[1] if seq.ndim == 2 else FEATURE_DIM))
    if len(seq) == 1:
        return np.repeat(seq, length, axis=0)
    src = np.linspace(0, 1, len(seq))
    dst = np.linspace(0, 1, length)
    return np.stack([np.interp(dst, src, seq[:, d]) for d in range(seq.shape[1])], axis=1)
