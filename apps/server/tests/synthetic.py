"""Synthetic signing clips for tests: three motions with distinct hand shapes and paths.

Each clip is randomly shifted, scaled, time-stretched and noised, so the tests check that
the recogniser is invariant to framing, distance from camera and signing speed.
"""

from __future__ import annotations

import numpy as np

rng = np.random.default_rng(0)


def _hand(shape: str) -> np.ndarray:
    """21x3 hand landmarks around a wrist at the origin, palm length 1."""
    pts = np.zeros((21, 3))
    spread = {"open": 1.0, "fist": 0.35, "point": 0.35}[shape]
    for finger in range(5):
        base = 1 + finger * 4
        angle = -0.6 + finger * 0.3
        for k in range(4):
            reach = (0.6 + 0.3 * k) * (1.0 if (shape == "point" and finger == 1) else spread)
            pts[base + k] = [np.sin(angle) * reach, -np.cos(angle) * reach, 0.0]
    pts[9] = [0.0, -1.0, 0.0]  # middle MCP defines palm length
    return pts


def _path(sign: str, t: np.ndarray) -> np.ndarray:
    if sign == "HELLO":  # open hand waving side to side near the head
        return np.stack([0.15 * np.sin(4 * np.pi * t), np.full_like(t, -0.35), 0 * t], axis=1)
    if sign == "YES":  # fist nodding up and down in front of the chest
        return np.stack([0 * t, 0.05 + 0.1 * np.sin(6 * np.pi * t), 0 * t], axis=1)
    if sign == "YOU":  # index finger pushing forward and right
        return np.stack([0.25 * t, 0.1 - 0.05 * t, -0.2 * t], axis=1)
    raise KeyError(sign)


SHAPES = {"HELLO": "open", "YES": "fist", "YOU": "point"}


def make_clip(sign: str, *, noise: float = 0.01) -> list[dict]:
    frames_n = int(rng.integers(18, 45))  # signing speed varies
    t = np.linspace(0, 1, frames_n)
    shoulder_w = rng.uniform(0.18, 0.32)  # distance from camera
    centre = np.array([rng.uniform(0.35, 0.65), rng.uniform(0.45, 0.6), 0.0])  # framing
    palm = shoulder_w * 0.45
    hand = _hand(SHAPES[sign])
    frames = []
    for i, ti in enumerate(t):
        wrist = centre + _path(sign, np.array([ti]))[0] * shoulder_w / 0.3
        pts = wrist + hand * palm + rng.normal(0, noise, (21, 3))
        pose = np.zeros((33, 4))
        pose[11, :3] = centre + [shoulder_w / 2, 0, 0]
        pose[12, :3] = centre - [shoulder_w / 2, 0, 0]
        frames.append({"t": i * 33.3, "left": None, "right": pts.tolist(), "pose": pose.tolist()})
    return frames


def make_noise_clip() -> list[dict]:
    """Random hand jitter that is not any sign."""
    frames = []
    for i in range(30):
        pts = rng.uniform(0.2, 0.8, (21, 3))
        pose = np.zeros((33, 4))
        pose[11, :3] = [0.6, 0.5, 0]
        pose[12, :3] = [0.4, 0.5, 0]
        frames.append({"t": i * 33.3, "left": None, "right": pts.tolist(), "pose": pose.tolist()})
    return frames
