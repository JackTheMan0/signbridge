"""Turn ASL Citizen validation landmarks into SignBridge templates.

The raw shards stay in data/external (gitignored). Landmark clips go to
data/corpora/asl-citizen, also gitignored. The recogniser does not load them:
two examples per gloss do not separate these signs. The gloss names are written
to data/signs/ASL/lexicon.txt and used when English is turned into signs.

Source: validation split of SharoonArshad/asl-citizen-processed-200, itself
derived from Microsoft's ASL Citizen keypoints. License: CC BY-NC-SA 4.0.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EXTERNAL = ROOT / "data" / "external"
OUT = ROOT / "data" / "corpora" / "asl-citizen"
LEXICON = ROOT / "data" / "signs" / "ASL" / "lexicon.txt"

# Numbered ASL Citizen glosses that are the café-demo word.
RENAME = {"WANT1": "WANT", "WHAT1": "WHAT"}
MAX_PER_GLOSS = 2
FRAMES = 32

# Shoulder-normalised coords back into an image frame the recogniser understands.
ORIGIN = np.array([0.5, 0.5, 0.0], dtype=np.float32)
SCALE = np.float32(0.25)


def load_split() -> tuple[np.ndarray, np.ndarray, dict[int, str]]:
    feats, labels = [], []
    for i in range(3):
        feats.append(np.load(EXTERNAL / f"val_features_{i:05d}.npy"))
        labels.append(np.load(EXTERNAL / f"val_labels_{i:05d}.npy"))
    id_to_label = json.loads((EXTERNAL / "id_to_label.json").read_text())
    names = {int(k): RENAME.get(v, v) for k, v in id_to_label.items()}
    return np.concatenate(feats), np.concatenate(labels), names


def to_frames(row: np.ndarray) -> list[dict]:
    """(200, 450) float features -> frames. Layout is pose 33, left hand 21, right hand 21."""
    pos = row.astype(np.float32)[:, :225].reshape(200, 75, 3)
    idx = np.linspace(0, pos.shape[0] - 1, FRAMES).astype(int)
    pos = pos[idx]
    image = pos * SCALE + ORIGIN

    def hand(block: np.ndarray) -> list | None:
        if float(block.std()) < 1e-3:
            return None
        return np.round(block, 4).tolist()

    frames = []
    for i in range(FRAMES):
        pose = np.concatenate([image[i, :33], np.ones((33, 1), dtype=np.float32)], axis=1)
        frames.append(
            {
                "t": round(i * 33.3, 1),
                "left": hand(image[i, 33:54]),
                "right": hand(image[i, 54:75]),
                "pose": np.round(pose, 4).tolist(),
            }
        )
    return frames


def main() -> None:
    features, labels, names = load_split()
    OUT.mkdir(parents=True, exist_ok=True)
    written: dict[str, int] = {}
    for gloss in sorted(set(names.values())):
        rows = np.flatnonzero(np.array([names[int(i)] == gloss for i in labels]))
        for n, row in enumerate(rows[:MAX_PER_GLOSS]):
            folder = OUT / gloss
            folder.mkdir(exist_ok=True)
            (folder / f"asl-citizen-{n}.json").write_text(json.dumps(to_frames(features[row]), separators=(",", ":")))
            written[gloss] = written.get(gloss, 0) + 1
    (OUT / "SOURCE.json").write_text(
        json.dumps(
            {
                "dataset": "ASL Citizen",
                "split": "validation landmarks, up to 3 clips per gloss",
                "processed_from": "https://huggingface.co/datasets/SharoonArshad/asl-citizen-processed-200",
                "original": "https://www.microsoft.com/en-us/research/project/asl-citizen/",
                "license": "CC BY-NC-SA 4.0 (processed keypoints). Commercial use of ASL Citizen needs permission from Microsoft.",
                "layout": "MediaPipe pose (33) + left hand (21) + right hand (21), shoulder-normalised",
                "glosses": len(written),
                "clips": sum(written.values()),
            },
            indent=2,
        )
        + "\n"
    )
    LEXICON.parent.mkdir(parents=True, exist_ok=True)
    LEXICON.write_text("\n".join(sorted(written)) + "\n")
    print(f"wrote {sum(written.values())} clips for {len(written)} glosses to {OUT}")
    print(f"lexicon {LEXICON}")


if __name__ == "__main__":
    main()
