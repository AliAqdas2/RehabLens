"""Experiment config schema validation tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from rehablens_ml.training.config import ExperimentConfigError, load_experiment_config


def _valid_raw(**overrides):
    raw = {
        "experiment_id": "exp_smoke",
        "seed": 42,
        "model_name": "temporal",
        "epochs": 3,
        "window_size": 8,
    }
    raw.update(overrides)
    return raw


def test_load_valid_config_from_mapping() -> None:
    cfg = load_experiment_config(_valid_raw())
    assert cfg.experiment_id == "exp_smoke"
    assert cfg.model_name == "temporal"
    assert cfg.seed == 42


def test_name_alias_for_experiment_id() -> None:
    raw = _valid_raw()
    del raw["experiment_id"]
    raw["name"] = "alias_exp"
    cfg = load_experiment_config(raw)
    assert cfg.experiment_id == "alias_exp"


def test_missing_required_fields() -> None:
    with pytest.raises(ExperimentConfigError, match="missing required"):
        load_experiment_config({"seed": 1})


def test_unknown_keys_rejected_in_strict_mode() -> None:
    with pytest.raises(ExperimentConfigError, match="unknown config keys"):
        load_experiment_config(_valid_raw(not_a_real_key=True), strict=True)


def test_invalid_model_name() -> None:
    with pytest.raises(ExperimentConfigError, match="model_name"):
        load_experiment_config(_valid_raw(model_name="transformer_xl"))


def test_load_from_yaml_file(tmp_path: Path) -> None:
    path = tmp_path / "exp.yaml"
    path.write_text(yaml.safe_dump(_valid_raw(resume=True)), encoding="utf-8")
    cfg = load_experiment_config(path)
    assert cfg.resume is True
    assert cfg.last_checkpoint_path(tmp_path).name == "last.ckpt"
