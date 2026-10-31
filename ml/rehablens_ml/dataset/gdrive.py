"""Secure Google Drive download helpers. Never log URLs, file IDs, or tokens."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlparse

import requests

from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

_FILE_D_RE = re.compile(r"/file/d/([a-zA-Z0-9_-]+)", re.IGNORECASE)
_CONFIRM_RE = re.compile(r"confirm=([0-9A-Za-z_-]+)", re.IGNORECASE)
_FORM_CONFIRM_RE = re.compile(
    r'name="confirm"\s+value="([0-9A-Za-z_-]+)"', re.IGNORECASE
)
_UUID_CONFIRM_RE = re.compile(
    r'name="uuid"\s+value="([0-9A-Za-z_-]+)"', re.IGNORECASE
)


class GDriveDownloadError(RuntimeError):
    """Raised when a Drive download cannot be completed safely."""


def parse_drive_file_id(share_url: str) -> str:
    """
    Extract a Drive file id from common share URL formats.

    Accepted shapes (value never logged):
    - .../file/d/<id>/...
    - .../open?id=<id>
    - .../uc?id=<id>&export=download
    """
    if not share_url or not share_url.strip():
        raise GDriveDownloadError("Empty Google Drive share URL.")

    url = share_url.strip()
    match = _FILE_D_RE.search(url)
    if match:
        return match.group(1)

    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    for key in ("id", "file_id"):
        values = query.get(key)
        if values and values[0].strip():
            return values[0].strip()

    raise GDriveDownloadError(
        "Could not parse a Google Drive file id from the configured share URL."
    )


def _is_html_payload(response: requests.Response) -> bool:
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" in content_type:
        return True
    # Peek without consuming entire body when streaming.
    return False


def _extract_confirm_token(html: str) -> tuple[str | None, str | None]:
    confirm = None
    match = _CONFIRM_RE.search(html)
    if match:
        confirm = match.group(1)
    else:
        match = _FORM_CONFIRM_RE.search(html)
        if match:
            confirm = match.group(1)

    uuid = None
    match = _UUID_CONFIRM_RE.search(html)
    if match:
        uuid = match.group(1)
    return confirm, uuid


def _confirm_from_cookies(session: requests.Session) -> str | None:
    for cookie in session.cookies:
        if cookie.name.startswith("download_warning"):
            return cookie.value
    return None


def download_share_url(
    share_url: str,
    destination: Path,
    *,
    chunk_size: int = 1024 * 1024,
    timeout: int = 120,
    progress_callback: Callable[[int], None] | None = None,
    session: requests.Session | None = None,
) -> Path:
    """
    Download a Drive share link to ``destination`` using the confirm-token flow.

    Logs byte counts and destination basename only — never the URL or file id.
    """
    file_id = parse_drive_file_id(share_url)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    owns_session = session is None
    session = session or requests.Session()
    base = "https://drive.google.com/uc"
    params: dict[str, str] = {"export": "download", "id": file_id}

    logger.info(
        "Starting Google Drive download (credential_source=env, dest=%s)",
        destination.name,
    )

    try:
        response = session.get(base, params=params, stream=True, timeout=timeout)
        response.raise_for_status()

        if "text/html" in response.headers.get("Content-Type", "").lower():
            html = response.text
            confirm, uuid = _extract_confirm_token(html)
            if confirm is None:
                confirm = _confirm_from_cookies(session)
            if confirm is None:
                # Access denied / login wall / quota HTML.
                lowered = html.lower()
                if "sign in" in lowered or "accounts.google.com" in lowered:
                    raise GDriveDownloadError(
                        "Google Drive download requires authentication or the link is not publicly accessible."
                    )
                if "quota" in lowered:
                    raise GDriveDownloadError(
                        "Google Drive download blocked by quota limits."
                    )
                raise GDriveDownloadError(
                    "Google Drive returned an HTML confirmation page without a usable confirm token."
                )
            params = {"export": "download", "id": file_id, "confirm": confirm}
            if uuid:
                params["uuid"] = uuid
            response = session.get(base, params=params, stream=True, timeout=timeout)
            response.raise_for_status()
            if "text/html" in response.headers.get("Content-Type", "").lower():
                raise GDriveDownloadError(
                    "Google Drive download still returned HTML after confirmation."
                )

        bytes_written = 0
        tmp_path = destination.with_suffix(destination.suffix + ".partial")
        with tmp_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if not chunk:
                    continue
                handle.write(chunk)
                bytes_written += len(chunk)
                if progress_callback is not None:
                    progress_callback(bytes_written)

        tmp_path.replace(destination)
        logger.info(
            "Finished Google Drive download (bytes=%s, dest=%s)",
            bytes_written,
            destination.name,
        )
        return destination
    finally:
        if owns_session:
            session.close()
