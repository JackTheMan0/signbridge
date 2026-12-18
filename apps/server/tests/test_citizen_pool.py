import numpy as np

from signbridge.recognizer.citizen_pool import FEATURE_DIM, TIME_BINS, TIME_STEPS, pool_batch, pool_clip, subsample_time


def test_pool_clip_averages_four_time_bins():
    clip = np.arange(8 * FEATURE_DIM, dtype=np.float32).reshape(8, FEATURE_DIM)
    pooled = pool_clip(clip)
    assert pooled.shape == (TIME_BINS * FEATURE_DIM,)
    # 8 frames split into 4 bins of 2. First bin is the mean of frames 0 and 1.
    expected = clip[:2].mean(axis=0)
    assert np.allclose(pooled[:FEATURE_DIM], expected)


def test_subsample_keeps_first_and_last_frame():
    clips = np.arange(2 * 8 * FEATURE_DIM, dtype=np.float32).reshape(2, 8, FEATURE_DIM)
    sampled = subsample_time(clips, steps=TIME_STEPS if TIME_STEPS <= 8 else 4)
    assert sampled.shape[0] == 2
    assert sampled.shape[2] == FEATURE_DIM
    assert np.allclose(sampled[:, 0], clips[:, 0])
    assert np.allclose(sampled[:, -1], clips[:, -1])


def test_pool_batch_stacks_clips():
    clips = np.ones((3, 5, FEATURE_DIM), dtype=np.float32)
    pooled = pool_batch(clips)
    assert pooled.shape == (3, TIME_BINS * FEATURE_DIM)
    assert np.allclose(pooled, 1)
