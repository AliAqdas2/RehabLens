"""Tests for silent .env loading."""

from __future__ import annotations

from pathlib import Path

from rehablens_ml.envfile import load_env_file


def test_load_env_file_applies_keys_without_override(
    tmp_path: Path, monkeypatch
) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "# comment\nUCO_PHYREHAB_GDRIVE_URL=https://example.invalid/secret\nEMPTY=\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("UCO_PHYREHAB_GDRIVE_URL", raising=False)
    keys = load_env_file(env_path)
    assert keys == ["UCO_PHYREHAB_GDRIVE_URL"]
    # Value present in environ for process use, but test does not print it.
    assert bool(__import__("os").environ.get("UCO_PHYREHAB_GDRIVE_URL"))
