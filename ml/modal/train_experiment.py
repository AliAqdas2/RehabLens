"""
Modal unified experiment training entrypoint (Stage 06).

Reads a validated experiment config, trains with checkpoint/resume support,
and writes artifacts under the Volume layout:

  /data/checkpoints/<experiment_id>/
  /data/metrics/<experiment_id>/
  /data/processed/
  /data/mediapipe/
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import modal

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import ALL_SUBJECTS, make_subject_splits
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table, load_mediapipe_csv_dir
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.training.config import load_experiment_config
from rehablens_ml.training.trainer import Trainer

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
def train_experiment_job(config_dict: dict[str, Any]) -> dict[str, Any]:
    config = load_experiment_config(config_dict, strict=True)
    artifact_root = Path(MOUNT)
    splits = make_subject_splits(ALL_SUBJECTS, seed=config.seed, version="v1")

    subjects = config.smoke.subjects if config.smoke.enabled else None
    cameras = config.smoke.cameras or config.cameras
    max_frames = config.smoke.max_frames_per_clip if config.smoke.enabled else None

    if config.feature_source == "mediapipe":
        mp_dir = artifact_root / config.paths.mediapipe_dir
        raw = load_mediapipe_csv_dir(mp_dir)
        if subjects:
            raw = raw[raw["subject"].isin(subjects)]
        if config.exercises:
            raw = raw[raw["exercise"].astype(str).str.zfill(2).isin(config.exercises)]
        if cameras:
            raw = raw[raw["camera"].astype(int).isin(cameras)]
        if max_frames is not None and not raw.empty:
            raw = (
                raw.sort_values(["subject", "exercise", "camera", "frame_index"])
                .groupby(["subject", "exercise", "camera"], sort=False)
                .head(int(max_frames))
                .reset_index(drop=True)
            )
    else:
        raw = build_gt2d_frame_table(
            Path(MOUNT) / PACKAGE_DIR,
            exercises=config.exercises,
            cameras=cameras,
            subjects=subjects,
            max_frames_per_clip=max_frames,
        )
    if raw.empty:
        raise RuntimeError("No frames available on Volume for experiment")

    frame_table = build_feature_matrix(raw, splits=splits, feature_source=config.feature_source)
    trainer = Trainer(config, artifact_root=artifact_root)

    if config.model_name == "temporal":
        batches = build_windows_from_frame_table(frame_table, window_size=config.window_size)
        # Prefer GPU when available on Modal.
        if config.device is None:
            config.device = "cuda"
        result = trainer.run(train_batch=batches["train"], batches=batches)
    else:
        result = trainer.run(frame_table=frame_table)

    volume.commit()
    test_mae = None
    if config.model_name == "temporal":
        test_mae = result.eval_report.get("splits", {}).get("test", {}).get("mae")
    else:
        test_mae = (
            result.eval_report.get("models", {})
            .get("mlp", {})
            .get("splits", {})
            .get("test", {})
            .get("mae")
        )

    payload = {
        "status": "ok",
        "experiment_id": result.experiment_id,
        "model_name": result.model_name,
        "epochs_trained": result.epochs_trained,
        "final_epoch": result.final_epoch,
        "resumed_from_epoch": result.resumed_from_epoch,
        "checkpoint_name": Path(result.checkpoint_path).name if result.checkpoint_path else None,
        "metrics_name": Path(result.metrics_path).name if result.metrics_path else None,
        "test_mae": test_mae,
    }
    logger.info("Experiment finished %s", payload)
    return payload


@app.local_entrypoint()
def main(
    config: str = "",
    experiment_id: str = "model_v1_pipeline",
    resume: bool = False,
    smoke: bool = False,
    epochs: int = 10,
    feature_source: str = "gt2d",
) -> None:
    """
    Run an experiment on the Volume package.

    Prefer ``--config path/to/experiment.yaml`` (reads local file, ships dict to Volume).
    Without ``--config``, builds a default temporal config (legacy Stage 06 entrypoint).
    """
    if config:
        from pathlib import Path as _Path

        import yaml

        cfg_path = _Path(config)
        if not cfg_path.is_file():
            # Allow repo-relative paths when invoked from project root.
            alt = _Path.cwd() / config
            cfg_path = alt if alt.is_file() else cfg_path
        raw_yaml = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        if not isinstance(raw_yaml, dict):
            raise ValueError(f"Config must be a mapping: {config}")
        config_dict: dict[str, Any] = dict(raw_yaml)
        if resume:
            config_dict["resume"] = True
        if smoke:
            smoke_block = dict(config_dict.get("smoke") or {})
            smoke_block["enabled"] = True
            config_dict["smoke"] = smoke_block
        if epochs and config_dict.get("epochs") is None:
            config_dict["epochs"] = epochs
    else:
        config_dict = {
            "experiment_id": experiment_id,
            "seed": 42,
            "model_name": "temporal",
            "feature_source": feature_source,
            "exercises": ["01", "04", "05", "09", "13"],
            "cameras": [2],
            "window_size": 16 if feature_source != "mediapipe" else 32,
            "epochs": epochs,
            "batch_size": 256,
            "lr": 0.001,
            "weight_decay": 0.0001,
            "abstain_coverage": 0.8,
            "resume": resume,
            "model": {"hidden": 64, "emb_dim": 8, "dropout": 0.1},
            "paths": {
                "checkpoints_dir": "checkpoints",
                "metrics_dir": "metrics",
                "processed_dir": "processed",
                "mediapipe_dir": "artifacts/mediapipe",
                "package_root": PACKAGE_DIR,
            },
            "smoke": {
                "enabled": smoke,
                "subjects": [
                    "subject01",
                    "subject02",
                    "subject03",
                    "subject00",
                    "subject04",
                    "subject05",
                ],
                "max_frames_per_clip": 80,
                "cameras": [2],
            },
        }
    result = train_experiment_job.remote(config_dict)
    logger.info("Modal experiment result=%s", result)
