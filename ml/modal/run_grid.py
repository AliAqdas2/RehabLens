"""
Modal Stage 08 experiment grid runner.

Trains + evaluates each pre-registered experiment, writes Volume artifacts:

  /data/checkpoints/<experiment_id>/last.ckpt
  /data/metrics/<experiment_id>/evaluation_v1.json

Selection metrics (calibration MAE) are returned for local aggregation.
Test metrics are recorded but never used for promotion.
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
from rehablens_ml.eval.runner import (
    evaluate_temporal_predictions,
    load_or_train_temporal,
    write_evaluation_report,
)
from rehablens_ml.experiments.grid import (
    ExperimentSpec,
    GridSelectionPolicy,
    expand_experiment_grid,
    load_experiment_grid,
)
from rehablens_ml.experiments.metrics_agg import extract_selection_metrics
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.training.checkpointing import CheckpointState, capture_rng_state, save_checkpoint

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
PACKAGE_DIR = "uco_phyrehab_modal"

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

grid_image = (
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


def _run_one_experiment(
    spec: ExperimentSpec,
    *,
    artifact_root: Path,
    package_root: Path,
    smoke: bool = False,
) -> dict[str, Any]:
    cfg = spec.config
    if smoke:
        cfg.smoke.enabled = True
        cfg.epochs = min(int(cfg.epochs), 6)

    splits = make_subject_splits(ALL_SUBJECTS, seed=cfg.seed, version="v1")
    subjects = cfg.smoke.subjects if cfg.smoke.enabled else None
    cameras = cfg.smoke.cameras if cfg.smoke.enabled and cfg.smoke.cameras else cfg.cameras
    max_frames = cfg.smoke.max_frames_per_clip if cfg.smoke.enabled else None

    raw = build_gt2d_frame_table(
        package_root,
        exercises=cfg.exercises,
        cameras=cameras,
        subjects=subjects,
        max_frames_per_clip=max_frames,
    )
    if raw.empty:
        return {
            "experiment_id": cfg.experiment_id,
            "status": "failed",
            "error": "no_frames",
            "ablation": spec.ablation,
        }

    frame_table = build_feature_matrix(raw, splits=splits, feature_source=cfg.feature_source)
    batches = build_windows_from_frame_table(frame_table, window_size=cfg.window_size)

    ckpt_path = cfg.last_checkpoint_path(artifact_root)
    # Fresh ablation runs: ignore prior checkpoints unless resume requested.
    load_path = ckpt_path if cfg.resume and ckpt_path.is_file() else None
    model, model_meta = load_or_train_temporal(
        batches,
        checkpoint_path=load_path,
        seed=cfg.seed,
        epochs=cfg.epochs,
        batch_size=cfg.batch_size,
        lr=cfg.lr,
        weight_decay=cfg.weight_decay,
        model_config=cfg.model,
        device="cuda",
    )

    if model_meta.get("source") == "trained":
        state = CheckpointState(
            experiment_id=cfg.experiment_id,
            epoch=int(cfg.epochs),
            global_step=0,
            seed=cfg.seed,
            model_name="temporal",
            model_state=model.state_dict(),
            optimizer_state=None,
            metrics={},
            rng_state=capture_rng_state(),
            config=cfg.to_dict(),
        )
        save_checkpoint(state, ckpt_path)

    report = evaluate_temporal_predictions(
        batches,
        model,
        device="cuda",
        frame_table=frame_table,
    )
    report["experiment_id"] = cfg.experiment_id
    report["model"] = model_meta
    report["config"] = {
        **{k: cfg.to_dict().get(k) for k in (
            "seed",
            "feature_source",
            "exercises",
            "cameras",
            "window_size",
            "epochs",
            "batch_size",
            "lr",
            "weight_decay",
            "model",
            "abstain_coverage",
        )},
        "ablation": spec.ablation,
        "tags": list(spec.tags),
        "smoke": bool(cfg.smoke.enabled),
    }

    out_path = cfg.metrics_dir(artifact_root) / "evaluation_v1.json"
    write_evaluation_report(report, out_path)

    selection = extract_selection_metrics(
        report,
        policy=GridSelectionPolicy(split="calibration", metric="mae"),
    )

    test = report.get("full_coverage_test_mae") or {}
    return {
        "experiment_id": cfg.experiment_id,
        "status": "ok",
        "ablation": spec.ablation,
        "tags": list(spec.tags),
        "selection_metrics": selection,
        "selection_value": selection.get("value"),
        "calibration_mae": selection.get("mae"),
        "test_mae": test.get("mae"),
        "test_rmse": test.get("rmse"),
        "n_calibration": report.get("protocol", {}).get("n_calibration"),
        "n_test": report.get("protocol", {}).get("n_test"),
        "checkpoint_name": ckpt_path.name if ckpt_path.is_file() else None,
        "metrics_name": out_path.name,
        "config_summary": {
            "window_size": cfg.window_size,
            "cameras": cfg.cameras,
            "model": cfg.model,
            "epochs": cfg.epochs,
        },
    }


@app.function(
    image=grid_image,
    volumes={MOUNT: volume},
    gpu="T4",
    memory=32768,
    timeout=60 * 180,
)
def run_grid_job(
    grid_payload: dict[str, Any] | None = None,
    *,
    experiment_ids: list[str] | None = None,
    smoke: bool = False,
) -> dict[str, Any]:
    if grid_payload is None:
        raise ValueError("grid_payload is required")
    grid = load_experiment_grid(grid_payload)
    specs = list(grid.experiments)
    if experiment_ids:
        wanted = set(experiment_ids)
        specs = [s for s in specs if s.experiment_id in wanted]
    if not specs:
        raise RuntimeError("no experiments selected")

    artifact_root = Path(MOUNT)
    package_root = Path(MOUNT) / PACKAGE_DIR
    results: list[dict[str, Any]] = []
    for spec in specs:
        logger.info("Starting experiment_id=%s ablation=%s", spec.experiment_id, spec.ablation)
        result = _run_one_experiment(
            spec,
            artifact_root=artifact_root,
            package_root=package_root,
            smoke=smoke,
        )
        results.append(result)
        logger.info(
            "Finished experiment_id=%s status=%s cal_mae=%s test_mae=%s",
            result.get("experiment_id"),
            result.get("status"),
            result.get("calibration_mae"),
            result.get("test_mae"),
        )
        volume.commit()

    payload = {
        "status": "ok",
        "grid_id": grid.grid_id,
        "selection": {
            "split": grid.selection.split,
            "metric": grid.selection.metric,
            "higher_is_better": grid.selection.higher_is_better,
        },
        "results": results,
        "smoke": smoke,
    }
    grid_summary_path = artifact_root / "metrics" / grid.grid_id / "grid_results.json"
    grid_summary_path.parent.mkdir(parents=True, exist_ok=True)
    grid_summary_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    volume.commit()
    return payload


@app.local_entrypoint()
def main(
    grid_path: str = "",
    smoke: bool = False,
    only: str = "",
) -> None:
    """
    Run the Stage 08 grid on Modal.

    ``only``: optional comma-separated experiment_id filter.
    """
    root = Path(__file__).resolve().parents[2]
    path = Path(grid_path) if grid_path else root / "configs" / "experiments" / "grid_v1.yaml"
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = [part.strip() for part in only.split(",") if part.strip()] or None
    # Validate locally before paying for GPU time.
    _ = expand_experiment_grid(payload)
    result = run_grid_job.remote(payload, experiment_ids=ids, smoke=smoke)
    logger.info("Modal grid result=%s", result)
