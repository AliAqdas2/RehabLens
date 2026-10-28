"""
Secret-aware Modal app stub for RehabLens UCO workloads.

This module intentionally does not download data or embed credential values.
Remote jobs must read UCO_PHYREHAB_GDRIVE_URL from a Modal Secret.
"""

from __future__ import annotations

import os

import modal

from rehablens_ml.config import (
    DEFAULT_MODAL_APP_NAME,
    DEFAULT_MODAL_SECRET_NAME,
    DEFAULT_MODAL_VOLUME_NAME,
    ENV_GDRIVE_URL,
    ENV_MODAL_SECRET_NAME,
)
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT_PATH = "/data"


def _secret_name() -> str:
    return os.environ.get(ENV_MODAL_SECRET_NAME, DEFAULT_MODAL_SECRET_NAME).strip() or (
        DEFAULT_MODAL_SECRET_NAME
    )


app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

# Reference secret by name only — never embed URL values in source.
uco_secret = modal.Secret.from_name(_secret_name())

stub_image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "numpy",
    "pandas",
    "requests",
)


@app.function(
    image=stub_image,
    secrets=[uco_secret],
    volumes={MOUNT_PATH: volume},
    timeout=60,
)
def healthcheck() -> dict[str, object]:
    """
    Verify the Modal Secret is attached without exposing its value.

    Returns presence flags only.
    """
    present = bool(os.environ.get(ENV_GDRIVE_URL, "").strip())
    logger.info(
        "Modal healthcheck: secret_name=%s gdrive_url_present=%s volume=%s",
        _secret_name(),
        present,
        VOLUME_NAME,
    )
    return {
        "app": APP_NAME,
        "volume": VOLUME_NAME,
        "secret_name": _secret_name(),
        "gdrive_url_present": present,
        "mount": MOUNT_PATH,
        "status": "ok" if present else "missing_secret_value",
    }


@app.local_entrypoint()
def main() -> None:
    """Local entry: print non-secret wiring info. Does not deploy download jobs."""
    result = healthcheck.remote()
    # Result contains booleans/names only.
    logger.info("healthcheck_result=%s", result)
