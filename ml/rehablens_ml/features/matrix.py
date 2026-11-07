"""Feature matrix construction, leakage guards, and geometric baseline metrics."""

from __future__ import annotations

from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from rehablens_ml.dataset.splits import SubjectSplits
from rehablens_ml.features.mediapipe_feats import (
    encode_context_flags,
    geometric_target_from_joints,
    landmark_feature_dict,
)

FEATURE_XY_VIS_COLUMNS: tuple[str, ...] = (
    "pose_j0_x",
    "pose_j0_y",
    "pose_j0_vis",
    "pose_j1_x",
    "pose_j1_y",
    "pose_j1_vis",
    "pose_j2_x",
    "pose_j2_y",
    "pose_j2_vis",
)
CONTEXT_COLUMNS: tuple[str, ...] = ("chain_id", "side_id", "posture_id", "camera_id")
FEATURE_COLUMNS: tuple[str, ...] = FEATURE_XY_VIS_COLUMNS + CONTEXT_COLUMNS
META_COLUMNS: tuple[str, ...] = (
    "subject",
    "exercise",
    "camera",
    "frame_index",
    "split",
    "feature_source",
    "target_kind",
    "target_deg",
    "geometric_deg",
)


def assert_subject_splits_disjoint(
    train_subjects: Iterable[str],
    calibration_subjects: Iterable[str],
    test_subjects: Iterable[str],
) -> None:
    train_set = set(train_subjects)
    cal_set = set(calibration_subjects)
    test_set = set(test_subjects)
    if train_set & cal_set or train_set & test_set or cal_set & test_set:
        raise AssertionError("Subject leakage detected across train/calibration/test")


def assign_split_labels(subjects: Sequence[str], splits: SubjectSplits) -> list[str]:
    train = set(splits.train)
    cal = set(splits.calibration)
    test = set(splits.test)
    assert_subject_splits_disjoint(train, cal, test)
    labels: list[str] = []
    for subject in subjects:
        if subject in train:
            labels.append("train")
        elif subject in cal:
            labels.append("calibration")
        elif subject in test:
            labels.append("test")
        else:
            labels.append("held_out")
    return labels


def _joints_from_row(row: pd.Series, prefix: str, dims: int) -> np.ndarray:
    joints = np.zeros((3, dims), dtype=np.float64)
    for joint_i in range(3):
        for axis_i, axis in enumerate("xyz"[:dims]):
            key = f"{prefix}_j{joint_i}_{axis}"
            joints[joint_i, axis_i] = float(row[key]) if key in row and pd.notna(row[key]) else float("nan")
    return joints


def build_feature_matrix(
    frames: pd.DataFrame,
    *,
    splits: SubjectSplits,
    feature_source: str = "gt2d",
    require_finite_target: bool = True,
) -> pd.DataFrame:
    """
    Build a model-ready frame table.

    ``feature_source``:
      - ``gt2d``: use ``p2d_j*_x/y`` columns from Stage 03 processed tables
      - ``mediapipe``: use ``mp2d_j*_x/y/vis`` columns from MediaPipe CSVs
      - ``pose``: use already-normalized ``pose_j*`` columns
    """
    if frames.empty:
        return pd.DataFrame(columns=list(META_COLUMNS) + list(FEATURE_COLUMNS))

    rows: list[dict[str, Any]] = []
    source = feature_source.strip().lower()

    for _, raw in frames.iterrows():
        subject = str(raw.get("subject", ""))
        exercise = str(raw.get("exercise", "")).zfill(2)
        camera = int(raw.get("camera", -1))
        frame_index = int(raw.get("frame_index", raw.get("frame", -1)))
        target_kind = str(raw.get("target_kind", raw.get("target", "knee_angle")))
        target_deg = float(raw["target_deg"]) if "target_deg" in raw and pd.notna(raw["target_deg"]) else float("nan")
        if "angle_gt3d" in raw and not np.isfinite(target_deg):
            target_deg = float(raw["angle_gt3d"])

        chain = str(raw.get("chain", ""))
        side = str(raw.get("side", ""))
        posture = str(raw.get("posture", ""))

        if source == "gt2d":
            joints2 = _joints_from_row(raw, "p2d", 2)
            vis = np.ones(3, dtype=np.float64)
            feat = landmark_feature_dict(joints2, vis, prefix="pose", normalize=True)
            geometric = geometric_target_from_joints(joints2, target_kind, dims=2)
        elif source == "mediapipe":
            joints2 = _joints_from_row(raw, "mp2d", 2)
            vis = np.array(
                [
                    float(raw.get("mp2d_j0_vis", 1.0)),
                    float(raw.get("mp2d_j1_vis", 1.0)),
                    float(raw.get("mp2d_j2_vis", 1.0)),
                ],
                dtype=np.float64,
            )
            feat = landmark_feature_dict(joints2, vis, prefix="pose", normalize=True)
            if "angle_mp2d" in raw and pd.notna(raw["angle_mp2d"]):
                geometric = float(raw["angle_mp2d"])
            else:
                geometric = geometric_target_from_joints(joints2, target_kind, dims=2)
        elif source == "pose":
            feat = {
                col: float(raw[col]) if col in raw and pd.notna(raw[col]) else float("nan")
                for col in FEATURE_XY_VIS_COLUMNS
            }
            joints2 = np.array(
                [
                    [feat["pose_j0_x"], feat["pose_j0_y"]],
                    [feat["pose_j1_x"], feat["pose_j1_y"]],
                    [feat["pose_j2_x"], feat["pose_j2_y"]],
                ],
                dtype=np.float64,
            )
            geometric = (
                float(raw["geometric_deg"])
                if "geometric_deg" in raw and pd.notna(raw["geometric_deg"])
                else geometric_target_from_joints(joints2, target_kind, dims=2)
            )
        else:
            raise ValueError(f"Unsupported feature_source: {feature_source}")

        if require_finite_target and not np.isfinite(target_deg):
            continue
        if not all(np.isfinite(feat[c]) for c in FEATURE_XY_VIS_COLUMNS[:6]):
            # require finite xy; visibility may be missing
            continue

        context = encode_context_flags(chain, side, posture, camera)
        row = {
            "subject": subject,
            "exercise": exercise,
            "camera": camera,
            "frame_index": frame_index,
            "feature_source": source,
            "target_kind": target_kind,
            "target_deg": target_deg,
            "geometric_deg": float(geometric),
            "chain": chain,
            "side": side,
            "posture": posture,
            **feat,
            **context,
        }
        rows.append(row)

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["split"] = assign_split_labels(out["subject"].tolist(), splits)
    # Drop subjects outside the frozen split file.
    out = out[out["split"].isin(["train", "calibration", "test"])].reset_index(drop=True)
    return out


def matrices_from_frame_table(frame_table: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    """Return X, y, and meta for rows with finite features and targets."""
    needed = list(FEATURE_COLUMNS) + ["target_deg", "subject", "split"]
    missing = [c for c in needed if c not in frame_table.columns]
    if missing:
        raise KeyError(f"frame_table missing columns: {missing}")
    mask = np.ones(len(frame_table), dtype=bool)
    for col in FEATURE_COLUMNS:
        mask &= np.isfinite(frame_table[col].to_numpy(dtype=np.float64))
    mask &= np.isfinite(frame_table["target_deg"].to_numpy(dtype=np.float64))
    filtered = frame_table.loc[mask].reset_index(drop=True)
    x = filtered.loc[:, list(FEATURE_COLUMNS)].to_numpy(dtype=np.float64)
    y = filtered["target_deg"].to_numpy(dtype=np.float64)
    return x, y, filtered


def geometric_baseline_metrics(frame_table: pd.DataFrame) -> dict[str, Any]:
    """MAE/RMSE of geometric pose angle vs OptiTrack target, overall and by split."""
    if frame_table.empty:
        return {"n": 0, "mae": None, "rmse": None, "by_split": {}, "by_exercise": {}}
    mask = np.isfinite(frame_table["target_deg"]) & np.isfinite(frame_table["geometric_deg"])
    subset = frame_table.loc[mask]
    if subset.empty:
        return {"n": 0, "mae": None, "rmse": None, "by_split": {}, "by_exercise": {}}
    err = subset["geometric_deg"].to_numpy(dtype=np.float64) - subset["target_deg"].to_numpy(dtype=np.float64)
    overall = {
        "n": int(len(subset)),
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
        "by_split": slice_metrics_by(subset, "geometric_deg", "target_deg", "split"),
        "by_exercise": slice_metrics_by(subset, "geometric_deg", "target_deg", "exercise"),
        "by_camera": slice_metrics_by(subset, "geometric_deg", "target_deg", "camera"),
    }
    return overall


def slice_metrics_by(
    frame_table: pd.DataFrame,
    pred_col: str,
    target_col: str,
    group_col: str,
) -> dict[str, dict[str, float | int]]:
    out: dict[str, dict[str, float | int]] = {}
    for key, group in frame_table.groupby(group_col):
        mask = np.isfinite(group[pred_col]) & np.isfinite(group[target_col])
        g = group.loc[mask]
        if g.empty:
            continue
        err = g[pred_col].to_numpy(dtype=np.float64) - g[target_col].to_numpy(dtype=np.float64)
        out[str(key)] = {
            "n": int(len(g)),
            "mae": float(np.mean(np.abs(err))),
            "rmse": float(np.sqrt(np.mean(err**2))),
        }
    return out
