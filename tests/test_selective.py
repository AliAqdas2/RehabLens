"""Unit tests for selective risk–coverage (Stage 07)."""

from __future__ import annotations

import numpy as np
import pytest

from rehablens_ml.eval.selective import (
    fit_score_threshold_on_calibration,
    risk_coverage_curve,
    selective_metrics_at_threshold,
)


def test_fit_threshold_refuses_shared_memory_with_test() -> None:
    scores = np.array([1.0, 2.0, 3.0, 4.0], dtype=np.float64)
    with pytest.raises(AssertionError, match="share memory"):
        fit_score_threshold_on_calibration(
            scores,
            target_coverage=0.5,
            forbidden_test_scores=scores,
        )


def test_fit_threshold_uses_calibration_quantile() -> None:
    cal = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    threshold = fit_score_threshold_on_calibration(cal, target_coverage=0.8)
    assert threshold == pytest.approx(float(np.quantile(cal, 0.8)))


def test_selective_metrics_at_threshold_accepts_low_scores() -> None:
    y_true = np.array([0.0, 0.0, 0.0, 0.0])
    y_pred = np.array([1.0, 2.0, 10.0, 20.0])
    scores = np.array([0.1, 0.2, 5.0, 9.0])
    point = selective_metrics_at_threshold(y_true, y_pred, scores, threshold=1.0)
    assert point.n_accepted == 2
    assert point.abstention_rate == pytest.approx(0.5)
    assert point.risk_mae == pytest.approx(1.5)


def test_risk_coverage_curve_thresholds_from_calibration_only() -> None:
    rng = np.random.default_rng(0)
    cal_scores = rng.uniform(0.0, 1.0, size=200)
    test_scores = rng.uniform(0.5, 1.5, size=100)
    y_true = rng.normal(0.0, 1.0, size=100)
    y_pred = y_true + rng.normal(0.0, 0.5, size=100)
    points = risk_coverage_curve(
        y_true,
        y_pred,
        test_scores,
        calibration_scores=cal_scores,
        coverages=(0.5, 0.8, 1.0),
    )
    assert len(points) == 3
    p80 = next(p for p in points if p.target_coverage == 0.8)
    assert p80.threshold == pytest.approx(float(np.quantile(cal_scores, 0.8)))
    full = next(p for p in points if p.target_coverage == 1.0)
    assert full.abstention_rate == pytest.approx(0.0)
    assert full.risk_mae is not None
