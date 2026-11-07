"""Build baseline frame tables from an extracted UCO package or MediaPipe CSVs."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

from rehablens_ml.dataset.annotations import (
    AnnotationStatus,
    CameraId,
    SessionPaths,
    align_frame_lengths,
    load_p2d,
    load_p3d,
    truncate_sequence,
)
from rehablens_ml.dataset.inventory import discover_sessions
from rehablens_ml.dataset.manifest import load_exercise_targets_document
from rehablens_ml.dataset.targets import (
    INITIAL_EXERCISES,
    compute_targets_from_p3d,
    load_exercise_specs,
    vertical_up_from_package,
)
from rehablens_ml.features.mediapipe_feats import geometric_target_from_joints
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)


def build_gt2d_frame_table(
    package_root: Path,
    *,
    exercises: Sequence[str] = INITIAL_EXERCISES,
    cameras: Sequence[int] | None = None,
    subjects: Iterable[str] | None = None,
    max_frames_per_clip: int | None = None,
) -> pd.DataFrame:
    """
    Emit per-frame rows with p2d landmarks + OptiTrack target angles.

    Does not require MediaPipe. Suitable for the GT2D feature_source baseline.
    """
    package_root = Path(package_root)
    clips_root = package_root / "clips"
    document = load_exercise_targets_document(package_root)
    specs = load_exercise_specs(document)
    vertical_up = vertical_up_from_package(document)
    wanted = {str(ex).zfill(2) for ex in exercises}
    subject_filter = None if subjects is None else {str(s) for s in subjects}
    camera_filter = None if cameras is None else {int(c) for c in cameras}

    rows: list[dict[str, object]] = []
    for session in discover_sessions(clips_root):
        if session.exercise not in wanted:
            continue
        if subject_filter is not None and session.subject not in subject_filter:
            continue
        spec = specs.get(session.exercise)
        if spec is None or not session.has_p3d:
            continue
        paths = SessionPaths.from_session_dir(clips_root / session.subject / session.exercise)
        p3d = load_p3d(paths.p3d_path())
        if p3d.status is not AnnotationStatus.OK or p3d.n_frames == 0:
            continue
        targets = compute_targets_from_p3d(p3d.frames, spec.target, vertical_up=vertical_up)
        cam_list = [c for c in session.cameras_p2d if camera_filter is None or c in camera_filter]
        for cam in cam_list:
            p2d = load_p2d(paths.p2d_path(CameraId(cam)), CameraId(cam))
            if p2d.status is not AnnotationStatus.OK or p2d.n_frames == 0:
                continue
            report = align_frame_lengths(p3d_frames=p3d.n_frames, p2d_frames=p2d.n_frames)
            if report.aligned_length <= 0:
                continue
            n = report.aligned_length
            if max_frames_per_clip is not None:
                n = min(n, int(max_frames_per_clip))
            p2d_a = truncate_sequence(p2d.frames, n)
            tgt_a = truncate_sequence(targets, n)
            for frame_idx in range(n):
                joints = p2d_a[frame_idx]
                geometric = geometric_target_from_joints(joints, spec.target, dims=2)
                row: dict[str, object] = {
                    "subject": session.subject,
                    "exercise": session.exercise,
                    "camera": int(cam),
                    "frame_index": int(frame_idx),
                    "chain": spec.chain,
                    "side": spec.side,
                    "posture": spec.posture,
                    "target_kind": spec.target.value,
                    "target_deg": float(tgt_a[frame_idx]),
                    "geometric_deg": float(geometric),
                }
                for joint_i in range(3):
                    row[f"p2d_j{joint_i}_x"] = float(joints[joint_i, 0])
                    row[f"p2d_j{joint_i}_y"] = float(joints[joint_i, 1])
                rows.append(row)

    logger.info("Built gt2d frame table rows=%s", len(rows))
    return pd.DataFrame(rows)


def load_mediapipe_csv_dir(mediapipe_dir: Path) -> pd.DataFrame:
    """Concatenate MediaPipe CSVs written by the Modal/local runner."""
    mediapipe_dir = Path(mediapipe_dir)
    files = sorted(mediapipe_dir.glob("*.csv"))
    if not files:
        return pd.DataFrame()
    frames = [pd.read_csv(path) for path in files]
    df = pd.concat(frames, ignore_index=True)
    if "frame" in df.columns and "frame_index" not in df.columns:
        df = df.rename(columns={"frame": "frame_index"})
    if "angle_gt3d" in df.columns and "target_deg" not in df.columns:
        df["target_deg"] = df["angle_gt3d"]
    if "target_kind" not in df.columns:
        df["target_kind"] = "knee_angle"
    return df


def extract_mediapipe_clip_to_rows(
    *,
    video_path: Path,
    p2d_path: Path,
    p3d_path: Path,
    subject: str,
    exercise: str,
    camera: int,
    chain: str,
    side: str,
    posture: str,
    target_kind: str,
    model_complexity: int = 0,
    max_frames: int | None = None,
) -> list[dict[str, object]]:
    """
    Run MediaPipe Pose on one clip and return per-frame feature rows.

    Requires ``mediapipe`` and ``opencv-python``. Missing deps raise ImportError.
    """
    import cv2
    import mediapipe as mp

    from rehablens_ml.features.mediapipe_feats import (
        extract_chain_from_mediapipe_landmarks,
        geometric_target_from_joints,
        mediapipe_indices_for_exercise,
    )

    p2d = load_p2d(p2d_path, CameraId(camera))
    p3d = load_p3d(p3d_path)
    if p3d.status is not AnnotationStatus.OK:
        return []
    # Target kind string -> enum via geometric helper / compute from p3d
    from rehablens_ml.dataset.targets import parse_target_kind, compute_targets_from_p3d

    kind = parse_target_kind(target_kind)
    targets = compute_targets_from_p3d(p3d.frames, kind)
    indices = mediapipe_indices_for_exercise(exercise)

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        return []
    width = float(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 1.0)
    height = float(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1.0)

    rows: list[dict[str, object]] = []
    try:
        with mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=model_complexity,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as pose:
            frame_idx = 0
            while True:
                if max_frames is not None and frame_idx >= max_frames:
                    break
                ok, frame = capture.read()
                if not ok:
                    break
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = pose.process(rgb)
                mp2d = {
                    "mp2d_j0_x": float("nan"),
                    "mp2d_j0_y": float("nan"),
                    "mp2d_j0_vis": float("nan"),
                    "mp2d_j1_x": float("nan"),
                    "mp2d_j1_y": float("nan"),
                    "mp2d_j1_vis": float("nan"),
                    "mp2d_j2_x": float("nan"),
                    "mp2d_j2_y": float("nan"),
                    "mp2d_j2_vis": float("nan"),
                }
                angle_mp2d = float("nan")
                if result.pose_landmarks is not None:
                    pose_frame = extract_chain_from_mediapipe_landmarks(
                        result.pose_landmarks.landmark,
                        indices,
                        image_width=width,
                        image_height=height,
                    )
                    for joint_i in range(3):
                        mp2d[f"mp2d_j{joint_i}_x"] = float(pose_frame.joints_xy[joint_i, 0])
                        mp2d[f"mp2d_j{joint_i}_y"] = float(pose_frame.joints_xy[joint_i, 1])
                        mp2d[f"mp2d_j{joint_i}_vis"] = float(pose_frame.visibility[joint_i])
                    angle_mp2d = geometric_target_from_joints(
                        pose_frame.joints_xy, kind, dims=2
                    )

                target = float(targets[frame_idx]) if frame_idx < len(targets) else float("nan")
                gt2d_ang = float("nan")
                if p2d.status is AnnotationStatus.OK and frame_idx < p2d.n_frames:
                    gt2d_ang = geometric_target_from_joints(p2d.frames[frame_idx], kind, dims=2)

                rows.append(
                    {
                        "subject": subject,
                        "exercise": str(exercise).zfill(2),
                        "camera": int(camera),
                        "frame_index": int(frame_idx),
                        "chain": chain,
                        "side": side,
                        "posture": posture,
                        "target_kind": kind.value,
                        "target_deg": target,
                        "angle_gt3d": target,
                        "angle_gt2d": gt2d_ang,
                        "angle_mp2d": angle_mp2d,
                        **mp2d,
                    }
                )
                frame_idx += 1
    finally:
        capture.release()
    return rows
