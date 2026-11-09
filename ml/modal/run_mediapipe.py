"""
Modal MediaPipe extraction over UCO clips on the RehabLens volume.

No dataset URLs are embedded. Reads package paths from the Volume only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import modal

from rehablens_ml.config import DEFAULT_MODAL_APP_NAME, DEFAULT_MODAL_VOLUME_NAME
from rehablens_ml.dataset.manifest import load_exercise_targets_document
from rehablens_ml.dataset.targets import INITIAL_EXERCISES, load_exercise_specs
from rehablens_ml.features.table_builder import extract_mediapipe_clip_to_rows
from rehablens_ml.logging_utils import get_logger

logger = get_logger(__name__)

APP_NAME = DEFAULT_MODAL_APP_NAME
VOLUME_NAME = DEFAULT_MODAL_VOLUME_NAME
MOUNT = "/data"
PACKAGE_DIR = "uco_phyrehab_modal"

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)

mp_image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0", "libsm6", "libxext6", "ffmpeg")
    .pip_install(
        "numpy==1.26.4",
        "pandas==2.2.3",
        "scikit-learn==1.5.2",
        "opencv-python-headless==4.10.0.84",
        "mediapipe==0.10.18",
        "pyyaml==6.0.2",
    )
    .add_local_python_source("rehablens_ml")
)


def _package_root() -> Path:
    return Path(MOUNT) / PACKAGE_DIR


def _mp_out_dir() -> Path:
    return Path(MOUNT) / "artifacts" / "mediapipe"


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=2, memory=8192, timeout=60 * 45)
def run_one_clip(
    subject: str,
    exercise: str,
    camera: int,
    *,
    model_complexity: int = 0,
    max_frames: int | None = None,
    force: bool = False,
) -> dict[str, Any]:
    import csv

    exercise = str(exercise).zfill(2)
    out_csv = _mp_out_dir() / f"{subject}_{exercise}_cam{camera}.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    if out_csv.is_file() and out_csv.stat().st_size > 2000 and not force:
        return {
            "status": "skipped_exists",
            "subject": subject,
            "exercise": exercise,
            "camera": camera,
            "out": out_csv.name,
        }

    session_dir = _package_root() / "clips" / subject / exercise
    video = session_dir / f"cam{camera}.mp4"
    p2d = session_dir / f"cam{camera}_p2d.txt"
    p3d = session_dir / "p3d.txt"
    if not video.is_file():
        return {"status": "missing_video", "subject": subject, "exercise": exercise, "camera": camera}

    document = load_exercise_targets_document(_package_root())
    specs = load_exercise_specs(document)
    spec = specs.get(exercise)
    if spec is None:
        return {"status": "unsupported_exercise", "exercise": exercise}

    rows = extract_mediapipe_clip_to_rows(
        video_path=video,
        p2d_path=p2d,
        p3d_path=p3d,
        subject=subject,
        exercise=exercise,
        camera=camera,
        chain=spec.chain,
        side=spec.side,
        posture=spec.posture,
        target_kind=spec.target.value,
        model_complexity=model_complexity,
        max_frames=max_frames,
    )
    if not rows:
        return {"status": "empty", "subject": subject, "exercise": exercise, "camera": camera}

    with out_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    volume.commit()
    return {
        "status": "ok",
        "subject": subject,
        "exercise": exercise,
        "camera": camera,
        "frames": len(rows),
        "out": out_csv.name,
    }


@app.function(image=mp_image, volumes={MOUNT: volume}, timeout=60 * 20)
def list_jobs(
    exercises: list[str] | None = None,
    cameras: list[int] | None = None,
    subjects: list[str] | None = None,
) -> list[tuple[str, str, int]]:
    exercises = [str(e).zfill(2) for e in (exercises or list(INITIAL_EXERCISES))]
    cameras = cameras or [0, 1, 2, 3, 4]
    subject_filter = set(subjects) if subjects else None
    jobs: list[tuple[str, str, int]] = []
    clips = _package_root() / "clips"
    for subject_dir in sorted(p for p in clips.iterdir() if p.is_dir()):
        if subject_filter is not None and subject_dir.name not in subject_filter:
            continue
        for exercise in exercises:
            session = subject_dir / exercise
            if not session.is_dir():
                continue
            for camera in cameras:
                video = session / f"cam{camera}.mp4"
                p2d = session / f"cam{camera}_p2d.txt"
                p3d = session / "p3d.txt"
                if video.is_file() and p2d.is_file() and p3d.is_file():
                    jobs.append((subject_dir.name, exercise, int(camera)))
    return jobs


@app.local_entrypoint()
def main(
    smoke: bool = True,
    camera: int = 2,
    max_frames: int = 90,
    force: bool = False,
) -> None:
    """
    Default: smoke MediaPipe on a few subjects × initial exercises × one camera.
    """
    subjects = (
        ["subject01", "subject02", "subject03", "subject00", "subject04", "subject05"]
        if smoke
        else None
    )
    jobs = list_jobs.remote(
        exercises=list(INITIAL_EXERCISES),
        cameras=[camera],
        subjects=subjects,
    )
    logger.info("MediaPipe jobs=%s", len(jobs))
    results = []
    for subject, exercise, cam in jobs:
        result = run_one_clip.remote(
            subject,
            exercise,
            cam,
            model_complexity=0,
            max_frames=max_frames if smoke else None,
            force=force,
        )
        results.append(result)
        logger.info(
            "mp status=%s subject=%s exercise=%s camera=%s",
            result.get("status"),
            subject,
            exercise,
            cam,
        )
    ok = sum(1 for r in results if r.get("status") in {"ok", "skipped_exists"})
    logger.info("MediaPipe finished ok_or_skip=%s total=%s", ok, len(results))
