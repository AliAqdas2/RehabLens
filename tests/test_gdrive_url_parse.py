"""Unit tests for Drive URL parsing and confirm-token HTML handling."""

from __future__ import annotations

from pathlib import Path

import pytest

from rehablens_ml.dataset.gdrive import (
    GDriveDownloadError,
    _extract_confirm_token,
    download_share_url,
    parse_drive_file_id,
)


def test_parse_file_d_path() -> None:
    url = "https://drive.google.com/file/d/TESTFILEID1234567890abcd/view?usp=sharing"
    assert parse_drive_file_id(url) == "TESTFILEID1234567890abcd"


def test_parse_open_id_query() -> None:
    url = "https://drive.google.com/open?id=TESTOPENID9876543210xyz"
    assert parse_drive_file_id(url) == "TESTOPENID9876543210xyz"


def test_parse_uc_export_query() -> None:
    url = "https://drive.google.com/uc?id=TESTUCID5555&export=download"
    assert parse_drive_file_id(url) == "TESTUCID5555"


def test_parse_empty_fails() -> None:
    with pytest.raises(GDriveDownloadError):
        parse_drive_file_id("   ")


def test_parse_unrelated_fails() -> None:
    with pytest.raises(GDriveDownloadError):
        parse_drive_file_id("https://example.invalid/no-id-here")


def test_extract_confirm_token_from_html() -> None:
    html = '<form><input type="hidden" name="confirm" value="tOKEN_1"><input name="uuid" value="uuid-99"></form>'
    confirm, uuid = _extract_confirm_token(html)
    assert confirm == "tOKEN_1"
    assert uuid == "uuid-99"


class _FakeResponse:
    def __init__(self, *, content_type: str, content: bytes = b"", text: str = "", status: int = 200):
        self.headers = {"Content-Type": content_type}
        self._content = content
        self.text = text
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"status {self.status_code}")

    def iter_content(self, chunk_size: int = 1024):
        yield self._content


class _FakeSession:
    def __init__(self, responses: list[_FakeResponse]):
        self._responses = list(responses)
        self.cookies = []
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        if not self._responses:
            raise AssertionError("unexpected GET")
        return self._responses.pop(0)

    def close(self) -> None:
        return None


def test_download_confirm_flow(tmp_path: Path) -> None:
    html = 'confirm=abcTOKEN&amp; other <input name="confirm" value="abcTOKEN">'
    session = _FakeSession(
        [
            _FakeResponse(content_type="text/html; charset=utf-8", text=html),
            _FakeResponse(content_type="application/zip", content=b"PK\x03\x04FAKEZIP"),
        ]
    )
    dest = tmp_path / "dataset.zip"
    # Synthetic share URL — not a real credential.
    out = download_share_url(
        "https://drive.google.com/file/d/TESTFILEIDCONFIRM0001/view",
        dest,
        session=session,  # type: ignore[arg-type]
    )
    assert out == dest
    assert dest.read_bytes().startswith(b"PK")
    assert session.calls == 2
