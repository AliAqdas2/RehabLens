"""Synthetic integration tests for the Stage 07 evaluation runner."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import torch

from rehablens_ml.data.window_dataset import WindowBatch
from rehablens_ml.eval.runner import evaluate_temporal_predictions, view_recommendation_proxy
from rehablens_ml.models.temporal import TemporalAngleRegressor


def _toy_batch(
    *,
    subjects: list[str],
    n: int,
    seed: int,
    cameras: list[int] | None = None,
) -> WindowBatch:
    rng = np.random.default_rng(seed)
    cameras = cameras or [2]
    t, f = 8, 4
    features = rng.normal(size=(n, t, f)).astype(np.float32)
    targets = rng.normal(loc=30.0, scale=5.0, size=(n,)).astype(np.float32)
    meta = pd.DataFrame(
        {
            "subject": [subjects[i % len(subjects)] for i in range(n)],
            "exercise": [["01", "04", "05"][i % 3] for i in range(n)],
            "camera": [cameras[i % len(cameras)] for i in range(n)],
            "frame_index": list(range(n)),
            "split": ["calibration"] * n,
            "target_kind": ["knee"] * n,
            "window_start": list(range(n)),
            "window_end": list(range(n)),
        }
    )
    return WindowBatch(
        features=features,
        targets=targets,
        chain_id=np.zeros((n,), dtype=np.int64),
        side_id=np.zeros((n,), dtype=np.int64),
        posture_id=np.zeros((n,), dtype=np.int64),
        camera_id=np.asarray([cameras[i % len(cameras)] for i in range(n)], dtype=np.int64),
        meta=meta,
    )


def test_evaluate_temporal_predictions_refuses_subject_leakage() -> None:
    cal = _toy_batch(subjects=["subject01"], n=16, seed=1)
    test = _toy_batch(subjects=["subject01"], n=16, seed=2)  # leak
    model = TemporalAngleRegressor(n_features=4, hidden=8, emb_dim=4)
    with pytest.raises(AssertionError, match="leakage"):
        evaluate_temporal_predictions(
            {"calibration": cal, "test": test, "train": _toy_batch(subjects=["subject00"], n=8, seed=0)},
            model,
            device="cpu",
        )


def test_evaluate_temporal_predictions_on_toy_model() -> None:
    train = _toy_batch(subjects=["subject00"], n=24, seed=0)
    cal = _toy_batch(subjects=["subject01"], n=24, seed=1)
    test = _toy_batch(subjects=["subject02"], n=24, seed=2)
    # Align split labels in meta for clarity.
    train.meta["split"] = "train"
    cal.meta["split"] = "calibration"
    test.meta["split"] = "test"

    torch.manual_seed(0)
    model = TemporalAngleRegressor(n_features=4, hidden=8, emb_dim=4)
    report = evaluate_temporal_predictions(
        {"train": train, "calibration": cal, "test": test},
        model,
        device="cpu",
        coverages=(0.8, 1.0),
        conformal_levels=(0.9,),
    )
    assert report["protocol"]["threshold_fit_split"] == "calibration"
    assert report["full_coverage_test_mae"]["n"] == 24
    assert report["selective"]["n_points"] == 2
    assert "0.9" in report["intervals"]["conformal"]["levels"]
    assert report["view_recommendation_proxy"]["enabled"] is False


def test_view_recommendation_proxy_multi_camera() -> None:
    frame = pd.DataFrame(
        {
            "subject": ["s1", "s1", "s1", "s1"],
            "exercise": ["01", "01", "01", "01"],
            "camera": [0, 0, 2, 2],
            "uncertainty_score": [5.0, 5.0, 0.1, 0.1],
        }
    )
    result = view_recommendation_proxy(frame, threshold=1.0)
    assert result["enabled"] is True
    assert result["n_abstained_multi_cam_sessions"] == 1
    assert result["n_reposition_would_accept"] == 1
