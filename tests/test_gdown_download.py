"""Tests for the gdown-backed Drive download helper."""

from __future__ import annotations

from pathlib import Path

import pytest

from rehablens_ml.dataset.gdrive import GDriveDownloadError, download_with_gdown


def test_download_with_gdown_writes_zip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dest = tmp_path / "dataset.zip"

    def _fake_download(**kwargs):
        assert "id" in kwargs
        assert kwargs.get("quiet") is True
        assert kwargs.get("retries") == 0
        payload = b"PK\x03\x04" + (b"B" * 2048)
        Path(kwargs["output"]).write_bytes(payload)
        return kwargs["output"]

    monkeypatch.setattr(
        "gdown.download",
        _fake_download,
    )
    out = download_with_gdown(
        "https://drive.google.com/file/d/TESTFILEIDGDOWN00001/view",
        dest,
        resume=True,
        speed=1024 * 1024,
    )
    assert out == dest
    assert dest.read_bytes().startswith(b"PK")


def test_download_with_gdown_maps_quota_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _Quota(Exception):
        pass

    def _fake_download(**kwargs):
        raise _Quota(
            "Too many users have viewed or downloaded this file recently."
        )

    monkeypatch.setattr("gdown.download", _fake_download)
    with pytest.raises(GDriveDownloadError, match="quota"):
        download_with_gdown(
            "https://drive.google.com/file/d/TESTFILEIDGDOWN00002/view",
            tmp_path / "x.zip",
        )
