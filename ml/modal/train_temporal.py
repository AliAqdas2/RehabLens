"""
Modal training entrypoint for Stage 05 temporal angle regressor.

Uses the same Volume package + subject splits as Stage 04. No dataset URLs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import modal

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import ALL_SUBJECTS, make_subject_splits
from rehablens_ml.dataset.targets import INITIAL_EXERCISES
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.train_temporal import evaluate_temporal_model, train_temporal_regressor

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
PACKAGE_DIR = "uco_phyrehab_modal"

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

train_image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "numpy==1.26.4",
        "pandas==2.2.3",
        "scikit-learn==1.5.2",
        "pyyaml==6.0.2",
        "torch==2.4.1",
    )
    .add_local_python_source("rehablens_ml")
)


@app.function(
    image=train_image,
    volumes={MOUNT: volume},
    gpu="T4",
    memory=32768,
    timeout=60 * 90,
)
def train_temporal_job(
    *,
    smoke: bool = False,
    seed: int = 42,
    window_size: int = 16,
    epochs: int = 25,
    cameras: list[int] | None = None,
    subjects: list[str] | None = None,
    max_frames_per_clip: int | None = None,
) -> dict[str, Any]:
    cameras = cameras or [2]
    if smoke and subjects is None:
        subjects = [
            "subject01",
            "subject02",
            "subject03",
            "subject00",
            "subject04",
            "subject05",
        ]
        max_frames_per_clip = max_frames_per_clip or 120
        epochs = min(epochs, 8)

    splits = make_subject_splits(ALL_SUBJECTS, seed=seed, version="v1")
    package_root = Path(MOUNT) / PACKAGE_DIR
    raw = build_gt2d_frame_table(
        package_root,
        exercises=list(INITIAL_EXERCISES),
        cameras=cameras,
        subjects=subjects,
        max_frames_per_clip=max_frames_per_clip,
    )
    if raw.empty:
        raise RuntimeError("No GT2D frames available on Volume")

    frame_table = build_feature_matrix(raw, splits=splits, feature_source="gt2d")
    batches = build_windows_from_frame_table(frame_table, window_size=window_size)
    model = train_temporal_regressor(
        batches["train"],
        seed=seed,
        epochs=epochs,
        batch_size=256,
        lr=1e-3,
        weight_decay=1e-4,
        model_config={"hidden": 64, "emb_dim": 8, "dropout": 0.1},
        device="cuda",
    )
    eval_report = evaluate_temporal_model(model, batches, device="cuda", abstain_coverage=0.8)

    report: dict[str, Any] = {
        "config_name": "model_v1",
        "seed": seed,
        "feature_source": "gt2d",
        "window_size": window_size,
        "smoke": smoke,
        "cameras": cameras,
        "epochs": epochs,
        "n_train_windows": batches["train"].n_windows,
        "n_calibration_windows": batches["calibration"].n_windows,
        "n_test_windows": batches["test"].n_windows,
        "model_params": model.count_parameters(),
        "baseline_reference": {
            "geometric_mae": 5.971,
            "mlp_test_mae": 7.551,
            "gbr_test_mae": 8.847,
        },
        **eval_report,
    }

    out_dir = Path(MOUNT) / "artifacts" / "model_v1"
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = "smoke" if smoke else "full"
    metrics_path = out_dir / f"model_v1_gt2d_{tag}.json"
    metrics_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    import torch

    ckpt_path = out_dir / f"model_v1_gt2d_{tag}.pt"
    torch.save({"state_dict": model.state_dict(), "report_keys": list(report.keys())}, ckpt_path)
    volume.commit()

    test_mae = report.get("splits", {}).get("test", {}).get("mae")
    logger.info(
        "Temporal job done smoke=%s windows_train=%s test_mae=%s out=%s",
        smoke,
        batches["train"].n_windows,
        test_mae,
        metrics_path.name,
    )
    return {
        "status": "ok",
        "metrics_name": metrics_path.name,
        "checkpoint_name": ckpt_path.name,
        "n_train_windows": batches["train"].n_windows,
        "n_test_windows": batches["test"].n_windows,
        "test_mae": test_mae,
        "selective": report.get("selective", {}),
        "uncertainty_corr": report.get("uncertainty", {}).get("calibration_error_score_corr"),
        "smoke": smoke,
    }


@app.local_entrypoint()
def main(smoke: bool = False, epochs: int = 25) -> None:
    result = train_temporal_job.remote(smoke=smoke, epochs=epochs)
    logger.info("Modal temporal result=%s", result)
