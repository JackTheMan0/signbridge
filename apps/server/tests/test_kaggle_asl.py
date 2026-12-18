"""ASL 250-sign model: landmark layout, and a real TFLite load on this machine."""

from signbridge.pipeline import sign_to_text
from signbridge.recognizer.dtw import TemplateRecognizer
from signbridge.recognizer.kaggle_asl import (
    FACE,
    LEFT,
    POSE,
    RIGHT,
    frames_to_input,
    recognise_asl,
)

import numpy as np


def _hand(x: float) -> list[list[float]]:
    return [[x, 0.5, 0.0] for _ in range(21)]


def _pose() -> list[list[float]]:
    return [[0.4, 0.6, 0.0, 1.0] for _ in range(33)]


def test_landmark_layout_matches_the_kaggle_order():
    face = [[0.1, 0.2, 0.3] for _ in range(500)]  # model keeps the first 468
    frames = [
        {"face": face, "left": _hand(0.2), "pose": _pose(), "right": _hand(0.8)},
        {"face": None, "left": None, "pose": None, "right": None},
    ]
    data = frames_to_input(frames)
    assert data.shape == (1, FACE + LEFT + POSE + RIGHT, 3)
    assert data[0, 0, 0] == np.float32(0.1)
    assert data[0, FACE - 1, 0] == np.float32(0.1)
    assert data[0, FACE, 0] == np.float32(0.2)
    assert data[0, FACE + LEFT + 11, 1] == np.float32(0.6)  # a pose point
    assert data[0, FACE + LEFT + POSE, 0] == np.float32(0.8)
    assert recognise_asl(frames) is None  # one finite frame is too short to score


def test_recorded_template_wins_over_the_asl_model(monkeypatch):
    frames = [{"t": i * 33, "face": None, "left": None, "right": _hand(0.2 + i * 0.01), "pose": _pose()} for i in range(12)]
    rec = TemplateRecognizer()
    for _ in range(3):
        rec.add("COFFEE", frames)

    def boom(_frames):
        raise AssertionError("the 250-sign model must not override a recorded template")

    monkeypatch.setattr("signbridge.recognizer.kaggle_asl.recognise_asl", boom)
    result = sign_to_text.recognise(rec, frames, [])
    assert result.gloss == "COFFEE" and result.source == "template"


def test_asl_model_is_off_by_default(monkeypatch):
    from fastapi.testclient import TestClient

    from signbridge import config
    from signbridge.main import app

    monkeypatch.setattr(config, "ASL_MODEL", False)

    def boom(_frames):
        raise AssertionError("the 250-sign model must not run unless ASL_MODEL=on")

    monkeypatch.setattr("signbridge.recognizer.kaggle_asl.recognise_asl", boom)
    frames = [{"t": i * 33, "face": None, "left": None, "right": _hand(0.2 + i * 0.01), "pose": _pose()} for i in range(12)]
    result = sign_to_text.recognise(TemplateRecognizer(), frames, [])
    assert result.gloss is None and result.source == "none"
    assert TestClient(app).get("/api/health").json()["asl_model"] is False


def test_asl_model_loads_and_the_api_reports_it(monkeypatch):
    from fastapi.testclient import TestClient

    from signbridge import config

    monkeypatch.setattr(config, "ASL_MODEL", True)

    from signbridge.main import app, recogniser
    from signbridge.recognizer.kaggle_asl import available

    recogniser.templates.clear()
    assert available()
    health = TestClient(app).get("/api/health").json()
    assert health["ok"] is True
    assert health["sign_language"] == "ASL"
    assert health["asl_model"] is True

    empty = [{"face": None, "left": None, "right": [[float("nan")] * 3] * 21, "pose": None} for _ in range(8)]
    assert recognise_asl(empty) is None

    moving = [{"face": None, "left": _hand(0.2 + i * 0.03), "right": _hand(0.8), "pose": _pose()} for i in range(16)]
    response = TestClient(app).post("/api/sign/recognise", json={"frames": moving, "keyframes": []})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] in {"kaggle", "none"}
    if body["source"] == "kaggle":
        assert body["gloss"]
        assert 0.05 <= body["confidence"] <= 1


def test_a_resting_take_is_no_sign():
    frames = [{"t": i * 33, "face": None, "left": None, "right": _hand(0.2 + i * 0.01), "pose": _pose()} for i in range(12)]
    rec = TemplateRecognizer()
    for _ in range(3):
        rec.add("PAUSE", frames)
    result = sign_to_text.recognise(rec, frames, [])
    assert result.gloss is None and result.source == "rest"
