"""Subject-aware filesystem inventory for UCO PhysRehab clips."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from rehablens_ml.dataset.manifest import (
    CompletenessTable,
    load_completeness,
    load_exercise_targets,
    load_manifest,
    read_text_metadata,
)

_SUBJECT_RE = re.compile(r"^subject(\d+)$", re.IGNORECASE)
_EXERCISE_RE = re.compile(r"^(\d{2})$")
_CAM_VIDEO_RE = re.compile(r"^cam(\d+)\.mp4$", re.IGNORECASE)
_CAM_P2D_RE = re.compile(r"^cam(\d+)_p2d\.txt$", re.IGNORECASE)


@dataclass
class SessionInventory:
    subject: str
    exercise: str
    cameras_video: list[int] = field(default_factory=list)
    cameras_p2d: list[int] = field(default_factory=list)
    has_p3d: bool = False
    missing_notes: list[str] = field(default_factory=list)

    @property
    def is_complete_five_cam(self) -> bool:
        return (
            self.has_p3d
            and set(self.cameras_video) >= {0, 1, 2, 3, 4}
            and set(self.cameras_p2d) >= {0, 1, 2, 3, 4}
        )


@dataclass
class DatasetInventory:
    root_name: str
    n_subjects: int
    n_sessions: int
    n_videos: int
    n_p2d: int
    n_p3d: int
    subjects: list[str]
    sessions: list[SessionInventory]
    completeness_rows: int | None
    completeness_fields: list[str]
    manifest_keys: list[str]
    exercise_target_keys: list[str]
    readme_chars: int
    project_context_chars: int
    incomplete_sessions: int
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        return payload


def discover_sessions(clips_root: Path) -> list[SessionInventory]:
    sessions: list[SessionInventory] = []
    if not clips_root.is_dir():
        return sessions

    for subject_dir in sorted(p for p in clips_root.iterdir() if p.is_dir()):
        subject_match = _SUBJECT_RE.match(subject_dir.name)
        if not subject_match:
            continue
        subject = subject_dir.name
        for exercise_dir in sorted(p for p in subject_dir.iterdir() if p.is_dir()):
            if not _EXERCISE_RE.match(exercise_dir.name):
                continue
            videos: list[int] = []
            p2ds: list[int] = []
            for path in exercise_dir.iterdir():
                if not path.is_file():
                    continue
                vm = _CAM_VIDEO_RE.match(path.name)
                if vm:
                    videos.append(int(vm.group(1)))
                    continue
                pm = _CAM_P2D_RE.match(path.name)
                if pm:
                    p2ds.append(int(pm.group(1)))
            has_p3d = (exercise_dir / "p3d.txt").is_file()
            notes: list[str] = []
            if not videos:
                notes.append("no_videos")
            if not p2ds:
                notes.append("no_p2d")
            if not has_p3d:
                notes.append("no_p3d")
            for cam in sorted(set(videos) - set(p2ds)):
                notes.append(f"missing_p2d_cam{cam}")
            for cam in sorted(set(p2ds) - set(videos)):
                notes.append(f"p2d_without_video_cam{cam}")
            sessions.append(
                SessionInventory(
                    subject=subject,
                    exercise=exercise_dir.name,
                    cameras_video=sorted(set(videos)),
                    cameras_p2d=sorted(set(p2ds)),
                    has_p3d=has_p3d,
                    missing_notes=notes,
                )
            )
    return sessions


def build_inventory(root: Path) -> DatasetInventory:
    root = Path(root)
    clips_root = root / "clips"
    sessions = discover_sessions(clips_root)
    subjects = sorted({s.subject for s in sessions})

    manifest_keys: list[str] = []
    completeness_rows = None
    completeness_fields: list[str] = []
    exercise_target_keys: list[str] = []
    notes: list[str] = []

    try:
        manifest = load_manifest(root)
        manifest_keys = manifest.keys
    except (OSError, ValueError) as exc:
        notes.append(f"manifest_error:{type(exc).__name__}")

    try:
        completeness: CompletenessTable = load_completeness(root)
        completeness_rows = completeness.n_rows
        completeness_fields = completeness.fieldnames
    except (OSError, ValueError) as exc:
        notes.append(f"completeness_error:{type(exc).__name__}")

    try:
        targets = load_exercise_targets(root)
        exercise_target_keys = sorted(str(k) for k in targets.keys())
    except (OSError, ValueError) as exc:
        notes.append(f"exercise_targets_error:{type(exc).__name__}")

    text_meta = read_text_metadata(root)

    n_videos = sum(len(s.cameras_video) for s in sessions)
    n_p2d = sum(len(s.cameras_p2d) for s in sessions)
    n_p3d = sum(1 for s in sessions if s.has_p3d)
    incomplete = sum(1 for s in sessions if s.missing_notes)

    if len(subjects) != 27:
        notes.append(f"subject_count_expected_27_got_{len(subjects)}")

    return DatasetInventory(
        root_name=root.name,
        n_subjects=len(subjects),
        n_sessions=len(sessions),
        n_videos=n_videos,
        n_p2d=n_p2d,
        n_p3d=n_p3d,
        subjects=subjects,
        sessions=sessions,
        completeness_rows=completeness_rows,
        completeness_fields=completeness_fields,
        manifest_keys=manifest_keys,
        exercise_target_keys=exercise_target_keys,
        readme_chars=len(text_meta.get("README.txt", "")),
        project_context_chars=len(text_meta.get("PROJECT_CONTEXT.md", "")),
        incomplete_sessions=incomplete,
        notes=notes,
    )


def inventory_to_markdown(inventory: DatasetInventory) -> str:
    """Redacted markdown summary (counts and structure only)."""
    lines = [
        "# UCO PhysRehab dataset inventory",
        "",
        "Redacted summary for the local confidential package. No share URLs or credentials.",
        "",
        f"- Package root name: `{inventory.root_name}`",
        f"- Subjects discovered: **{inventory.n_subjects}**",
        f"- Sessions (subject×exercise): **{inventory.n_sessions}**",
        f"- Videos (`cam*.mp4`): **{inventory.n_videos}**",
        f"- 2D annotation files (`cam*_p2d.txt`): **{inventory.n_p2d}**",
        f"- 3D annotation files (`p3d.txt`): **{inventory.n_p3d}**",
        f"- Sessions with any missing modality note: **{inventory.incomplete_sessions}**",
        f"- completeness.csv rows: **{inventory.completeness_rows}**",
        f"- completeness.csv fields: `{', '.join(inventory.completeness_fields) or 'n/a'}`",
        f"- MANIFEST.json top-level keys: `{', '.join(inventory.manifest_keys) or 'n/a'}`",
        f"- exercise_targets.json keys: `{', '.join(inventory.exercise_target_keys) or 'n/a'}`",
        f"- README.txt characters: **{inventory.readme_chars}**",
        f"- PROJECT_CONTEXT.md characters: **{inventory.project_context_chars}**",
        "",
        "## Subjects",
        "",
    ]
    if inventory.subjects:
        lines.append(", ".join(f"`{s}`" for s in inventory.subjects))
    else:
        lines.append("_None discovered._")

    lines.extend(["", "## Incomplete session notes (aggregated)", ""])
    note_counts: dict[str, int] = {}
    for session in inventory.sessions:
        for note in session.missing_notes:
            note_counts[note] = note_counts.get(note, 0) + 1
    if note_counts:
        for note, count in sorted(note_counts.items()):
            lines.append(f"- `{note}`: {count}")
    else:
        lines.append("_No incompleteness notes._")

    if inventory.notes:
        lines.extend(["", "## Inventory warnings", ""])
        for note in inventory.notes:
            lines.append(f"- `{note}`")

    lines.extend(
        [
            "",
            "## Subject-aware split reminder",
            "",
            "Preserve subject identities for train/calibration/test. Do not randomly split frames across subjects.",
            "",
        ]
    )
    return "\n".join(lines) + "\n"


def write_inventory_outputs(
    inventory: DatasetInventory,
    markdown_path: Path,
    json_path: Path | None = None,
) -> None:
    markdown_path = Path(markdown_path)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(inventory_to_markdown(inventory), encoding="utf-8")
    if json_path is not None:
        json_path = Path(json_path)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        # Full session listing stays local/gitignored if under datasets/; 
        # documentation JSON should be counts-oriented — write full only when asked.
        json_path.write_text(
            json.dumps(inventory.to_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
