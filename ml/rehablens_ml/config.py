"""Environment-based configuration. Secrets are never hardcoded."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Env key for the confidential dataset share URL (value lives only in local .env / Modal Secret).
ENV_GDRIVE_URL = "UCO_PHYREHAB_GDRIVE_URL"
ENV_LOCAL_ROOT = "UCO_PHYREHAB_LOCAL_ROOT"
ENV_MODAL_SECRET_NAME = "MODAL_UCO_SECRET_NAME"

DEFAULT_MODAL_SECRET_NAME = "uco-phyrehab"
DEFAULT_MODAL_APP_NAME = "rehablens-uco"
DEFAULT_MODAL_VOLUME_NAME = "rehablens-uco"
DEFAULT_LOCAL_ROOT = Path("datasets") / "uco_phyrehab_modal"


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


def _optional_env(name: str) -> str | None:
    value = os.environ.get(name)
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


@dataclass(frozen=True)
class Settings:
    """Runtime settings. Secret fields must not be logged."""

    modal_secret_name: str
    modal_app_name: str
    modal_volume_name: str
    local_dataset_root: Path
    gdrive_url: str | None = None

    def require_gdrive_url(self) -> str:
        """Return the Drive URL or fail closed without echoing the value."""
        if not self.gdrive_url:
            raise ConfigError(
                f"Missing required environment variable {ENV_GDRIVE_URL}. "
                "Set it in local .env or provide it via the configured Modal Secret."
            )
        return self.gdrive_url


def load_settings(*, require_gdrive_url: bool = False) -> Settings:
    """
    Load settings from environment variables only.

    Does not read files other than what the process environment already provides.
    Never logs secret values.
    """
    settings = Settings(
        modal_secret_name=_optional_env(ENV_MODAL_SECRET_NAME) or DEFAULT_MODAL_SECRET_NAME,
        modal_app_name=DEFAULT_MODAL_APP_NAME,
        modal_volume_name=DEFAULT_MODAL_VOLUME_NAME,
        local_dataset_root=Path(
            _optional_env(ENV_LOCAL_ROOT) or str(DEFAULT_LOCAL_ROOT)
        ),
        gdrive_url=_optional_env(ENV_GDRIVE_URL),
    )
    if require_gdrive_url:
        settings.require_gdrive_url()
    return settings
