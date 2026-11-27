"""YAML experiment grid expansion and calibration-only best-run selection."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import yaml

from rehablens_ml.training.config import ExperimentConfig, load_experiment_config


class ExperimentGridError(ValueError):
    """Raised when an experiment grid is invalid."""


@dataclass(frozen=True)
class GridSelectionPolicy:
    """How to pick the promoted config — must never use the test split."""

    split: str = "calibration"
    metric: str = "mae"
    higher_is_better: bool = False

    def __post_init__(self) -> None:
        if self.split == "test":
            raise ExperimentGridError(
                "selection.split cannot be 'test'; use calibration (or train) only"
            )
        if self.split not in {"calibration", "train"}:
            raise ExperimentGridError(
                f"selection.split must be 'calibration' or 'train'; got {self.split!r}"
            )


@dataclass(frozen=True)
class ExperimentSpec:
    """One concrete experiment expanded from the grid."""

    experiment_id: str
    config: ExperimentConfig
    ablation: str = ""
    tags: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        payload = self.config.to_dict()
        payload["ablation"] = self.ablation
        payload["tags"] = list(self.tags)
        return payload


@dataclass(frozen=True)
class ExperimentGrid:
    grid_id: str
    selection: GridSelectionPolicy
    base: dict[str, Any]
    experiments: tuple[ExperimentSpec, ...]
    notes: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)


def _deep_merge(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = deepcopy(dict(base))
    for key, value in override.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, Mapping):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = deepcopy(value)
    return out


def load_experiment_grid(path: Path | str | Mapping[str, Any]) -> ExperimentGrid:
    """Load and validate a Stage 08 experiment grid."""
    if isinstance(path, Mapping):
        raw = dict(path)
        source_name = "mapping"
    else:
        grid_path = Path(path)
        if not grid_path.is_file():
            raise ExperimentGridError(f"grid file not found: {grid_path.name}")
        loaded = yaml.safe_load(grid_path.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            raise ExperimentGridError("grid YAML root must be a mapping")
        raw = loaded
        source_name = grid_path.name

    grid_id = str(raw.get("grid_id") or raw.get("name") or "").strip()
    if not grid_id:
        raise ExperimentGridError("grid_id is required")

    selection_raw = dict(raw.get("selection") or {})
    selection = GridSelectionPolicy(
        split=str(selection_raw.get("split", "calibration")),
        metric=str(selection_raw.get("metric", "mae")),
        higher_is_better=bool(selection_raw.get("higher_is_better", False)),
    )

    base = dict(raw.get("base") or {})
    if not base:
        raise ExperimentGridError("base experiment defaults are required")

    entries = raw.get("experiments")
    if not isinstance(entries, list) or not entries:
        raise ExperimentGridError("experiments must be a non-empty list")

    specs: list[ExperimentSpec] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping):
            raise ExperimentGridError(f"experiments[{index}] must be a mapping")
        merged = _deep_merge(base, entry)
        # Grid-only keys are not part of ExperimentConfig.
        ablation = str(merged.pop("ablation", entry.get("ablation", "")) or "")
        tags_raw = merged.pop("tags", entry.get("tags", []))
        tags = tuple(str(t) for t in (tags_raw or []))
        if "experiment_id" not in merged and "name" in merged:
            merged["experiment_id"] = merged.pop("name")
        try:
            config = load_experiment_config(merged, strict=True)
        except Exception as exc:  # noqa: BLE001 - surface as grid error
            raise ExperimentGridError(
                f"experiments[{index}] ({merged.get('experiment_id', '?')}) invalid: {exc}"
            ) from exc
        if config.experiment_id in seen:
            raise ExperimentGridError(f"duplicate experiment_id: {config.experiment_id}")
        seen.add(config.experiment_id)
        specs.append(
            ExperimentSpec(
                experiment_id=config.experiment_id,
                config=config,
                ablation=ablation,
                tags=tags,
            )
        )

    return ExperimentGrid(
        grid_id=grid_id,
        selection=selection,
        base=base,
        experiments=tuple(specs),
        notes=str(raw.get("notes", "")),
        raw={"source": source_name, **{k: raw[k] for k in raw if k != "experiments"}},
    )


def expand_experiment_grid(path: Path | str | Mapping[str, Any]) -> list[ExperimentSpec]:
    return list(load_experiment_grid(path).experiments)


def select_best_experiment(
    rows: Sequence[Mapping[str, Any]],
    *,
    policy: GridSelectionPolicy,
) -> dict[str, Any]:
    """
    Choose the best completed run using **non-test** metrics only.

    Each row must include ``experiment_id`` and ``selection_value`` (already
    extracted for ``policy.split`` / ``policy.metric``), or nested
    ``selection_metrics``.
    """
    if policy.split == "test":
        raise ExperimentGridError("refusing to select on test metrics")

    candidates: list[dict[str, Any]] = []
    for row in rows:
        payload = dict(row)
        if payload.get("status") not in (None, "ok", "completed"):
            continue
        value = payload.get("selection_value")
        if value is None:
            metrics = payload.get("selection_metrics") or {}
            value = metrics.get(policy.metric)
        if value is None:
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        if numeric != numeric:  # NaN
            continue
        payload["selection_value"] = numeric
        candidates.append(payload)

    if not candidates:
        raise ExperimentGridError("no completed experiments with selection metrics")

    reverse = bool(policy.higher_is_better)
    ranked = sorted(
        candidates,
        key=lambda item: (item["selection_value"], str(item.get("experiment_id", ""))),
        reverse=reverse,
    )
    best = dict(ranked[0])
    best["selection_policy"] = {
        "split": policy.split,
        "metric": policy.metric,
        "higher_is_better": policy.higher_is_better,
    }
    best["n_candidates"] = len(candidates)
    return best
