"""Tests for environment-based configuration (no real secrets required)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from rehablens_ml.config import (
    ENV_GDRIVE_URL,
    ENV_LOCAL_ROOT,
    ENV_MODAL_SECRET_NAME,
    ConfigError,
    load_settings,
)


@pytest.fixture(autouse=True)
def _clear_relevant_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (ENV_GDRIVE_URL, ENV_LOCAL_ROOT, ENV_MODAL_SECRET_NAME):
        monkeypatch.delenv(key, raising=False)


def test_load_settings_without_gdrive_url_succeeds() -> None:
    settings = load_settings(require_gdrive_url=False)
    assert settings.gdrive_url is None
    assert settings.modal_secret_name == "uco-phyrehab"
    assert settings.modal_app_name == "rehablens-uco"
    assert settings.modal_volume_name == "rehablens-uco"
    assert settings.local_dataset_root == Path("datasets") / "uco_phyrehab_modal"


def test_require_gdrive_url_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_GDRIVE_URL, raising=False)
    with pytest.raises(ConfigError) as exc_info:
        load_settings(require_gdrive_url=True)
    message = str(exc_info.value)
    assert ENV_GDRIVE_URL in message
    # Must not echo a URL-looking value.
    assert "http" not in message.lower()


def test_require_gdrive_url_accepts_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Synthetic placeholder — not a real share link.
    monkeypatch.setenv(ENV_GDRIVE_URL, "https://example.invalid/file/d/TESTFILEID/view")
    settings = load_settings(require_gdrive_url=True)
    assert settings.gdrive_url is not None
    assert settings.gdrive_url.endswith("/view")


def test_blank_gdrive_url_treated_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_GDRIVE_URL, "   ")
    with pytest.raises(ConfigError):
        load_settings(require_gdrive_url=True)


def test_custom_secret_name_and_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_MODAL_SECRET_NAME, "custom-secret")
    monkeypatch.setenv(ENV_LOCAL_ROOT, "/tmp/uco_test_root")
    settings = load_settings()
    assert settings.modal_secret_name == "custom-secret"
    assert settings.local_dataset_root == Path("/tmp/uco_test_root")
