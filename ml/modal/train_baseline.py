"""
Modal baseline training entrypoint (GT2D and/or MediaPipe features).

No dataset URLs. Uses Volume package + optional MediaPipe CSVs + bundled config/splits.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import modal

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.dataset.splits import ALL_SUBJECTS, make_subject_splits
from rehablens_ml.dataset.targets import INITIAL_EXERCISES
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table, load_mediapipe_csv_dir
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.evaluate import train_eval_baseline_suite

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
        # Required because rehablens_ml.models.__init__ imports TemporalAngleRegressor.
        "torch==2.4.1",
    )
    .add_local_python_source("rehablens_ml")
)


@app.function(image=train_image, volumes={MOUNT: volume}, cpu=4, memory=16384, timeout=60 * 90)
def train_baseline_job(
    *,
    feature_source: str = "gt2d",
    smoke: bool = True,
    seed: int = 42,
    exercises: list[str] | None = None,
    cameras: list[int] | None = None,
    subjects: list[str] | None = None,
    max_frames_per_clip: int | None = 120,
) -> dict[str, Any]:
    exercises = [str(e).zfill(2) for e in (exercises or list(INITIAL_EXERCISES))]
    # Default to frontal cam2 for tractable full-subject runs; smoke also uses cam2.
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

    # Regenerates the frozen subjects_v1 split (seed=42, all 27 subjects).
    splits = make_subject_splits(ALL_SUBJECTS, seed=seed, version="v1")
    package_root = Path(MOUNT) / PACKAGE_DIR

    if feature_source == "mediapipe":
        raw = load_mediapipe_csv_dir(Path(MOUNT) / "artifacts" / "mediapipe")
        if subjects:
            raw = raw[raw["subject"].isin(subjects)]
        raw = raw[raw["exercise"].astype(str).str.zfill(2).isin(exercises)]
        raw = raw[raw["camera"].astype(int).isin(cameras)]
    else:
        raw = build_gt2d_frame_table(
            package_root,
            exercises=exercises,
            cameras=cameras,
            subjects=subjects,
            max_frames_per_clip=max_frames_per_clip if smoke else None,
        )

    if raw.empty:
        raise RuntimeError(f"No frames for feature_source={feature_source}")

    table = build_feature_matrix(raw, splits=splits, feature_source=feature_source)
    report = train_eval_baseline_suite(
        table,
        seed=seed,
        models=["geometric", "mlp", "gbr"],
        mlp_kwargs={"hidden_layer_sizes": (128, 64), "max_iter": 400},
        gbr_kwargs={"n_estimators": 200, "max_depth": 3, "learning_rate": 0.05},
    )
    report["feature_source"] = feature_source
    report["smoke"] = smoke
    report["exercises"] = exercises
    report["cameras"] = cameras
    report["config_name"] = "baseline_v1"

    out_dir = Path(MOUNT) / "artifacts" / "baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"baseline_v1_{feature_source}_{'smoke' if smoke else 'full'}.json"
    out_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    volume.commit()

    logger.info(
        "Baseline job done source=%s rows=%s test_gbr_mae=%s out=%s",
        feature_source,
        report.get("n_rows"),
        report.get("models", {}).get("gbr", {}).get("splits", {}).get("test", {}).get("mae"),
        out_json.name,
    )
    return {
        "status": "ok",
        "metrics_name": out_json.name,
        "n_rows": report.get("n_rows"),
        "test_gbr_mae": report.get("models", {}).get("gbr", {}).get("splits", {}).get("test", {}).get("mae"),
        "test_mlp_mae": report.get("models", {}).get("mlp", {}).get("splits", {}).get("test", {}).get("mae"),
        "geometric_mae": report.get("models", {}).get("geometric", {}).get("mae"),
        "feature_source": feature_source,
        "smoke": smoke,
    }


@app.local_entrypoint()
def main(feature_source: str = "gt2d", smoke: bool = True) -> None:
    result = train_baseline_job.remote(feature_source=feature_source, smoke=smoke)
    logger.info("Modal baseline result=%s", result)
