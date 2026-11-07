"""Gradient boosting angle regressor baseline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor


@dataclass
class GradientBoostingBaseline:
    """Fitted GBR for angle regression."""

    model: GradientBoostingRegressor
    feature_names: list[str]
    seed: int

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(self.model.predict(np.asarray(x, dtype=np.float64)), dtype=np.float64)


def train_gbr_baseline(
    x_train: np.ndarray,
    y_train: np.ndarray,
    *,
    feature_names: list[str],
    seed: int = 42,
    n_estimators: int = 200,
    max_depth: int = 3,
    learning_rate: float = 0.05,
) -> GradientBoostingBaseline:
    model = GradientBoostingRegressor(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        random_state=seed,
    )
    model.fit(np.asarray(x_train, dtype=np.float64), np.asarray(y_train, dtype=np.float64))
    return GradientBoostingBaseline(model=model, feature_names=list(feature_names), seed=seed)


def gbr_params(baseline: GradientBoostingBaseline) -> dict[str, Any]:
    return {
        "type": "gbr",
        "seed": baseline.seed,
        "n_estimators": int(baseline.model.n_estimators),
        "max_depth": int(baseline.model.max_depth),
        "learning_rate": float(baseline.model.learning_rate),
        "n_features": len(baseline.feature_names),
    }
