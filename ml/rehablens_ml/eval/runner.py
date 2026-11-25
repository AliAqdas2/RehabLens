"""End-to-end offline evaluation protocol (subject-held-out)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from rehablens_ml.data.window_dataset import WindowBatch
from rehablens_ml.eval.calibration import evaluate_conformal_intervals, interval_coverage
from rehablens_ml.eval.metrics import (
    assert_subjects_disjoint,
    regression_metrics,
    slice_regression_metrics,
    summarize_prediction_table,
)
from rehablens_ml.eval.selective import risk_coverage_curve, summarize_risk_coverage
from rehablens_ml.features.matrix import geometric_baseline_metrics
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.temporal import TemporalAngleRegressor, build_temporal_model
from rehablens_ml.models.train_temporal import _predict_batch, train_temporal_regressor
from rehablens_ml.models.uncertainty import intervals_from_model_outputs
from rehablens_ml.selective.scoring import score_residual_proxy
from rehablens_ml.training.checkpointing import load_checkpoint

logger = get_logger(__name__)


def _subjects_from_batch(batch: WindowBatch) -> list[str]:
    if batch.meta.empty or "subject" not in batch.meta.columns:
        return []
    return sorted({str(s) for s in batch.meta["subject"].tolist()})


def _prediction_frame(
    batch: WindowBatch,
    mu: np.ndarray,
    lo: np.ndarray,
    hi: np.ndarray,
) -> pd.DataFrame:
    intervals = intervals_from_model_outputs(mu, lo, hi)
    frame = batch.meta.reset_index(drop=True).copy()
    frame["y_true"] = batch.targets.astype(np.float64)
    frame["y_pred"] = mu.astype(np.float64)
    frame["lower"] = intervals.lower
    frame["upper"] = intervals.upper
    frame["uncertainty_score"] = score_residual_proxy(lo, hi)
    frame["posture_id"] = batch.posture_id.astype(np.int64)
    frame["chain_id"] = batch.chain_id.astype(np.int64)
    return frame


def view_recommendation_proxy(test_frame: pd.DataFrame, *, threshold: float) -> dict[str, Any]:
    """
    Lab-only multi-view analysis.

    For sessions where the evaluated camera abstains, check whether another
    camera on the same (subject, exercise) would have been accepted under the
    same calibration-fitted threshold.
    """
    required = {"subject", "exercise", "camera", "uncertainty_score"}
    if test_frame.empty or not required.issubset(test_frame.columns):
        return {"enabled": False, "reason": "missing_columns_or_empty"}

    cams = sorted({int(c) for c in test_frame["camera"].tolist()})
    if len(cams) < 2:
        return {
            "enabled": False,
            "reason": "single_camera_eval",
            "cameras": cams,
            "note": "Re-run with multiple cameras to estimate reposition benefit.",
        }

    # Aggregate mean score per session-camera, then ask: if primary abstains,
    # does any sibling camera accept?
    session_cols = ["subject", "exercise", "camera"]
    agg = (
        test_frame.groupby(session_cols, sort=False)["uncertainty_score"]
        .mean()
        .reset_index()
    )
    accepted = agg["uncertainty_score"] <= float(threshold)
    agg["accept"] = accepted

    improved = 0
    abstained_sessions = 0
    for (subject, exercise), group in agg.groupby(["subject", "exercise"], sort=False):
        if len(group) < 2:
            continue
        # Use the worst (highest score) camera as the "phone view" proxy when abstaining.
        worst = group.loc[group["uncertainty_score"].idxmax()]
        if bool(worst["accept"]):
            continue
        abstained_sessions += 1
        siblings = group[group["camera"] != worst["camera"]]
        if siblings["accept"].any():
            improved += 1

    rate = float(improved / abstained_sessions) if abstained_sessions else None
    return {
        "enabled": True,
        "cameras": cams,
        "n_abstained_multi_cam_sessions": abstained_sessions,
        "n_reposition_would_accept": improved,
        "reposition_rescue_rate": rate,
    }


def evaluate_temporal_predictions(
    batches: dict[str, WindowBatch],
    model: TemporalAngleRegressor,
    *,
    device: str | None = None,
    coverages: tuple[float, ...] = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
    conformal_levels: tuple[float, ...] = (0.8, 0.9),
    frame_table: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """
    Full Stage 07 evaluation for a temporal model.

    Thresholds / conformal quantiles are fit on calibration only; accuracy and
    selective curves are reported on test.
    """
    train_batch = batches.get("train")
    split_subjects = {
        "train": _subjects_from_batch(train_batch) if train_batch is not None else [],
        "calibration": _subjects_from_batch(batches["calibration"]),
        "test": _subjects_from_batch(batches["test"]),
    }
    assert_subjects_disjoint(split_subjects)

    if batches["calibration"].n_windows == 0 or batches["test"].n_windows == 0:
        raise ValueError("calibration and test batches must be non-empty for Stage 07 eval")

    dev = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    model = model.to(dev)

    cal_mu, cal_lo, cal_hi = _predict_batch(model, batches["calibration"], dev)
    te_mu, te_lo, te_hi = _predict_batch(model, batches["test"], dev)

    cal_frame = _prediction_frame(batches["calibration"], cal_mu, cal_lo, cal_hi)
    te_frame = _prediction_frame(batches["test"], te_mu, te_lo, te_hi)

    accuracy = {
        "calibration": summarize_prediction_table(cal_frame),
        "test": summarize_prediction_table(te_frame),
    }
    # Explicit exercise / camera slices on test for the report.
    accuracy["test"]["by_exercise"] = slice_regression_metrics(
        te_frame["y_true"], te_frame["y_pred"], te_frame["exercise"]
    )
    if "camera" in te_frame.columns:
        accuracy["test"]["by_camera"] = slice_regression_metrics(
            te_frame["y_true"], te_frame["y_pred"], te_frame["camera"]
        )
    if "posture" in te_frame.columns:
        accuracy["test"]["by_posture"] = slice_regression_metrics(
            te_frame["y_true"], te_frame["y_pred"], te_frame["posture"]
        )
    elif "posture_id" in te_frame.columns:
        accuracy["test"]["by_posture_id"] = slice_regression_metrics(
            te_frame["y_true"], te_frame["y_pred"], te_frame["posture_id"]
        )

    curve = risk_coverage_curve(
        te_frame["y_true"].to_numpy(),
        te_frame["y_pred"].to_numpy(),
        te_frame["uncertainty_score"].to_numpy(),
        calibration_scores=cal_frame["uncertainty_score"].to_numpy(),
        coverages=coverages,
    )
    selective = summarize_risk_coverage(curve)

    # Raw model intervals on test (pre-conformal).
    raw_interval = interval_coverage(
        te_frame["y_true"],
        te_frame["lower"],
        te_frame["upper"],
        nominal_coverage=0.9,
    )

    conformal = evaluate_conformal_intervals(
        cal_frame["y_true"],
        cal_frame["y_pred"],
        te_frame["y_true"],
        te_frame["y_pred"],
        nominal_levels=conformal_levels,
    )

    # Use coverage=0.8 threshold for view proxy when available.
    threshold_80 = next((p.threshold for p in curve if abs(p.target_coverage - 0.8) < 1e-9), None)
    view_proxy = (
        view_recommendation_proxy(te_frame, threshold=threshold_80)
        if threshold_80 is not None and np.isfinite(threshold_80)
        else {"enabled": False, "reason": "no_threshold"}
    )

    geometric = None
    if frame_table is not None and not frame_table.empty:
        geometric = geometric_baseline_metrics(frame_table)

    report: dict[str, Any] = {
        "protocol": {
            "splits": {k: list(v) for k, v in split_subjects.items()},
            "n_calibration": int(batches["calibration"].n_windows),
            "n_test": int(batches["test"].n_windows),
            "threshold_fit_split": "calibration",
            "metrics_split": "test",
        },
        "accuracy": accuracy,
        "selective": selective,
        "intervals": {
            "raw_model_nominal_0.9": raw_interval.to_dict(),
            "conformal": conformal,
        },
        "view_recommendation_proxy": view_proxy,
        "geometric_baseline": geometric,
        "full_coverage_test_mae": regression_metrics(
            te_frame["y_true"], te_frame["y_pred"]
        ).to_dict(),
    }
    return report


def load_or_train_temporal(
    batches: dict[str, WindowBatch],
    *,
    checkpoint_path: Path | None,
    seed: int = 42,
    epochs: int = 25,
    batch_size: int = 256,
    lr: float = 1e-3,
    weight_decay: float = 1e-4,
    model_config: dict[str, Any] | None = None,
    device: str | None = None,
) -> tuple[TemporalAngleRegressor, dict[str, Any]]:
    """Load ``last.ckpt`` when present; otherwise train a fresh temporal model."""
    meta: dict[str, Any] = {"source": None, "checkpoint": None}
    if checkpoint_path is not None and Path(checkpoint_path).is_file():
        loaded = load_checkpoint(Path(checkpoint_path), map_location="cpu")
        cfg = dict(model_config or {})
        cfg.update(dict(loaded.config.get("model") or {}))
        cfg.setdefault("n_features", batches["train"].n_features if batches["train"].n_windows else batches["test"].n_features)
        model = build_temporal_model(cfg)
        model.load_state_dict(loaded.model_state)
        meta["source"] = "checkpoint"
        meta["checkpoint"] = Path(checkpoint_path).name
        meta["experiment_id"] = loaded.experiment_id
        meta["epoch"] = loaded.epoch
        logger.info("Loaded temporal checkpoint name=%s epoch=%s", Path(checkpoint_path).name, loaded.epoch)
        return model, meta

    if batches["train"].n_windows == 0:
        raise FileNotFoundError(
            "checkpoint missing and train batch empty; cannot train for evaluation"
        )
    model = train_temporal_regressor(
        batches["train"],
        seed=seed,
        epochs=epochs,
        batch_size=batch_size,
        lr=lr,
        weight_decay=weight_decay,
        model_config=model_config,
        device=device,
    )
    meta["source"] = "trained"
    meta["epochs"] = epochs
    logger.info("Trained temporal model for evaluation epochs=%s", epochs)
    return model, meta


def write_evaluation_report(report: dict[str, Any], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
