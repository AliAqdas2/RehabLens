"""Annotation loader and alignment tests using synthetic fixtures."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from rehablens_ml.dataset.annotations import (
    AnnotationStatus,
    CameraId,
    SessionPaths,
    align_frame_lengths,
    load_p2d,
    load_p3d,
    truncate_sequence,
)

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "mini_session"
SESSION_00 = FIXTURE_ROOT / "clips" / "subject00" / "01"
SESSION_01 = FIXTURE_ROOT / "clips" / "subject01" / "01"


def test_session_paths_from_dir() -> None:
    paths = SessionPaths.from_session_dir(SESSION_00)
    assert paths.subject == "subject00"
    assert paths.exercise == "01"
    assert paths.p3d_path().name == "p3d.txt"
    assert paths.p2d_path(CameraId(0)).name == "cam0_p2d.txt"


def test_load_p2d_ok_shape() -> None:
    seq = load_p2d(SESSION_00 / "cam0_p2d.txt", CameraId(0))
    assert seq.status is AnnotationStatus.OK
    assert seq.frames.shape == (3, 3, 2)
    assert np.isfinite(seq.frames).all()


def test_load_p2d_missing_returns_status() -> None:
    seq = load_p2d(SESSION_00 / "cam9_p2d.txt", CameraId(9))
    assert seq.status is AnnotationStatus.MISSING
    assert seq.n_frames == 0
    assert seq.message == "file_missing"


def test_load_p2d_malformed_width() -> None:
    seq = load_p2d(SESSION_01 / "cam0_p2d.txt", CameraId(0))
    assert seq.status is AnnotationStatus.MALFORMED
    assert "bad_width" in seq.message
    assert seq.n_frames == 0


def test_load_p3d_keeps_valid_prefix_when_trailing_corrupt(tmp_path: Path) -> None:
    path = tmp_path / "p3d.txt"
    path.write_text(
        "0 0 0 1 0 0 1 1 0\n"
        "0 0 0 1 0 0 2 0 0\n"
        "0\n"
        "0\n",
        encoding="utf-8",
    )
    seq = load_p3d(path)
    assert seq.status is AnnotationStatus.OK
    assert seq.n_frames == 2
    assert "skipped_bad_lines=2" in seq.message


def test_load_p3d_ok_shape() -> None:
    seq = load_p3d(SESSION_00 / "p3d.txt")
    assert seq.status is AnnotationStatus.OK
    assert seq.frames.shape == (3, 3, 3)


def test_load_p3d_missing() -> None:
    seq = load_p3d(SESSION_01 / "p3d.txt")
    assert seq.status is AnnotationStatus.MISSING
    assert seq.n_frames == 0


def test_align_truncates_to_min() -> None:
    report = align_frame_lengths(p3d_frames=3, p2d_frames=1, video_frames=5)
    assert report.aligned_length == 1
    assert report.truncated is True
    assert report.exclusion_code is None
    truncated = truncate_sequence(np.arange(12).reshape(3, 2, 2), report.aligned_length)
    assert truncated.shape[0] == 1


def test_align_excludes_empty_p3d() -> None:
    report = align_frame_lengths(p3d_frames=0, p2d_frames=3)
    assert report.aligned_length == 0
    assert report.exclusion_code == "no_p3d_frames"


def test_invalid_session_dir_rejected() -> None:
    with pytest.raises(ValueError):
        SessionPaths.from_session_dir(FIXTURE_ROOT / "clips" / "subject00")
