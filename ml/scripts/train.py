#!/usr/bin/env python3
"""Unified config-driven training entrypoint (Stage 06)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import load_subject_splits
from rehablens_ml.envfile import load_env_file
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table, load_mediapipe_csv_dir
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.training.config import load_experiment_config
from rehablens_ml.training.trainer import Trainer

logger = get_logger(__name__)


def _resolve(path_value: str | Path, root: Path = ROOT) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else root / path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Experiment YAML (configs/experiments/*.yaml)",
    )
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=ROOT / "artifacts",
        help="Local artifact root (gitignored)",
    )
    parser.add_argument("--package-root", type=Path, default=None)
    parser.add_argument("--resume", action="store_true", help="Force resume from last.ckpt")
    parser.add_argument("--smoke", action="store_true", help="Force smoke subset")
    args = parser.parse_args(argv)

    load_env_file(args.env_file)
    config = load_experiment_config(_resolve(args.config))
    if args.resume:
        config.resume = True
    if args.smoke:
        config.smoke.enabled = True

    artifact_root = _resolve(args.artifact_root)
    splits = load_subject_splits(_resolve(config.splits_path))

    subjects = config.smoke.subjects if config.smoke.enabled else None
    cameras = config.smoke.cameras or config.cameras
    max_frames = config.smoke.max_frames_per_clip if config.smoke.enabled else None

    try:
        if config.feature_source == "mediapipe":
            raw = load_mediapipe_csv_dir(artifact_root / config.paths.mediapipe_dir)
            if subjects:
                raw = raw[raw["subject"].isin(subjects)]
            if config.exercises:
                raw = raw[raw["exercise"].astype(str).str.zfill(2).isin(config.exercises)]
            if cameras:
                raw = raw[raw["camera"].astype(int).isin(cameras)]
        else:
            package_root = args.package_root or config.paths.package_root
            package_root = _resolve(package_root)
            raw = build_gt2d_frame_table(
                package_root,
                exercises=config.exercises,
                cameras=cameras,
                subjects=subjects,
                max_frames_per_clip=max_frames,
            )
        if raw.empty:
            raise FileNotFoundError("No training frames resolved from config paths")

        frame_table = build_feature_matrix(
            raw,
            splits=splits,
            feature_source=config.feature_source,
        )
        trainer = Trainer(config, artifact_root=artifact_root)

        if config.model_name == "temporal":
            batches = build_windows_from_frame_table(
                frame_table,
                window_size=config.window_size,
            )
            result = trainer.run(train_batch=batches["train"], batches=batches)
        else:
            result = trainer.run(frame_table=frame_table)

        logger.info(
            "Training complete experiment_id=%s model=%s epochs_trained=%s metrics=%s",
            result.experiment_id,
            result.model_name,
            result.epochs_trained,
            Path(result.metrics_path).name if result.metrics_path else None,
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("Training failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
