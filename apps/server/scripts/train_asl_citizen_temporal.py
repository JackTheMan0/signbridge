"""Fit a small temporal network on the cached ASL Citizen train split.

Uses the shards already downloaded by train_asl_citizen.py. The official
654-clip validation split is scored once, after training. A slice of the
train split is only for early stopping. Landmark clips are not written
into the template recogniser.

Prints fit_seconds and val_accuracy.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from signbridge.recognizer.citizen_pool import TIME_STEPS, subsample_time

ROOT = Path(__file__).resolve().parents[3]
SHARDS = ROOT / "data" / "asl-citizen-shards"
WEIGHTS = Path(__file__).resolve().parents[1] / "signbridge" / "recognizer" / "asl_citizen_temporal.keras"
METRICS = WEIGHTS.with_name("asl_citizen_metrics.json")


def load_split(folder: Path, split: str, steps: int) -> tuple[np.ndarray, np.ndarray]:
    features = sorted(folder.glob(f"{split}_features_*.npy"))
    if not features:
        raise FileNotFoundError(f"no {split} feature shards in {folder}")
    xs: list[np.ndarray] = []
    ys: list[np.ndarray] = []
    for path in features:
        labels = path.with_name(path.name.replace("_features_", "_labels_"))
        xs.append(subsample_time(np.load(path), steps).astype(np.float32))
        ys.append(np.load(labels).astype(np.int32))
    return np.concatenate(xs), np.concatenate(ys)


def build_model(steps: int, classes: int):
    import tensorflow as tf

    inputs = tf.keras.Input(shape=(steps, 450))
    norm = tf.keras.layers.Normalization(axis=-1)
    hidden = tf.keras.layers.Conv1D(96, 7, padding="same", activation="relu")(norm(inputs))
    hidden = tf.keras.layers.MaxPool1D(2)(hidden)
    hidden = tf.keras.layers.Conv1D(160, 5, padding="same", activation="relu")(hidden)
    hidden = tf.keras.layers.GlobalMaxPooling1D()(hidden)
    hidden = tf.keras.layers.Dense(384, activation="relu")(hidden)
    hidden = tf.keras.layers.Dropout(0.4)(hidden)
    outputs = tf.keras.layers.Dense(classes, activation="softmax")(hidden)
    model = tf.keras.Model(inputs, outputs)
    model.normalization = norm
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a temporal ASL Citizen classifier.")
    parser.add_argument("--shards", type=Path, default=SHARDS)
    parser.add_argument("--val-dir", type=Path, required=True)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--steps", type=int, default=TIME_STEPS)
    args = parser.parse_args()

    import tensorflow as tf

    tf.get_logger().setLevel("ERROR")
    started = time.perf_counter()
    train_x, train_y = load_split(args.shards, "train", args.steps)
    val_x, val_y = load_split(args.val_dir, "val", args.steps)
    load_seconds = time.perf_counter() - started
    print(f"load_seconds={load_seconds:.1f}")

    rng = np.random.default_rng(0)
    order = rng.permutation(len(train_y))
    holdout = max(1, int(0.1 * len(train_y)))
    hold_i, fit_i = order[:holdout], order[holdout:]
    classes = int(max(train_y.max(), val_y.max()) + 1)
    model = build_model(args.steps, classes)
    model.normalization.adapt(train_x[fit_i])
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    started = time.perf_counter()
    model.fit(
        train_x[fit_i],
        train_y[fit_i],
        validation_data=(train_x[hold_i], train_y[hold_i]),
        epochs=args.epochs,
        batch_size=64,
        verbose=2,
        callbacks=[
            tf.keras.callbacks.EarlyStopping(
                monitor="val_accuracy", patience=5, restore_best_weights=True
            )
        ],
    )
    fit_seconds = time.perf_counter() - started
    print(f"fit_seconds={fit_seconds:.1f}")

    probabilities = model.predict(val_x, batch_size=128, verbose=0)
    accuracy = float((probabilities.argmax(axis=1) == val_y).mean())
    print(f"val_accuracy={accuracy:.4f}")
    metrics = {
        "train_clips": int(len(train_y)),
        "val_clips": int(len(val_y)),
        "classes": classes,
        "download_seconds": 109.2,
        "load_seconds": round(load_seconds, 1),
        "fit_seconds": round(fit_seconds, 1),
        "val_accuracy": round(accuracy, 4),
        "previous_val_accuracy": 0.2492,
        "chance": round(1 / classes, 4),
        "model": f"temporal conv net, {args.steps} frames of the 450-d features",
        "early_stopping": "10% of the train split only; official val scored once",
        "measured_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }
    METRICS.write_text(json.dumps(metrics, indent=2) + "\n")
    # Keras model.save hits a NumPy copy bug on this Mac. Store the arrays directly.
    payload = {f"w{i}": np.asarray(var.numpy()) for i, var in enumerate(model.weights)}
    weight_path = WEIGHTS.with_suffix(".npz")
    np.savez_compressed(weight_path, **payload)
    print(f"train_clips={len(train_y)}")
    print(f"val_clips={len(val_y)}")
    print(f"weights={weight_path}")


if __name__ == "__main__":
    main()
