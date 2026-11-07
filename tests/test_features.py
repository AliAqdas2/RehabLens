"""Feature schema, geometric angles, and subject-leakage guards."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from rehablens_ml.dataset.splits import make_subject_splits
from rehablens_ml.features.matrix import (
    FEATURE_COLUMNS,
    assert_subject_splits_disjoint,
    build_feature_matrix,
    geometric_baseline_metrics,
    matrices_from_frame_table,
)
from rehablens_ml.features.mediapipe_feats import (
    geometric_target_from_joints,
    landmark_feature_dict,
    normalize_chain_xy,
    resolve_chain_key,
)


def test_resolve_chain_key() -> None:
    assert resolve_chain_key("lower", "left") == "lower_left"
    with pytest.raises(ValueError):
        resolve_chain_key("lower", "middle")


def test_normalize_and_feature_dict() -> None:
    joints = np.array([[10.0, 10.0], [20.0, 10.0], [20.0, 20.0]], dtype=np.float64)
    normed = normalize_chain_xy(joints)
    assert normed.shape == (3, 2)
    assert np.allclose(normed[0], [0.0, 0.0])
    feat = landmark_feature_dict(joints, np.array([1.0, 0.9, 0.8]), prefix="pose")
    assert set(FEATURE_COLUMNS[:9]).issubset(feat.keys())
    assert feat["pose_j0_vis"] == pytest.approx(1.0)


def test_geometric_knee_from_2d() -> None:
    joints = np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]], dtype=np.float64)
    angle = geometric_target_from_joints(joints, "knee_angle", dims=2)
    assert angle == pytest.approx(90.0)


def test_leakage_guard() -> None:
    assert_subject_splits_disjoint(["a"], ["b"], ["c"])
    with pytest.raises(AssertionError):
        assert_subject_splits_disjoint(["a"], ["a"], ["c"])


def test_build_feature_matrix_from_gt2d() -> None:
    frames = pd.DataFrame(
        [
            {
                "subject": "subject01",
                "exercise": "01",
                "camera": 0,
                "frame_index": 0,
                "chain": "lower",
                "side": "left",
                "posture": "seated",
                "target_kind": "knee_angle",
                "target_deg": 90.0,
                "p2d_j0_x": 0.0,
                "p2d_j0_y": 0.0,
                "p2d_j1_x": 1.0,
                "p2d_j1_y": 0.0,
                "p2d_j2_x": 1.0,
                "p2d_j2_y": 1.0,
            },
            {
                "subject": "subject00",
                "exercise": "01",
                "camera": 2,
                "frame_index": 0,
                "chain": "lower",
                "side": "left",
                "posture": "seated",
                "target_kind": "knee_angle",
                "target_deg": 100.0,
                "p2d_j0_x": 0.0,
                "p2d_j0_y": 0.0,
                "p2d_j1_x": 1.0,
                "p2d_j1_y": 0.0,
                "p2d_j2_x": 2.0,
                "p2d_j2_y": 0.0,
            },
        ]
    )
    splits = make_subject_splits(
        ["subject00", "subject01", "subject02", "subject03", "subject04", "subject05"],
        seed=42,
    )
    table = build_feature_matrix(frames, splits=splits, feature_source="gt2d")
    assert not table.empty
    assert set(table["split"]).issubset({"train", "calibration", "test"})
    assert "pose_j0_x" in table.columns
    geom = geometric_baseline_metrics(table)
    assert geom["n"] >= 1
    x, y, meta = matrices_from_frame_table(table)
    assert x.shape[1] == len(FEATURE_COLUMNS)
    assert len(y) == len(meta)
