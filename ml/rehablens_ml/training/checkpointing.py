"""Checkpoint save/load helpers for resumable training."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import torch


@dataclass
class CheckpointState:
    """Serializable training state stored in ``last.ckpt`` / ``best.ckpt``."""

    experiment_id: str
    epoch: int
    global_step: int
    seed: int
    model_name: str
    model_state: dict[str, Any]
    optimizer_state: dict[str, Any] | None = None
    scheduler_state: dict[str, Any] | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    rng_state: dict[str, Any] | None = None
    config: dict[str, Any] = field(default_factory=dict)

    def to_payload(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "epoch": int(self.epoch),
            "global_step": int(self.global_step),
            "seed": int(self.seed),
            "model_name": self.model_name,
            "model_state": self.model_state,
            "optimizer_state": self.optimizer_state,
            "scheduler_state": self.scheduler_state,
            "metrics": self.metrics,
            "rng_state": self.rng_state,
            "config": self.config,
        }

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> CheckpointState:
        required = ["experiment_id", "epoch", "model_state", "model_name", "seed"]
        missing = [key for key in required if key not in payload]
        if missing:
            raise ValueError(f"checkpoint missing fields: {', '.join(missing)}")
        return cls(
            experiment_id=str(payload["experiment_id"]),
            epoch=int(payload["epoch"]),
            global_step=int(payload.get("global_step", 0)),
            seed=int(payload["seed"]),
            model_name=str(payload["model_name"]),
            model_state=dict(payload["model_state"]),
            optimizer_state=payload.get("optimizer_state"),
            scheduler_state=payload.get("scheduler_state"),
            metrics=dict(payload.get("metrics") or {}),
            rng_state=payload.get("rng_state"),
            config=dict(payload.get("config") or {}),
        )


def save_checkpoint(state: CheckpointState, path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(state.to_payload(), path)
    return path


def load_checkpoint(path: Path, *, map_location: str | torch.device | None = "cpu") -> CheckpointState:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"checkpoint not found: {path.name}")
    payload = torch.load(path, map_location=map_location, weights_only=False)
    if not isinstance(payload, dict):
        raise ValueError("checkpoint payload must be a dict")
    return CheckpointState.from_payload(payload)


def capture_rng_state() -> dict[str, Any]:
    """Capture torch/numpy RNG bits for optional exact resume."""
    import numpy as np

    state: dict[str, Any] = {
        "torch": torch.get_rng_state(),
        "numpy": np.random.get_state(),
    }
    if torch.cuda.is_available():
        state["torch_cuda"] = torch.cuda.get_rng_state_all()
    return state


def _as_byte_tensor(value: Any) -> torch.Tensor:
    """torch.save/load may round-trip ByteTensor as a generic Tensor."""
    if isinstance(value, torch.Tensor):
        tensor = value.detach().cpu().contiguous()
        if tensor.dtype != torch.uint8:
            tensor = tensor.to(dtype=torch.uint8)
        return tensor
    return torch.tensor(value, dtype=torch.uint8)


def restore_rng_state(state: dict[str, Any] | None) -> None:
    if not state:
        return
    import numpy as np

    if "torch" in state and state["torch"] is not None:
        torch.set_rng_state(_as_byte_tensor(state["torch"]))
    if "numpy" in state and state["numpy"] is not None:
        np.random.set_state(state["numpy"])
    if "torch_cuda" in state and state["torch_cuda"] is not None and torch.cuda.is_available():
        cuda_states = state["torch_cuda"]
        restored = [_as_byte_tensor(item) for item in cuda_states]
        torch.cuda.set_rng_state_all(restored)
