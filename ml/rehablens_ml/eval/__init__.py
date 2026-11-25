"""Offline evaluation toolkit (Stage 07): metrics, selective risk, calibration."""

from rehablens_ml.eval.metrics import (
    RegressionMetrics,
    assert_subjects_disjoint,
    regression_metrics,
    slice_regression_metrics,
)
from rehablens_ml.eval.selective import (
    RiskCoveragePoint,
    fit_score_threshold_on_calibration,
    risk_coverage_curve,
    selective_metrics_at_threshold,
)

__all__ = [
    "RegressionMetrics",
    "RiskCoveragePoint",
    "assert_subjects_disjoint",
    "fit_score_threshold_on_calibration",
    "regression_metrics",
    "risk_coverage_curve",
    "selective_metrics_at_threshold",
    "slice_regression_metrics",
]
