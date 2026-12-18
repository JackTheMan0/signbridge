"""Measure held-out accuracy of recorded sign templates.

Templates are `data/signs/<LANG>/<GLOSS>/*.json`, the same files
`TemplateRecognizer.load_dir` reads. Each clip is scored against every other
clip, so one take is always held out. Recording still happens in the web app.

This does not choose ASL or ÖGS and does not change `REJECT_DISTANCE`.

    uv run python -m signbridge.recognizer.eval data/signs/<LANG>
    uv run python -m signbridge.recognizer.eval
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .dtw import RESAMPLE_LEN, dtw_distance
from .features import resample, sequence_features

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SIGNS_ROOT = REPO_ROOT / "data" / "signs"
DEFAULT_VOCAB = REPO_ROOT / "docs" / "VOCAB.md"
_GLOSS = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")


@dataclass(frozen=True)
class LoadedClip:
    gloss: str
    source: str
    features: np.ndarray


@dataclass(frozen=True)
class LoadResult:
    clips: list[LoadedClip]
    skipped_files: list[str]


@dataclass(frozen=True)
class Trial:
    gloss: str
    source: str
    skipped: bool
    rank_correct: bool | None
    accepted: bool | None
    same_distance: float | None
    other_distance: float | None
    nearest_gloss: str | None


@dataclass(frozen=True)
class EvalReport:
    directory: str
    trials: list[Trial]
    skipped_files: list[str]
    reject_distance: float
    suggested_reject_distance: float | None
    vocab_short: list[tuple[str, int]]
    extra_glosses: list[str]
    min_examples: int

    @property
    def evaluable(self) -> list[Trial]:
        return [trial for trial in self.trials if not trial.skipped]

    @property
    def nearest_correct(self) -> int:
        return sum(1 for trial in self.evaluable if trial.rank_correct)

    @property
    def accepted_correct(self) -> int:
        return sum(1 for trial in self.evaluable if trial.accepted and trial.rank_correct)


def parse_vocab_glosses(text: str) -> list[str]:
    """Gloss column from the café table in `docs/VOCAB.md`."""
    glosses: list[str] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells:
            continue
        gloss = cells[0]
        if _GLOSS.fullmatch(gloss):
            glosses.append(gloss)
    return glosses


def _language_dirs(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    return sorted(path for path in root.iterdir() if path.is_dir() and _has_clips(path))


def _has_clips(root: Path) -> bool:
    return any(path.glob("*.json") for path in root.iterdir() if path.is_dir()) if root.is_dir() else False


def resolve_sign_dirs(paths: list[Path]) -> list[Path]:
    """Accept a language directory or the parent `data/signs` directory."""
    if not paths:
        return _language_dirs(DEFAULT_SIGNS_ROOT)
    resolved: list[Path] = []
    for path in paths:
        if _has_clips(path):
            resolved.append(path)
        else:
            resolved.extend(_language_dirs(path))
    return resolved


def load_clips(root: Path) -> LoadResult:
    clips: list[LoadedClip] = []
    skipped: list[str] = []
    if not root.is_dir():
        return LoadResult(clips, skipped)
    for gloss_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        for clip_path in sorted(gloss_dir.glob("*.json")):
            try:
                frames = json.loads(clip_path.read_text())
                if not isinstance(frames, list):
                    raise ValueError("clip is not a list of frames")
                seq = sequence_features(frames)
                if len(seq) < 3:
                    raise ValueError("fewer than 3 frames with hands visible")
                features = resample(seq, RESAMPLE_LEN)
                if not np.isfinite(features).all():
                    raise ValueError("non-finite features")
            except (ValueError, json.JSONDecodeError, OSError, TypeError, AttributeError):
                skipped.append(str(clip_path))
                continue
            clips.append(LoadedClip(gloss_dir.name.upper(), str(clip_path), features))
    return LoadResult(clips, skipped)


def suggest_reject_distance(same: list[float], other: list[float]) -> float | None:
    """A threshold between true-sign distances and other-sign distances.

    When the two ranges overlap, use a high percentile of the true-sign
    distances so most real signs would still be accepted. Returns None when
    there is no other gloss to compare against.
    """
    if not same or not other:
        return None
    same_arr = np.asarray(same, dtype=float)
    other_arr = np.asarray(other, dtype=float)
    hi_same = float(np.percentile(same_arr, 95))
    lo_other = float(np.percentile(other_arr, 5))
    if hi_same < lo_other:
        return round((hi_same + lo_other) / 2, 3)
    return round(float(np.percentile(same_arr, 90)), 3)


def leave_one_out(clips: list[LoadedClip], reject_distance: float) -> list[Trial]:
    trials: list[Trial] = []
    for index, held in enumerate(clips):
        same: list[float] = []
        other_best: dict[str, float] = {}
        for other_index, other in enumerate(clips):
            if other_index == index:
                continue
            distance = dtw_distance(held.features, other.features)
            if other.gloss == held.gloss:
                same.append(distance)
            else:
                previous = other_best.get(other.gloss)
                if previous is None or distance < previous:
                    other_best[other.gloss] = distance
        if not same:
            trials.append(
                Trial(held.gloss, held.source, True, None, None, None, None, None)
            )
            continue
        same_distance = min(same)
        if other_best:
            nearest_other = min(other_best, key=lambda gloss: other_best[gloss])
            other_distance = other_best[nearest_other]
        else:
            nearest_other = None
            other_distance = float("inf")
        rank_correct = same_distance < other_distance
        best = same_distance if rank_correct else other_distance
        nearest = held.gloss if rank_correct else nearest_other
        accepted = best <= reject_distance
        trials.append(
            Trial(
                held.gloss,
                held.source,
                False,
                rank_correct,
                accepted,
                same_distance,
                None if other_distance == float("inf") else other_distance,
                nearest,
            )
        )
    return trials


def _short_vocab(
    clips: list[LoadedClip], vocab: list[str], minimum: int
) -> tuple[list[tuple[str, int]], list[str]]:
    counts: dict[str, int] = {}
    for clip in clips:
        counts[clip.gloss] = counts.get(clip.gloss, 0) + 1
    short = [(gloss, counts.get(gloss.upper(), 0)) for gloss in vocab if counts.get(gloss.upper(), 0) < minimum]
    known = {gloss.upper() for gloss in vocab}
    extra = sorted(gloss for gloss in counts if gloss not in known)
    return short, extra


def evaluate(
    root: Path,
    *,
    reject_distance: float = 1.5,
    vocab: list[str] | None = None,
    min_examples: int = 3,
) -> EvalReport:
    loaded = load_clips(root)
    trials = leave_one_out(loaded.clips, reject_distance)
    same = [trial.same_distance for trial in trials if trial.same_distance is not None]
    other = [trial.other_distance for trial in trials if trial.other_distance is not None]
    short, extra = _short_vocab(loaded.clips, vocab or [], min_examples)
    return EvalReport(
        directory=str(root),
        trials=trials,
        skipped_files=loaded.skipped_files,
        reject_distance=reject_distance,
        suggested_reject_distance=suggest_reject_distance(same, other),
        vocab_short=short,
        extra_glosses=extra,
        min_examples=min_examples,
    )


def _ratio(numerator: int, denominator: int) -> str:
    if denominator == 0:
        return "n/a"
    return f"{numerator}/{denominator} ({numerator / denominator:.0%})"


def format_report(report: EvalReport) -> str:
    evaluable = report.evaluable
    rejected = sum(1 for trial in evaluable if not trial.accepted)
    false_accepts = sum(1 for trial in evaluable if trial.accepted and not trial.rank_correct)
    skipped = sum(1 for trial in report.trials if trial.skipped)
    lines = [
        f"Held-out recognition: {report.directory}",
        (
            f"clips: {len(report.trials)}  evaluable: {len(evaluable)}  "
            f"skipped (no second example): {skipped}  unreadable: {len(report.skipped_files)}"
        ),
        f"nearest-gloss accuracy: {_ratio(report.nearest_correct, len(evaluable))}",
        (
            f"accepted at REJECT_DISTANCE={report.reject_distance:g}: "
            f"{_ratio(report.accepted_correct, len(evaluable))}  "
            f"rejected true signs: {rejected}  false accepts: {false_accepts}"
        ),
    ]
    same = [trial.same_distance for trial in evaluable if trial.same_distance is not None]
    other = [trial.other_distance for trial in evaluable if trial.other_distance is not None]
    if same:
        lines.append(
            "same-gloss distance: median "
            f"{float(np.median(same)):.3f}  p95 {float(np.percentile(same, 95)):.3f}"
        )
    if other:
        lines.append(
            "other-gloss distance: median "
            f"{float(np.median(other)):.3f}  p5 {float(np.percentile(other, 5)):.3f}"
        )
    else:
        lines.append("other-gloss distance: unknown (need at least two glosses)")
    if report.suggested_reject_distance is None:
        lines.append("suggested REJECT_DISTANCE: n/a (not applied)")
    else:
        lines.append(
            f"suggested REJECT_DISTANCE: {report.suggested_reject_distance:.3f}  "
            f"(current {report.reject_distance:g}; not applied)"
        )
    glosses = sorted({trial.gloss for trial in evaluable})
    if glosses:
        lines.append("per gloss (accepted and correct / evaluable):")
        for gloss in glosses:
            group = [trial for trial in evaluable if trial.gloss == gloss]
            hits = sum(1 for trial in group if trial.accepted and trial.rank_correct)
            distances = [trial.same_distance for trial in group if trial.same_distance is not None]
            median = f"{float(np.median(distances)):.3f}" if distances else "n/a"
            lines.append(f"  {gloss}  {hits}/{len(group)}  median same-gloss {median}")
    if report.vocab_short:
        lines.append(f"vocabulary below {report.min_examples} examples:")
        for gloss, count in report.vocab_short:
            lines.append(f"  {gloss}  {count}")
    if report.extra_glosses:
        lines.append("recorded glosses not in the vocabulary: " + ", ".join(report.extra_glosses))
    if report.skipped_files:
        lines.append("unreadable:")
        lines.extend(f"  {path}" for path in report.skipped_files)
    return "\n".join(lines)


def _read_vocab(path: Path | None) -> list[str]:
    if path is None or not path.is_file():
        return []
    return parse_vocab_glosses(path.read_text())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure held-out accuracy of recorded sign templates.")
    parser.add_argument(
        "signs",
        nargs="*",
        type=Path,
        help="Language directory, e.g. data/signs/<LANG>. Default: every language under data/signs.",
    )
    parser.add_argument("--reject-distance", type=float, default=1.5)
    parser.add_argument("--vocab", type=Path, default=DEFAULT_VOCAB)
    parser.add_argument("--min-examples", type=int, default=3)
    args = parser.parse_args(argv)

    for path in args.signs:
        if not path.exists():
            print(f"No such directory: {path}")
            return 1

    directories = resolve_sign_dirs(list(args.signs))
    vocab = _read_vocab(args.vocab)
    if not directories:
        where = ", ".join(str(path) for path in args.signs) or str(DEFAULT_SIGNS_ROOT)
        print(f"No recorded templates under {where}.")
        print("Record 3 to 5 examples of each gloss in the web app. This command does not pick a sign language.")
        if vocab:
            print(f"vocabulary below {args.min_examples} examples:")
            for gloss in vocab:
                print(f"  {gloss}  0")
        return 0

    for directory in directories:
        report = evaluate(
            directory,
            reject_distance=args.reject_distance,
            vocab=vocab,
            min_examples=args.min_examples,
        )
        print(format_report(report))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
