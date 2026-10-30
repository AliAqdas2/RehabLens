"""Load local .env files into the process environment without logging values."""

from __future__ import annotations

import os
from pathlib import Path


def load_env_file(path: Path, *, override: bool = False) -> list[str]:
    """
    Parse KEY=VALUE lines from a local env file into os.environ.

    Returns the list of keys that were applied. Never returns or logs values.
    Lines that are blank or start with '#' are ignored.
    """
    if not path.is_file():
        return []

    applied: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        cleaned = value.strip().strip('"').strip("'")
        if not cleaned:
            continue
        if not override and key in os.environ and os.environ.get(key, "").strip():
            continue
        os.environ[key] = cleaned
        applied.append(key)
    return applied
