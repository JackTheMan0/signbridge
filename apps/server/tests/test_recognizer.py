from signbridge.recognizer.dtw import TemplateRecognizer, dtw_distance
from signbridge.recognizer.features import FEATURE_DIM, sequence_features

from .synthetic import SHAPES, make_clip, make_noise_clip

import numpy as np


def test_features_shape_and_dropped_empty_frames():
    clip = make_clip("HELLO")
    clip.append({"t": 0, "left": None, "right": None, "pose": None})
    feats = sequence_features(clip)
    assert feats.shape == (len(clip) - 1, FEATURE_DIM)


def test_dtw_identity_is_zero_and_symmetric():
    a = np.random.default_rng(1).normal(size=(20, 5))
    b = np.random.default_rng(2).normal(size=(25, 5))
    assert dtw_distance(a, a) == 0
    assert abs(dtw_distance(a, b) - dtw_distance(b, a)) < 1e-9


def test_held_out_accuracy_with_three_templates_per_sign():
    rec = TemplateRecognizer()
    for sign in SHAPES:
        for _ in range(3):
            rec.add(sign, make_clip(sign))
    trials = [(sign, make_clip(sign, noise=0.015)) for sign in SHAPES for _ in range(10)]
    correct = sum(1 for sign, clip in trials if (m := rec.recognise(clip)) and m.gloss == sign)
    assert correct / len(trials) >= 0.9, f"accuracy {correct}/{len(trials)}"


def test_rejects_random_motion():
    rec = TemplateRecognizer()
    for sign in SHAPES:
        for _ in range(3):
            rec.add(sign, make_clip(sign))
    rejected = sum(1 for _ in range(10) if rec.recognise(make_noise_clip()) is None)
    assert rejected >= 8
