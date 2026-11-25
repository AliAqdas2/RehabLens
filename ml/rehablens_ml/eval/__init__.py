"""Offline evaluation toolkit (Stage 07): metrics, selective risk, calibration."""

from rehablens_ml.eval.calibration import (
    conformal_abs_residual_quantile,
    interval_coverage,
    wrap_point_prediction_interval,
)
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
    "conformal_abs_residual_quantile",
    "fit_score_threshold_on_calibration",
    "interval_coverage",
    "regression_metrics",
    "risk_coverage_curve",
    "selective_metrics_at_threshold",
    "slice_regression_metrics",
    "wrap_point_prediction_interval",
]
