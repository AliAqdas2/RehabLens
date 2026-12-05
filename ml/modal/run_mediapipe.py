"""
Modal MediaPipe extraction over UCO clips on the RehabLens volume.

No dataset URLs are embedded. Reads package paths from the Volume only.

Stage 10: supports full-corpus extraction (all subjects × initial exercises × cam)
with skip-if-exists caching and a coverage summary JSON on the Volume.
"""

from __future__ import annotations

import json
from collections import Counter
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
        # Full-corpus runs (max_frames=None) must not keep truncated smoke CSVs.
        if max_frames is None:
            with out_csv.open(encoding="utf-8") as handle:
                n_rows = max(sum(1 for _ in handle) - 1, 0)
            if n_rows > 95:
                return {
                    "status": "skipped_exists",
                    "subject": subject,
                    "exercise": exercise,
                    "camera": camera,
                    "out": out_csv.name,
                    "rows": n_rows,
                }
        else:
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

    try:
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
    except Exception as exc:  # noqa: BLE001 - per-clip isolation for corpus runs
        return {
            "status": "error",
            "subject": subject,
            "exercise": exercise,
            "camera": camera,
            "error": type(exc).__name__,
        }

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


@app.function(image=mp_image, volumes={MOUNT: volume}, timeout=60 * 10)
def inventory_mediapipe(
    exercises: list[str] | None = None,
    cameras: list[int] | None = None,
) -> dict[str, Any]:
    """Count existing MediaPipe CSVs vs expected jobs for coverage reporting."""
    exercises = [str(e).zfill(2) for e in (exercises or list(INITIAL_EXERCISES))]
    cameras = cameras or [2]
    jobs = list_jobs.local(exercises=exercises, cameras=cameras, subjects=None)
    out_dir = _mp_out_dir()
    present_full: list[str] = []
    present_truncated: list[str] = []
    missing: list[str] = []
    for subject, exercise, camera in jobs:
        name = f"{subject}_{exercise}_cam{camera}.csv"
        path = out_dir / name
        if not path.is_file() or path.stat().st_size <= 2000:
            missing.append(name)
            continue
        with path.open(encoding="utf-8") as handle:
            n_rows = max(sum(1 for _ in handle) - 1, 0)
        if n_rows <= 95:
            present_truncated.append(name)
        else:
            present_full.append(name)
    return {
        "n_expected_jobs": len(jobs),
        "n_present_full_csvs": len(present_full),
        "n_present_truncated_smoke_csvs": len(present_truncated),
        "n_missing_csvs": len(missing),
        "exercises": exercises,
        "cameras": cameras,
        "missing_sample": missing[:20],
        "truncated_sample": present_truncated[:10],
    }


@app.local_entrypoint()
def main(
    smoke: bool = True,
    camera: int = 2,
    max_frames: int = 90,
    force: bool = False,
    inventory_only: bool = False,
) -> None:
    """
    Default: smoke MediaPipe on a few subjects × initial exercises × one camera.
    Full corpus: ``--no-smoke`` (all subjects, no frame cap, parallel map).
    """
    exercises = list(INITIAL_EXERCISES)
    cameras = [int(camera)]

    if inventory_only:
        inv = inventory_mediapipe.remote(exercises=exercises, cameras=cameras)
        logger.info("MediaPipe inventory=%s", inv)
        print(json.dumps(inv, indent=2))
        return

    subjects = (
        ["subject01", "subject02", "subject03", "subject00", "subject04", "subject05"]
        if smoke
        else None
    )
    jobs = list_jobs.remote(
        exercises=exercises,
        cameras=cameras,
        subjects=subjects,
    )
    logger.info("MediaPipe jobs=%s smoke=%s", len(jobs), smoke)

    frame_cap = max_frames if smoke else None
    results: list[dict[str, Any]] = []

    if smoke or len(jobs) <= 8:
        for subject, exercise, cam in jobs:
            result = run_one_clip.remote(
                subject,
                exercise,
                cam,
                model_complexity=0,
                max_frames=frame_cap,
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
    else:
        # Parallel full-corpus extraction.
        args = [(subject, exercise, cam) for subject, exercise, cam in jobs]
        for result in run_one_clip.starmap(
            args,
            kwargs={"model_complexity": 0, "max_frames": frame_cap, "force": force},
        ):
            results.append(result)
            if len(results) % 10 == 0 or result.get("status") not in {"ok", "skipped_exists"}:
                logger.info(
                    "mp progress=%s/%s last_status=%s subject=%s exercise=%s",
                    len(results),
                    len(jobs),
                    result.get("status"),
                    result.get("subject"),
                    result.get("exercise"),
                )

    counts = Counter(str(r.get("status")) for r in results)
    ok = sum(1 for r in results if r.get("status") in {"ok", "skipped_exists"})
    summary = {
        "smoke": smoke,
        "camera": camera,
        "n_jobs": len(results),
        "ok_or_skip": ok,
        "status_counts": dict(counts),
        "exercises": exercises,
    }
    write_coverage_summary.remote(summary)

    logger.info("MediaPipe finished summary=%s", summary)
    print(json.dumps(summary, indent=2))


@app.function(image=mp_image, volumes={MOUNT: volume}, timeout=60)
def write_coverage_summary(payload: dict[str, Any]) -> str:
    path = Path(MOUNT) / "artifacts" / "mediapipe" / "coverage_stage10.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    volume.commit()
    return path.name
