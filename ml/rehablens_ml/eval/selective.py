"""Selective assessment: risk–coverage curves fitted on calibration only."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable, Sequence

import numpy as np

from rehablens_ml.eval.metrics import regression_metrics
from rehablens_ml.selective.scoring import AbstentionScorer


@dataclass(frozen=True)
class RiskCoveragePoint:
    """One operating point on a risk–coverage curve."""

    target_coverage: float
    empirical_coverage: float
    abstention_rate: float
    threshold: float
    risk_mae: float | None
    n_accepted: int
    n_total: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def fit_score_threshold_on_calibration(
    calibration_scores: Iterable[float] | np.ndarray,
    *,
    target_coverage: float,
    forbidden_test_scores: Iterable[float] | np.ndarray | None = None,
) -> float:
    """
    Fit an abstention threshold using **calibration scores only**.

    ``forbidden_test_scores`` is accepted solely so callers can pass test scores
    explicitly; if provided, this function never uses them for fitting and raises
    if the caller accidentally passes the same array identity as calibration
    (a common leakage foot-gun in notebooks).
    """
    cal = np.asarray(calibration_scores, dtype=np.float64).reshape(-1)
    if forbidden_test_scores is not None:
        test = np.asarray(forbidden_test_scores, dtype=np.float64).reshape(-1)
        # Refuse accidental same-buffer pass-through (common notebook foot-gun).
        if cal.size and test.size and np.shares_memory(cal, test):
            raise AssertionError(
                "refusing to fit threshold: calibration scores share memory with test scores"
            )
    scorer = AbstentionScorer()
    return scorer.fit_threshold_for_coverage(cal, target_coverage=target_coverage)


def selective_metrics_at_threshold(
    y_true: Iterable[float] | np.ndarray,
    y_pred: Iterable[float] | np.ndarray,
    scores: Iterable[float] | np.ndarray,
    *,
    threshold: float,
) -> RiskCoveragePoint:
    """Apply a fixed threshold (typically calibration-fitted) to a prediction set."""
    yt = np.asarray(list(y_true), dtype=np.float64).reshape(-1)
    yp = np.asarray(list(y_pred), dtype=np.float64).reshape(-1)
    sc = np.asarray(list(scores), dtype=np.float64).reshape(-1)
    if not (yt.shape == yp.shape == sc.shape):
        raise ValueError("y_true, y_pred, and scores must share the same length")
    scorer = AbstentionScorer(threshold=threshold)
    decision = scorer.decide(sc)
    accepted = ~decision.abstain
    metrics = regression_metrics(yt[accepted], yp[accepted]) if accepted.any() else regression_metrics([], [])
    return RiskCoveragePoint(
        target_coverage=float("nan"),
        empirical_coverage=decision.coverage,
        abstention_rate=decision.abstention_rate,
        threshold=float(threshold),
        risk_mae=metrics.mae,
        n_accepted=int(accepted.sum()),
        n_total=int(len(yt)),
    )


def risk_coverage_curve(
    y_true: Iterable[float] | np.ndarray,
    y_pred: Iterable[float] | np.ndarray,
    scores: Iterable[float] | np.ndarray,
    *,
    calibration_scores: Iterable[float] | np.ndarray,
    coverages: Sequence[float] = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
) -> list[RiskCoveragePoint]:
    """
    Build a risk–coverage curve.

    Thresholds are fit exclusively on ``calibration_scores``. Metrics are
    computed on ``(y_true, y_pred, scores)`` which should be the **test** set.
    """
    cal = np.asarray(list(calibration_scores), dtype=np.float64).reshape(-1)
    points: list[RiskCoveragePoint] = []
    for cov in coverages:
        if not 0.0 < float(cov) <= 1.0:
            raise ValueError(f"coverage must be in (0, 1], got {cov}")
        if float(cov) >= 1.0 - 1e-12:
            # Full coverage: accept everything finite.
            yt = np.asarray(list(y_true), dtype=np.float64).reshape(-1)
            yp = np.asarray(list(y_pred), dtype=np.float64).reshape(-1)
            metrics = regression_metrics(yt, yp)
            points.append(
                RiskCoveragePoint(
                    target_coverage=1.0,
                    empirical_coverage=1.0 if metrics.n else float("nan"),
                    abstention_rate=0.0 if metrics.n else float("nan"),
                    threshold=float("inf"),
                    risk_mae=metrics.mae,
                    n_accepted=metrics.n,
                    n_total=metrics.n,
                )
            )
            continue
        threshold = fit_score_threshold_on_calibration(
            cal,
            target_coverage=float(cov),
            forbidden_test_scores=scores,
        )
        point = selective_metrics_at_threshold(y_true, y_pred, scores, threshold=threshold)
        points.append(
            RiskCoveragePoint(
                target_coverage=float(cov),
                empirical_coverage=point.empirical_coverage,
                abstention_rate=point.abstention_rate,
                threshold=point.threshold,
                risk_mae=point.risk_mae,
                n_accepted=point.n_accepted,
                n_total=point.n_total,
            )
        )
    return points


def summarize_risk_coverage(points: Sequence[RiskCoveragePoint]) -> dict[str, Any]:
    """Compact JSON-friendly summary of a risk–coverage curve."""
    return {
        "n_points": len(points),
        "points": [p.to_dict() for p in points],
    }
