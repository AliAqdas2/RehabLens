"""Conformal / prediction-interval evaluation helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

import numpy as np


@dataclass(frozen=True)
class IntervalCoverageResult:
    """Empirical coverage of prediction intervals at a nominal level."""

    n: int
    nominal_coverage: float
    empirical_coverage: float | None
    mean_width: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def interval_coverage(
    y_true: Iterable[float] | np.ndarray,
    lower: Iterable[float] | np.ndarray,
    upper: Iterable[float] | np.ndarray,
    *,
    nominal_coverage: float,
) -> IntervalCoverageResult:
    """Fraction of targets falling inside [lower, upper] among finite triples."""
    if not 0.0 < nominal_coverage < 1.0:
        raise ValueError("nominal_coverage must be in (0, 1)")
    yt = np.asarray(list(y_true), dtype=np.float64).reshape(-1)
    lo = np.asarray(list(lower), dtype=np.float64).reshape(-1)
    hi = np.asarray(list(upper), dtype=np.float64).reshape(-1)
    if not (yt.shape == lo.shape == hi.shape):
        raise ValueError("y_true, lower, and upper must share the same length")
    mask = np.isfinite(yt) & np.isfinite(lo) & np.isfinite(hi)
    n = int(mask.sum())
    if n == 0:
        return IntervalCoverageResult(
            n=0,
            nominal_coverage=float(nominal_coverage),
            empirical_coverage=None,
            mean_width=None,
        )
    inside = (yt[mask] >= lo[mask]) & (yt[mask] <= hi[mask])
    widths = hi[mask] - lo[mask]
    return IntervalCoverageResult(
        n=n,
        nominal_coverage=float(nominal_coverage),
        empirical_coverage=float(np.mean(inside.astype(np.float64))),
        mean_width=float(np.mean(widths)),
    )


def conformal_abs_residual_quantile(
    y_true_cal: Iterable[float] | np.ndarray,
    y_pred_cal: Iterable[float] | np.ndarray,
    *,
    nominal_coverage: float = 0.9,
) -> float:
    """
    Split-conformal absolute residual quantile from **calibration** only.

    Returns ``q`` such that intervals ``[ŷ − q, ŷ + q]`` aim for
    ``nominal_coverage`` on exchangeable test points.
    """
    if not 0.0 < nominal_coverage < 1.0:
        raise ValueError("nominal_coverage must be in (0, 1)")
    yt = np.asarray(list(y_true_cal), dtype=np.float64).reshape(-1)
    yp = np.asarray(list(y_pred_cal), dtype=np.float64).reshape(-1)
    if yt.shape != yp.shape:
        raise ValueError("calibration y_true and y_pred must share the same length")
    mask = np.isfinite(yt) & np.isfinite(yp)
    residuals = np.abs(yt[mask] - yp[mask])
    n = int(residuals.size)
    if n == 0:
        raise ValueError("no finite calibration residuals for conformal quantile")
    # Finite-sample correction: level = ceil((n+1)*coverage)/n
    level = min(1.0, np.ceil((n + 1) * nominal_coverage) / n)
    return float(np.quantile(residuals, level))


def wrap_point_prediction_interval(
    y_pred: Iterable[float] | np.ndarray,
    *,
    half_width: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Symmetric intervals around point predictions."""
    if half_width < 0:
        raise ValueError("half_width must be non-negative")
    yp = np.asarray(list(y_pred), dtype=np.float64).reshape(-1)
    return yp - float(half_width), yp + float(half_width)


def evaluate_conformal_intervals(
    y_true_cal: Iterable[float] | np.ndarray,
    y_pred_cal: Iterable[float] | np.ndarray,
    y_true_test: Iterable[float] | np.ndarray,
    y_pred_test: Iterable[float] | np.ndarray,
    *,
    nominal_levels: tuple[float, ...] = (0.8, 0.9),
) -> dict[str, Any]:
    """
    Fit conformal half-widths on calibration; report test interval coverage.

    Never uses test residuals for quantile fitting.
    """
    results: dict[str, Any] = {"levels": {}}
    for level in nominal_levels:
        q = conformal_abs_residual_quantile(
            y_true_cal,
            y_pred_cal,
            nominal_coverage=level,
        )
        lo, hi = wrap_point_prediction_interval(y_pred_test, half_width=q)
        cov = interval_coverage(y_true_test, lo, hi, nominal_coverage=level)
        results["levels"][str(level)] = {
            "half_width": q,
            **cov.to_dict(),
        }
    return results
