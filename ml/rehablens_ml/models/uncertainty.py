"""Uncertainty losses and interval helpers for temporal angle models."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F


@dataclass(frozen=True)
class IntervalPrediction:
    mu: np.ndarray
    lower: np.ndarray
    upper: np.ndarray

    @property
    def width(self) -> np.ndarray:
        return self.upper - self.lower


def asymmetric_interval_loss(
    y: torch.Tensor,
    mu: torch.Tensor,
    lo: torch.Tensor,
    hi: torch.Tensor,
    *,
    mae_weight: float = 1.0,
    cover_weight: float = 0.2,
) -> torch.Tensor:
    """
    Point MAE plus a soft coverage penalty on [mu-lo, mu+hi].

    This is a Stage 05 starter uncertainty objective; Stage 07 may replace it
    with calibrated conformal intervals.
    """
    mae = torch.mean(torch.abs(mu - y))
    lower = mu - lo
    upper = mu + hi
    below = F.relu(lower - y)
    above = F.relu(y - upper)
    cover = torch.mean(below + above)
    width_pen = 0.01 * torch.mean(lo + hi)
    return mae_weight * mae + cover_weight * cover + width_pen


def pinball_loss(y: torch.Tensor, q_hat: torch.Tensor, quantile: float) -> torch.Tensor:
    """Standard pinball / quantile regression loss."""
    if not 0.0 < quantile < 1.0:
        raise ValueError("quantile must be in (0, 1)")
    err = y - q_hat
    return torch.mean(torch.maximum(quantile * err, (quantile - 1.0) * err))


def intervals_from_model_outputs(
    mu: np.ndarray | torch.Tensor,
    lo: np.ndarray | torch.Tensor,
    hi: np.ndarray | torch.Tensor,
) -> IntervalPrediction:
    mu_np = _as_numpy(mu)
    lo_np = _as_numpy(lo)
    hi_np = _as_numpy(hi)
    return IntervalPrediction(mu=mu_np, lower=mu_np - lo_np, upper=mu_np + hi_np)


def residual_error_correlation(
    abs_error: np.ndarray,
    uncertainty_score: np.ndarray,
) -> float:
    """Pearson correlation between |error| and an uncertainty score (basic check)."""
    abs_error = np.asarray(abs_error, dtype=np.float64)
    uncertainty_score = np.asarray(uncertainty_score, dtype=np.float64)
    mask = np.isfinite(abs_error) & np.isfinite(uncertainty_score)
    if mask.sum() < 3:
        return float("nan")
    a = abs_error[mask]
    u = uncertainty_score[mask]
    if np.allclose(a.std(), 0) or np.allclose(u.std(), 0):
        return float("nan")
    return float(np.corrcoef(a, u)[0, 1])


def _as_numpy(value: np.ndarray | torch.Tensor) -> np.ndarray:
    if isinstance(value, torch.Tensor):
        return value.detach().cpu().numpy().astype(np.float64)
    return np.asarray(value, dtype=np.float64)
