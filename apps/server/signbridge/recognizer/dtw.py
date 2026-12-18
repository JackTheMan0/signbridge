"""Few-shot isolated-sign recogniser: dynamic time warping over landmark features.

Record 3-5 examples of each sign in the vocabulary (web app → "Record sign"), and the
recogniser matches a new clip against every template. No training step, works with a
20-50 sign vocabulary after ~10 minutes of recording, and runs in milliseconds on CPU.

Grok vision is the fallback for clips the recogniser rejects (see pipeline/sign_to_text.py).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from .features import resample, sequence_features

RESAMPLE_LEN = 32


def dtw_distance(a: np.ndarray, b: np.ndarray, band: int | None = 8) -> float:
    """Length-normalised DTW distance between two (T, D) sequences (Sakoe-Chiba band)."""
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return float("inf")
    cost = np.linalg.norm(a[:, None, :] - b[None, :, :], axis=2)
    acc = np.full((n + 1, m + 1), np.inf)
    acc[0, 0] = 0.0
    w = max(band or max(n, m), abs(n - m))
    for i in range(1, n + 1):
        lo, hi = max(1, i - w), min(m, i + w)
        for j in range(lo, hi + 1):
            acc[i, j] = cost[i - 1, j - 1] + min(acc[i - 1, j], acc[i, j - 1], acc[i - 1, j - 1])
    return float(acc[n, m] / (n + m))


@dataclass
class Match:
    gloss: str
    distance: float
    confidence: float


@dataclass
class TemplateRecognizer:
    """Holds templates per gloss and classifies clips by nearest template."""

    reject_distance: float = 1.5
    templates: dict[str, list[np.ndarray]] = field(default_factory=dict)

    # --- templates -----------------------------------------------------
    def add(self, gloss: str, frames: Sequence[dict[str, Any]]) -> None:
        seq = sequence_features(frames)
        if len(seq) < 3:
            raise ValueError("clip has fewer than 3 frames with hands visible")
        self.templates.setdefault(gloss.upper(), []).append(resample(seq, RESAMPLE_LEN))

    def load_dir(self, root: Path) -> int:
        """Load `root/<GLOSS>/*.json`, each file a list of frames. Returns templates loaded."""
        count = 0
        if not root.exists():
            return 0
        for gloss_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            for clip in sorted(gloss_dir.glob("*.json")):
                try:
                    self.add(gloss_dir.name, json.loads(clip.read_text()))
                    count += 1
                except (ValueError, json.JSONDecodeError):
                    continue
        return count

    @property
    def vocabulary(self) -> list[str]:
        return sorted(self.templates)

    # --- inference -----------------------------------------------------
    def classify(self, frames: Sequence[dict[str, Any]], top_k: int = 3) -> list[Match]:
        seq = sequence_features(frames)
        if len(seq) < 3 or not self.templates:
            return []
        query = resample(seq, RESAMPLE_LEN)
        best: dict[str, float] = {
            gloss: min(dtw_distance(query, t) for t in temps) for gloss, temps in self.templates.items()
        }
        ranked = sorted(best.items(), key=lambda kv: kv[1])[:top_k]
        dists = np.array([d for _, d in ranked])
        weights = np.exp(-(dists - dists.min()) / 0.1)
        probs = weights / weights.sum()
        return [Match(g, d, float(p)) for (g, d), p in zip(ranked, probs)]

    def recognise(self, frames: Sequence[dict[str, Any]]) -> Match | None:
        """Best match, or None if nothing is close enough (caller should fall back to Grok)."""
        matches = self.classify(frames)
        if not matches or matches[0].distance > self.reject_distance:
            return None
        return matches[0]
