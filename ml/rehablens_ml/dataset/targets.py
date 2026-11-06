"""Kinematic target computation from OptiTrack joint chains."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

import numpy as np

# OptiTrack: Y is gravity-aligned; world up decreases Y (see VERTICAL_AXIS / package note).
VERTICAL_UP = np.asarray([0.0, -1.0, 0.0], dtype=np.float64)

# Initial RehabLens training subset (matches prior multi-exercise chain work).
INITIAL_EXERCISES: tuple[str, ...] = ("01", "04", "05", "09", "13")


class TargetKind(str, Enum):
    KNEE_ANGLE = "knee_angle"
    UPPER_ARM_ELEVATION = "upper_arm_elevation_vs_vertical"
    THIGH_ELEVATION = "thigh_elevation_vs_vertical"


@dataclass(frozen=True)
class ExerciseTargetSpec:
    exercise: str
    chain: str
    side: str
    posture: str
    target: TargetKind
    name: str = ""


def normalize_exercise_targets(raw: dict[str, Any]) -> dict[str, Any]:
    """
    Accept both package layouts:

    - nested: ``{"vertical": ..., "exercises": {"01": ...}}``
    - flat: ``{"01": {...}, "09": {...}}``
    """
    if not isinstance(raw, dict):
        raise ValueError("exercise_targets must be a JSON object")
    if "exercises" in raw and isinstance(raw["exercises"], dict):
        return dict(raw["exercises"])
    # Flat map of exercise id -> spec (legacy / fixtures without nested wrapper).
    out: dict[str, Any] = {}
    for key, value in raw.items():
        text = str(key)
        if text.isdigit() and 1 <= int(text) <= 16:
            out[text.zfill(2)] = value
    return out


def parse_target_kind(value: str) -> TargetKind:
    normalized = value.strip().lower()
    aliases = {
        "knee": TargetKind.KNEE_ANGLE,
        "knee_angle": TargetKind.KNEE_ANGLE,
        "elevation": TargetKind.UPPER_ARM_ELEVATION,
        "upper_arm_elevation_vs_vertical": TargetKind.UPPER_ARM_ELEVATION,
        "thigh_elevation_vs_vertical": TargetKind.THIGH_ELEVATION,
    }
    if normalized not in aliases:
        raise ValueError(f"Unsupported target kind: {value}")
    return aliases[normalized]


def load_exercise_specs(raw: dict[str, Any]) -> dict[str, ExerciseTargetSpec]:
    exercises = normalize_exercise_targets(raw)
    specs: dict[str, ExerciseTargetSpec] = {}
    for key, value in exercises.items():
        exercise = str(key).zfill(2)
        if not isinstance(value, dict):
            continue
        target_raw = value.get("target")
        if not isinstance(target_raw, str):
            continue
        specs[exercise] = ExerciseTargetSpec(
            exercise=exercise,
            chain=str(value.get("chain", "")),
            side=str(value.get("side", "")),
            posture=str(value.get("posture", "")),
            target=parse_target_kind(target_raw),
            name=str(value.get("name", "")),
        )
    return specs


def joint_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Interior joint angle at ``b`` formed by points ``a-b-c``, in degrees."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    c = np.asarray(c, dtype=np.float64)
    ba = a - b
    bc = c - b
    nba = float(np.linalg.norm(ba))
    nbc = float(np.linalg.norm(bc))
    if nba < 1e-8 or nbc < 1e-8:
        return float("nan")
    cos = float(np.clip(np.dot(ba, bc) / (nba * nbc), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos)))


def elevation_vs_vertical_deg(
    proximal: np.ndarray,
    distal: np.ndarray,
    vertical_up: np.ndarray = VERTICAL_UP,
) -> float:
    """
    Angle between (distal - proximal) and world vertical-up.

    ~0° means the segment points along vertical up; ~180° along vertical down.
    """
    proximal = np.asarray(proximal, dtype=np.float64)
    distal = np.asarray(distal, dtype=np.float64)
    vector = distal - proximal
    norm = float(np.linalg.norm(vector))
    if norm < 1e-8:
        return float("nan")
    up = np.asarray(vertical_up, dtype=np.float64)
    up_norm = float(np.linalg.norm(up))
    if up_norm < 1e-8:
        return float("nan")
    cos = float(np.clip(np.dot(vector / norm, up / up_norm), -1.0, 1.0))
    return float(np.degrees(np.arccos(cos)))


def target_from_joints(
    j0: np.ndarray,
    j1: np.ndarray,
    j2: np.ndarray,
    kind: TargetKind,
    *,
    vertical_up: np.ndarray = VERTICAL_UP,
) -> float:
    """Compute one scalar target from three joints (proximal, middle, distal)."""
    if kind is TargetKind.KNEE_ANGLE:
        return joint_angle_deg(j0, j1, j2)
    # Elevation uses proximal → middle (upper arm / thigh), not the elbow/knee angle.
    return elevation_vs_vertical_deg(j0, j1, vertical_up=vertical_up)


def compute_targets_from_p3d(
    frames: np.ndarray,
    kind: TargetKind,
    *,
    vertical_up: np.ndarray = VERTICAL_UP,
) -> np.ndarray:
    """
    Vectorized target series from p3d frames shaped (N, 3, 3).

    Returns float64 array of length N (NaN where a frame is undefined).
    """
    frames = np.asarray(frames, dtype=np.float64)
    if frames.ndim != 3 or frames.shape[1:] != (3, 3):
        raise ValueError(f"Expected p3d shape (N, 3, 3); got {frames.shape}")
    out = np.empty(frames.shape[0], dtype=np.float64)
    for index in range(frames.shape[0]):
        j0, j1, j2 = frames[index, 0], frames[index, 1], frames[index, 2]
        out[index] = target_from_joints(j0, j1, j2, kind, vertical_up=vertical_up)
    return out


def vertical_up_from_package(raw: dict[str, Any]) -> np.ndarray:
    """Read vertical-up vector from package exercise_targets.json when present."""
    vertical = raw.get("vertical") if isinstance(raw, dict) else None
    if isinstance(vertical, dict) and "up" in vertical:
        up = np.asarray(vertical["up"], dtype=np.float64)
        if up.shape == (3,):
            return up
    return VERTICAL_UP.copy()
