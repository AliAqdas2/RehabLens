#!/usr/bin/env python3
"""Build processed target tables from an extracted UCO PhysRehab package."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.config import load_settings
from rehablens_ml.dataset.extract import validate_dataset_root
from rehablens_ml.dataset.targets import INITIAL_EXERCISES
from rehablens_ml.envfile import load_env_file
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.preprocess.pipeline import build_processed_dataset

logger = get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Extracted package root (default: settings.local_dataset_root)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "data" / "processed" / "v1",
        help="Gitignored output directory for CSV/markdown artifacts",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=ROOT / ".env",
    )
    parser.add_argument(
        "--exercises",
        nargs="+",
        default=list(INITIAL_EXERCISES),
        help="Exercise IDs to include (default: initial RehabLens subset)",
    )
    parser.add_argument(
        "--probe-video",
        action="store_true",
        help="Optionally probe mp4 frame counts via OpenCV (slower)",
    )
    args = parser.parse_args(argv)

    load_env_file(args.env_file)
    settings = load_settings(require_gdrive_url=False)
    root = Path(args.root) if args.root else settings.local_dataset_root
    if not root.is_absolute():
        root = ROOT / root
    output_dir = args.output_dir if args.output_dir.is_absolute() else ROOT / args.output_dir

    try:
        validate_dataset_root(root)
        result = build_processed_dataset(
            root,
            output_dir,
            exercises=args.exercises,
            include_video_probe=bool(args.probe_video),
        )
        logger.info(
            "OK frames=%s sessions_emitted=%s excluded=%s summary=%s",
            result.n_frame_rows,
            result.n_sessions_emitted,
            result.n_sessions_excluded,
            result.output_summary_md.name,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        logger.error("Processed dataset build failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
