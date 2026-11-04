"""
Modal job: download/extract UCO package onto a persistent Volume.

Credentials come from a Modal Secret (name only in source). Never embed URLs.
"""

from __future__ import annotations

import os
from pathlib import Path

import modal

from rehablens_ml.config import (
    DEFAULT_MODAL_APP_NAME,
    DEFAULT_MODAL_SECRET_NAME,
    DEFAULT_MODAL_VOLUME_NAME,
    ENV_GDRIVE_URL,
    ENV_MODAL_SECRET_NAME,
)
from rehablens_ml.dataset.extract import extract_archive
from rehablens_ml.dataset.gdrive import download_with_gdown
from rehablens_ml.dataset.inventory import build_inventory
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
# Steady throttle (~4 MiB/s) to reduce bursty Drive access.
GDOWN_SPEED_BPS = 4 * 1024 * 1024


def _secret_name() -> str:
    return os.environ.get(ENV_MODAL_SECRET_NAME, DEFAULT_MODAL_SECRET_NAME).strip() or (
        DEFAULT_MODAL_SECRET_NAME
    )


app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
uco_secret = modal.Secret.from_name(_secret_name())

image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("requests", "numpy", "pandas", "gdown")
    .add_local_python_source("rehablens_ml")
)


@app.function(
    image=image,
    secrets=[uco_secret],
    volumes={MOUNT: volume},
    timeout=60 * 60 * 3,
    memory=8192,
)
def download_and_extract(*, force: bool = False) -> dict[str, object]:
    """Download once into the Volume unless force=True or package missing."""
    root = Path(MOUNT)
    archive = root / "uco_phyrehab_modal.zip"
    package = root / "uco_phyrehab_modal"
    marker = package / "MANIFEST.json"

    if marker.is_file() and not force:
        inventory = build_inventory(package)
        volume.commit()
        return {
            "status": "cached",
            "subjects": inventory.n_subjects,
            "sessions": inventory.n_sessions,
            "incomplete_sessions": inventory.incomplete_sessions,
            "archive_present": archive.is_file(),
        }

    url = os.environ.get(ENV_GDRIVE_URL, "").strip()
    if not url:
        return {
            "status": "missing_secret_value",
            "detail": f"{ENV_GDRIVE_URL} not present in Modal Secret",
        }

    # Resume if a partial/full archive already exists on the Volume.
    download_with_gdown(
        url,
        archive,
        resume=True,
        speed=GDOWN_SPEED_BPS,
        timeout=(30, 600),
    )
    staging = root / ".extract_uco_phyrehab_modal"
    package_root = extract_archive(archive, staging, clean=True)
    if package.exists():
        import shutil

        shutil.rmtree(package)
    package_root.rename(package)
    if staging.exists():
        import shutil

        shutil.rmtree(staging, ignore_errors=True)

    inventory = build_inventory(package)
    volume.commit()
    logger.info(
        "Modal dataset ready (subjects=%s sessions=%s)",
        inventory.n_subjects,
        inventory.n_sessions,
    )
    return {
        "status": "downloaded",
        "subjects": inventory.n_subjects,
        "sessions": inventory.n_sessions,
        "incomplete_sessions": inventory.incomplete_sessions,
        "videos": inventory.n_videos,
    }


@app.local_entrypoint()
def main(force: bool = False) -> None:
    """
    Prefer: modal run --detach modal/download_dataset.py --force

    --detach keeps the remote job alive if this laptop disconnects/sleeps/powers off.
    Data lands on Modal Volume ``rehablens-uco`` under /uco_phyrehab_modal/.
    """
    logger.info(
        "Starting Modal dataset job (force=%s). Use --detach so it survives laptop shutdown.",
        force,
    )
    result = download_and_extract.remote(force=force)
    logger.info("modal_download_result=%s", result)
