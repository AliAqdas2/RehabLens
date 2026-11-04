"""Secure Google Drive download helpers. Never log URLs, file IDs, or tokens."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests

from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

_FILE_D_RE = re.compile(r"/file/d/([a-zA-Z0-9_-]+)", re.IGNORECASE)
_CONFIRM_RE = re.compile(r"confirm=([0-9A-Za-z_-]+)", re.IGNORECASE)
_FORM_CONFIRM_RE = re.compile(
    r'name=["\']confirm["\']\s+value=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_UUID_CONFIRM_RE = re.compile(
    r'name=["\']uuid["\']\s+value=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_FORM_ACTION_RE = re.compile(
    r'<form[^>]*id=["\']download-form["\'][^>]*action=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_ANY_FORM_ACTION_RE = re.compile(
    r'<form[^>]*action=["\']([^"\']*(?:uc|download)[^"\']*)["\']',
    re.IGNORECASE,
)
_HIDDEN_INPUT_RE = re.compile(
    r'<input[^>]*type=["\']hidden["\'][^>]*>',
    re.IGNORECASE,
)
_INPUT_NAME_RE = re.compile(r'name=["\']([^"\']+)["\']', re.IGNORECASE)
_INPUT_VALUE_RE = re.compile(r'value=["\']([^"\']*)["\']', re.IGNORECASE)


class GDriveDownloadError(RuntimeError):
    """Raised when a Drive download cannot be completed safely."""


def download_with_gdown(
    share_url: str,
    destination: Path,
    *,
    resume: bool = True,
    speed: float | None = 4 * 1024 * 1024,
    progress_callback: Callable[[int], None] | None = None,
    timeout: float | tuple[float, float] | None = (30, 600),
) -> Path:
    """
    Download via ``gdown`` using a parsed file id (never logs the URL/id).

    ``speed`` is an optional bytes/second throttle for a steadier transfer.
    """
    try:
        import gdown
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise GDriveDownloadError(
            "The gdown package is required for dataset download. "
            "Install it with: pip install gdown"
        ) from exc

    file_id = parse_drive_file_id(share_url)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    logger.info(
        "Starting gdown download (credential_source=env, dest=%s, resume=%s, speed=%s)",
        destination.name,
        resume,
        speed,
    )

    last_logged = {"n": -1}

    def _progress(current: int, total: int | None) -> None:
        if progress_callback is not None:
            progress_callback(current)
            return
        if current - last_logged["n"] >= 256 * 1024 * 1024 or last_logged["n"] < 0:
            if total:
                logger.info(
                    "gdown_progress_bytes=%s total_hint=%s",
                    current,
                    total,
                )
            else:
                logger.info("gdown_progress_bytes=%s", current)
            last_logged["n"] = current

    try:
        result = gdown.download(
            id=file_id,
            output=str(destination),
            quiet=True,
            resume=resume,
            speed=speed,
            use_cookies=True,
            retries=0,
            timeout=timeout,
            progress=_progress,
        )
    except Exception as exc:  # noqa: BLE001 - normalize gdown failures
        message = str(exc)
        lowered = message.lower()
        if "too many users" in lowered or "quota" in lowered:
            raise GDriveDownloadError(
                "Google Drive download quota exceeded for this file. "
                "Wait and retry, or place the archive manually and use --skip-download."
            ) from None
        raise GDriveDownloadError(
            f"gdown download failed ({type(exc).__name__})."
        ) from None

    if not result:
        raise GDriveDownloadError("gdown returned no output path (download failed).")

    out = Path(str(result))
    if not out.is_file() or out.stat().st_size < 1024:
        raise GDriveDownloadError(
            "gdown produced a missing or suspiciously small file."
        )
    with out.open("rb") as handle:
        head = handle.read(256).lstrip().lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        out.unlink(missing_ok=True)
        raise GDriveDownloadError(
            "gdown saved an HTML page instead of the archive (likely quota/warning)."
        )

    logger.info(
        "Finished gdown download (bytes=%s, dest=%s)",
        out.stat().st_size,
        out.name,
    )
    return out


def parse_drive_file_id(share_url: str) -> str:
    """Extract a Drive file id from common share URL formats (value never logged)."""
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


def _extract_confirm_token(html: str) -> tuple[str | None, str | None]:
    confirm = None
    match = _FORM_CONFIRM_RE.search(html) or _CONFIRM_RE.search(html)
    if match:
        confirm = match.group(1)
    uuid = None
    match = _UUID_CONFIRM_RE.search(html)
    if match:
        uuid = match.group(1)
    return confirm, uuid


def _parse_hidden_fields(html: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for tag in _HIDDEN_INPUT_RE.findall(html):
        name_match = _INPUT_NAME_RE.search(tag)
        value_match = _INPUT_VALUE_RE.search(tag)
        if not name_match:
            continue
        fields[name_match.group(1)] = value_match.group(1) if value_match else ""
    return fields


def _extract_form_action(html: str, base_url: str) -> str | None:
    match = _FORM_ACTION_RE.search(html) or _ANY_FORM_ACTION_RE.search(html)
    if not match:
        return None
    return urljoin(base_url, match.group(1))


def _classify_html_failure(html: str) -> str:
    lowered = html.lower()
    if "quota exceeded" in lowered or "quota" in lowered and "exceed" in lowered:
        return (
            "Google Drive download quota exceeded for this network. "
            "Wait and retry, download via Modal, or upload the archive manually."
        )
    if "sign in" in lowered or "accounts.google.com" in lowered:
        return (
            "Google Drive download requires authentication or the link is not publicly accessible."
        )
    if "virus" in lowered or "can't scan" in lowered or "cannot scan" in lowered:
        return (
            "Google Drive large-file warning page could not be converted into a binary download."
        )
    return "Google Drive returned HTML instead of a binary download."


def _is_binary_response(response: requests.Response) -> bool:
    content_type = response.headers.get("Content-Type", "").lower()
    disposition = response.headers.get("Content-Disposition", "").lower()
    if "attachment" in disposition or "filename=" in disposition:
        return True
    if content_type.startswith("text/html"):
        return False
    if "octet-stream" in content_type or "zip" in content_type:
        return True
    return bool(content_type) and not content_type.startswith("text/")


def _safe_request(
    session: requests.Session,
    method: str,
    url: str,
    *,
    timeout: int,
    **kwargs,
) -> requests.Response:
    try:
        response = session.request(method, url, timeout=timeout, **kwargs)
        response.raise_for_status()
        return response
    except requests.RequestException as exc:
        raise GDriveDownloadError(
            f"Google Drive HTTP request failed ({type(exc).__name__})."
        ) from None


def _write_stream(
    response: requests.Response,
    destination: Path,
    *,
    chunk_size: int,
    progress_callback: Callable[[int], None] | None,
) -> int:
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
    with tmp_path.open("rb") as handle:
        head = handle.read(256).lstrip().lower()
    if (
        bytes_written < 1024
        or head.startswith(b"<!doctype html")
        or head.startswith(b"<html")
    ):
        tmp_path.unlink(missing_ok=True)
        raise GDriveDownloadError(
            "Google Drive download body was HTML or suspiciously small."
        )
    tmp_path.replace(destination)
    return bytes_written


def _try_stream_download(
    session: requests.Session,
    url: str,
    params: dict[str, str],
    destination: Path,
    *,
    timeout: int,
    chunk_size: int,
    progress_callback: Callable[[int], None] | None,
) -> Path | None:
    response = _safe_request(
        session,
        "get",
        url,
        params=params,
        stream=True,
        timeout=timeout,
        allow_redirects=True,
    )
    if _is_binary_response(response):
        nbytes = _write_stream(
            response,
            destination,
            chunk_size=chunk_size,
            progress_callback=progress_callback,
        )
        logger.info(
            "Finished Google Drive download (bytes=%s, dest=%s)",
            nbytes,
            destination.name,
        )
        return destination
    return None


def download_share_url(
    share_url: str,
    destination: Path,
    *,
    chunk_size: int = 1024 * 1024,
    timeout: int | tuple[float, float] = (30, 600),
    progress_callback: Callable[[int], None] | None = None,
    session: requests.Session | None = None,
    single_shot: bool = True,
) -> Path:
    """
    Download a Drive share link using the large-file warning form (confirm + uuid).

    By default ``single_shot=True``: one warning-page fetch + one binary stream.
    No fallback endpoint retries (those burn Drive quota). Logs byte counts and
    destination basename only — never the URL or file id.
    """
    file_id = parse_drive_file_id(share_url)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    owns_session = session is None
    session = session or requests.Session()
    session.headers.setdefault(
        "User-Agent",
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    )

    logger.info(
        "Starting Google Drive download (credential_source=env, dest=%s, single_shot=%s)",
        destination.name,
        single_shot,
    )

    try:
        # 1) Fetch warning / gate page (one request).
        warning = _safe_request(
            session,
            "get",
            "https://drive.google.com/uc",
            params={"export": "download", "id": file_id},
            stream=False,
            timeout=timeout,
            allow_redirects=True,
        )
        html = warning.text
        lowered = html.lower()
        if "quota exceeded" in lowered or ("quota" in lowered and "exceed" in lowered):
            raise GDriveDownloadError(_classify_html_failure(html))

        fields = _parse_hidden_fields(html)
        confirm, uuid = _extract_confirm_token(html)
        if confirm is not None:
            fields.setdefault("confirm", confirm)
        if uuid is not None:
            fields.setdefault("uuid", uuid)
        fields.setdefault("id", file_id)
        fields.setdefault("export", "download")
        if "confirm" not in fields:
            fields["confirm"] = "t"
        action = (
            _extract_form_action(html, warning.url)
            or "https://drive.usercontent.google.com/download"
        )

        # 2) Single continuous binary stream (second request only).
        result = _try_stream_download(
            session,
            action,
            fields,
            destination,
            timeout=timeout,
            chunk_size=chunk_size,
            progress_callback=progress_callback,
        )
        if result is not None:
            return result

        if single_shot:
            raise GDriveDownloadError(_classify_html_failure(html))

        # Optional legacy fallbacks (disabled by default to protect quota).
        for url, params in (
            (
                "https://drive.usercontent.google.com/download",
                {"id": file_id, "export": "download", "confirm": "t"},
            ),
            (
                "https://drive.google.com/uc",
                {"export": "download", "id": file_id, "confirm": "t"},
            ),
        ):
            result = _try_stream_download(
                session,
                url,
                params,
                destination,
                timeout=timeout,
                chunk_size=chunk_size,
                progress_callback=progress_callback,
            )
            if result is not None:
                return result

        raise GDriveDownloadError(_classify_html_failure(html))
    finally:
        if owns_session:
            session.close()
