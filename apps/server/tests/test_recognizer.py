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


def test_vocab_parser_reads_gloss_column_only():
    from signbridge.recognizer.eval import parse_vocab_glosses

    text = """
# Demo vocabulary

| Gloss | Template recorded (3–5x) | Output clip | Notes |
|---|---|---|---|
| HELLO | ☐ | ☐ | |
| THANK-YOU | ☐ | ☐ | |
| not a row
"""
    assert parse_vocab_glosses(text) == ["HELLO", "THANK-YOU"]


def test_suggest_reject_distance_sits_between_classes():
    from signbridge.recognizer.eval import suggest_reject_distance

    suggestion = suggest_reject_distance([0.2, 0.3, 0.4], [1.0, 1.2, 1.4])
    assert suggestion is not None
    assert 0.4 < suggestion < 1.0
    assert suggest_reject_distance([0.2], []) is None
    # Overlapping classes fall back to a high percentile of the true-sign distances.
    overlap = suggest_reject_distance([0.2, 0.9], [0.3, 1.0])
    assert overlap == round(float(np.percentile([0.2, 0.9], 90)), 3)


def test_leave_one_out_on_synthetic_directory(tmp_path):
    import copy
    import json

    from signbridge.recognizer.eval import evaluate, format_report
    from .synthetic import rng

    state = copy.deepcopy(rng.bit_generator.state)
    try:
        for sign in SHAPES:
            gloss_dir = tmp_path / sign
            gloss_dir.mkdir()
            for index in range(4):
                (gloss_dir / f"{index}.json").write_text(json.dumps(make_clip(sign, noise=0.01)))
        (tmp_path / "HELLO" / "broken.json").write_text("{")
        report = evaluate(tmp_path, reject_distance=1.5, vocab=["HELLO", "YES", "YOU", "COFFEE"], min_examples=3)
    finally:
        rng.bit_generator.state = state

    assert report.skipped_files
    assert len(report.evaluable) == 12
    assert report.nearest_correct == 12
    assert report.accepted_correct == 12
    assert report.suggested_reject_distance is not None
    assert ("COFFEE", 0) in report.vocab_short
    text = format_report(report)
    assert "nearest-gloss accuracy: 12/12" in text
    assert "COFFEE  0" in text


def test_single_example_is_skipped(tmp_path):
    import copy
    import json

    from signbridge.recognizer.eval import leave_one_out, load_clips
    from .synthetic import rng

    state = copy.deepcopy(rng.bit_generator.state)
    try:
        (tmp_path / "HELLO").mkdir()
        (tmp_path / "HELLO" / "0.json").write_text(json.dumps(make_clip("HELLO")))
        for sign in ("YES", "YOU"):
            gloss_dir = tmp_path / sign
            gloss_dir.mkdir()
            for index in range(3):
                (gloss_dir / f"{index}.json").write_text(json.dumps(make_clip(sign)))
        loaded = load_clips(tmp_path)
        trials = leave_one_out(loaded.clips, reject_distance=1.5)
    finally:
        rng.bit_generator.state = state

    skipped = [trial for trial in trials if trial.skipped]
    assert len(skipped) == 1 and skipped[0].gloss == "HELLO"
    evaluable = [trial for trial in trials if not trial.skipped]
    assert evaluable
    assert all(trial.rank_correct for trial in evaluable)


def test_threshold_splits_correct_accepts_from_rejections():
    from signbridge.recognizer.eval import LoadedClip, leave_one_out

    far = np.ones((32, 4)) * 5
    near = np.zeros((32, 4))
    trials = leave_one_out(
        [LoadedClip("YES", "a", near), LoadedClip("YES", "b", far)],
        reject_distance=0.1,
    )
    assert len(trials) == 2
    assert all(trial.rank_correct and trial.accepted is False for trial in trials)

    tied = leave_one_out(
        [
            LoadedClip("YES", "a", near),
            LoadedClip("YES", "b", near),
            LoadedClip("NO", "c", near),
            LoadedClip("NO", "d", near),
        ],
        reject_distance=1.5,
    )
    assert tied and all(trial.accepted and not trial.rank_correct for trial in tied)


def test_malformed_clip_is_skipped(tmp_path):
    import json

    from signbridge.recognizer.eval import load_clips

    gloss_dir = tmp_path / "HELLO"
    gloss_dir.mkdir()
    (gloss_dir / "bad.json").write_text(json.dumps(["nope"]))
    (gloss_dir / "object.json").write_text(json.dumps({"frames": []}))
    loaded = load_clips(tmp_path)
    assert loaded.clips == []
    assert len(loaded.skipped_files) == 2


def test_cli_reports_empty_signs_dir(tmp_path, capsys):
    from signbridge.recognizer.eval import main

    vocab = tmp_path / "VOCAB.md"
    vocab.write_text("| Gloss | Notes |\n|---|---|\n| HELLO | |\n")
    empty = tmp_path / "signs"
    empty.mkdir()
    assert main(["--vocab", str(vocab), str(empty)]) == 0
    out = capsys.readouterr().out
    assert "No recorded templates" in out
    assert "HELLO  0" in out
    assert main([str(tmp_path / "missing")]) == 1


def _brows(inner: float, outer: float, down: float) -> dict:
    return {
        "innerUp": inner,
        "outerUpLeft": outer,
        "outerUpRight": outer,
        "downLeft": down,
        "downRight": down,
    }


def test_question_brows_need_a_face_and_ignore_hand_features():
    import copy

    from signbridge.recognizer.face import question_brows
    from .synthetic import rng

    state = copy.deepcopy(rng.bit_generator.state)
    try:
        clip = make_clip("HELLO")
    finally:
        rng.bit_generator.state = state
    assert question_brows(clip).marked is None
    plain = sequence_features(clip)
    with_brows = sequence_features([{**frame, "brows": _brows(1, 1, 0)} for frame in clip])
    assert with_brows.shape == plain.shape == (len(clip), FEATURE_DIM)
    assert np.allclose(with_brows, plain)


def test_raised_or_furrowed_brows_mark_a_question():
    from signbridge.recognizer.face import question_brows

    raised = question_brows([{"brows": _brows(1, 1, 0)}])
    assert raised.marked is True
    assert raised.raised == 1
    assert raised.furrowed == 0

    furrowed = question_brows([{"brows": _brows(0, 0, 1)}])
    assert furrowed.marked is True
    assert furrowed.furrowed == 1

    neutral = question_brows([{"brows": _brows(0.1, 0.1, 0.1)}])
    assert neutral.marked is False


def test_question_brows_use_the_median_and_skip_bad_frames():
    from signbridge.recognizer.face import question_brows

    # One spike must not outweigh two neutral frames.
    spiked = question_brows(
        [
            {"brows": _brows(0.1, 0.1, 0)},
            {"brows": _brows(1, 1, 0)},
            {"brows": _brows(0.1, 0.1, 0)},
            {"brows": None},
            {"brows": {"innerUp": "nope"}},
        ]
    )
    assert spiked.marked is False
    assert spiked.raised is not None and abs(spiked.raised - 0.1) < 1e-9
