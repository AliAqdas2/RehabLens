#!/usr/bin/env python3
"""Build a redacted inventory from an already-extracted local package root."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

from rehablens_ml.config import load_settings
from rehablens_ml.dataset.extract import validate_dataset_root
from rehablens_ml.dataset.inventory import build_inventory, write_inventory_outputs
from rehablens_ml.envfile import load_env_file
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Package root containing MANIFEST.json (default: settings.local_dataset_root)",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=ROOT / ".env",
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
    )
    args = parser.parse_args(argv)
    load_env_file(args.env_file)
    settings = load_settings(require_gdrive_url=False)
    root = Path(args.root) if args.root else settings.local_dataset_root
    if not root.is_absolute():
        root = ROOT / root
    try:
        validate_dataset_root(root)
        inventory = build_inventory(root)
        inv_md = args.inventory_md if args.inventory_md.is_absolute() else ROOT / args.inventory_md
        inv_json = (
            args.inventory_json
            if args.inventory_json.is_absolute()
            else ROOT / args.inventory_json
        )
        write_inventory_outputs(inventory, markdown_path=inv_md, json_path=inv_json)
        logger.info(
            "Inventory OK (subjects=%s sessions=%s incomplete=%s)",
            inventory.n_subjects,
            inventory.n_sessions,
            inventory.incomplete_sessions,
        )
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        logger.error("Audit failed: %s", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
