"""Typed loaders for UCO PhysRehab cam*_p2d.txt and p3d.txt annotations."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import NewType

import numpy as np

SubjectId = NewType("SubjectId", str)
ExerciseId = NewType("ExerciseId", str)
CameraId = NewType("CameraId", int)

_SUBJECT_RE = re.compile(r"^subject(\d{2})$", re.IGNORECASE)
_EXERCISE_RE = re.compile(r"^(\d{2})$")
_P2D_FLOATS_PER_FRAME = 6  # 3 joints × xy
_P3D_FLOATS_PER_FRAME = 9  # 3 joints × xyz


class AnnotationStatus(str, Enum):
    OK = "ok"
    MISSING = "missing"
    EMPTY = "empty"
    MALFORMED = "malformed"
    NON_FINITE = "non_finite"


@dataclass(frozen=True)
class SessionPaths:
    """Filesystem paths for one subject × exercise session."""

    subject: SubjectId
    exercise: ExerciseId
    session_dir: Path

    def video_path(self, camera: CameraId) -> Path:
        return self.session_dir / f"cam{int(camera)}.mp4"

    def p2d_path(self, camera: CameraId) -> Path:
        return self.session_dir / f"cam{int(camera)}_p2d.txt"

    def p3d_path(self) -> Path:
        return self.session_dir / "p3d.txt"

    @classmethod
    def from_session_dir(cls, session_dir: Path) -> SessionPaths:
        session_dir = Path(session_dir)
        exercise = session_dir.name
        subject = session_dir.parent.name
        if not _SUBJECT_RE.match(subject):
            raise ValueError(f"Invalid subject directory name: {subject}")
        if not _EXERCISE_RE.match(exercise):
            raise ValueError(f"Invalid exercise directory name: {exercise}")
        return cls(
            subject=SubjectId(subject),
            exercise=ExerciseId(exercise),
            session_dir=session_dir,
        )


@dataclass
class Pose2DSequence:
    """Per-camera 2D annotations shaped (n_frames, 3, 2)."""

    camera: CameraId
    frames: np.ndarray
    status: AnnotationStatus
    path: Path | None = None
    message: str = ""

    @property
    def n_frames(self) -> int:
        return int(self.frames.shape[0]) if self.frames.ndim == 3 else 0


@dataclass
class Pose3DSequence:
    """Shared 3D annotations shaped (n_frames, 3, 3)."""

    frames: np.ndarray
    status: AnnotationStatus
    path: Path | None = None
    message: str = ""

    @property
    def n_frames(self) -> int:
        return int(self.frames.shape[0]) if self.frames.ndim == 3 else 0


@dataclass
class AlignmentReport:
    """Result of truncating modalities to a common frame count."""

    lengths: dict[str, int] = field(default_factory=dict)
    aligned_length: int = 0
    truncated: bool = False
    exclusion_code: str | None = None
    message: str = ""


def _empty_p2d(camera: CameraId, status: AnnotationStatus, path: Path | None, message: str) -> Pose2DSequence:
    return Pose2DSequence(
        camera=camera,
        frames=np.zeros((0, 3, 2), dtype=np.float64),
        status=status,
        path=path,
        message=message,
    )


def _empty_p3d(status: AnnotationStatus, path: Path | None, message: str) -> Pose3DSequence:
    return Pose3DSequence(
        frames=np.zeros((0, 3, 3), dtype=np.float64),
        status=status,
        path=path,
        message=message,
    )


def _parse_numeric_rows(
    path: Path,
    *,
    floats_per_frame: int,
) -> tuple[np.ndarray, AnnotationStatus, str]:
    """Parse whitespace-separated float rows; never raise for missing/bad files."""
    if not path.is_file():
        return np.zeros((0, floats_per_frame), dtype=np.float64), AnnotationStatus.MISSING, "file_missing"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return (
            np.zeros((0, floats_per_frame), dtype=np.float64),
            AnnotationStatus.MALFORMED,
            f"read_error:{type(exc).__name__}",
        )

    rows: list[list[float]] = []
    skipped_bad = 0
    first_bad: str | None = None
    for line_no, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) != floats_per_frame:
            skipped_bad += 1
            if first_bad is None:
                first_bad = f"bad_width:line={line_no}:got={len(parts)}:expected={floats_per_frame}"
            continue
        try:
            values = [float(p) for p in parts]
        except ValueError:
            skipped_bad += 1
            if first_bad is None:
                first_bad = f"non_numeric:line={line_no}"
            continue
        rows.append(values)

    if not rows:
        message = first_bad or "no_data_rows"
        status = AnnotationStatus.MALFORMED if first_bad else AnnotationStatus.EMPTY
        return np.zeros((0, floats_per_frame), dtype=np.float64), status, message

    array = np.asarray(rows, dtype=np.float64)
    suffix = f";skipped_bad_lines={skipped_bad};{first_bad}" if skipped_bad else ""
    if not np.isfinite(array).all():
        return array, AnnotationStatus.NON_FINITE, f"non_finite_values{suffix}"
    message = suffix.lstrip(";") if suffix else ""
    return array, AnnotationStatus.OK, message


def load_p2d(path: Path, camera: CameraId) -> Pose2DSequence:
    """
    Load a cam*_p2d.txt file.

    Expected layout: one line per frame with 6 floats (joint0_xy, joint1_xy, joint2_xy).
    Missing or invalid files return an empty sequence with an explicit status.
    """
    path = Path(path)
    flat, status, message = _parse_numeric_rows(path, floats_per_frame=_P2D_FLOATS_PER_FRAME)
    if status is not AnnotationStatus.OK and flat.size == 0:
        return _empty_p2d(camera, status, path if path.exists() else path, message)
    if status is AnnotationStatus.NON_FINITE:
        # Keep values for diagnostics but mark status; caller may drop frames.
        frames = flat.reshape(-1, 3, 2)
        return Pose2DSequence(camera=camera, frames=frames, status=status, path=path, message=message)
    if status is not AnnotationStatus.OK:
        return _empty_p2d(camera, status, path, message)
    frames = flat.reshape(-1, 3, 2)
    return Pose2DSequence(camera=camera, frames=frames, status=AnnotationStatus.OK, path=path, message=message)


def load_p3d(path: Path) -> Pose3DSequence:
    """
    Load a session p3d.txt file.

    Expected layout: one line per frame with 9 floats (joint0_xyz, joint1_xyz, joint2_xyz).
    """
    path = Path(path)
    flat, status, message = _parse_numeric_rows(path, floats_per_frame=_P3D_FLOATS_PER_FRAME)
    if status is not AnnotationStatus.OK and flat.size == 0:
        return _empty_p3d(status, path if path.exists() else path, message)
    if status is AnnotationStatus.NON_FINITE:
        frames = flat.reshape(-1, 3, 3)
        return Pose3DSequence(frames=frames, status=status, path=path, message=message)
    if status is not AnnotationStatus.OK:
        return _empty_p3d(status, path, message)
    frames = flat.reshape(-1, 3, 3)
    return Pose3DSequence(frames=frames, status=AnnotationStatus.OK, path=path, message=message)


def probe_video_frame_count(path: Path) -> tuple[int | None, str]:
    """
    Best-effort video frame count via OpenCV.

    Returns (count, status_message). Missing OpenCV or unreadable video → (None, reason).
    """
    path = Path(path)
    if not path.is_file():
        return None, "video_missing"
    try:
        import cv2  # type: ignore[import-not-found]
    except ImportError:
        return None, "opencv_unavailable"
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        capture.release()
        return None, "video_unreadable"
    try:
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    finally:
        capture.release()
    if count <= 0:
        return None, "video_frame_count_unknown"
    return count, "ok"


def align_frame_lengths(
    *,
    p3d_frames: int,
    p2d_frames: int | None = None,
    video_frames: int | None = None,
) -> AlignmentReport:
    """
    Truncate modalities to the minimum positive length.

    Zero-length required modalities yield exclusion_code rather than silent success.
    """
    lengths: dict[str, int] = {"p3d": int(p3d_frames)}
    if p2d_frames is not None:
        lengths["p2d"] = int(p2d_frames)
    if video_frames is not None:
        lengths["video"] = int(video_frames)

    positive = {name: length for name, length in lengths.items() if length > 0}
    if "p3d" not in positive:
        return AlignmentReport(
            lengths=lengths,
            aligned_length=0,
            truncated=False,
            exclusion_code="no_p3d_frames",
            message="p3d has no usable frames",
        )
    if p2d_frames is not None and "p2d" not in positive:
        return AlignmentReport(
            lengths=lengths,
            aligned_length=0,
            truncated=False,
            exclusion_code="no_p2d_frames",
            message="p2d has no usable frames",
        )

    aligned = min(positive.values())
    truncated = any(length != aligned for length in positive.values())
    return AlignmentReport(
        lengths=lengths,
        aligned_length=aligned,
        truncated=truncated,
        exclusion_code=None,
        message="truncated_to_min" if truncated else "aligned",
    )


def truncate_sequence(frames: np.ndarray, length: int) -> np.ndarray:
    """Return frames[:length] without copying when already short enough."""
    if length <= 0:
        return frames[:0]
    if frames.shape[0] <= length:
        return frames
    return frames[:length]
