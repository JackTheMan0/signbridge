"""Pool an ASL Citizen feature clip into a fixed vector.

Each clip is (T, 450): 225 position values, then 225 velocity values, already
resampled to 200 frames by the dataset. Four time bins keep a little order
without loading the two-example landmark clips into the template recogniser.
"""

from __future__ import annotations

import numpy as np

FEATURE_DIM = 450
TIME_BINS = 4
TIME_STEPS = 32


def pool_clip(clip: np.ndarray, bins: int = TIME_BINS) -> np.ndarray:
    """Mean of each time bin. Shape (bins * 450,)."""
    arr = np.asarray(clip, dtype=np.float32)
    if arr.ndim != 2 or arr.shape[1] != FEATURE_DIM:
        raise ValueError(f"expected (T, {FEATURE_DIM}), got {arr.shape}")
    if bins < 1:
        raise ValueError("bins must be positive")
    parts = np.array_split(arr, bins, axis=0)
    return np.concatenate([part.mean(axis=0) for part in parts]).astype(np.float32)


def subsample_time(clips: np.ndarray, steps: int = TIME_STEPS) -> np.ndarray:
    """(N, T, 450) -> (N, steps, 450), evenly sampled over the clip."""
    arr = np.asarray(clips)
    if arr.ndim != 3 or arr.shape[2] != FEATURE_DIM:
        raise ValueError(f"expected (N, T, {FEATURE_DIM}), got {arr.shape}")
    if steps < 2 or steps > arr.shape[1]:
        raise ValueError(f"steps must be between 2 and {arr.shape[1]}")
    index = np.linspace(0, arr.shape[1] - 1, steps).astype(np.int32)
    return np.ascontiguousarray(arr[:, index])


def pool_batch(clips: np.ndarray, bins: int = TIME_BINS) -> np.ndarray:
    """(N, T, 450) -> (N, bins * 450)."""
    arr = np.asarray(clips, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != FEATURE_DIM:
        raise ValueError(f"expected (N, T, {FEATURE_DIM}), got {arr.shape}")
    return np.stack([pool_clip(clip, bins) for clip in arr])
