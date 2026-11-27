"""Tests for Stage 08 experiment grid and calibration-only selection."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from rehablens_ml.experiments.grid import (
    ExperimentGridError,
    GridSelectionPolicy,
    expand_experiment_grid,
    load_experiment_grid,
    select_best_experiment,
)
from rehablens_ml.experiments.metrics_agg import (
    build_leaderboard,
    extract_selection_metrics,
    render_leaderboard_markdown,
)


ROOT = Path(__file__).resolve().parents[1]
GRID_PATH = ROOT / "configs" / "experiments" / "grid_v1.yaml"


def test_grid_v1_loads_and_expands() -> None:
    grid = load_experiment_grid(GRID_PATH)
    assert grid.grid_id == "grid_v1"
    assert grid.selection.split == "calibration"
    specs = expand_experiment_grid(GRID_PATH)
    assert len(specs) >= 5
    ids = [s.experiment_id for s in specs]
    assert len(ids) == len(set(ids))
    assert "ablation_baseline_w16_h64" in ids
    window8 = next(s for s in specs if s.experiment_id == "ablation_window_8")
    assert window8.config.window_size == 8
    assert window8.config.seed == 42


def test_selection_policy_rejects_test_split() -> None:
    with pytest.raises(ExperimentGridError, match="test"):
        GridSelectionPolicy(split="test", metric="mae")


def test_select_best_uses_calibration_values_only() -> None:
    rows = [
        {
            "experiment_id": "a",
            "status": "ok",
            "selection_value": 8.0,
            "test_mae": 1.0,  # better on test — must not win
        },
        {
            "experiment_id": "b",
            "status": "ok",
            "selection_value": 6.0,
            "test_mae": 9.0,
        },
        {
            "experiment_id": "c",
            "status": "failed",
            "selection_value": 1.0,
            "test_mae": 0.1,
        },
    ]
    best = select_best_experiment(
        rows,
        policy=GridSelectionPolicy(split="calibration", metric="mae"),
    )
    assert best["experiment_id"] == "b"
    assert best["selection_value"] == 6.0


def test_extract_selection_metrics_reads_calibration() -> None:
    report = {
        "accuracy": {
            "calibration": {"mae": 5.0, "rmse": 6.0, "n": 10},
            "test": {"mae": 1.0, "rmse": 2.0, "n": 10},
        }
    }
    metrics = extract_selection_metrics(
        report,
        policy=GridSelectionPolicy(split="calibration", metric="mae"),
    )
    assert metrics["value"] == 5.0
    assert metrics["split"] == "calibration"


def test_build_leaderboard_ranks_by_calibration() -> None:
    reports = [
        {
            "experiment_id": "worse_cal",
            "accuracy": {
                "calibration": {"n": 10, "mae": 9.0, "rmse": 10.0},
                "test": {"n": 10, "mae": 2.0, "rmse": 3.0},
            },
            "full_coverage_test_mae": {"n": 10, "mae": 2.0, "rmse": 3.0},
            "selective": {"points": []},
            "protocol": {"n_calibration": 10, "n_test": 10},
            "config": {"window_size": 16},
        },
        {
            "experiment_id": "best_cal",
            "accuracy": {
                "calibration": {"n": 10, "mae": 4.0, "rmse": 5.0},
                "test": {"n": 10, "mae": 8.0, "rmse": 9.0},
            },
            "full_coverage_test_mae": {"n": 10, "mae": 8.0, "rmse": 9.0},
            "selective": {
                "points": [
                    {"target_coverage": 0.8, "risk_mae": 7.5},
                ]
            },
            "protocol": {"n_calibration": 10, "n_test": 10},
            "config": {"window_size": 8},
        },
    ]
    policy = GridSelectionPolicy(split="calibration", metric="mae")
    rows, best = build_leaderboard(reports, policy=policy)
    assert best is not None
    assert best["experiment_id"] == "best_cal"
    assert rows[0].experiment_id == "best_cal"
    md = render_leaderboard_markdown(rows, best=best, policy=policy, grid_id="unit")
    assert "best_cal" in md
    assert "non-test" in md.lower() or "calibration" in md


def test_grid_yaml_has_no_secret_like_keys() -> None:
    raw = yaml.safe_load(GRID_PATH.read_text(encoding="utf-8"))
    dumped = yaml.safe_dump(raw).lower()
    for needle in ("drive.google", "gdrive", "password", "api_key", "secret", ".env"):
        assert needle not in dumped
