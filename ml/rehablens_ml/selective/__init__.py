"""Selective prediction / abstention interfaces."""

from rehablens_ml.selective.scoring import (
    AbstentionDecision,
    AbstentionScorer,
    score_interval_width,
    score_residual_proxy,
)

__all__ = [
    "AbstentionDecision",
    "AbstentionScorer",
    "score_interval_width",
    "score_residual_proxy",
]
