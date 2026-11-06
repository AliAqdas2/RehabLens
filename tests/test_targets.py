"""Unit tests for kinematic target definitions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from rehablens_ml.dataset.annotations import load_p3d
from rehablens_ml.dataset.manifest import load_exercise_targets, load_exercise_targets_document
from rehablens_ml.dataset.targets import (
    INITIAL_EXERCISES,
    TargetKind,
    VERTICAL_UP,
    compute_targets_from_p3d,
    elevation_vs_vertical_deg,
    joint_angle_deg,
    load_exercise_specs,
    vertical_up_from_package,
)

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "mini_session"


def test_knee_angle_right_angle() -> None:
    hip = np.array([0.0, 0.0, 0.0])
    knee = np.array([1.0, 0.0, 0.0])
    ankle = np.array([1.0, 1.0, 0.0])
    assert joint_angle_deg(hip, knee, ankle) == pytest.approx(90.0)


def test_knee_angle_collinear() -> None:
    hip = np.array([0.0, 0.0, 0.0])
    knee = np.array([1.0, 0.0, 0.0])
    ankle = np.array([2.0, 0.0, 0.0])
    assert joint_angle_deg(hip, knee, ankle) == pytest.approx(180.0)


def test_elevation_aligned_with_vertical_up() -> None:
    shoulder = np.array([0.0, 0.0, 0.0])
    elbow = np.array([0.0, -1.0, 0.0])  # along VERTICAL_UP
    assert elevation_vs_vertical_deg(shoulder, elbow, VERTICAL_UP) == pytest.approx(0.0)


def test_elevation_opposite_vertical() -> None:
    shoulder = np.array([0.0, 0.0, 0.0])
    elbow = np.array([0.0, 1.0, 0.0])
    assert elevation_vs_vertical_deg(shoulder, elbow, VERTICAL_UP) == pytest.approx(180.0)


def test_compute_targets_from_fixture_p3d() -> None:
    seq = load_p3d(FIXTURE_ROOT / "clips" / "subject00" / "01" / "p3d.txt")
    angles = compute_targets_from_p3d(seq.frames, TargetKind.KNEE_ANGLE)
    assert angles.shape == (3,)
    assert angles[0] == pytest.approx(90.0)
    assert angles[1] == pytest.approx(180.0)


def test_nested_exercise_targets_normalized() -> None:
    document = load_exercise_targets_document(FIXTURE_ROOT)
    assert "vertical" in document
    exercises = load_exercise_targets(FIXTURE_ROOT)
    assert "01" in exercises
    assert "vertical" not in exercises
    specs = load_exercise_specs(document)
    assert specs["01"].target is TargetKind.KNEE_ANGLE
    assert specs["09"].target is TargetKind.UPPER_ARM_ELEVATION
    up = vertical_up_from_package(document)
    assert np.allclose(up, VERTICAL_UP)


def test_initial_exercise_subset() -> None:
    assert INITIAL_EXERCISES == ("01", "04", "05", "09", "13")
