"""MediaPipe / GT2D landmark feature helpers for RehabLens baselines."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from rehablens_ml.dataset.targets import (
    INITIAL_EXERCISES,
    TargetKind,
    load_exercise_specs,
    parse_target_kind,
    target_from_joints,
)

# MediaPipe BlazePose landmark indices for exercised limb chains.
CHAIN_LANDMARK_INDICES: dict[str, tuple[int, int, int]] = {
    "lower_left": (23, 25, 27),  # hip, knee, ankle
    "lower_right": (24, 26, 28),
    "upper_left": (11, 13, 15),  # shoulder, elbow, wrist
    "upper_right": (12, 14, 16),
}

# Fallback metadata when package exercise_targets.json is unavailable (fixtures / unit tests).
EXERCISE_META: dict[str, dict[str, str]] = {
    "01": {"chain": "lower", "side": "left", "posture": "seated", "target": "knee_angle"},
    "04": {"chain": "lower", "side": "left", "posture": "supine", "target": "knee_angle"},
    "05": {"chain": "lower", "side": "right", "posture": "seated", "target": "knee_angle"},
    "09": {
        "chain": "upper",
        "side": "left",
        "posture": "seated",
        "target": "upper_arm_elevation_vs_vertical",
    },
    "13": {
        "chain": "upper",
        "side": "right",
        "posture": "seated",
        "target": "upper_arm_elevation_vs_vertical",
    },
}

CHAIN_TO_ID = {"lower": 0, "upper": 1}
SIDE_TO_ID = {"left": 0, "right": 1}
POSTURE_TO_ID = {"seated": 0, "standing": 1, "supine": 2}


@dataclass(frozen=True)
class PoseFeatureFrame:
    """Three-joint pose sample used for geometric angles and learned features."""

    joints_xy: np.ndarray  # (3, 2)
    visibility: np.ndarray  # (3,)
    source: str  # "mediapipe" | "gt2d" | "synthetic"


def resolve_chain_key(chain: str, side: str) -> str:
    key = f"{chain.strip().lower()}_{side.strip().lower()}"
    if key not in CHAIN_LANDMARK_INDICES:
        raise ValueError(f"Unknown chain key: {key}")
    return key


def exercise_meta(exercise: str, package_targets: Mapping[str, Any] | None = None) -> dict[str, str]:
    exercise = str(exercise).zfill(2)
    if package_targets is not None:
        specs = load_exercise_specs(dict(package_targets))
        if exercise in specs:
            spec = specs[exercise]
            return {
                "chain": spec.chain,
                "side": spec.side,
                "posture": spec.posture,
                "target": spec.target.value,
            }
    if exercise not in EXERCISE_META:
        raise KeyError(f"No metadata for exercise {exercise}")
    return dict(EXERCISE_META[exercise])


def normalize_chain_xy(joints_xy: np.ndarray) -> np.ndarray:
    """
    Center on proximal joint (j0) and scale by median proximal–distal length.

    Returns shape (3, 2). Non-finite inputs propagate as NaN.
    """
    joints = np.asarray(joints_xy, dtype=np.float64).reshape(3, 2)
    origin = joints[0].copy()
    centered = joints - origin
    lengths = np.linalg.norm(joints - joints[0], axis=1)
    positive = lengths[np.isfinite(lengths) & (lengths > 1e-6)]
    scale = float(np.median(positive)) if positive.size else 1.0
    if scale < 1e-6:
        scale = 1.0
    return centered / scale


def landmark_feature_dict(
    joints_xy: np.ndarray,
    visibility: np.ndarray | None = None,
    *,
    prefix: str = "pose",
    normalize: bool = True,
) -> dict[str, float]:
    """Flatten three joints into a stable feature dict (xy + visibility)."""
    xy = np.asarray(joints_xy, dtype=np.float64).reshape(3, 2)
    if normalize:
        xy = normalize_chain_xy(xy)
    if visibility is None:
        vis = np.ones(3, dtype=np.float64)
    else:
        vis = np.asarray(visibility, dtype=np.float64).reshape(3)
    out: dict[str, float] = {}
    for index in range(3):
        out[f"{prefix}_j{index}_x"] = float(xy[index, 0])
        out[f"{prefix}_j{index}_y"] = float(xy[index, 1])
        out[f"{prefix}_j{index}_vis"] = float(vis[index])
    return out


def geometric_target_from_joints(
    joints: np.ndarray,
    target_kind: str | TargetKind,
    *,
    dims: int | None = None,
) -> float:
    """Compute geometric angle/elevation from three joints (2D or 3D)."""
    kind = target_kind if isinstance(target_kind, TargetKind) else parse_target_kind(str(target_kind))
    arr = np.asarray(joints, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] != 3:
        raise ValueError(f"Expected joints shape (3, D); got {arr.shape}")
    if dims is None:
        dims = int(arr.shape[1])
    pts = [arr[i, :dims] for i in range(3)]
    if any(not np.isfinite(p).all() for p in pts):
        return float("nan")
    # For 2D elevation, pad z=0 so the same vertical-up convention applies in-plane.
    if dims == 2 and kind is not TargetKind.KNEE_ANGLE:
        pts = [np.array([p[0], p[1], 0.0], dtype=np.float64) for p in pts]
    elif dims == 2:
        pts = [np.asarray(p, dtype=np.float64) for p in pts]
    return float(target_from_joints(pts[0], pts[1], pts[2], kind))


def encode_context_flags(chain: str, side: str, posture: str, camera: int) -> dict[str, float]:
    """Numeric context features (ids + camera id)."""
    return {
        "chain_id": float(CHAIN_TO_ID.get(chain, -1)),
        "side_id": float(SIDE_TO_ID.get(side, -1)),
        "posture_id": float(POSTURE_TO_ID.get(posture, -1)),
        "camera_id": float(camera),
    }


def mediapipe_indices_for_exercise(exercise: str, package_targets: Mapping[str, Any] | None = None) -> tuple[int, int, int]:
    meta = exercise_meta(exercise, package_targets)
    return CHAIN_LANDMARK_INDICES[resolve_chain_key(meta["chain"], meta["side"])]


def extract_chain_from_mediapipe_landmarks(
    landmarks: Sequence[Any],
    indices: tuple[int, int, int],
    *,
    image_width: float,
    image_height: float,
) -> PoseFeatureFrame:
    """
    Pull chain joints from a MediaPipe landmark list.

    ``landmarks`` elements expose ``x``, ``y``, ``visibility`` in normalized image coords.
    """
    joints = np.zeros((3, 2), dtype=np.float64)
    vis = np.zeros(3, dtype=np.float64)
    for out_i, lm_i in enumerate(indices):
        lm = landmarks[lm_i]
        joints[out_i, 0] = float(lm.x) * float(image_width)
        joints[out_i, 1] = float(lm.y) * float(image_height)
        vis[out_i] = float(getattr(lm, "visibility", 1.0))
    return PoseFeatureFrame(joints_xy=joints, visibility=vis, source="mediapipe")


def initial_exercises() -> tuple[str, ...]:
    return INITIAL_EXERCISES


def iter_expected_feature_columns(prefix: str = "pose") -> list[str]:
    cols = []
    for index in range(3):
        cols.extend(
            [
                f"{prefix}_j{index}_x",
                f"{prefix}_j{index}_y",
                f"{prefix}_j{index}_vis",
            ]
        )
    cols.extend(["chain_id", "side_id", "posture_id", "camera_id"])
    return cols
