"""Subject-aware train / calibration / test split utilities."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_SEED = 42
DEFAULT_RATIOS = (0.60, 0.15, 0.25)  # train / cal / test
ALL_SUBJECTS: tuple[str, ...] = tuple(f"subject{index:02d}" for index in range(27))


@dataclass(frozen=True)
class SubjectSplits:
    """Disjoint subject ID lists. Never contains frame-level samples."""

    seed: int
    ratios: tuple[float, float, float]
    train: tuple[str, ...]
    calibration: tuple[str, ...]
    test: tuple[str, ...]
    version: str = "v1"

    def all_subjects(self) -> tuple[str, ...]:
        return tuple(sorted({*self.train, *self.calibration, *self.test}))

    def assert_disjoint(self) -> None:
        train_set = set(self.train)
        cal_set = set(self.calibration)
        test_set = set(self.test)
        if train_set & cal_set or train_set & test_set or cal_set & test_set:
            raise AssertionError("Subject splits are not disjoint")
        if len(train_set) != len(self.train):
            raise AssertionError("Duplicate subjects in train split")
        if len(cal_set) != len(self.calibration):
            raise AssertionError("Duplicate subjects in calibration split")
        if len(test_set) != len(self.test):
            raise AssertionError("Duplicate subjects in test split")

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["ratios"] = list(self.ratios)
        payload["train"] = list(self.train)
        payload["calibration"] = list(self.calibration)
        payload["test"] = list(self.test)
        return payload


def _normalize_subjects(subjects: Iterable[str]) -> list[str]:
    unique = sorted({str(subject) for subject in subjects})
    if not unique:
        raise ValueError("subjects must be a non-empty collection")
    return unique


def make_subject_splits(
    subjects: Sequence[str],
    *,
    ratios: tuple[float, float, float] = DEFAULT_RATIOS,
    seed: int = DEFAULT_SEED,
    version: str = "v1",
) -> SubjectSplits:
    """
    Split subjects into train / calibration / test with a fixed seed.

    Ratios must sum to 1.0 (±1e-6). Uses sklearn ``train_test_split`` twice so
    the freeze is reproducible across platforms for the same sklearn version.
    """
    train_ratio, cal_ratio, test_ratio = ratios
    total = train_ratio + cal_ratio + test_ratio
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"ratios must sum to 1.0; got {ratios}")
    if min(ratios) <= 0:
        raise ValueError("each ratio must be positive")

    from sklearn.model_selection import train_test_split

    ordered = _normalize_subjects(subjects)
    if len(ordered) < 3:
        raise ValueError("need at least 3 subjects to form train/cal/test")

    train_cal, test = train_test_split(
        ordered,
        test_size=test_ratio,
        random_state=seed,
        shuffle=True,
    )
    relative_cal = cal_ratio / (train_ratio + cal_ratio)
    train, calibration = train_test_split(
        train_cal,
        test_size=relative_cal,
        random_state=seed,
        shuffle=True,
    )
    splits = SubjectSplits(
        seed=seed,
        ratios=ratios,
        train=tuple(sorted(train)),
        calibration=tuple(sorted(calibration)),
        test=tuple(sorted(test)),
        version=version,
    )
    splits.assert_disjoint()
    if set(splits.all_subjects()) != set(ordered):
        raise AssertionError("Split subjects do not cover the input set")
    return splits


def save_subject_splits(splits: SubjectSplits, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(splits.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_subject_splits(path: Path) -> SubjectSplits:
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    splits = SubjectSplits(
        seed=int(raw["seed"]),
        ratios=tuple(float(x) for x in raw["ratios"]),  # type: ignore[arg-type]
        train=tuple(raw["train"]),
        calibration=tuple(raw["calibration"]),
        test=tuple(raw["test"]),
        version=str(raw.get("version", "v1")),
    )
    splits.assert_disjoint()
    return splits
