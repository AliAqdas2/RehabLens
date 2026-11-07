"""Subject-aware split tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from rehablens_ml.dataset.splits import (
    ALL_SUBJECTS,
    load_subject_splits,
    make_subject_splits,
    save_subject_splits,
)


def test_make_subject_splits_disjoint_and_seeded() -> None:
    a = make_subject_splits(ALL_SUBJECTS, seed=42)
    b = make_subject_splits(ALL_SUBJECTS, seed=42)
    c = make_subject_splits(ALL_SUBJECTS, seed=7)
    a.assert_disjoint()
    assert a.train == b.train
    assert a.calibration == b.calibration
    assert a.test == b.test
    assert set(a.all_subjects()) == set(ALL_SUBJECTS)
    assert a.train != c.train or a.test != c.test


def test_split_ratios_invalid() -> None:
    with pytest.raises(ValueError):
        make_subject_splits(ALL_SUBJECTS, ratios=(0.5, 0.5, 0.5))


def test_save_load_roundtrip(tmp_path: Path) -> None:
    splits = make_subject_splits(ALL_SUBJECTS, seed=42, version="v1")
    path = tmp_path / "subjects_v1.json"
    save_subject_splits(splits, path)
    loaded = load_subject_splits(path)
    assert loaded == splits


def test_frozen_config_matches_generator() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    frozen_path = repo_root / "configs" / "splits" / "subjects_v1.json"
    if not frozen_path.is_file():
        pytest.skip("frozen split file not present yet")
    frozen = load_subject_splits(frozen_path)
    regenerated = make_subject_splits(ALL_SUBJECTS, seed=frozen.seed, ratios=frozen.ratios, version=frozen.version)
    assert frozen == regenerated
