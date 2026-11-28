"""
Stage 09 locked final validation on Modal.

Loads the Stage 08 winning checkpoint (ablation_window_32) and evaluates
once under configs/final_v1.yaml settings. Does not retune on test.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import modal
import yaml

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import ALL_SUBJECTS, make_subject_splits
from rehablens_ml.eval.runner import evaluate_temporal_predictions, write_evaluation_report
from rehablens_ml.experiments.grid import GridSelectionPolicy
from rehablens_ml.experiments.metrics_agg import extract_selection_metrics
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint
from rehablens_ml.training.config import load_experiment_config

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
PACKAGE_DIR = "uco_phyrehab_modal"
SOURCE_CHECKPOINT_EXPERIMENT = "ablation_window_32"

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

image = (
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
    image=image,
    volumes={MOUNT: volume},
    gpu="T4",
    memory=32768,
    timeout=60 * 90,
)
def validate_final_job(config_dict: dict[str, Any]) -> dict[str, Any]:
    cfg = load_experiment_config(config_dict, strict=True)
    if cfg.experiment_id != "final_v1":
        raise ValueError("final validation requires experiment_id=final_v1")

    splits = make_subject_splits(ALL_SUBJECTS, seed=cfg.seed, version="v1")
    package_root = Path(MOUNT) / PACKAGE_DIR
    raw = build_gt2d_frame_table(
        package_root,
        exercises=cfg.exercises,
        cameras=cfg.cameras,
        subjects=None,
        max_frames_per_clip=None,
    )
    if raw.empty:
        raise RuntimeError("No frames available for final validation")

    frame_table = build_feature_matrix(raw, splits=splits, feature_source=cfg.feature_source)
    batches = build_windows_from_frame_table(frame_table, window_size=cfg.window_size)

    source_ckpt = Path(MOUNT) / "checkpoints" / SOURCE_CHECKPOINT_EXPERIMENT / "last.ckpt"
    if not source_ckpt.is_file():
        raise FileNotFoundError(
            f"frozen source checkpoint missing: checkpoints/{SOURCE_CHECKPOINT_EXPERIMENT}/last.ckpt"
        )

    loaded = load_checkpoint(source_ckpt, map_location="cpu")
    model_cfg = dict(cfg.model)
    model_cfg.setdefault(
        "n_features",
        batches["test"].n_features if batches["test"].n_windows else 13,
    )
    model = build_temporal_model(model_cfg)
    model.load_state_dict(loaded.model_state)

    # Mirror frozen weights under final_v1 for Stage 09 artifact naming.
    final_ckpt_dir = Path(MOUNT) / "checkpoints" / "final_v1"
    final_ckpt_dir.mkdir(parents=True, exist_ok=True)
    final_ckpt = final_ckpt_dir / "last.ckpt"
    # Re-save with final experiment_id metadata (weights unchanged).
    from rehablens_ml.training.checkpointing import CheckpointState, save_checkpoint

    save_checkpoint(
        CheckpointState(
            experiment_id="final_v1",
            epoch=int(loaded.epoch),
            global_step=int(loaded.global_step),
            seed=int(cfg.seed),
            model_name="temporal",
            model_state=loaded.model_state,
            optimizer_state=None,
            metrics={"source_checkpoint_experiment": SOURCE_CHECKPOINT_EXPERIMENT},
            rng_state=None,
            config=cfg.to_dict(),
        ),
        final_ckpt,
    )

    report = evaluate_temporal_predictions(
        batches,
        model,
        device="cuda",
        frame_table=frame_table,
    )
    report["experiment_id"] = "final_v1"
    report["model"] = {
        "source": "frozen_checkpoint",
        "source_checkpoint_experiment": SOURCE_CHECKPOINT_EXPERIMENT,
        "checkpoint": final_ckpt.name,
        "loaded_epoch": loaded.epoch,
    }
    report["config"] = {
        "seed": cfg.seed,
        "feature_source": cfg.feature_source,
        "exercises": cfg.exercises,
        "cameras": cfg.cameras,
        "window_size": cfg.window_size,
        "model": cfg.model,
        "epochs_trained_source": cfg.epochs,
        "abstain_coverage": cfg.abstain_coverage,
        "locked": True,
    }
    report["freeze"] = {
        "splits_path": cfg.splits_path,
        "source_checkpoint_experiment": SOURCE_CHECKPOINT_EXPERIMENT,
        "retune_on_test": False,
    }

    out_path = Path(MOUNT) / "metrics" / "final_v1" / "evaluation_final.json"
    write_evaluation_report(report, out_path)
    volume.commit()

    selection = extract_selection_metrics(
        report,
        policy=GridSelectionPolicy(split="calibration", metric="mae"),
    )
    point_80 = next(
        (
            p
            for p in (report.get("selective") or {}).get("points") or []
            if abs(float(p.get("target_coverage", -1)) - 0.8) < 1e-9
        ),
        None,
    )
    payload = {
        "status": "ok",
        "experiment_id": "final_v1",
        "locked": True,
        "source_checkpoint_experiment": SOURCE_CHECKPOINT_EXPERIMENT,
        "n_calibration": report.get("protocol", {}).get("n_calibration"),
        "n_test": report.get("protocol", {}).get("n_test"),
        "calibration_mae": selection.get("mae"),
        "test_mae": (report.get("full_coverage_test_mae") or {}).get("mae"),
        "test_rmse": (report.get("full_coverage_test_mae") or {}).get("rmse"),
        "selective_0.8": point_80,
        "conformal_0.9": (report.get("intervals") or {})
        .get("conformal", {})
        .get("levels", {})
        .get("0.9"),
        "by_exercise": (report.get("accuracy") or {}).get("test", {}).get("by_exercise"),
        "metrics_name": out_path.name,
        "checkpoint_name": final_ckpt.name,
    }
    logger.info("Final validation finished %s", payload)
    return payload


@app.local_entrypoint()
def main(config_path: str = "") -> None:
    root = Path(__file__).resolve().parents[2]
    path = Path(config_path) if config_path else root / "configs" / "final_v1.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    # Strip comment-only safety: YAML load ignores comments.
    result = validate_final_job.remote(raw)
    print(json.dumps(result, indent=2, sort_keys=True))
    logger.info("Modal final validation result=%s", result)
