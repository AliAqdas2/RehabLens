"""Angle regression metrics for subject-held-out evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class RegressionMetrics:
    """Aggregate absolute / squared error summary."""

    n: int
    mae: float | None
    rmse: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def regression_metrics(
    y_true: Iterable[float] | np.ndarray,
    y_pred: Iterable[float] | np.ndarray,
) -> RegressionMetrics:
    """Compute MAE / RMSE over finite pairs only."""
    yt = np.asarray(list(y_true), dtype=np.float64).reshape(-1)
    yp = np.asarray(list(y_pred), dtype=np.float64).reshape(-1)
    if yt.shape != yp.shape:
        raise ValueError(f"shape mismatch: y_true={yt.shape} y_pred={yp.shape}")
    mask = np.isfinite(yt) & np.isfinite(yp)
    n = int(mask.sum())
    if n == 0:
        return RegressionMetrics(n=0, mae=None, rmse=None)
    err = yp[mask] - yt[mask]
    return RegressionMetrics(
        n=n,
        mae=float(np.mean(np.abs(err))),
        rmse=float(np.sqrt(np.mean(err**2))),
    )


def slice_regression_metrics(
    y_true: Iterable[float] | np.ndarray,
    y_pred: Iterable[float] | np.ndarray,
    groups: Iterable[Any] | np.ndarray | pd.Series,
) -> dict[str, dict[str, Any]]:
    """
    Per-group MAE/RMSE.

    Empty groups are omitted. Always include ``n`` so rare slices are not
    misread as percentages without sample size.
    """
    yt = np.asarray(list(y_true), dtype=np.float64).reshape(-1)
    yp = np.asarray(list(y_pred), dtype=np.float64).reshape(-1)
    g = np.asarray(list(groups)).reshape(-1)
    if not (yt.shape == yp.shape == g.shape):
        raise ValueError("y_true, y_pred, and groups must share the same length")
    out: dict[str, dict[str, Any]] = {}
    for key in pd.unique(g):
        mask = g == key
        metrics = regression_metrics(yt[mask], yp[mask])
        if metrics.n == 0:
            continue
        out[str(key)] = metrics.to_dict()
    return out


def assert_subjects_disjoint(
    split_subjects: Mapping[str, Iterable[str]],
    *,
    required: tuple[str, ...] = ("train", "calibration", "test"),
) -> None:
    """
    Fail closed if any subject appears in more than one evaluation role.

    Used by the eval protocol so calibration thresholds cannot be fit on test
    subjects by accident.
    """
    sets: dict[str, set[str]] = {}
    for name in required:
        if name not in split_subjects:
            raise AssertionError(f"missing required split '{name}' for subject disjointness check")
        sets[name] = {str(s) for s in split_subjects[name]}
    pairs = (("train", "calibration"), ("train", "test"), ("calibration", "test"))
    for left, right in pairs:
        overlap = sets[left] & sets[right]
        if overlap:
            raise AssertionError(
                f"subject leakage between {left} and {right}: {sorted(overlap)[:8]}"
            )


def summarize_prediction_table(
    frame: pd.DataFrame,
    *,
    y_true_col: str = "y_true",
    y_pred_col: str = "y_pred",
    slice_cols: tuple[str, ...] = ("exercise", "camera", "posture"),
) -> dict[str, Any]:
    """Overall metrics plus optional slice tables from a prediction DataFrame."""
    if frame.empty:
        return {"n": 0, "mae": None, "rmse": None, "slices": {}}
    overall = regression_metrics(frame[y_true_col], frame[y_pred_col]).to_dict()
    slices: dict[str, dict[str, Any]] = {}
    for col in slice_cols:
        if col in frame.columns:
            slices[col] = slice_regression_metrics(
                frame[y_true_col],
                frame[y_pred_col],
                frame[col],
            )
    overall["slices"] = slices
    return overall
