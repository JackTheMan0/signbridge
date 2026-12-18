"""Download the ASL Citizen train split and fit a linear classifier.

The shards are CC BY-NC-SA 4.0 features from
https://huggingface.co/datasets/SharoonArshad/asl-citizen-processed-200
They are cached under data/asl-citizen-shards and are not copied into
data/signs, so the template recogniser never loads them.

Prints download_seconds and fit_seconds on their own lines.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.request
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from signbridge.recognizer.citizen_pool import pool_batch

ROOT = Path(__file__).resolve().parents[3]
SHARDS = ROOT / "data" / "asl-citizen-shards"
HF = "https://huggingface.co/datasets/SharoonArshad/asl-citizen-processed-200/resolve/main"
TRAIN_SHARDS = 24
WEIGHTS = Path(__file__).resolve().parents[1] / "signbridge" / "recognizer" / "asl_citizen_linear.npz"
LABELS = WEIGHTS.with_name("asl_citizen_labels.json")


def _curl(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    partial = dest.with_suffix(dest.suffix + ".partial")
    if dest.is_file() and dest.stat().st_size > 0:
        return
    subprocess.run(
        ["curl", "-fL", "--retry", "3", "--retry-delay", "2", "-o", str(partial), url],
        check=True,
    )
    partial.replace(dest)


def download_train(dest: Path) -> None:
    """Train feature and label shards only. Skips a file that is already complete."""
    for index in range(TRAIN_SHARDS):
        for kind in ("features", "labels"):
            name = f"train_{kind}_{index:05d}.npy"
            _curl(f"{HF}/shards/{name}", dest / name)


def _load_split(folder: Path, split: str) -> tuple[np.ndarray, np.ndarray]:
    features = sorted(folder.glob(f"{split}_features_*.npy"))
    if not features:
        raise FileNotFoundError(f"no {split} feature shards in {folder}")
    xs: list[np.ndarray] = []
    ys: list[np.ndarray] = []
    for path in features:
        labels = path.with_name(path.name.replace("_features_", "_labels_"))
        xs.append(pool_batch(np.load(path)))
        ys.append(np.load(labels))
    return np.concatenate(xs), np.concatenate(ys)


def fit_classifier(train_x: np.ndarray, train_y: np.ndarray) -> tuple[StandardScaler, LogisticRegression]:
    scaler = StandardScaler()
    scaled = scaler.fit_transform(train_x)
    model = LogisticRegression(max_iter=400)
    model.fit(scaled, train_y)
    return scaler, model


def save_weights(scaler: StandardScaler, model: LogisticRegression, labels: dict[str, str]) -> None:
    np.savez_compressed(
        WEIGHTS,
        coef=model.coef_.astype(np.float32),
        intercept=model.intercept_.astype(np.float32),
        mean=scaler.mean_.astype(np.float32),
        scale=scaler.scale_.astype(np.float32),
        classes=model.classes_.astype(np.int32),
    )
    LABELS.write_text(json.dumps(labels, indent=2) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Train an ASL Citizen linear classifier.")
    parser.add_argument("--shards", type=Path, default=SHARDS)
    parser.add_argument(
        "--val-dir",
        type=Path,
        default=None,
        help="Directory of val_features_*.npy. Downloaded next to the train shards when omitted.",
    )
    args = parser.parse_args()
    args.shards.mkdir(parents=True, exist_ok=True)

    started = time.perf_counter()
    download_train(args.shards)
    download_seconds = time.perf_counter() - started
    print(f"download_seconds={download_seconds:.1f}")

    val_dir = args.val_dir
    if val_dir is None:
        if not any(args.shards.glob("val_features_*.npy")):
            for index in range(3):
                for kind in ("features", "labels"):
                    name = f"val_{kind}_{index:05d}.npy"
                    _curl(f"{HF}/shards/{name}", args.shards / name)
        val_dir = args.shards

    train_x, train_y = _load_split(args.shards, "train")
    val_x, val_y = _load_split(val_dir, "val")
    started = time.perf_counter()
    scaler, model = fit_classifier(train_x, train_y)
    fit_seconds = time.perf_counter() - started
    print(f"fit_seconds={fit_seconds:.1f}")

    predicted = model.predict(scaler.transform(val_x))
    accuracy = float((predicted == val_y).mean())
    labels = json.loads(urllib.request.urlopen(f"{HF}/metadata/id_to_label.json", timeout=60).read().decode())
    save_weights(scaler, model, labels)
    print(f"train_clips={len(train_y)}")
    print(f"val_clips={len(val_y)}")
    print(f"val_accuracy={accuracy:.4f}")
    print(f"weights={WEIGHTS}")


if __name__ == "__main__":
    main()
