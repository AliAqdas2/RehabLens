"""Build processed angle-target tables from an extracted UCO package."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd

from rehablens_ml.dataset.annotations import (
    AnnotationStatus,
    CameraId,
    SessionPaths,
    align_frame_lengths,
    load_p2d,
    load_p3d,
    probe_video_frame_count,
    truncate_sequence,
)
from rehablens_ml.dataset.inventory import SessionInventory, discover_sessions
from rehablens_ml.dataset.manifest import load_exercise_targets_document
from rehablens_ml.dataset.targets import (
    INITIAL_EXERCISES,
    ExerciseTargetSpec,
    compute_targets_from_p3d,
    load_exercise_specs,
    vertical_up_from_package,
)
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

EXCLUSION_CODES: dict[str, str] = {
    "ok": "Session usable for the requested modalities.",
    "unsupported_exercise": "Exercise not in the configured training subset.",
    "no_p3d": "Missing p3d.txt required for OptiTrack targets.",
    "p3d_unusable": "p3d present but empty/malformed/non-finite.",
    "no_p2d": "No usable cam*_p2d.txt for monocular view samples.",
    "frame_mismatch": "Modalities truncated to min length (logged; not always excluded).",
    "non_finite_targets": "All derived target angles are non-finite.",
    "no_aligned_frames": "Alignment produced zero frames.",
}


@dataclass
class SessionUsability:
    subject: str
    exercise: str
    cameras_video: list[int]
    cameras_p2d: list[int]
    has_p3d: bool
    usable: bool
    exclusion_code: str
    notes: list[str] = field(default_factory=list)
    p3d_frames: int = 0
    target_kind: str | None = None


@dataclass
class ProcessedBuildResult:
    n_frame_rows: int
    n_sessions_considered: int
    n_sessions_emitted: int
    n_sessions_excluded: int
    exclusion_counts: dict[str, int]
    angle_summary: dict[str, Any]
    output_frames_csv: Path
    output_sessions_csv: Path
    output_summary_md: Path


def _spec_for_exercise(
    specs: dict[str, ExerciseTargetSpec],
    exercise: str,
) -> ExerciseTargetSpec | None:
    return specs.get(str(exercise).zfill(2))


def analyze_initial_exercise_usability(
    root: Path,
    *,
    exercises: Sequence[str] = INITIAL_EXERCISES,
    require_p2d: bool = True,
) -> list[SessionUsability]:
    """
    Classify sessions for the initial exercise subset.

    A session is usable when p3d loads cleanly and (optionally) at least one p2d
    camera is present. Incomplete sessions remain listed with exclusion codes.
    """
    root = Path(root)
    clips_root = root / "clips"
    document = load_exercise_targets_document(root)
    specs = load_exercise_specs(document)
    wanted = {str(ex).zfill(2) for ex in exercises}
    rows: list[SessionUsability] = []

    for session in discover_sessions(clips_root):
        if session.exercise not in wanted:
            continue
        spec = _spec_for_exercise(specs, session.exercise)
        paths = SessionPaths.from_session_dir(clips_root / session.subject / session.exercise)
        p3d = load_p3d(paths.p3d_path())
        notes = list(session.missing_notes)

        if spec is None:
            rows.append(
                SessionUsability(
                    subject=session.subject,
                    exercise=session.exercise,
                    cameras_video=session.cameras_video,
                    cameras_p2d=session.cameras_p2d,
                    has_p3d=session.has_p3d,
                    usable=False,
                    exclusion_code="unsupported_exercise",
                    notes=notes + ["missing_target_spec"],
                )
            )
            continue

        if p3d.status is not AnnotationStatus.OK or p3d.n_frames == 0:
            code = "no_p3d" if p3d.status is AnnotationStatus.MISSING else "p3d_unusable"
            rows.append(
                SessionUsability(
                    subject=session.subject,
                    exercise=session.exercise,
                    cameras_video=session.cameras_video,
                    cameras_p2d=session.cameras_p2d,
                    has_p3d=session.has_p3d,
                    usable=False,
                    exclusion_code=code,
                    notes=notes + ([p3d.message] if p3d.message else []),
                    p3d_frames=p3d.n_frames,
                    target_kind=spec.target.value,
                )
            )
            continue

        if require_p2d and not session.cameras_p2d:
            rows.append(
                SessionUsability(
                    subject=session.subject,
                    exercise=session.exercise,
                    cameras_video=session.cameras_video,
                    cameras_p2d=session.cameras_p2d,
                    has_p3d=session.has_p3d,
                    usable=False,
                    exclusion_code="no_p2d",
                    notes=notes,
                    p3d_frames=p3d.n_frames,
                    target_kind=spec.target.value,
                )
            )
            continue

        rows.append(
            SessionUsability(
                subject=session.subject,
                exercise=session.exercise,
                cameras_video=session.cameras_video,
                cameras_p2d=session.cameras_p2d,
                has_p3d=session.has_p3d,
                usable=True,
                exclusion_code="ok",
                notes=notes,
                p3d_frames=p3d.n_frames,
                target_kind=spec.target.value,
            )
        )
    return rows


def _session_frame_rows(
    *,
    paths: SessionPaths,
    session: SessionInventory,
    spec: ExerciseTargetSpec,
    vertical_up: np.ndarray,
    include_video_probe: bool,
) -> tuple[list[dict[str, Any]], str | None, list[str]]:
    """Return frame-level rows for one session, or an exclusion code."""
    p3d = load_p3d(paths.p3d_path())
    notes: list[str] = []
    if p3d.status is not AnnotationStatus.OK or p3d.n_frames == 0:
        code = "no_p3d" if p3d.status is AnnotationStatus.MISSING else "p3d_unusable"
        return [], code, notes + ([p3d.message] if p3d.message else [])

    targets = compute_targets_from_p3d(p3d.frames, spec.target, vertical_up=vertical_up)
    if not np.isfinite(targets).any():
        return [], "non_finite_targets", notes

    cameras = session.cameras_p2d or []
    if not cameras:
        # Still emit p3d-only rows with camera=-1 for target EDA.
        cameras = [-1]

    rows: list[dict[str, Any]] = []
    for cam in cameras:
        if cam < 0:
            p2d_frames = None
            p2d_status = "p3d_only"
            p2d_n = p3d.n_frames
            video_n = None
            video_status = "skipped"
        else:
            p2d = load_p2d(paths.p2d_path(CameraId(cam)), CameraId(cam))
            if p2d.status is not AnnotationStatus.OK or p2d.n_frames == 0:
                notes.append(f"skip_cam{cam}:{p2d.status.value}:{p2d.message}")
                continue
            p2d_frames = p2d.frames
            p2d_status = p2d.status.value
            p2d_n = p2d.n_frames
            if include_video_probe:
                video_n, video_status = probe_video_frame_count(paths.video_path(CameraId(cam)))
            else:
                video_n, video_status = None, "skipped"

        report = align_frame_lengths(
            p3d_frames=p3d.n_frames,
            p2d_frames=None if cam < 0 else p2d_n,
            video_frames=video_n,
        )
        if report.aligned_length <= 0:
            notes.append(f"cam{cam}:{report.exclusion_code or 'no_aligned_frames'}")
            continue
        if report.truncated:
            notes.append(f"cam{cam}:frame_mismatch:{report.lengths}")

        aligned_targets = truncate_sequence(targets, report.aligned_length)
        p2d_aligned = (
            None
            if p2d_frames is None
            else truncate_sequence(p2d_frames, report.aligned_length)
        )
        p3d_aligned = truncate_sequence(p3d.frames, report.aligned_length)

        for frame_idx in range(report.aligned_length):
            target_value = float(aligned_targets[frame_idx])
            row: dict[str, Any] = {
                "subject": paths.subject,
                "exercise": paths.exercise,
                "camera": int(cam),
                "frame_index": int(frame_idx),
                "target_deg": target_value,
                "target_kind": spec.target.value,
                "chain": spec.chain,
                "side": spec.side,
                "posture": spec.posture,
                "p2d_status": p2d_status,
                "video_status": video_status,
                "aligned_length": int(report.aligned_length),
                "truncated": bool(report.truncated),
            }
            # Flatten joints for parquet/csv consumers (p3d always; p2d when present).
            for joint_i in range(3):
                for axis_i, axis_name in enumerate("xyz"):
                    row[f"p3d_j{joint_i}_{axis_name}"] = float(p3d_aligned[frame_idx, joint_i, axis_i])
            if p2d_aligned is not None:
                for joint_i in range(3):
                    row[f"p2d_j{joint_i}_x"] = float(p2d_aligned[frame_idx, joint_i, 0])
                    row[f"p2d_j{joint_i}_y"] = float(p2d_aligned[frame_idx, joint_i, 1])
            rows.append(row)

    if not rows:
        return [], "no_aligned_frames", notes
    return rows, None, notes


def build_processed_dataset(
    root: Path,
    output_dir: Path,
    *,
    exercises: Sequence[str] = INITIAL_EXERCISES,
    include_video_probe: bool = False,
    subjects: Iterable[str] | None = None,
) -> ProcessedBuildResult:
    """
    Emit processed CSV tables + summary markdown under ``output_dir`` (gitignored).

    MediaPipe feature extraction is intentionally deferred (schema documented only).
    """
    root = Path(root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    document = load_exercise_targets_document(root)
    specs = load_exercise_specs(document)
    vertical_up = vertical_up_from_package(document)
    wanted = {str(ex).zfill(2) for ex in exercises}
    subject_filter = None if subjects is None else {str(s) for s in subjects}

    clips_root = root / "clips"
    frame_rows: list[dict[str, Any]] = []
    session_rows: list[dict[str, Any]] = []
    exclusion_counts: dict[str, int] = {}
    considered = 0
    emitted = 0

    for session in discover_sessions(clips_root):
        if session.exercise not in wanted:
            continue
        if subject_filter is not None and session.subject not in subject_filter:
            continue
        considered += 1
        spec = _spec_for_exercise(specs, session.exercise)
        if spec is None:
            exclusion_counts["unsupported_exercise"] = exclusion_counts.get("unsupported_exercise", 0) + 1
            session_rows.append(
                {
                    "subject": session.subject,
                    "exercise": session.exercise,
                    "usable": False,
                    "exclusion_code": "unsupported_exercise",
                    "n_frames_emitted": 0,
                    "notes": "missing_target_spec",
                }
            )
            continue

        paths = SessionPaths.from_session_dir(clips_root / session.subject / session.exercise)
        rows, code, notes = _session_frame_rows(
            paths=paths,
            session=session,
            spec=spec,
            vertical_up=vertical_up,
            include_video_probe=include_video_probe,
        )
        if code is not None:
            exclusion_counts[code] = exclusion_counts.get(code, 0) + 1
            session_rows.append(
                {
                    "subject": session.subject,
                    "exercise": session.exercise,
                    "usable": False,
                    "exclusion_code": code,
                    "n_frames_emitted": 0,
                    "notes": ";".join(notes),
                }
            )
            continue

        emitted += 1
        frame_rows.extend(rows)
        exclusion_counts["ok"] = exclusion_counts.get("ok", 0) + 1
        session_rows.append(
            {
                "subject": session.subject,
                "exercise": session.exercise,
                "usable": True,
                "exclusion_code": "ok",
                "n_frames_emitted": len(rows),
                "notes": ";".join(notes),
            }
        )

    frames_df = pd.DataFrame(frame_rows)
    sessions_df = pd.DataFrame(session_rows)
    frames_csv = output_dir / "frames_targets.csv"
    sessions_csv = output_dir / "sessions_usability.csv"
    summary_md = output_dir / "preprocessing_summary.md"
    frames_df.to_csv(frames_csv, index=False)
    sessions_df.to_csv(sessions_csv, index=False)

    angle_summary: dict[str, Any] = {}
    if not frames_df.empty and "target_deg" in frames_df.columns:
        finite = frames_df[np.isfinite(frames_df["target_deg"])]
        for exercise, group in finite.groupby("exercise"):
            angle_summary[str(exercise)] = {
                "n_frames": int(len(group)),
                "min_deg": float(group["target_deg"].min()),
                "max_deg": float(group["target_deg"].max()),
                "mean_deg": float(group["target_deg"].mean()),
                "cameras": sorted({int(c) for c in group["camera"].unique().tolist()}),
            }

    summary_lines = [
        "# Preprocessing summary",
        "",
        f"- Package root name: `{root.name}`",
        f"- Exercises: {', '.join(sorted(wanted))}",
        f"- Sessions considered: **{considered}**",
        f"- Sessions emitted: **{emitted}**",
        f"- Sessions excluded: **{considered - emitted}**",
        f"- Frame rows written: **{len(frames_df)}**",
        "",
        "## Exclusion counts",
        "",
    ]
    for code, count in sorted(exclusion_counts.items()):
        summary_lines.append(f"- `{code}`: {count} — {EXCLUSION_CODES.get(code, '')}")
    summary_lines.extend(["", "## Angle ranges (finite targets)", ""])
    if angle_summary:
        for exercise, stats in sorted(angle_summary.items()):
            summary_lines.append(
                f"- `{exercise}`: n={stats['n_frames']} "
                f"min={stats['min_deg']:.1f} max={stats['max_deg']:.1f} "
                f"mean={stats['mean_deg']:.1f} cams={stats['cameras']}"
            )
    else:
        summary_lines.append("_No finite targets emitted._")
    summary_lines.extend(
        [
            "",
            "## MediaPipe feature schema (deferred extraction)",
            "",
            "Planned columns for Stage 04+: `mp_j{i}_x|y|z|v` for i in 0..32, "
            "`camera_id`, `posture_id`, `chain_id`, `side_id`, aligned to `frame_index`.",
            "This stage persists OptiTrack-derived targets only.",
            "",
        ]
    )
    summary_md.write_text("\n".join(summary_lines) + "\n", encoding="utf-8")

    # Machine-readable usability dump (gitignored with output_dir).
    usability_json = output_dir / "usability.json"
    usability_json.write_text(
        json.dumps([asdict(row) for row in analyze_initial_exercise_usability(root, exercises=exercises)], indent=2)
        + "\n",
        encoding="utf-8",
    )

    logger.info(
        "Processed dataset built (sessions_emitted=%s frame_rows=%s)",
        emitted,
        len(frames_df),
    )
    return ProcessedBuildResult(
        n_frame_rows=len(frames_df),
        n_sessions_considered=considered,
        n_sessions_emitted=emitted,
        n_sessions_excluded=considered - emitted,
        exclusion_counts=exclusion_counts,
        angle_summary=angle_summary,
        output_frames_csv=frames_csv,
        output_sessions_csv=sessions_csv,
        output_summary_md=summary_md,
    )
