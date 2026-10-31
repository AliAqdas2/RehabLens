"""Archive extraction and dataset root validation."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

EXPECTED_TOP_LEVEL = (
    "README.txt",
    "MANIFEST.json",
    "completeness.csv",
    "exercise_targets.json",
    "PROJECT_CONTEXT.md",
    "clips",
)


class DatasetExtractError(RuntimeError):
    """Raised when extraction or layout validation fails."""


def _find_package_root(extract_dir: Path) -> Path:
    """Locate the directory that contains MANIFEST.json after extraction."""
    direct = extract_dir / "MANIFEST.json"
    if direct.is_file():
        return extract_dir

    matches = list(extract_dir.rglob("MANIFEST.json"))
    # Prefer shallowest match named like uco_phyrehab*
    matches.sort(key=lambda p: (len(p.parts), str(p)))
    for manifest in matches:
        return manifest.parent
    raise DatasetExtractError(
        "Extracted archive does not contain MANIFEST.json at any level."
    )


def validate_dataset_root(root: Path) -> dict[str, bool]:
    """Return presence flags for expected top-level entries."""
    if not root.is_dir():
        raise DatasetExtractError(f"Dataset root does not exist: {root.name}")
    presence = {name: (root / name).exists() for name in EXPECTED_TOP_LEVEL}
    missing = [name for name, ok in presence.items() if not ok]
    if missing:
        raise DatasetExtractError(
            "Dataset root is missing required entries: " + ", ".join(missing)
        )
    if not (root / "clips").is_dir():
        raise DatasetExtractError("Dataset 'clips' path exists but is not a directory.")
    return presence


def extract_archive(
    archive_path: Path,
    destination: Path,
    *,
    clean: bool = False,
) -> Path:
    """
    Extract a zip archive into ``destination`` and return the package root.

    Only the archive basename and byte size are logged.
    """
    archive_path = Path(archive_path)
    destination = Path(destination)
    if not archive_path.is_file():
        raise DatasetExtractError(f"Archive not found: {archive_path.name}")

    if clean and destination.exists():
        shutil.rmtree(destination)

    destination.mkdir(parents=True, exist_ok=True)
    logger.info(
        "Extracting archive (name=%s, bytes=%s) -> %s",
        archive_path.name,
        archive_path.stat().st_size,
        destination.name,
    )

    try:
        with zipfile.ZipFile(archive_path, "r") as zf:
            zf.extractall(destination)
    except zipfile.BadZipFile as exc:
        raise DatasetExtractError(
            f"Archive is not a valid zip file: {archive_path.name}"
        ) from exc

    package_root = _find_package_root(destination)
    # If archive extracted to a nested folder and destination should be the package,
    # normalize by returning package_root; caller may relocate.
    validate_dataset_root(package_root)
    logger.info("Extract validation OK (root=%s)", package_root.name)
    return package_root
