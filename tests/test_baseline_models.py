"""Baseline MLP/GBR training smoke tests on synthetic pose features."""

from __future__ import annotations

import numpy as np
import pandas as pd

from rehablens_ml.dataset.splits import make_subject_splits
from rehablens_ml.features.matrix import FEATURE_COLUMNS, build_feature_matrix
from rehablens_ml.models.evaluate import train_eval_baseline_suite


def _synthetic_frames(n_per_subject: int = 40) -> pd.DataFrame:
    rows = []
    subjects = [f"subject{i:02d}" for i in range(6)]
    rng = np.random.default_rng(0)
    for subject in subjects:
        for frame_i in range(n_per_subject):
            # Simple monotone mapping: target ~ 90 + 30*j1_y_norm proxy via raw coords
            j1y = float(rng.uniform(0.2, 1.5))
            target = 90.0 + 40.0 * j1y + float(rng.normal(0, 1.0))
            rows.append(
                {
                    "subject": subject,
                    "exercise": "01",
                    "camera": int(rng.integers(0, 3)),
                    "frame_index": frame_i,
                    "chain": "lower",
                    "side": "left",
                    "posture": "seated",
                    "target_kind": "knee_angle",
                    "target_deg": target,
                    "p2d_j0_x": 0.0,
                    "p2d_j0_y": 0.0,
                    "p2d_j1_x": 1.0,
                    "p2d_j1_y": j1y,
                    "p2d_j2_x": 1.0,
                    "p2d_j2_y": j1y + 0.8,
                }
            )
    return pd.DataFrame(rows)


def test_baseline_suite_runs_without_leakage() -> None:
    frames = _synthetic_frames()
    splits = make_subject_splits(sorted(frames["subject"].unique()), seed=42)
    table = build_feature_matrix(frames, splits=splits, feature_source="gt2d")
    assert set(FEATURE_COLUMNS).issubset(table.columns)
    report = train_eval_baseline_suite(
        table,
        seed=42,
        models=["geometric", "mlp", "gbr"],
        mlp_kwargs={"hidden_layer_sizes": (32,), "max_iter": 80},
        gbr_kwargs={"n_estimators": 30, "max_depth": 2},
    )
    assert report["n_train_subjects"] >= 1
    assert report["n_test_subjects"] >= 1
    assert report["models"]["geometric"]["n"] > 0
    assert report["models"]["mlp"]["splits"]["test"]["n"] > 0
    assert report["models"]["gbr"]["splits"]["test"]["mae"] is not None
    # Learned models should beat (or at least be finite vs) noise on this synthetic map.
    assert report["models"]["gbr"]["splits"]["test"]["mae"] < 25.0
