"""Abstention scoring hooks for selective assessment (Stage 07 wraps conformal)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


@dataclass(frozen=True)
class AbstentionDecision:
    """Per-sample selective decision."""

    scores: np.ndarray
    abstain: np.ndarray  # bool
    threshold: float
    coverage: float

    @property
    def abstention_rate(self) -> float:
        if len(self.abstain) == 0:
            return float("nan")
        return float(np.mean(self.abstain.astype(np.float64)))


def score_interval_width(lower: np.ndarray, upper: np.ndarray) -> np.ndarray:
    """Higher width ⇒ less confident ⇒ more likely to abstain."""
    lower = np.asarray(lower, dtype=np.float64)
    upper = np.asarray(upper, dtype=np.float64)
    return upper - lower


def score_residual_proxy(lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Proxy uncertainty from asymmetric half-widths."""
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    return 0.5 * (lo + hi)


class AbstentionScorer:
    """
    Threshold an uncertainty score to emit or abstain.

    Stage 07 may replace the threshold rule with conformal risk control; this
    class only defines the scoring/threshold interface.
    """

    def __init__(self, threshold: float | None = None) -> None:
        self.threshold = threshold

    def fit_threshold_for_coverage(
        self,
        scores: Iterable[float] | np.ndarray,
        *,
        target_coverage: float = 0.8,
    ) -> float:
        """
        Choose a score threshold so that approximately ``target_coverage`` of
        calibration scores fall below it (i.e. are accepted).
        """
        if not 0.0 < target_coverage <= 1.0:
            raise ValueError("target_coverage must be in (0, 1]")
        arr = np.asarray(list(scores), dtype=np.float64)
        arr = arr[np.isfinite(arr)]
        if arr.size == 0:
            raise ValueError("no finite scores to fit threshold")
        self.threshold = float(np.quantile(arr, target_coverage))
        return self.threshold

    def decide(self, scores: Iterable[float] | np.ndarray) -> AbstentionDecision:
        if self.threshold is None:
            raise RuntimeError("threshold is not set; call fit_threshold_for_coverage first")
        arr = np.asarray(list(scores), dtype=np.float64)
        abstain = ~np.isfinite(arr) | (arr > self.threshold)
        accepted = (~abstain).sum()
        coverage = float(accepted / len(arr)) if len(arr) else float("nan")
        return AbstentionDecision(
            scores=arr,
            abstain=abstain,
            threshold=float(self.threshold),
            coverage=coverage,
        )
