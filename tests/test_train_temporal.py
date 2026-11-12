"""Smoke test for temporal train/eval loop on synthetic windows."""

from __future__ import annotations

import numpy as np
import pandas as pd

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.features.matrix import FEATURE_COLUMNS
from rehablens_ml.models.train_temporal import evaluate_temporal_model, train_temporal_regressor


def _frames(n_subjects: int = 6, n_frames: int = 40) -> pd.DataFrame:
    rows = []
    splits = {
        0: "test",
        1: "train",
        2: "train",
        3: "train",
        4: "calibration",
        5: "train",
    }
    rng = np.random.default_rng(0)
    for s in range(n_subjects):
        subject = f"subject{s:02d}"
        for i in range(n_frames):
            j1y = 0.3 + 0.02 * i + float(rng.normal(0, 0.01))
            target = 90.0 + 30.0 * j1y
            row = {
                "subject": subject,
                "exercise": "01",
                "camera": 2,
                "frame_index": i,
                "split": splits[s],
                "target_kind": "knee_angle",
                "target_deg": target,
            }
            for col in FEATURE_COLUMNS:
                if col == "pose_j1_y":
                    row[col] = j1y
                elif col.endswith("_vis"):
                    row[col] = 1.0
                elif col == "chain_id":
                    row[col] = 0.0
                elif col == "side_id":
                    row[col] = 0.0
                elif col == "posture_id":
                    row[col] = 0.0
                elif col == "camera_id":
                    row[col] = 2.0
                else:
                    row[col] = 0.0
            rows.append(row)
    return pd.DataFrame(rows)


def test_train_temporal_smoke_cpu() -> None:
    frames = _frames()
    batches = build_windows_from_frame_table(frames, window_size=8)
    assert batches["train"].n_windows > 0
    model = train_temporal_regressor(
        batches["train"],
        seed=0,
        epochs=3,
        batch_size=32,
        model_config={"hidden": 16, "emb_dim": 4, "dropout": 0.0},
        device="cpu",
    )
    report = evaluate_temporal_model(model, batches, device="cpu", abstain_coverage=0.8)
    assert report["splits"]["test"]["n"] > 0
    assert report["splits"]["test"]["mae"] is not None
    assert "threshold" in report["selective"]
