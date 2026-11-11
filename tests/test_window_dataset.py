"""Temporal window dataset construction and leakage guards."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.features.matrix import FEATURE_COLUMNS


def _clip_rows(subject: str, split: str, n: int = 20, exercise: str = "01") -> list[dict]:
    rows = []
    for i in range(n):
        row = {
            "subject": subject,
            "exercise": exercise,
            "camera": 2,
            "frame_index": i,
            "split": split,
            "target_kind": "knee_angle",
            "target_deg": 90.0 + 0.5 * i,
            "chain_id": 0,
            "side_id": 0,
            "posture_id": 0,
            "camera_id": 2.0,
        }
        for col in FEATURE_COLUMNS:
            if col.endswith("_vis"):
                row[col] = 1.0
            elif col in {"chain_id", "side_id", "posture_id", "camera_id"}:
                continue
            else:
                row[col] = float(i) * 0.01
        row["chain_id"] = 0.0
        row["side_id"] = 0.0
        row["posture_id"] = 0.0
        row["camera_id"] = 2.0
        rows.append(row)
    return rows


def test_windows_predict_last_frame_and_shapes() -> None:
    frames = pd.DataFrame(_clip_rows("subject01", "train", n=20) + _clip_rows("subject00", "test", n=20))
    batches = build_windows_from_frame_table(frames, window_size=8)
    train = batches["train"]
    assert train.n_windows == 20 - 8 + 1
    assert train.features.shape == (train.n_windows, 8, len(FEATURE_COLUMNS))
    # Last-frame target for first window (end index 7) => 90 + 0.5*7
    assert train.targets[0] == pytest.approx(90.0 + 0.5 * 7)


def test_windows_do_not_cross_clips() -> None:
    rows = _clip_rows("subject01", "train", n=10, exercise="01")
    rows += _clip_rows("subject01", "train", n=10, exercise="04")
    frames = pd.DataFrame(rows)
    batches = build_windows_from_frame_table(frames, window_size=8)
    # Each clip of length 10 yields 3 windows; never 13 across exercises.
    assert batches["train"].n_windows == 2 * (10 - 8 + 1)
    assert set(batches["train"].meta["exercise"]) == {"01", "04"}


def test_mixed_split_inside_clip_raises() -> None:
    rows = _clip_rows("subject01", "train", n=12)
    rows[5]["split"] = "test"
    with pytest.raises(AssertionError, match="mixed splits"):
        build_windows_from_frame_table(pd.DataFrame(rows), window_size=8)


def test_nan_frames_skipped() -> None:
    rows = _clip_rows("subject01", "train", n=16)
    rows[10]["pose_j0_x"] = float("nan")
    batches = build_windows_from_frame_table(pd.DataFrame(rows), window_size=8)
    # Windows that include frame 10 are dropped.
    assert batches["train"].n_windows < (16 - 8 + 1)
    assert np.isfinite(batches["train"].features).all()
