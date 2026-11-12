#!/usr/bin/env python3
"""Train Stage 05 temporal model and compare against Stage 04 baselines."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.data.window_dataset import build_windows_from_frame_table
from rehablens_ml.dataset.splits import load_subject_splits
from rehablens_ml.envfile import load_env_file
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table, load_mediapipe_csv_dir
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.train_temporal import evaluate_temporal_model, train_temporal_regressor

logger = get_logger(__name__)


def _load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Config must be a mapping")
    return raw


def _resolve(path_value: str | Path, root: Path = ROOT) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else root / path


def report_to_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Temporal model results — `{report.get('config_name', 'model_v1')}`",
        "",
        "Redacted numeric summary. Same splits/features as Stage 04 for comparison.",
        "",
        f"- Seed: `{report.get('seed')}`",
        f"- Feature source: `{report.get('feature_source')}`",
        f"- Window size: `{report.get('window_size')}`",
        f"- Train/cal/test windows: "
        f"**{report.get('n_train_windows')}** / "
        f"**{report.get('n_calibration_windows')}** / "
        f"**{report.get('n_test_windows')}**",
        "",
        "## Comparison vs Stage 04 baseline (test MAE °)",
        "",
        "| Model | Test MAE (°) |",
        "| --- | ---: |",
    ]
    baseref = report.get("baseline_reference", {})
    lines.append(f"| Geometric GT2D (Stage 04) | {baseref.get('geometric_mae', 'n/a')} |")
    lines.append(f"| MLP (Stage 04) | {baseref.get('mlp_test_mae', 'n/a')} |")
    lines.append(f"| GBR (Stage 04) | {baseref.get('gbr_test_mae', 'n/a')} |")
    test = report.get("splits", {}).get("test", {})
    mae = test.get("mae")
    mae_s = "n/a" if mae is None else f"{mae:.3f}"
    lines.append(f"| Temporal CNN + conditioning (Stage 05) | {mae_s} |")
    lines.extend(["", "## Temporal splits", ""])
    for split_name, stats in (report.get("splits") or {}).items():
        lines.append(
            f"- `{split_name}`: n={stats.get('n')} MAE={stats.get('mae')} "
            f"RMSE={stats.get('rmse')} width={stats.get('mean_interval_width')}"
        )
    sel = report.get("selective", {})
    if sel:
        lines.extend(["", "## Selective abstention (calibration-fitted)", ""])
        lines.append(f"- Target coverage: `{sel.get('target_coverage')}`")
        lines.append(f"- Threshold: `{sel.get('threshold')}`")
        if "test" in sel:
            te = sel["test"]
            lines.append(f"- Test abstention rate: `{te.get('abstention_rate')}`")
            lines.append(f"- Accepted MAE: `{te.get('accepted_metrics', {}).get('mae')}`")
    unc = report.get("uncertainty", {})
    if unc:
        lines.extend(["", "## Uncertainty check", ""])
        lines.append(
            f"- Calibration |error| vs score correlation: `{unc.get('calibration_error_score_corr')}`"
        )
    lines.extend(
        [
            "",
            "## Reproduce",
            "",
            "```bash",
            "cd ml",
            "./.venv/bin/modal run modal/train_temporal.py --no-smoke",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "model_v1.yaml")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--package-root", type=Path, default=None)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--write-docs", action="store_true")
    args = parser.parse_args(argv)

    load_env_file(args.env_file)
    config = _load_config(_resolve(args.config))
    paths = config.get("paths", {})
    smoke_cfg = config.get("smoke", {})
    smoke = bool(args.smoke or smoke_cfg.get("enabled"))

    splits = load_subject_splits(_resolve(config["splits_path"]))
    feature_source = str(config.get("feature_source", "gt2d")).lower()
    exercises = [str(e).zfill(2) for e in config.get("exercises", [])]
    cameras = [int(c) for c in config.get("cameras", [2])]
    seed = int(config.get("seed", 42))
    window_size = int(config.get("window_size", 16))

    subjects = list(smoke_cfg.get("subjects") or []) if smoke else None
    max_frames = smoke_cfg.get("max_frames_per_clip") if smoke else None

    try:
        if feature_source == "mediapipe":
            raw = load_mediapipe_csv_dir(_resolve(paths.get("mediapipe_dir", "artifacts/mediapipe")))
            if subjects:
                raw = raw[raw["subject"].isin(subjects)]
        else:
            package_root = _resolve(args.package_root or paths.get("package_root", "datasets/uco_phyrehab_modal"))
            raw = build_gt2d_frame_table(
                package_root,
                exercises=exercises,
                cameras=cameras,
                subjects=subjects,
                max_frames_per_clip=int(max_frames) if max_frames is not None else None,
            )
        if raw.empty:
            raise FileNotFoundError("No frames available for temporal training")

        frame_table = build_feature_matrix(raw, splits=splits, feature_source=feature_source)
        batches = build_windows_from_frame_table(frame_table, window_size=window_size)
        model = train_temporal_regressor(
            batches["train"],
            seed=seed,
            epochs=int(config.get("epochs", 25)),
            batch_size=int(config.get("batch_size", 256)),
            lr=float(config.get("lr", 1e-3)),
            weight_decay=float(config.get("weight_decay", 1e-4)),
            model_config=config.get("model"),
        )
        eval_report = evaluate_temporal_model(
            model,
            batches,
            abstain_coverage=float(config.get("abstain_coverage", 0.8)),
        )
        report = {
            "config_name": config.get("name", "model_v1"),
            "seed": seed,
            "feature_source": feature_source,
            "window_size": window_size,
            "smoke": smoke,
            "n_train_windows": batches["train"].n_windows,
            "n_calibration_windows": batches["calibration"].n_windows,
            "n_test_windows": batches["test"].n_windows,
            "baseline_reference": config.get("baseline_reference", {}),
            "model_params": model.count_parameters(),
            **eval_report,
        }

        ckpt = _resolve(paths.get("checkpoint", "artifacts/checkpoints/model_v1.pt"))
        ckpt.parent.mkdir(parents=True, exist_ok=True)
        torch.save({"state_dict": model.state_dict(), "config": config}, ckpt)

        metrics_json = _resolve(paths.get("metrics_json", "artifacts/model_v1_metrics.json"))
        metrics_json.parent.mkdir(parents=True, exist_ok=True)
        metrics_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        logger.info("Wrote metrics JSON name=%s test_mae=%s", metrics_json.name, report.get("splits", {}).get("test", {}).get("mae"))

        if args.write_docs:
            md_path = _resolve(paths.get("metrics_markdown", "documentation/model_v1_results.md"))
            md_path.write_text(report_to_markdown(report), encoding="utf-8")
            logger.info("Wrote metrics markdown name=%s", md_path.name)
    except Exception as exc:  # noqa: BLE001
        logger.error("Temporal training failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
