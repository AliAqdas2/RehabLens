"""Parsers for UCO PhysRehab package metadata files."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ManifestData:
    raw: dict[str, Any]
    path: Path

    @property
    def keys(self) -> list[str]:
        return sorted(self.raw.keys())


@dataclass
class CompletenessRow:
    values: dict[str, str]

    def get(self, *names: str) -> str | None:
        lower_map = {k.lower(): v for k, v in self.values.items()}
        for name in names:
            if name.lower() in lower_map:
                value = lower_map[name.lower()].strip()
                return value if value else None
        return None


@dataclass
class CompletenessTable:
    path: Path
    fieldnames: list[str]
    rows: list[CompletenessRow] = field(default_factory=list)

    @property
    def n_rows(self) -> int:
        return len(self.rows)


def load_manifest(root: Path) -> ManifestData:
    path = Path(root) / "MANIFEST.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing MANIFEST.json under {root.name}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("MANIFEST.json must contain a JSON object at the top level.")
    return ManifestData(raw=raw, path=path)


def load_completeness(root: Path) -> CompletenessTable:
    path = Path(root) / "completeness.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Missing completeness.csv under {root.name}")
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("completeness.csv has no header row.")
        fieldnames = list(reader.fieldnames)
        rows = [CompletenessRow(values={k: (v or "") for k, v in row.items()}) for row in reader]
    return CompletenessTable(path=path, fieldnames=fieldnames, rows=rows)


def load_exercise_targets_document(root: Path) -> dict[str, Any]:
    """Load the full exercise_targets.json document (may include vertical metadata)."""
    path = Path(root) / "exercise_targets.json"
    if not path.is_file():
        raise FileNotFoundError(f"Missing exercise_targets.json under {root.name}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("exercise_targets.json must contain a JSON object.")
    return raw


def load_exercise_targets(root: Path) -> dict[str, Any]:
    """
    Load exercise id → spec mapping.

    Supports nested package layout ``{"vertical": ..., "exercises": {...}}`` and
    flat maps used by older fixtures.
    """
    from rehablens_ml.dataset.targets import normalize_exercise_targets

    return normalize_exercise_targets(load_exercise_targets_document(root))


def read_text_metadata(root: Path) -> dict[str, str]:
    """Read optional text metadata files; missing files become empty strings."""
    out: dict[str, str] = {}
    for name in ("README.txt", "PROJECT_CONTEXT.md"):
        path = Path(root) / name
        out[name] = path.read_text(encoding="utf-8") if path.is_file() else ""
    return out
