"""Temporal model shapes, uncertainty helpers, and abstention scoring."""

from __future__ import annotations

import numpy as np
import pytest
import torch

from rehablens_ml.models.temporal import TemporalAngleRegressor
from rehablens_ml.models.uncertainty import (
    asymmetric_interval_loss,
    intervals_from_model_outputs,
    pinball_loss,
    residual_error_correlation,
)
from rehablens_ml.selective.scoring import AbstentionScorer, score_interval_width


def test_temporal_forward_shapes() -> None:
    model = TemporalAngleRegressor(n_features=13, hidden=32, emb_dim=4)
    batch = 5
    t = 16
    x = torch.randn(batch, t, 13)
    chain = torch.zeros(batch, dtype=torch.long)
    side = torch.ones(batch, dtype=torch.long)
    posture = torch.zeros(batch, dtype=torch.long)
    mu, lo, hi = model(x, chain, side, posture)
    assert mu.shape == (batch,)
    assert lo.shape == (batch,)
    assert hi.shape == (batch,)
    assert torch.all(lo > 0)
    assert torch.all(hi > 0)
    assert model.count_parameters() < 200_000


def test_asymmetric_interval_loss_finite() -> None:
    y = torch.tensor([90.0, 100.0])
    mu = torch.tensor([91.0, 98.0])
    lo = torch.tensor([2.0, 2.0])
    hi = torch.tensor([2.0, 2.0])
    loss = asymmetric_interval_loss(y, mu, lo, hi)
    assert torch.isfinite(loss)


def test_pinball_and_intervals() -> None:
    y = torch.tensor([1.0, 2.0, 3.0])
    q = torch.tensor([0.5, 2.0, 4.0])
    loss = pinball_loss(y, q, 0.5)
    assert torch.isfinite(loss)
    intervals = intervals_from_model_outputs(
        np.array([10.0, 20.0]),
        np.array([1.0, 2.0]),
        np.array([3.0, 4.0]),
    )
    assert np.allclose(intervals.lower, [9.0, 18.0])
    assert np.allclose(intervals.upper, [13.0, 24.0])
    assert np.allclose(intervals.width, [4.0, 6.0])


def test_uncertainty_error_correlation_and_abstention() -> None:
    abs_err = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    scores = np.array([0.5, 1.0, 1.5, 2.0, 2.5])
    corr = residual_error_correlation(abs_err, scores)
    assert corr == pytest.approx(1.0)

    widths = score_interval_width(np.array([0.0, 0.0, 0.0]), np.array([1.0, 3.0, 5.0]))
    scorer = AbstentionScorer()
    thr = scorer.fit_threshold_for_coverage(widths, target_coverage=0.67)
    decision = scorer.decide(widths)
    assert thr > 0
    assert decision.abstain.dtype == bool
    assert 0.0 <= decision.coverage <= 1.0
