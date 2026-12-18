import numpy as np

from signbridge.recognizer.citizen_pool import FEATURE_DIM, TIME_BINS, pool_batch, pool_clip


def test_pool_clip_averages_four_time_bins():
    clip = np.arange(8 * FEATURE_DIM, dtype=np.float32).reshape(8, FEATURE_DIM)
    pooled = pool_clip(clip)
    assert pooled.shape == (TIME_BINS * FEATURE_DIM,)
    # 8 frames split into 4 bins of 2. First bin is the mean of frames 0 and 1.
    expected = clip[:2].mean(axis=0)
    assert np.allclose(pooled[:FEATURE_DIM], expected)


def test_pool_batch_stacks_clips():
    clips = np.ones((3, 5, FEATURE_DIM), dtype=np.float32)
    pooled = pool_batch(clips)
    assert pooled.shape == (3, TIME_BINS * FEATURE_DIM)
    assert np.allclose(pooled, 1)
