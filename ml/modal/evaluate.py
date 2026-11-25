"""
Modal offline evaluation job (Stage 07).

Loads a Volume checkpoint when available, otherwise trains a temporal model
with the Stage 05/06 settings, then writes a redacted evaluation JSON under:

  /data/metrics/<experiment_id>/evaluation_v1.json
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import modal

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import ALL_SUBJECTS, make_subject_splits
from rehablens_ml.eval.runner import (
    evaluate_temporal_predictions,
    load_or_train_temporal,
    write_evaluation_report,
)
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
PACKAGE_DIR = "uco_phyrehab_modal"

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

eval_image = (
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


def _summary(report: dict[str, Any]) -> dict[str, Any]:
    """Compact payload safe for logs (no paths with tokens, no raw predictions)."""
    selective_points = report.get("selective", {}).get("points", [])
    point_80 = next(
        (p for p in selective_points if abs(float(p.get("target_coverage", -1)) - 0.8) < 1e-9),
        None,
    )
    geom = report.get("geometric_baseline") or {}
    return {
        "experiment_id": report.get("experiment_id"),
        "model_source": (report.get("model") or {}).get("source"),
        "n_calibration": report.get("protocol", {}).get("n_calibration"),
        "n_test": report.get("protocol", {}).get("n_test"),
        "test_mae": (report.get("full_coverage_test_mae") or {}).get("mae"),
        "test_rmse": (report.get("full_coverage_test_mae") or {}).get("rmse"),
        "geometric_mae": geom.get("mae"),
        "selective_0.8": point_80,
        "conformal_0.9": (report.get("intervals") or {})
        .get("conformal", {})
        .get("levels", {})
        .get("0.9"),
        "view_recommendation_proxy": report.get("view_recommendation_proxy"),
        "by_exercise": (report.get("accuracy") or {}).get("test", {}).get("by_exercise"),
    }


@app.function(
    image=eval_image,
    volumes={MOUNT: volume},
    gpu="T4",
    memory=32768,
    timeout=60 * 120,
)
def evaluate_job(
    *,
    experiment_id: str = "model_v1",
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
        max_frames_per_clip = max_frames_per_clip or 80
        epochs = min(epochs, 8)
        experiment_id = f"{experiment_id}_smoke"

    splits = make_subject_splits(ALL_SUBJECTS, seed=seed, version="v1")
    package_root = Path(MOUNT) / PACKAGE_DIR
    raw = build_gt2d_frame_table(
        package_root,
        exercises=["01", "04", "05", "09", "13"],
        cameras=cameras,
        subjects=subjects,
        max_frames_per_clip=max_frames_per_clip,
    )
    if raw.empty:
        raise RuntimeError("No frames available on Volume for evaluation")

    frame_table = build_feature_matrix(raw, splits=splits, feature_source="gt2d")
    batches = build_windows_from_frame_table(frame_table, window_size=window_size)

    ckpt_path = Path(MOUNT) / "checkpoints" / experiment_id / "last.ckpt"
    model, model_meta = load_or_train_temporal(
        batches,
        checkpoint_path=ckpt_path,
        seed=seed,
        epochs=epochs,
        model_config={"hidden": 64, "emb_dim": 8, "dropout": 0.1},
        device="cuda",
    )

    report = evaluate_temporal_predictions(
        batches,
        model,
        device="cuda",
        frame_table=frame_table,
    )
    report["experiment_id"] = experiment_id
    report["model"] = model_meta
    report["config"] = {
        "seed": seed,
        "feature_source": "gt2d",
        "exercises": ["01", "04", "05", "09", "13"],
        "cameras": cameras,
        "window_size": window_size,
        "smoke": smoke,
    }

    out_path = Path(MOUNT) / "metrics" / experiment_id / "evaluation_v1.json"
    write_evaluation_report(report, out_path)
    volume.commit()

    payload = _summary(report)
    payload["metrics_name"] = out_path.name
    payload["status"] = "ok"
    logger.info("Evaluation finished %s", payload)
    return payload


@app.local_entrypoint()
def main(
    experiment_id: str = "model_v1",
    smoke: bool = False,
    epochs: int = 25,
    camera: int = 2,
) -> None:
    result = evaluate_job.remote(
        experiment_id=experiment_id,
        smoke=smoke,
        epochs=epochs,
        cameras=[int(camera)],
    )
    logger.info("Modal evaluation result=%s", result)
