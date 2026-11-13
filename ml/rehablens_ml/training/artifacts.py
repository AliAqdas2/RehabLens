"""Modal / local artifact layout helpers for experiments."""

from __future__ import annotations

from pathlib import Path

from rehablens_ml.training.config import ExperimentConfig


def ensure_experiment_dirs(root: Path, config: ExperimentConfig) -> dict[str, Path]:
    """
    Create the standard experiment artifact tree:

    ``checkpoints/<experiment_id>/``, ``metrics/<experiment_id>/``,
    plus shared ``processed/`` and ``mediapipe/`` cache dirs.
    """
    root = Path(root)
    paths = {
        "root": root,
        "processed": root / config.paths.processed_dir,
        "mediapipe": root / config.paths.mediapipe_dir,
        "checkpoints": config.checkpoint_dir(root),
        "metrics": config.metrics_dir(root),
    }
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def processed_cache_key(config: ExperimentConfig) -> str:
    """Versioned cache directory name for processed feature tables."""
    cams = "-".join(str(c) for c in config.cameras)
    exs = "-".join(config.exercises)
    return f"{config.feature_source}_ex{exs}_cam{cams}_w{config.window_size}_v1"
