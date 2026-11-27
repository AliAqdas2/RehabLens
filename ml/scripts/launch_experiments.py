#!/usr/bin/env python3
"""Launch Stage 08 experiment grid runs (local dry-run or Modal)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.experiments.grid import expand_experiment_grid, load_experiment_grid
from rehablens_ml.logging_utils import get_logger

logger = get_logger("launch_experiments")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch RehabLens Stage 08 experiment grid")
    parser.add_argument(
        "--grid",
        type=Path,
        default=ROOT / "configs" / "experiments" / "grid_v1.yaml",
    )
    parser.add_argument("--dry-run", action="store_true", help="List expanded experiments only")
    parser.add_argument("--modal", action="store_true", help="Run grid on Modal via run_grid.py")
    parser.add_argument("--smoke", action="store_true", help="Smoke mode (tiny subject subset)")
    parser.add_argument(
        "--only",
        type=str,
        default="",
        help="Comma-separated experiment_id filter",
    )
    parser.add_argument(
        "--write-json",
        type=Path,
        default=None,
        help="Optional path to write expanded experiment configs JSON",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    grid = load_experiment_grid(args.grid)
    specs = expand_experiment_grid(args.grid)
    if args.only:
        wanted = {part.strip() for part in args.only.split(",") if part.strip()}
        specs = [s for s in specs if s.experiment_id in wanted]

    summary = {
        "grid_id": grid.grid_id,
        "selection": {
            "split": grid.selection.split,
            "metric": grid.selection.metric,
            "higher_is_better": grid.selection.higher_is_better,
        },
        "n_experiments": len(specs),
        "experiment_ids": [s.experiment_id for s in specs],
        "ablations": sorted({s.ablation for s in specs if s.ablation}),
    }
    print(json.dumps(summary, indent=2))

    if args.write_json:
        payload = {
            "grid_id": grid.grid_id,
            "experiments": [
                {
                    "experiment_id": s.experiment_id,
                    "ablation": s.ablation,
                    "tags": list(s.tags),
                    "config": s.config.to_dict(),
                }
                for s in specs
            ],
        }
        args.write_json.parent.mkdir(parents=True, exist_ok=True)
        args.write_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        logger.info("Wrote expanded grid JSON name=%s", args.write_json.name)

    if args.dry_run and not args.modal:
        return 0

    if not args.modal:
        logger.error("Specify --modal to launch remote jobs, or --dry-run to list only")
        return 2

    cmd = [
        str(ROOT / "ml" / ".venv" / "bin" / "modal"),
        "run",
        str(ROOT / "ml" / "modal" / "run_grid.py"),
        "--grid-path",
        str(args.grid.resolve()),
    ]
    if args.smoke:
        cmd.append("--smoke")
    if args.only:
        cmd.extend(["--only", args.only])

    logger.info("Launching Modal grid: %s", " ".join(cmd))
    completed = subprocess.run(cmd, cwd=str(ROOT / "ml"), check=False)
    return int(completed.returncode)


if __name__ == "__main__":
    raise SystemExit(main())
