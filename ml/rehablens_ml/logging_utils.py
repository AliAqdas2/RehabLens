"""Logging helpers that redact URLs and sensitive query parameters."""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

_URL_RE = re.compile(r"https?://[^\s\"']+", re.IGNORECASE)
_SENSITIVE_QUERY_KEYS = {
    "id",
    "confirm",
    "token",
    "key",
    "auth",
    "signature",
    "sig",
    "access_token",
    "refresh_token",
    "client_secret",
}


def redact_url(url: str) -> str:
    """Replace a URL with a host-only redaction; strip sensitive query keys."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return "<redacted:unparseable-url>"

    if not parts.scheme and not parts.netloc:
        return "<redacted:url>"

    query_pairs = []
    for key, _value in parse_qsl(parts.query, keep_blank_values=True):
        if key.lower() in _SENSITIVE_QUERY_KEYS:
            query_pairs.append((key, "<redacted>"))
        else:
            query_pairs.append((key, "<redacted>"))

    # Always redact query values; keep keys only when non-sensitive naming helps debugging.
    safe_query = "&".join(f"{k}={v}" for k, v in query_pairs) if query_pairs else ""
    host = parts.netloc or "<unknown-host>"
    # Do not echo path segments that may contain file ids.
    return urlunsplit((parts.scheme or "https", host, "/<redacted-path>", safe_query, ""))


def redact_text(text: str) -> str:
    """Redact any http(s) URLs found in free-form text."""
    return _URL_RE.sub(lambda match: redact_url(match.group(0)), text)


class RedactingFilter(logging.Filter):
    """Logging filter that redacts URLs inside message strings."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    key: redact_text(value) if isinstance(value, str) else value
                    for key, value in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_text(arg) if isinstance(arg, str) else arg for arg in record.args
                )
        return True


def get_logger(name: str, *, level: int = logging.INFO) -> logging.Logger:
    """Return a module logger with redaction enabled."""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not any(isinstance(f, RedactingFilter) for f in logger.filters):
        logger.addFilter(RedactingFilter())
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s")
        )
        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
    return logger


def safe_format(template: str, **kwargs: Any) -> str:
    """Format a message after redacting string kwargs."""
    safe_kwargs = {
        key: redact_text(value) if isinstance(value, str) else value
        for key, value in kwargs.items()
    }
    return redact_text(template.format(**safe_kwargs))
