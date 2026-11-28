"""Tests for the frozen Stage 09 final_v1 configuration."""

from __future__ import annotations

from pathlib import Path

from rehablens_ml.training.config import load_experiment_config

ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "configs" / "final_v1.yaml"


def test_final_v1_config_loads() -> None:
    cfg = load_experiment_config(FINAL)
    assert cfg.experiment_id == "final_v1"
    assert cfg.window_size == 32
    assert cfg.seed == 42
    assert cfg.cameras == [2]
    assert cfg.exercises == ["01", "04", "05", "09", "13"]
    assert "ablation_window_32" in cfg.notes or "window_size" in cfg.notes.lower()


def test_final_v1_has_no_secret_urls() -> None:
    text = FINAL.read_text(encoding="utf-8").lower()
    for needle in ("drive.google", "dropbox", "password", "api_key", ".env"):
        assert needle not in text
