"""Dataset acquisition, parsing, and inventory utilities."""

from rehablens_ml.dataset.extract import (
    EXPECTED_TOP_LEVEL,
    DatasetExtractError,
    extract_archive,
    validate_dataset_root,
)
from rehablens_ml.dataset.gdrive import (
    GDriveDownloadError,
    download_share_url,
    download_with_gdown,
    parse_drive_file_id,
)
from rehablens_ml.dataset.inventory import build_inventory, inventory_to_markdown
from rehablens_ml.dataset.manifest import (
    CompletenessTable,
    ManifestData,
    load_completeness,
    load_exercise_targets,
    load_manifest,
)

__all__ = [
    "EXPECTED_TOP_LEVEL",
    "CompletenessTable",
    "DatasetExtractError",
    "GDriveDownloadError",
    "ManifestData",
    "build_inventory",
    "download_share_url",
    "download_with_gdown",
    "extract_archive",
    "inventory_to_markdown",
    "load_completeness",
    "load_exercise_targets",
    "load_manifest",
    "parse_drive_file_id",
    "validate_dataset_root",
]
