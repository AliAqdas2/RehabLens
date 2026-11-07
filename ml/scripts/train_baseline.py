#!/usr/bin/env python3
"""Train and evaluate Stage 04 baselines from a YAML config."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.dataset.splits import load_subject_splits
from rehablens_ml.envfile import load_env_file
from rehablens_ml.features.matrix import build_feature_matrix
from rehablens_ml.features.table_builder import build_gt2d_frame_table, load_mediapipe_csv_dir
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.evaluate import train_eval_baseline_suite

logger = get_logger(__name__)


def _load_config(path: Path) -> dict[str, Any]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Config must be a mapping")
    return raw


def _resolve(path_value: str | Path, root: Path = ROOT) -> Path:
    path = Path(path_value)
    return path if path.is_absolute() else root / path


def metrics_to_markdown(report: dict[str, Any], config_name: str) -> str:
    lines = [
        f"# Baseline results — `{config_name}`",
        "",
        "Redacted numeric summary only. No dataset URLs, paths to confidential media, or raw annotations.",
        "",
        f"- Seed: `{report.get('seed')}`",
        f"- Feature source: `{report.get('feature_source')}`",
        f"- Rows: **{report.get('n_rows')}**",
        f"- Train / cal / test subjects: "
        f"**{report.get('n_train_subjects')}** / "
        f"**{report.get('n_calibration_subjects')}** / "
        f"**{report.get('n_test_subjects')}**",
        "",
        "## Models",
        "",
    ]
    models = report.get("models", {})
    if "geometric" in models:
        geom = models["geometric"]
        lines.append("### Geometric (no learning)")
        lines.append("")
        lines.append(f"- n={geom.get('n')} MAE={geom.get('mae')} RMSE={geom.get('rmse')}")
        if geom.get("by_exercise"):
            lines.append("- By exercise:")
            for ex, stats in sorted(geom["by_exercise"].items()):
                lines.append(f"  - `{ex}`: MAE={stats['mae']:.3f} (n={stats['n']})")
        lines.append("")
    for name in ("mlp", "gbr"):
        if name not in models:
            continue
        block = models[name]
        lines.append(f"### {name.upper()}")
        lines.append("")
        for split_name, stats in (block.get("splits") or {}).items():
            mae = stats.get("mae")
            mae_s = "n/a" if mae is None else f"{mae:.3f}"
            lines.append(f"- `{split_name}`: n={stats.get('n')} MAE={mae_s} RMSE={stats.get('rmse')}")
        lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```bash")
    lines.append(
        "PYTHONPATH=ml ml/.venv/bin/python ml/scripts/train_baseline.py "
        "--config configs/baseline_v1.yaml"
    )
    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "baseline_v1.yaml")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--package-root", type=Path, default=None)
    parser.add_argument("--smoke", action="store_true", help="Force smoke subset from config")
    parser.add_argument("--write-docs", action="store_true", help="Write documentation/baseline_results.md")
    args = parser.parse_args(argv)

    load_env_file(args.env_file)
    config = _load_config(_resolve(args.config))
    paths = config.get("paths", {})
    smoke_cfg = config.get("smoke", {})
    smoke = bool(args.smoke or smoke_cfg.get("enabled"))

    splits = load_subject_splits(_resolve(config["splits_path"]))
    feature_source = str(config.get("feature_source", "gt2d")).lower()
    exercises = [str(e).zfill(2) for e in config.get("exercises", [])]
    cameras = [int(c) for c in config.get("cameras", list(range(5)))]
    seed = int(config.get("seed", 42))
    models = list(config.get("models", ["geometric", "mlp", "gbr"]))

    subjects = None
    max_frames = None
    if smoke:
        subjects = list(smoke_cfg.get("subjects") or [])
        cameras = [int(c) for c in smoke_cfg.get("cameras", cameras)]
        max_frames = smoke_cfg.get("max_frames_per_clip")
        logger.info("Smoke mode subjects=%s cameras=%s max_frames=%s", subjects, cameras, max_frames)

    try:
        if feature_source == "mediapipe":
            mp_dir = _resolve(paths.get("mediapipe_dir", "artifacts/mediapipe"))
            raw_frames = load_mediapipe_csv_dir(mp_dir)
            if raw_frames.empty:
                raise FileNotFoundError(f"No MediaPipe CSVs under {mp_dir}")
            if subjects:
                raw_frames = raw_frames[raw_frames["subject"].isin(subjects)]
            if exercises:
                raw_frames = raw_frames[raw_frames["exercise"].astype(str).str.zfill(2).isin(exercises)]
            if cameras:
                raw_frames = raw_frames[raw_frames["camera"].astype(int).isin(cameras)]
        else:
            package_root = args.package_root or paths.get("package_root", "datasets/uco_phyrehab_modal")
            package_root = _resolve(package_root)
            raw_frames = build_gt2d_frame_table(
                package_root,
                exercises=exercises,
                cameras=cameras,
                subjects=subjects,
                max_frames_per_clip=int(max_frames) if max_frames is not None else None,
            )
            if raw_frames.empty:
                raise FileNotFoundError(f"No usable gt2d frames under {package_root.name}")

        frame_table = build_feature_matrix(raw_frames, splits=splits, feature_source=feature_source)
        mlp_cfg = config.get("mlp", {})
        gbr_cfg = config.get("gbr", {})
        mlp_kwargs = {
            "hidden_layer_sizes": tuple(mlp_cfg.get("hidden_layer_sizes", [128, 64])),
            "max_iter": int(mlp_cfg.get("max_iter", 400)),
            "alpha": float(mlp_cfg.get("alpha", 1e-4)),
        }
        gbr_kwargs = {
            "n_estimators": int(gbr_cfg.get("n_estimators", 200)),
            "max_depth": int(gbr_cfg.get("max_depth", 3)),
            "learning_rate": float(gbr_cfg.get("learning_rate", 0.05)),
        }
        report = train_eval_baseline_suite(
            frame_table,
            seed=seed,
            models=models,
            mlp_kwargs=mlp_kwargs,
            gbr_kwargs=gbr_kwargs,
        )
        report["config_name"] = config.get("name", "baseline")
        report["feature_source"] = feature_source
        report["smoke"] = smoke
        report["exercises"] = exercises

        metrics_json = _resolve(paths.get("metrics_json", "artifacts/baseline_v1_metrics.json"))
        metrics_json.parent.mkdir(parents=True, exist_ok=True)
        metrics_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        logger.info("Wrote metrics JSON name=%s", metrics_json.name)

        if args.write_docs:
            md_path = _resolve(paths.get("metrics_markdown", "documentation/baseline_results.md"))
            md_path.parent.mkdir(parents=True, exist_ok=True)
            md_path.write_text(metrics_to_markdown(report, str(config.get("name", "baseline"))), encoding="utf-8")
            logger.info("Wrote metrics markdown name=%s", md_path.name)

        test_mae = (
            report.get("models", {}).get("gbr", {}).get("splits", {}).get("test", {}).get("mae")
        )
        logger.info("Baseline complete test_gbr_mae=%s", test_mae)
    except Exception as exc:  # noqa: BLE001
        logger.error("Baseline training failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
