"""Validated experiment configuration schema for reproducible training."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Mapping

import yaml

ALLOWED_MODELS = frozenset({"temporal", "baseline_mlp", "baseline_gbr", "baseline_suite"})
ALLOWED_FEATURE_SOURCES = frozenset({"gt2d", "mediapipe", "pose"})
REQUIRED_TOP_LEVEL = frozenset({"experiment_id", "seed", "model_name"})


class ExperimentConfigError(ValueError):
    """Raised when an experiment YAML fails schema validation."""


@dataclass
class ArtifactPaths:
    """Relative artifact layout (resolved against a root / Modal mount)."""

    package_root: str = "datasets/uco_phyrehab_modal"
    processed_dir: str = "processed"
    mediapipe_dir: str = "mediapipe"
    checkpoints_dir: str = "checkpoints"
    metrics_dir: str = "metrics"

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> ArtifactPaths:
        raw = raw or {}
        return cls(
            package_root=str(raw.get("package_root", cls.package_root)),
            processed_dir=str(raw.get("processed_dir", cls.processed_dir)),
            mediapipe_dir=str(raw.get("mediapipe_dir", cls.mediapipe_dir)),
            checkpoints_dir=str(raw.get("checkpoints_dir", cls.checkpoints_dir)),
            metrics_dir=str(raw.get("metrics_dir", cls.metrics_dir)),
        )


@dataclass
class SmokeConfig:
    enabled: bool = False
    subjects: list[str] = field(default_factory=list)
    max_frames_per_clip: int | None = 120
    cameras: list[int] | None = None

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> SmokeConfig:
        raw = raw or {}
        cameras = raw.get("cameras")
        return cls(
            enabled=bool(raw.get("enabled", False)),
            subjects=[str(s) for s in raw.get("subjects", [])],
            max_frames_per_clip=(
                int(raw["max_frames_per_clip"]) if raw.get("max_frames_per_clip") is not None else None
            ),
            cameras=[int(c) for c in cameras] if cameras is not None else None,
        )


@dataclass
class ExperimentConfig:
    """
    Strict-ish experiment config.

    Unknown top-level keys are rejected when ``strict=True`` (default).
    """

    experiment_id: str
    seed: int
    model_name: str
    splits_path: str = "configs/splits/subjects_v1.json"
    feature_source: str = "gt2d"
    exercises: list[str] = field(default_factory=lambda: ["01", "04", "05", "09", "13"])
    cameras: list[int] = field(default_factory=lambda: [2])
    window_size: int = 16
    epochs: int = 25
    batch_size: int = 256
    lr: float = 1e-3
    weight_decay: float = 1e-4
    abstain_coverage: float = 0.8
    device: str | None = None
    mixed_precision: bool = False
    resume: bool = False
    model: dict[str, Any] = field(default_factory=dict)
    paths: ArtifactPaths = field(default_factory=ArtifactPaths)
    smoke: SmokeConfig = field(default_factory=SmokeConfig)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        return payload

    def checkpoint_dir(self, root: Path) -> Path:
        return Path(root) / self.paths.checkpoints_dir / self.experiment_id

    def metrics_dir(self, root: Path) -> Path:
        return Path(root) / self.paths.metrics_dir / self.experiment_id

    def last_checkpoint_path(self, root: Path) -> Path:
        return self.checkpoint_dir(root) / "last.ckpt"

    def best_checkpoint_path(self, root: Path) -> Path:
        return self.checkpoint_dir(root) / "best.ckpt"


_KNOWN_TOP_LEVEL = {f.name for f in fields(ExperimentConfig)} | {
    # aliases accepted then normalized
    "name",
}


def _validate_raw(raw: Mapping[str, Any], *, strict: bool) -> None:
    if not isinstance(raw, Mapping):
        raise ExperimentConfigError("config root must be a mapping")
    missing = [key for key in REQUIRED_TOP_LEVEL if key not in raw and not (key == "experiment_id" and "name" in raw)]
    # allow name as alias for experiment_id
    if "experiment_id" not in raw and "name" not in raw:
        missing.append("experiment_id")
    if "seed" not in raw:
        missing.append("seed")
    if "model_name" not in raw:
        missing.append("model_name")
    missing = sorted(set(missing))
    if missing:
        raise ExperimentConfigError(f"missing required fields: {', '.join(missing)}")
    if strict:
        unknown = sorted(set(raw.keys()) - _KNOWN_TOP_LEVEL)
        if unknown:
            raise ExperimentConfigError(f"unknown config keys: {', '.join(unknown)}")


def load_experiment_config(
    path: Path | str | Mapping[str, Any],
    *,
    strict: bool = True,
) -> ExperimentConfig:
    """Load and validate an experiment config from YAML path or mapping."""
    if isinstance(path, Mapping):
        raw = dict(path)
    else:
        config_path = Path(path)
        if not config_path.is_file():
            raise ExperimentConfigError(f"config file not found: {config_path.name}")
        loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ExperimentConfigError("YAML root must be a mapping")
        raw = loaded

    _validate_raw(raw, strict=strict)

    experiment_id = str(raw.get("experiment_id") or raw.get("name") or "").strip()
    if not experiment_id:
        raise ExperimentConfigError("experiment_id must be non-empty")

    model_name = str(raw["model_name"]).strip().lower()
    if model_name not in ALLOWED_MODELS:
        raise ExperimentConfigError(
            f"model_name must be one of {sorted(ALLOWED_MODELS)}; got {model_name}"
        )

    feature_source = str(raw.get("feature_source", "gt2d")).strip().lower()
    if feature_source not in ALLOWED_FEATURE_SOURCES:
        raise ExperimentConfigError(
            f"feature_source must be one of {sorted(ALLOWED_FEATURE_SOURCES)}; got {feature_source}"
        )

    seed = int(raw["seed"])
    if seed < 0:
        raise ExperimentConfigError("seed must be non-negative")

    exercises = [str(e).zfill(2) for e in raw.get("exercises", ["01", "04", "05", "09", "13"])]
    cameras = [int(c) for c in raw.get("cameras", [2])]
    if not exercises:
        raise ExperimentConfigError("exercises must be non-empty")
    if not cameras:
        raise ExperimentConfigError("cameras must be non-empty")

    window_size = int(raw.get("window_size", 16))
    if window_size < 2 and model_name == "temporal":
        raise ExperimentConfigError("window_size must be >= 2 for temporal models")

    epochs = int(raw.get("epochs", 25))
    if epochs < 1:
        raise ExperimentConfigError("epochs must be >= 1")

    return ExperimentConfig(
        experiment_id=experiment_id,
        seed=seed,
        model_name=model_name,
        splits_path=str(raw.get("splits_path", "configs/splits/subjects_v1.json")),
        feature_source=feature_source,
        exercises=exercises,
        cameras=cameras,
        window_size=window_size,
        epochs=epochs,
        batch_size=int(raw.get("batch_size", 256)),
        lr=float(raw.get("lr", 1e-3)),
        weight_decay=float(raw.get("weight_decay", 1e-4)),
        abstain_coverage=float(raw.get("abstain_coverage", 0.8)),
        device=(str(raw["device"]) if raw.get("device") is not None else None),
        mixed_precision=bool(raw.get("mixed_precision", False)),
        resume=bool(raw.get("resume", False)),
        model=dict(raw.get("model") or {}),
        paths=ArtifactPaths.from_mapping(raw.get("paths")),
        smoke=SmokeConfig.from_mapping(raw.get("smoke")),
        notes=str(raw.get("notes", "")),
    )
