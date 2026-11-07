"""Pose feature extraction and matrix construction for baselines."""

from rehablens_ml.features.matrix import (
    FEATURE_XY_VIS_COLUMNS,
    META_COLUMNS,
    assert_subject_splits_disjoint,
    build_feature_matrix,
    geometric_baseline_metrics,
    slice_metrics_by,
)
from rehablens_ml.features.mediapipe_feats import (
    CHAIN_LANDMARK_INDICES,
    EXERCISE_META,
    PoseFeatureFrame,
    geometric_target_from_joints,
    landmark_feature_dict,
    normalize_chain_xy,
    resolve_chain_key,
)

__all__ = [
    "CHAIN_LANDMARK_INDICES",
    "EXERCISE_META",
    "FEATURE_XY_VIS_COLUMNS",
    "META_COLUMNS",
    "PoseFeatureFrame",
    "assert_subject_splits_disjoint",
    "build_feature_matrix",
    "geometric_baseline_metrics",
    "geometric_target_from_joints",
    "landmark_feature_dict",
    "normalize_chain_xy",
    "resolve_chain_key",
    "slice_metrics_by",
]
