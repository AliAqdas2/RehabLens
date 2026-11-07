"""Evaluation helpers for baseline angle regressors."""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd

from rehablens_ml.features.matrix import (
    FEATURE_COLUMNS,
    geometric_baseline_metrics,
    matrices_from_frame_table,
    slice_metrics_by,
)
from rehablens_ml.models.baseline_gbr import gbr_params, train_gbr_baseline
from rehablens_ml.models.baseline_mlp import mlp_params, train_mlp_baseline


def evaluate_predictions(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    meta: pd.DataFrame | None = None,
) -> dict[str, Any]:
    y_true = np.asarray(y_true, dtype=np.float64)
    y_pred = np.asarray(y_pred, dtype=np.float64)
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    if not np.any(mask):
        return {"n": 0, "mae": None, "rmse": None}
    err = y_pred[mask] - y_true[mask]
    result: dict[str, Any] = {
        "n": int(mask.sum()),
        "mae": float(np.mean(np.abs(err))),
        "rmse": float(np.sqrt(np.mean(err**2))),
    }
    if meta is not None and not meta.empty:
        scored = meta.loc[mask].copy()
        scored["y_pred"] = y_pred[mask]
        scored["y_true"] = y_true[mask]
        for col in ("split", "exercise", "camera"):
            if col in scored.columns:
                result[f"by_{col}"] = slice_metrics_by(scored, "y_pred", "y_true", col)
    return result


def _split_xy(frame_table: pd.DataFrame, split: str) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    subset = frame_table[frame_table["split"] == split].reset_index(drop=True)
    return matrices_from_frame_table(subset)


def train_eval_baseline_suite(
    frame_table: pd.DataFrame,
    *,
    seed: int = 42,
    models: list[str] | None = None,
    mlp_kwargs: dict[str, Any] | None = None,
    gbr_kwargs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Train selected baselines on train subjects; evaluate on test (and calibration).

    Always includes the geometric (no-learning) baseline metrics.
    """
    models = models or ["geometric", "mlp", "gbr"]
    mlp_kwargs = mlp_kwargs or {}
    gbr_kwargs = gbr_kwargs or {}

    # Leakage guard: no subject appears in more than one split label within the table.
    split_map: dict[str, set[str]] = {}
    for split_name, group in frame_table.groupby("split"):
        split_map[str(split_name)] = set(group["subject"].astype(str))
    train_s = split_map.get("train", set())
    cal_s = split_map.get("calibration", set())
    test_s = split_map.get("test", set())
    if train_s & cal_s or train_s & test_s or cal_s & test_s:
        raise AssertionError("Subject leakage in frame_table splits")

    report: dict[str, Any] = {
        "seed": seed,
        "n_rows": int(len(frame_table)),
        "n_train_subjects": len(train_s),
        "n_calibration_subjects": len(cal_s),
        "n_test_subjects": len(test_s),
        "feature_columns": list(FEATURE_COLUMNS),
        "models": {},
    }

    if "geometric" in models:
        report["models"]["geometric"] = geometric_baseline_metrics(frame_table)

    x_train, y_train, _meta_train = _split_xy(frame_table, "train")
    if x_train.shape[0] == 0:
        report["warning"] = "no_train_rows"
        return report

    predictors: dict[str, Callable[[np.ndarray], np.ndarray]] = {}

    if "mlp" in models:
        mlp = train_mlp_baseline(
            x_train,
            y_train,
            feature_names=list(FEATURE_COLUMNS),
            seed=seed,
            **mlp_kwargs,
        )
        predictors["mlp"] = mlp.predict
        report["models"]["mlp"] = {"params": mlp_params(mlp), "splits": {}}

    if "gbr" in models:
        gbr = train_gbr_baseline(
            x_train,
            y_train,
            feature_names=list(FEATURE_COLUMNS),
            seed=seed,
            **gbr_kwargs,
        )
        predictors["gbr"] = gbr.predict
        report["models"]["gbr"] = {"params": gbr_params(gbr), "splits": {}}

    for model_name, predict_fn in predictors.items():
        for split_name in ("train", "calibration", "test"):
            x, y, meta = _split_xy(frame_table, split_name)
            if x.shape[0] == 0:
                report["models"][model_name]["splits"][split_name] = {"n": 0, "mae": None, "rmse": None}
                continue
            pred = predict_fn(x)
            report["models"][model_name]["splits"][split_name] = evaluate_predictions(y, pred, meta)

    return report
