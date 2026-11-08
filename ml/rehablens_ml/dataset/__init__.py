"""Dataset acquisition, parsing, and inventory utilities."""

from rehablens_ml.dataset.annotations import (
    AnnotationStatus,
    Pose2DSequence,
    Pose3DSequence,
    SessionPaths,
    align_frame_lengths,
    load_p2d,
    load_p3d,
)
from rehablens_ml.dataset.extract import (
    EXPECTED_TOP_LEVEL,
    DatasetExtractError,
    extract_archive,
    validate_dataset_root,
)
from rehablens_ml.dataset.inventory import build_inventory, inventory_to_markdown
from rehablens_ml.dataset.manifest import (
    CompletenessTable,
    ManifestData,
    load_completeness,
    load_exercise_targets,
    load_manifest,
)

# Heavy optional download helpers are imported lazily so Modal train/feature
# images do not require requests/gdown unless download code is used.


def __getattr__(name: str):
    if name in {
        "GDriveDownloadError",
        "download_share_url",
        "download_with_gdown",
        "parse_drive_file_id",
    }:
        from rehablens_ml.dataset import gdrive

        mapping = {
            "GDriveDownloadError": gdrive.GDriveDownloadError,
            "download_share_url": gdrive.download_share_url,
            "download_with_gdown": gdrive.download_with_gdown,
            "parse_drive_file_id": gdrive.parse_drive_file_id,
        }
        return mapping[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "AnnotationStatus",
    "EXPECTED_TOP_LEVEL",
    "CompletenessTable",
    "DatasetExtractError",
    "GDriveDownloadError",
    "ManifestData",
    "Pose2DSequence",
    "Pose3DSequence",
    "SessionPaths",
    "align_frame_lengths",
    "build_inventory",
    "download_share_url",
    "download_with_gdown",
    "extract_archive",
    "inventory_to_markdown",
    "load_completeness",
    "load_exercise_targets",
    "load_manifest",
    "load_p2d",
    "load_p3d",
    "parse_drive_file_id",
    "validate_dataset_root",
]
