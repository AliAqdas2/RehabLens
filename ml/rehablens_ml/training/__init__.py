"""Config-driven training pipeline utilities."""

from rehablens_ml.training.checkpointing import (
    CheckpointState,
    load_checkpoint,
    save_checkpoint,
)
from rehablens_ml.training.config import (
    ExperimentConfig,
    ExperimentConfigError,
    load_experiment_config,
)

__all__ = [
    "CheckpointState",
    "ExperimentConfig",
    "ExperimentConfigError",
    "Trainer",
    "TrainerResult",
    "load_checkpoint",
    "load_experiment_config",
    "save_checkpoint",
]


def __getattr__(name: str):
    if name in {"Trainer", "TrainerResult"}:
        from rehablens_ml.training import trainer as trainer_mod

        return getattr(trainer_mod, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
