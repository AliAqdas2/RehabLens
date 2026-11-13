"""Unified Trainer resume and seed-loss reproducibility tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import torch

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.features.matrix import FEATURE_COLUMNS
from rehablens_ml.training.config import load_experiment_config
from rehablens_ml.training.trainer import Trainer


def _tiny_batches(seed: int = 0):
    rng = np.random.default_rng(seed)
    rows = []
    for subject, split in [
        ("subject01", "train"),
        ("subject02", "train"),
        ("subject00", "test"),
        ("subject03", "calibration"),
    ]:
        for i in range(24):
            target = 90.0 + 0.2 * i + float(rng.normal(0, 0.05))
            row = {
                "subject": subject,
                "exercise": "01",
                "camera": 2,
                "frame_index": i,
                "split": split,
                "target_kind": "knee_angle",
                "target_deg": target,
            }
            for col in FEATURE_COLUMNS:
                if col.endswith("_vis"):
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
                    row[col] = float(i) * 0.01
            rows.append(row)
    frames = pd.DataFrame(rows)
    return build_windows_from_frame_table(frames, window_size=8)


def test_trainer_resume_continues_epochs(tmp_path: Path) -> None:
    batches = _tiny_batches()
    cfg = load_experiment_config(
        {
            "experiment_id": "resume_unit",
            "seed": 0,
            "model_name": "temporal",
            "epochs": 2,
            "batch_size": 16,
            "window_size": 8,
            "device": "cpu",
            "model": {"hidden": 8, "emb_dim": 2, "dropout": 0.0},
            "resume": False,
        }
    )
    trainer = Trainer(cfg, artifact_root=tmp_path)
    result1 = trainer.run(train_batch=batches["train"], batches=batches)
    assert result1.final_epoch == 2
    assert result1.epochs_trained == 2
    assert Path(result1.checkpoint_path).is_file()

    cfg_resume = load_experiment_config(
        {
            "experiment_id": "resume_unit",
            "seed": 0,
            "model_name": "temporal",
            "epochs": 4,
            "batch_size": 16,
            "window_size": 8,
            "device": "cpu",
            "model": {"hidden": 8, "emb_dim": 2, "dropout": 0.0},
            "resume": True,
        }
    )
    trainer2 = Trainer(cfg_resume, artifact_root=tmp_path)
    result2 = trainer2.run(train_batch=batches["train"], batches=batches)
    assert result2.resumed_from_epoch == 2
    assert result2.final_epoch == 4
    assert result2.epochs_trained == 2
    assert len(result2.history) == 4


def test_same_seed_matching_loss_curve(tmp_path: Path) -> None:
    batches = _tiny_batches(seed=1)

    def run_once(exp_id: str) -> list[float]:
        torch.manual_seed(123)
        np.random.seed(123)
        cfg = load_experiment_config(
            {
                "experiment_id": exp_id,
                "seed": 123,
                "model_name": "temporal",
                "epochs": 2,
                "batch_size": 16,
                "window_size": 8,
                "device": "cpu",
                "model": {"hidden": 8, "emb_dim": 2, "dropout": 0.0},
            }
        )
        result = Trainer(cfg, artifact_root=tmp_path).run(
            train_batch=batches["train"],
            batches=batches,
        )
        return [row["train_loss"] for row in result.history]

    a = run_once("seed_a")
    b = run_once("seed_b")
    assert len(a) == len(b) == 2
    assert np.allclose(a, b, rtol=0, atol=1e-5)
