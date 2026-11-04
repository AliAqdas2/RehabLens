#!/usr/bin/env python3
"""Download and extract the confidential UCO package using local .env credentials."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.config import ConfigError, load_settings
from rehablens_ml.dataset.extract import DatasetExtractError, extract_archive
from rehablens_ml.dataset.gdrive import (
    GDriveDownloadError,
    download_share_url,
    download_with_gdown,
)
from rehablens_ml.dataset.inventory import build_inventory, write_inventory_outputs
from rehablens_ml.envfile import load_env_file
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)


def _normalize_to_dest(package_root: Path, dest: Path) -> Path:
    package_root = package_root.resolve()
    dest = dest.resolve()
    if package_root == dest:
        return dest
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(package_root), str(dest))
    return dest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--env-file",
        type=Path,
        default=ROOT / ".env",
        help="Path to local env file (default: repo .env)",
    )
    parser.add_argument(
        "--archive",
        type=Path,
        default=None,
        help="Archive output path (default: datasets/<root_name>.zip)",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help="Final package directory (default: settings.local_dataset_root)",
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Skip download and only extract/inventory an existing archive",
    )
    parser.add_argument(
        "--downloader",
        choices=("gdown", "requests"),
        default="gdown",
        help="Download backend (default: gdown)",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=4 * 1024 * 1024,
        help="Optional gdown throttle in bytes/sec (default: 4 MiB/s)",
    )
    parser.add_argument(
        "--inventory-md",
        type=Path,
        default=ROOT / "documentation" / "dataset_inventory.md",
    )
    parser.add_argument(
        "--inventory-json",
        type=Path,
        default=ROOT / "datasets" / "inventory_full.json",
        help="Full inventory JSON under gitignored datasets/",
    )
    args = parser.parse_args(argv)

    keys = load_env_file(args.env_file)
    logger.info("Loaded env keys from file: %s", ",".join(keys) if keys else "<none>")

    try:
        settings = load_settings(require_gdrive_url=not args.skip_download)
    except ConfigError as exc:
        logger.error("%s", exc)
        return 2

    dest = Path(args.dest) if args.dest else settings.local_dataset_root
    if not dest.is_absolute():
        dest = ROOT / dest
    archive = Path(args.archive) if args.archive else dest.parent / f"{dest.name}.zip"
    if not archive.is_absolute():
        archive = ROOT / archive

    staging = dest.parent / f".extract_{dest.name}"

    try:
        if not args.skip_download:
            url = settings.require_gdrive_url()
            last_logged = {"n": 0}

            def _progress(n: int) -> None:
                # Log about every 256 MiB to confirm steady progress without spam.
                if n - last_logged["n"] >= 256 * 1024 * 1024 or n < 1024 * 1024:
                    logger.info("download_progress_bytes=%s", n)
                    last_logged["n"] = n

            if args.downloader == "gdown":
                download_with_gdown(
                    url,
                    archive,
                    resume=True,
                    speed=args.speed,
                    progress_callback=_progress,
                    timeout=(30, 600),
                )
            else:
                download_share_url(
                    url,
                    archive,
                    single_shot=True,
                    timeout=(30, 600),
                    chunk_size=1024 * 1024,
                    progress_callback=_progress,
                )
        if not archive.is_file():
            logger.error("Archive missing: %s", archive.name)
            return 3
        if staging.exists():
            shutil.rmtree(staging)
        package_root = extract_archive(archive, staging)
        package_root = _normalize_to_dest(package_root, dest)
        if staging.exists() and staging.resolve() != package_root.resolve():
            shutil.rmtree(staging, ignore_errors=True)

        inventory = build_inventory(package_root)
        inv_md = args.inventory_md
        inv_json = args.inventory_json
        if not inv_md.is_absolute():
            inv_md = ROOT / inv_md
        if not inv_json.is_absolute():
            inv_json = ROOT / inv_json
        write_inventory_outputs(inventory, markdown_path=inv_md, json_path=inv_json)
        logger.info(
            "Inventory written (subjects=%s sessions=%s incomplete=%s)",
            inventory.n_subjects,
            inventory.n_sessions,
            inventory.incomplete_sessions,
        )
    except (GDriveDownloadError, DatasetExtractError, OSError, ValueError) as exc:
        logger.error("Dataset acquisition failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
