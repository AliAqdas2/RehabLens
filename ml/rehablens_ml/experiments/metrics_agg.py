"""Aggregate evaluation JSON into a calibration-ranked leaderboard."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from rehablens_ml.experiments.grid import (
    ExperimentGridError,
    GridSelectionPolicy,
    select_best_experiment,
)


@dataclass(frozen=True)
class LeaderboardRow:
    experiment_id: str
    status: str
    ablation: str
    selection_split: str
    selection_metric: str
    selection_value: float | None
    calibration_mae: float | None
    calibration_rmse: float | None
    test_mae: float | None
    test_rmse: float | None
    selective_test_mae_at_0_8: float | None
    n_calibration: int | None
    n_test: int | None
    config_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "status": self.status,
            "ablation": self.ablation,
            "selection_split": self.selection_split,
            "selection_metric": self.selection_metric,
            "selection_value": self.selection_value,
            "calibration_mae": self.calibration_mae,
            "calibration_rmse": self.calibration_rmse,
            "test_mae": self.test_mae,
            "test_rmse": self.test_rmse,
            "selective_test_mae_at_0_8": self.selective_test_mae_at_0_8,
            "n_calibration": self.n_calibration,
            "n_test": self.n_test,
            "config_summary": self.config_summary,
        }


def extract_selection_metrics(
    report: Mapping[str, Any],
    *,
    policy: GridSelectionPolicy,
) -> dict[str, Any]:
    """
    Pull selection metrics from an ``evaluation_v1.json``-shaped report.

    Raises if the caller asks for the test split.
    """
    if policy.split == "test":
        raise ExperimentGridError("refusing to extract selection metrics from test split")

    accuracy = report.get("accuracy") or {}
    split_block = accuracy.get(policy.split) or {}
    if not isinstance(split_block, Mapping):
        split_block = {}

    value = split_block.get(policy.metric)
    return {
        "split": policy.split,
        "metric": policy.metric,
        "value": float(value) if value is not None else None,
        "mae": split_block.get("mae"),
        "rmse": split_block.get("rmse"),
        "n": split_block.get("n"),
    }


def _selective_risk_at(
    report: Mapping[str, Any],
    *,
    target_coverage: float = 0.8,
) -> float | None:
    points = (report.get("selective") or {}).get("points") or []
    for point in points:
        if abs(float(point.get("target_coverage", -1)) - target_coverage) < 1e-9:
            risk = point.get("risk_mae")
            return float(risk) if risk is not None else None
    return None


def _config_summary(report: Mapping[str, Any]) -> dict[str, Any]:
    cfg = dict(report.get("config") or {})
    keep = ("seed", "feature_source", "window_size", "cameras", "exercises", "epochs", "model")
    return {key: cfg[key] for key in keep if key in cfg}


def row_from_evaluation_report(
    report: Mapping[str, Any],
    *,
    policy: GridSelectionPolicy,
    ablation: str = "",
    status: str = "ok",
) -> LeaderboardRow:
    selection = extract_selection_metrics(report, policy=policy)
    cal = (report.get("accuracy") or {}).get("calibration") or {}
    test = report.get("full_coverage_test_mae") or (report.get("accuracy") or {}).get("test") or {}
    protocol = report.get("protocol") or {}
    return LeaderboardRow(
        experiment_id=str(report.get("experiment_id") or "unknown"),
        status=status,
        ablation=ablation or str((report.get("config") or {}).get("ablation") or ""),
        selection_split=policy.split,
        selection_metric=policy.metric,
        selection_value=selection.get("value"),
        calibration_mae=(float(cal["mae"]) if cal.get("mae") is not None else None),
        calibration_rmse=(float(cal["rmse"]) if cal.get("rmse") is not None else None),
        test_mae=(float(test["mae"]) if test.get("mae") is not None else None),
        test_rmse=(float(test["rmse"]) if test.get("rmse") is not None else None),
        selective_test_mae_at_0_8=_selective_risk_at(report),
        n_calibration=protocol.get("n_calibration"),
        n_test=protocol.get("n_test"),
        config_summary=_config_summary(report),
    )


def load_evaluation_reports(paths: Iterable[Path | str]) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    for path in paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ExperimentGridError(f"metrics file must be a JSON object: {Path(path).name}")
        reports.append(payload)
    return reports


def build_leaderboard(
    reports: Sequence[Mapping[str, Any]],
    *,
    policy: GridSelectionPolicy,
    ablation_by_id: Mapping[str, str] | None = None,
) -> tuple[list[LeaderboardRow], dict[str, Any] | None]:
    """
    Build ranked rows. Ranking / best pick uses calibration (non-test) only.

    Test metrics are attached for reporting after selection, never for ranking.
    """
    ablation_by_id = dict(ablation_by_id or {})
    rows = [
        row_from_evaluation_report(
            report,
            policy=policy,
            ablation=ablation_by_id.get(str(report.get("experiment_id")), ""),
        )
        for report in reports
    ]

    selectable = []
    for row in rows:
        selectable.append(
            {
                "experiment_id": row.experiment_id,
                "status": row.status,
                "selection_value": row.selection_value,
                "calibration_mae": row.calibration_mae,
                "test_mae": row.test_mae,
            }
        )

    best: dict[str, Any] | None
    try:
        best = select_best_experiment(selectable, policy=policy)
    except ExperimentGridError:
        best = None

    # Sort leaderboard the same way as selection (cal metric), test columns ignored.
    reverse = bool(policy.higher_is_better)

    def sort_key(row: LeaderboardRow) -> tuple[int, float, str]:
        if row.selection_value is None:
            return (1, 0.0, row.experiment_id)
        return (0, row.selection_value if not reverse else -row.selection_value, row.experiment_id)

    ranked = sorted(rows, key=sort_key)
    return ranked, best


def render_leaderboard_markdown(
    rows: Sequence[LeaderboardRow],
    *,
    best: Mapping[str, Any] | None,
    policy: GridSelectionPolicy,
    grid_id: str,
) -> str:
    lines = [
        f"# Experiments leaderboard — `{grid_id}`",
        "",
        "Selection uses **non-test** metrics only "
        f"(split=`{policy.split}`, metric=`{policy.metric}`, "
        f"higher_is_better=`{policy.higher_is_better}`).",
        "",
        "Test columns are reported for transparency after selection and were "
        "**not** used to choose the promoted configuration.",
        "",
        "| Rank | experiment_id | ablation | cal MAE | cal RMSE | test MAE | test RMSE | sel@0.8 test MAE |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for index, row in enumerate(rows, start=1):
        lines.append(
            "| {rank} | `{eid}` | {ablation} | {cal_mae} | {cal_rmse} | {test_mae} | {test_rmse} | {sel} |".format(
                rank=index,
                eid=row.experiment_id,
                ablation=row.ablation or "—",
                cal_mae=_fmt(row.calibration_mae),
                cal_rmse=_fmt(row.calibration_rmse),
                test_mae=_fmt(row.test_mae),
                test_rmse=_fmt(row.test_rmse),
                sel=_fmt(row.selective_test_mae_at_0_8),
            )
        )

    lines.extend(["", "## Promoted configuration", ""])
    if best is None:
        lines.append("_No completed candidate available for promotion._")
    else:
        lines.append(
            f"- **Selected:** `{best.get('experiment_id')}` "
            f"(calibration `{policy.metric}` = {_fmt(best.get('selection_value'))})"
        )
        lines.append(f"- **Candidates considered:** {best.get('n_candidates')}")
        lines.append(
            "- Rationale: lowest calibration MAE among pre-registered grid runs "
            "(test metrics ignored during selection)."
        )
    lines.append("")
    return "\n".join(lines)


def _fmt(value: Any) -> str:
    if value is None:
        return "—"
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return str(value)
