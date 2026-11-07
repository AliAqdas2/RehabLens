"""Sklearn MLP angle regressor baseline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


@dataclass
class MLPBaseline:
    """Fitted MLP + scaler for angle regression."""

    model: MLPRegressor
    scaler: StandardScaler
    feature_names: list[str]
    seed: int

    def predict(self, x: np.ndarray) -> np.ndarray:
        xs = self.scaler.transform(np.asarray(x, dtype=np.float64))
        return np.asarray(self.model.predict(xs), dtype=np.float64)


def train_mlp_baseline(
    x_train: np.ndarray,
    y_train: np.ndarray,
    *,
    feature_names: list[str],
    seed: int = 42,
    hidden_layer_sizes: tuple[int, ...] = (128, 64),
    max_iter: int = 300,
    alpha: float = 1e-4,
) -> MLPBaseline:
    scaler = StandardScaler()
    xs = scaler.fit_transform(np.asarray(x_train, dtype=np.float64))
    model = MLPRegressor(
        hidden_layer_sizes=hidden_layer_sizes,
        max_iter=max_iter,
        random_state=seed,
        alpha=alpha,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=20,
    )
    model.fit(xs, np.asarray(y_train, dtype=np.float64))
    return MLPBaseline(model=model, scaler=scaler, feature_names=list(feature_names), seed=seed)


def mlp_params(baseline: MLPBaseline) -> dict[str, Any]:
    return {
        "type": "mlp",
        "seed": baseline.seed,
        "hidden_layer_sizes": list(baseline.model.hidden_layer_sizes),
        "n_features": len(baseline.feature_names),
        "n_iter_": int(getattr(baseline.model, "n_iter_", -1)),
    }
