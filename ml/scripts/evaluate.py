#!/usr/bin/env python3
"""Local offline evaluation CLI (Stage 07)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import load_subject_splits
from rehablens_ml.eval.runner import (
    evaluate_temporal_predictions,
    load_or_train_temporal,
    write_evaluation_report,
)
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.training.config import load_experiment_config

logger = get_logger("evaluate")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RehabLens Stage 07 offline evaluation")
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "experiments" / "temporal_v1.yaml")
    parser.add_argument("--artifact-root", type=Path, default=ROOT / "artifacts")
    parser.add_argument("--package-root", type=Path, default=None)
    parser.add_argument("--checkpoint", type=Path, default=None, help="Override last.ckpt path")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--epochs", type=int, default=None, help="Train epochs if no checkpoint")
    parser.add_argument("--output", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cfg = load_experiment_config(args.config)
    if args.smoke:
        cfg.smoke.enabled = True
    if args.epochs is not None:
        cfg.epochs = int(args.epochs)

    package_root = args.package_root or (args.artifact_root / cfg.paths.package_root)
    splits = load_subject_splits(ROOT / cfg.splits_path)

    subjects = cfg.smoke.subjects if cfg.smoke.enabled else None
    cameras = cfg.smoke.cameras or cfg.cameras
    max_frames = cfg.smoke.max_frames_per_clip if cfg.smoke.enabled else None

    raw = build_gt2d_frame_table(
        package_root,
        exercises=cfg.exercises,
        cameras=cameras,
        subjects=subjects,
        max_frames_per_clip=max_frames,
    )
    if raw.empty:
        logger.error("No frames found under package root name=%s", package_root.name)
        return 1

    frame_table = build_feature_matrix(raw, splits=splits, feature_source=cfg.feature_source)
    batches = build_windows_from_frame_table(frame_table, window_size=cfg.window_size)

    ckpt = args.checkpoint or cfg.last_checkpoint_path(args.artifact_root)
    model, model_meta = load_or_train_temporal(
        batches,
        checkpoint_path=ckpt,
        seed=cfg.seed,
        epochs=cfg.epochs,
        batch_size=cfg.batch_size,
        lr=cfg.lr,
        weight_decay=cfg.weight_decay,
        model_config=cfg.model,
        device=cfg.device,
    )
    report = evaluate_temporal_predictions(
        batches,
        model,
        device=cfg.device,
        frame_table=frame_table,
    )
    report["model"] = model_meta
    report["experiment_id"] = cfg.experiment_id
    report["config"] = {
        "seed": cfg.seed,
        "feature_source": cfg.feature_source,
        "exercises": cfg.exercises,
        "cameras": cfg.cameras,
        "window_size": cfg.window_size,
    }

    out = args.output or (
        args.artifact_root / cfg.paths.metrics_dir / cfg.experiment_id / "evaluation_v1.json"
    )
    write_evaluation_report(report, out)
    summary = {
        "experiment_id": cfg.experiment_id,
        "model_source": model_meta.get("source"),
        "test_mae": report["full_coverage_test_mae"].get("mae"),
        "output": out.name,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
