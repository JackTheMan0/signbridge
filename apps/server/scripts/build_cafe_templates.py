"""Build café landmark templates from the public clips in public/signs.

Each `<GLOSS>.mp4` is read with MediaPipe hands and pose, the same way the
browser tracker does, including the mirrored-webcam hand swap. The clip is
segmented with the live SignSegmenter rules. Two JSON templates are written
per gloss that has a visible hand: the segmented clip, and the same clip with
every other frame dropped, so the held-out eval has a second take.

ASL Citizen landmark pairs are not read and are not written.

    cd apps/server
    .venv/bin/python scripts/build_cafe_templates.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CLIPS = ROOT / "apps" / "web" / "public" / "signs"
OUT = ROOT / "data" / "signs" / "ASL"
MODELS = ROOT / "apps" / "server" / ".mediapipe"
FFMPEG = Path("/tmp/ffbin/ffmpeg")

GLOSSES = [
    "HELLO",
    "THANK-YOU",
    "PLEASE",
    "YES",
    "NO",
    "ME",
    "YOU",
    "WANT",
    "COFFEE",
    "TEA",
    "WATER",
    "TWO",
    "HOW-MUCH",
    "NAME",
    "WHAT",
    "READY",
    "WAIT",
    "GOOD",
    "BYE",
]

HAND_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
POSE_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"

REST_GRID = (250, 350, 450, 600, 800)
MOTION_GRID = (0.002, 0.004, 0.008, 0.012)
MIN_FRAMES = 8


def ffmpeg() -> str:
    if FFMPEG.is_file():
        return str(FFMPEG)
    return "ffmpeg"


def ensure_models() -> tuple[Path, Path]:
    MODELS.mkdir(parents=True, exist_ok=True)
    paths = []
    for url, name in ((HAND_URL, "hand_landmarker.task"), (POSE_URL, "pose_landmarker_lite.task")):
        dest = MODELS / name
        if not dest.is_file() or dest.stat().st_size < 100_000:
            print(f"downloading {name}")
            urllib.request.urlretrieve(url, dest)
        paths.append(dest)
    return paths[0], paths[1]


def video_size(path: Path) -> tuple[int, int]:
    probe = subprocess.run([ffmpeg(), "-i", str(path)], capture_output=True, text=True)
    text = probe.stderr
    for token in text.replace(",", " ").split():
        if "x" in token and token[0].isdigit():
            w, _, h = token.partition("x")
            if w.isdigit() and h.isdigit():
                return int(w), int(h)
    raise RuntimeError(f"could not read frame size of {path}")


def read_frames(path: Path) -> list[np.ndarray]:
    width, height = video_size(path)
    proc = subprocess.run(
        [ffmpeg(), "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
        capture_output=True,
        check=True,
    )
    frame_bytes = width * height * 3
    if frame_bytes == 0 or len(proc.stdout) < frame_bytes:
        raise RuntimeError(f"{path.name} produced no frames")
    count = len(proc.stdout) // frame_bytes
    frames = []
    for i in range(count):
        raw = proc.stdout[i * frame_bytes : (i + 1) * frame_bytes]
        frames.append(np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3).copy())
    return frames


def landmarks_for(frames: list[np.ndarray], hand_model: Path, pose_model: Path) -> list[dict]:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python.vision import (
        HandLandmarker,
        HandLandmarkerOptions,
        PoseLandmarker,
        PoseLandmarkerOptions,
        RunningMode,
    )

    hands = HandLandmarker.create_from_options(
        HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(hand_model)),
            running_mode=RunningMode.IMAGE,
            num_hands=2,
        )
    )
    pose = PoseLandmarker.create_from_options(
        PoseLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(pose_model)),
            running_mode=RunningMode.IMAGE,
        )
    )
    out = []
    for index, rgb in enumerate(frames):
        # Archive clips are not mirrored. Flip them so they match the webcam path.
        mirrored = np.ascontiguousarray(rgb[:, ::-1, :])
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=mirrored)
        hand = hands.detect(image)
        posed = pose.detect(image)
        frame: dict = {"t": round(index * 1000 / 30, 1), "left": None, "right": None, "pose": None}
        for landmarks, handed in zip(hand.hand_landmarks, hand.handedness, strict=False):
            name = handed[0].category_name if handed else ""
            # Same swap as landmarks.ts: MediaPipe "Left" on a mirrored camera is the signer's right.
            side = "right" if name == "Left" else "left"
            frame[side] = [[round(p.x, 5), round(p.y, 5), round(p.z, 5)] for p in landmarks]
        if posed.pose_landmarks:
            frame["pose"] = [
                [round(p.x, 5), round(p.y, 5), round(p.z, 5), round(p.visibility or 0, 5)]
                for p in posed.pose_landmarks[0]
            ]
        out.append(frame)
    hands.close()
    pose.close()
    return out


def wrist_delta(a: dict, b: dict) -> float:
    delta = 0.0
    for side in ("left", "right"):
        pa, pb = a.get(side), b.get(side)
        if pa and pb:
            delta = max(delta, ((pa[0][0] - pb[0][0]) ** 2 + (pa[0][1] - pb[0][1]) ** 2) ** 0.5)
    return delta


def segment(frames: list[dict], rest_ms: float, motion: float) -> list[list[dict]]:
    """Same rules as SignSegmenter, plus a flush when the clip ends mid-sign."""
    buf: list[dict] = []
    last_motion = 0.0
    prev = None
    clips: list[list[dict]] = []

    def close() -> None:
        nonlocal buf
        if len(buf) >= MIN_FRAMES:
            clips.append(buf)
        buf = []

    for frame in frames:
        has_hands = bool(frame.get("left") or frame.get("right"))
        moving = bool(prev and has_hands and wrist_delta(prev, frame) > motion)
        prev = frame
        if moving:
            last_motion = frame["t"]
        if has_hands and (moving or buf):
            buf.append(frame)
        resting = frame["t"] - last_motion > rest_ms
        if buf and (resting or not has_hands):
            close()
    close()
    return clips


def choose_thresholds(streams: dict[str, list[dict]]) -> tuple[float, float, dict[str, list[dict]]]:
    best = None
    for rest in REST_GRID:
        for motion in MOTION_GRID:
            chosen: dict[str, list[dict]] = {}
            extras = 0
            for gloss, frames in streams.items():
                clips = segment(frames, rest, motion)
                if len(clips) == 1:
                    chosen[gloss] = clips[0]
                else:
                    extras += abs(len(clips) - 1)
            score = (len(chosen), -extras, -abs(rest - 450), -abs(motion - 0.004))
            if best is None or score > best[0]:
                best = (score, rest, motion, chosen)
    assert best is not None
    return best[1], best[2], best[3]


def thin(frames: list[dict]) -> list[dict] | None:
    """A second take of the same clip, so leave-one-out has something to hold out.

    Drop every other frame. A short clip drops every third frame instead, so it
    still keeps enough frames for the segmenter minimum.
    """
    kept = frames[::2]
    if len(kept) < MIN_FRAMES:
        kept = [frame for index, frame in enumerate(frames) if index % 3 != 2]
    if len(kept) < MIN_FRAMES or len(kept) == len(frames):
        return None
    return [{**frame, "t": round(index * 1000 / 15, 1)} for index, frame in enumerate(kept)]


def main() -> None:
    hand_model, pose_model = ensure_models()
    streams: dict[str, list[dict]] = {}
    skipped: list[str] = []
    for gloss in GLOSSES:
        path = CLIPS / f"{gloss}.mp4"
        if not path.is_file():
            skipped.append(f"{gloss}: no {path.name}")
            continue
        print(f"{gloss}: reading {path.name}")
        try:
            rgb = read_frames(path)
            frames = landmarks_for(rgb, hand_model, pose_model)
        except Exception as err:  # noqa: BLE001 - one bad clip should not stop the rest
            skipped.append(f"{gloss}: {err}")
            continue
        with_hands = sum(1 for frame in frames if frame.get("left") or frame.get("right"))
        if with_hands < MIN_FRAMES:
            skipped.append(f"{gloss}: only {with_hands} frames with a hand")
            continue
        streams[gloss] = frames
        print(f"{gloss}: {len(frames)} frames, {with_hands} with a hand")

    if not streams:
        print("no templates written")
        for line in skipped:
            print("skipped", line)
        sys.exit(1)

    rest_ms, motion, chosen = choose_thresholds(streams)
    print(f"restMs={rest_ms}")
    print(f"motionThreshold={motion}")
    written = []
    for gloss, clip in sorted(chosen.items()):
        folder = OUT / gloss
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "0.json").write_text(json.dumps(clip, separators=(",", ":")))
        faster = thin(clip)
        if faster:
            (folder / "1.json").write_text(json.dumps(faster, separators=(",", ":")))
        written.append(gloss)
        print(f"{gloss}: wrote {len(clip)} frames")
    missed = [gloss for gloss in streams if gloss not in chosen]
    for gloss in missed:
        skipped.append(f"{gloss}: segmenter did not keep a single clip")
    for line in skipped:
        print("skipped", line)

    sys.path.insert(0, str(ROOT / "apps" / "server"))
    from signbridge.recognizer.eval import evaluate, format_report

    report = evaluate(OUT, reject_distance=1.5, min_examples=2)
    print(format_report(report))
    print(f"suggested_reject_distance={report.suggested_reject_distance}")
    print("wrote", ", ".join(written))


if __name__ == "__main__":
    main()
