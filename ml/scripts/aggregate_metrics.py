#!/usr/bin/env python3
"""Aggregate Stage 08 evaluation JSON into a calibration-ranked leaderboard."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.experiments.grid import load_experiment_grid
from rehablens_ml.experiments.metrics_agg import (
    build_leaderboard,
    load_evaluation_reports,
    render_leaderboard_markdown,
)
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.training.config import load_experiment_config

logger = get_logger("aggregate_metrics")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Aggregate RehabLens experiment metrics")
    parser.add_argument(
        "--grid",
        type=Path,
        default=ROOT / "configs" / "experiments" / "grid_v1.yaml",
    )
    parser.add_argument(
        "--metrics-root",
        type=Path,
        required=True,
        help="Directory containing <experiment_id>/evaluation_v1.json (local copy)",
    )
    parser.add_argument(
        "--leaderboard-out",
        type=Path,
        default=ROOT / "documentation" / "experiments_leaderboard.md",
    )
    parser.add_argument(
        "--summary-json-out",
        type=Path,
        default=None,
    )
    parser.add_argument(
        "--final-config-out",
        type=Path,
        default=ROOT / "configs" / "experiments" / "final_v1.yaml",
    )
    parser.add_argument(
        "--from-grid-result",
        type=Path,
        default=None,
        help="Optional Modal grid result JSON (results[].experiment_id + paths under metrics-root)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    grid = load_experiment_grid(args.grid)
    ablation_by_id = {s.experiment_id: s.ablation for s in grid.experiments}

    report_paths: list[Path] = []
    if args.from_grid_result is not None:
        payload = json.loads(args.from_grid_result.read_text(encoding="utf-8"))
        for row in payload.get("results") or []:
            eid = str(row.get("experiment_id") or "")
            if not eid:
                continue
            candidate = args.metrics_root / eid / "evaluation_v1.json"
            if candidate.is_file():
                report_paths.append(candidate)
    else:
        report_paths = sorted(args.metrics_root.glob("*/evaluation_v1.json"))

    if not report_paths:
        logger.error("No evaluation_v1.json files found under %s", args.metrics_root.name)
        return 1

    reports = load_evaluation_reports(report_paths)
    rows, best = build_leaderboard(
        reports,
        policy=grid.selection,
        ablation_by_id=ablation_by_id,
    )
    markdown = render_leaderboard_markdown(
        rows,
        best=best,
        policy=grid.selection,
        grid_id=grid.grid_id,
    )
    args.leaderboard_out.parent.mkdir(parents=True, exist_ok=True)
    args.leaderboard_out.write_text(markdown, encoding="utf-8")
    logger.info("Wrote leaderboard name=%s", args.leaderboard_out.name)

    summary = {
        "grid_id": grid.grid_id,
        "selection": {
            "split": grid.selection.split,
            "metric": grid.selection.metric,
            "higher_is_better": grid.selection.higher_is_better,
        },
        "best": best,
        "rows": [row.to_dict() for row in rows],
    }
    if args.summary_json_out is not None:
        args.summary_json_out.parent.mkdir(parents=True, exist_ok=True)
        args.summary_json_out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    if best is not None:
        winner = next(s for s in grid.experiments if s.experiment_id == best["experiment_id"])
        # Promote as final_v1 with stable experiment_id for Stage 09.
        promoted = winner.config.to_dict()
        promoted["experiment_id"] = "final_v1"
        promoted["notes"] = (
            f"Promoted from {winner.experiment_id} ({winner.ablation or 'baseline'}) "
            f"by calibration {grid.selection.metric}="
            f"{best.get('selection_value')}. Test metrics were not used for selection."
        )
        # Keep exercise IDs zero-padded strings in YAML (avoid 09 → int).
        promoted["exercises"] = [str(e).zfill(2) for e in promoted.get("exercises") or []]
        # Re-validate before write.
        load_experiment_config(promoted, strict=True)
        import yaml

        class _SafeQuotedDumper(yaml.SafeDumper):
            pass

        def _represent_str(dumper: yaml.SafeDumper, data: str) -> yaml.Node:
            # Quote short zero-padded IDs so PyYAML does not emit bare 09.
            style = "'" if data.isdigit() and len(data) <= 2 else None
            return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)

        _SafeQuotedDumper.add_representer(str, _represent_str)

        args.final_config_out.parent.mkdir(parents=True, exist_ok=True)
        args.final_config_out.write_text(
            yaml.dump(promoted, Dumper=_SafeQuotedDumper, sort_keys=False),
            encoding="utf-8",
        )
        logger.info(
            "Wrote final config name=%s from winner=%s",
            args.final_config_out.name,
            winner.experiment_id,
        )

    print(
        json.dumps(
            {
                "leaderboard": args.leaderboard_out.name,
                "best_experiment_id": None if best is None else best.get("experiment_id"),
                "n_rows": len(rows),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
