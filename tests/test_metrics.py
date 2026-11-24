"""Unit tests for Stage 07 angle regression metrics."""

from __future__ import annotations

import numpy as np
import pytest

from rehablens_ml.eval.metrics import (
    assert_subjects_disjoint,
    regression_metrics,
    slice_regression_metrics,
)


def test_regression_metrics_known_toy_arrays() -> None:
    y_true = np.array([0.0, 10.0, 20.0])
    y_pred = np.array([1.0, 10.0, 18.0])
    metrics = regression_metrics(y_true, y_pred)
    assert metrics.n == 3
    assert metrics.mae == pytest.approx(1.0)
    # errors: 1, 0, -2 → mse = (1+0+4)/3 = 5/3
    assert metrics.rmse == pytest.approx(np.sqrt(5.0 / 3.0))


def test_regression_metrics_ignores_nan_pairs() -> None:
    y_true = np.array([1.0, np.nan, 3.0])
    y_pred = np.array([1.0, 2.0, np.nan])
    metrics = regression_metrics(y_true, y_pred)
    assert metrics.n == 1
    assert metrics.mae == pytest.approx(0.0)


def test_slice_regression_metrics_includes_n() -> None:
    y_true = np.array([0.0, 0.0, 10.0, 10.0])
    y_pred = np.array([1.0, 2.0, 10.0, 12.0])
    groups = np.array(["a", "a", "b", "b"])
    sliced = slice_regression_metrics(y_true, y_pred, groups)
    assert sliced["a"]["n"] == 2
    assert sliced["a"]["mae"] == pytest.approx(1.5)
    assert sliced["b"]["n"] == 2
    assert sliced["b"]["mae"] == pytest.approx(1.0)


def test_assert_subjects_disjoint_raises_on_leakage() -> None:
    with pytest.raises(AssertionError, match="leakage"):
        assert_subjects_disjoint(
            {
                "train": ["subject01", "subject02"],
                "calibration": ["subject02"],
                "test": ["subject03"],
            }
        )


def test_assert_subjects_disjoint_ok() -> None:
    assert_subjects_disjoint(
        {
            "train": ["subject01"],
            "calibration": ["subject02"],
            "test": ["subject03"],
        }
    )
