#!/usr/bin/env python3
"""Scan text files for likely credential / share-URL leaks."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("google_drive_share", re.compile(r"drive\.google\.com/(?:file/d/|open\?id=)", re.I)),
    ("dropbox_usercontent", re.compile(r"dropboxusercontent\.com", re.I)),
    ("dropbox_share", re.compile(r"dropbox\.com/.+dl=0", re.I)),
    ("pem_block", re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----")),
]

SKIP_DIR_NAMES = {
    ".git",
    ".venv",
    ".venv312",
    "node_modules",
    "__pycache__",
    "dl",
    "datasets",
    "checkpoints",
    "artifacts",
    "tests",  # synthetic URL fixtures allowed in unit tests
}

# Local secret files are expected to contain the Drive URL; they must stay gitignored.
SKIP_FILE_NAMES = {
    ".env",
}


def _should_skip_file(path: Path) -> bool:
    if path.name in SKIP_FILE_NAMES or path.name.startswith(".env."):
        return True
    if any(part in SKIP_DIR_NAMES for part in path.parts):
        return True
    return False


def _iter_staged_files() -> list[Path]:
    result = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    files: list[Path] = []
    for line in result.stdout.splitlines():
        path = ROOT / line.strip()
        if path.is_file() and not _should_skip_file(path):
            files.append(path)
    return files


def _iter_tree_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.name in SKIP_FILE_NAMES or path.name.startswith(".env."):
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".zip", ".pt", ".pth", ".onnx"}:
            continue
        files.append(path)
    return files


def scan(paths: list[Path]) -> list[str]:
    findings: list[str] = []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pattern in PATTERNS:
            if pattern.search(text):
                rel = path.relative_to(ROOT)
                findings.append(f"{rel}: matched {label}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--staged",
        action="store_true",
        help="Scan only git staged files",
    )
    args = parser.parse_args(argv)
    paths = _iter_staged_files() if args.staged else _iter_tree_files()
    findings = scan(paths)
    if findings:
        print("Potential secret / attribution issues:", file=sys.stderr)
        for item in findings:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"OK: scanned {len(paths)} file(s); no matches.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
