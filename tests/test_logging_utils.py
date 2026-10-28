"""Tests for URL redaction helpers."""

from __future__ import annotations

from rehablens_ml.logging_utils import redact_text, redact_url, safe_format


def test_redact_url_strips_path_and_query_values() -> None:
    raw = "https://example.invalid/file/d/SECRETID/view?usp=sharing&confirm=TOKEN"
    redacted = redact_url(raw)
    assert "SECRETID" not in redacted
    assert "TOKEN" not in redacted
    assert "example.invalid" in redacted
    assert "<redacted>" in redacted


def test_redact_text_replaces_embedded_urls() -> None:
    text = "fetch https://files.example.invalid/file/d/ABC123/view?usp=sharing done"
    redacted = redact_text(text)
    assert "ABC123" not in redacted
    assert "files.example.invalid" in redacted
    assert "/<redacted-path>" in redacted


def test_safe_format_redacts_kwargs() -> None:
    message = safe_format(
        "url={url}",
        url="https://example.invalid/open?id=FILEID&confirm=YES",
    )
    assert "FILEID" not in message
    assert "YES" not in message
