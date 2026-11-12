"""Train/eval helpers for the Stage 05 temporal angle regressor."""

from __future__ import annotations

from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader

from rehablens_ml.data.window_dataset import WindowBatch, WindowDataset
from rehablens_ml.models.evaluate import evaluate_predictions
from rehablens_ml.models.temporal import TemporalAngleRegressor, build_temporal_model
from rehablens_ml.models.uncertainty import (
    asymmetric_interval_loss,
    intervals_from_model_outputs,
    residual_error_correlation,
)
from rehablens_ml.selective.scoring import AbstentionScorer, score_residual_proxy


def _device(requested: str | None = None) -> torch.device:
    if requested:
        return torch.device(requested)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _predict_batch(
    model: TemporalAngleRegressor,
    batch: WindowBatch,
    device: torch.device,
    batch_size: int = 512,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if batch.n_windows == 0:
        return (
            np.zeros((0,), dtype=np.float64),
            np.zeros((0,), dtype=np.float64),
            np.zeros((0,), dtype=np.float64),
        )
    loader = DataLoader(WindowDataset(batch), batch_size=batch_size, shuffle=False)
    mus: list[np.ndarray] = []
    los: list[np.ndarray] = []
    his: list[np.ndarray] = []
    model.eval()
    with torch.no_grad():
        for item in loader:
            feats = item["features"].to(device)
            chain = item["chain_id"].to(device)
            side = item["side_id"].to(device)
            posture = item["posture_id"].to(device)
            mu, lo, hi = model(feats, chain, side, posture)
            mus.append(mu.cpu().numpy())
            los.append(lo.cpu().numpy())
            his.append(hi.cpu().numpy())
    return (
        np.concatenate(mus).astype(np.float64),
        np.concatenate(los).astype(np.float64),
        np.concatenate(his).astype(np.float64),
    )


def train_temporal_regressor(
    train_batch: WindowBatch,
    *,
    seed: int = 42,
    epochs: int = 20,
    batch_size: int = 256,
    lr: float = 1e-3,
    weight_decay: float = 1e-4,
    model_config: dict[str, Any] | None = None,
    device: str | None = None,
) -> TemporalAngleRegressor:
    if train_batch.n_windows == 0:
        raise ValueError("train_batch is empty")
    torch.manual_seed(seed)
    np.random.seed(seed)
    dev = _device(device)
    cfg = dict(model_config or {})
    cfg.setdefault("n_features", train_batch.n_features)
    model = build_temporal_model(cfg).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    loader = DataLoader(WindowDataset(train_batch), batch_size=batch_size, shuffle=True)

    model.train()
    for _epoch in range(epochs):
        for item in loader:
            feats = item["features"].to(dev)
            y = item["target"].to(dev)
            chain = item["chain_id"].to(dev)
            side = item["side_id"].to(dev)
            posture = item["posture_id"].to(dev)
            mu, lo, hi = model(feats, chain, side, posture)
            loss = asymmetric_interval_loss(y, mu, lo, hi)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
    return model


def evaluate_temporal_model(
    model: TemporalAngleRegressor,
    batches: dict[str, WindowBatch],
    *,
    device: str | None = None,
    abstain_coverage: float = 0.8,
) -> dict[str, Any]:
    dev = _device(device)
    model = model.to(dev)
    report: dict[str, Any] = {"splits": {}, "selective": {}, "uncertainty": {}}

    preds: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
    for split_name, batch in batches.items():
        mu, lo, hi = _predict_batch(model, batch, dev)
        preds[split_name] = (mu, lo, hi)
        metrics = evaluate_predictions(batch.targets, mu, batch.meta)
        intervals = intervals_from_model_outputs(mu, lo, hi)
        metrics["mean_interval_width"] = (
            float(np.mean(intervals.width)) if len(intervals.width) else None
        )
        report["splits"][split_name] = metrics

    # Fit abstention threshold on calibration uncertainty; apply to test.
    if batches.get("calibration") and batches["calibration"].n_windows > 0:
        cal_mu, cal_lo, cal_hi = preds["calibration"]
        cal_scores = score_residual_proxy(cal_lo, cal_hi)
        scorer = AbstentionScorer()
        threshold = scorer.fit_threshold_for_coverage(cal_scores, target_coverage=abstain_coverage)
        report["selective"]["threshold"] = threshold
        report["selective"]["target_coverage"] = abstain_coverage

        cal_err = np.abs(cal_mu - batches["calibration"].targets)
        report["uncertainty"]["calibration_error_score_corr"] = residual_error_correlation(
            cal_err, cal_scores
        )

        if batches.get("test") and batches["test"].n_windows > 0:
            te_mu, te_lo, te_hi = preds["test"]
            te_scores = score_residual_proxy(te_lo, te_hi)
            decision = scorer.decide(te_scores)
            accepted = ~decision.abstain
            if accepted.any():
                meta_acc = (
                    batches["test"]
                    .meta.reset_index(drop=True)
                    .loc[np.asarray(accepted, dtype=bool)]
                    .reset_index(drop=True)
                )
                sel = evaluate_predictions(
                    batches["test"].targets[accepted],
                    te_mu[accepted],
                    meta_acc,
                )
            else:
                sel = {"n": 0, "mae": None, "rmse": None}
            report["selective"]["test"] = {
                "abstention_rate": decision.abstention_rate,
                "empirical_coverage": decision.coverage,
                "accepted_metrics": sel,
            }

    return report
