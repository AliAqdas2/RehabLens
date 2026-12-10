"""MediaPipe Tasks PoseLandmarker extraction (frozen .task, VIDEO mode) and p3d parsing.

One pose pass per clip. Stores all 33 world landmarks (meters), normalized image
landmarks, visibility, presence, detection flag and timestamps. No pixel scaling,
no clamping, no filling of missing joints. Never uses ``mp.solutions.pose``.
"""

from __future__ import annotations

import math
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from rehablens_ml.mvp.reference import target_angle_deg

# Pinned, versioned model URLs (public Google storage). Hashes recorded at download.
TASK_URLS = {
    "lite": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task",
    "full": "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task",
}
LANDMARKER_OPTIONS = {
    "running_mode": "VIDEO",
    "num_poses": 1,
    "min_pose_detection_confidence": 0.5,
    "min_pose_presence_confidence": 0.5,
    "min_tracking_confidence": 0.5,
    "output_segmentation_masks": False,
    "delegate": "CPU",
    "input": "decoded RGB (BGR->RGB), upright, unmirrored, no resize",
    "timestamps": "round(frame_index * 1000 / fps) ms, strictly increasing; fresh landmarker per clip",
}


def atomic_savez(path: Path, **arrays: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, **arrays)
    os.replace(tmp, path)


def parse_p3d_preserving(path: Path) -> tuple[np.ndarray, int]:
    """Parse p3d.txt keeping row indices: malformed rows become NaN, never dropped."""
    rows: list[list[float]] = []
    n_bad = 0
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        vals: list[float] | None = None
        if len(parts) == 9:
            try:
                vals = [float(p) for p in parts]
            except ValueError:
                vals = None
        if vals is None or not all(math.isfinite(v) for v in vals):
            n_bad += 1
            vals = [float("nan")] * 9
        rows.append(vals)
    arr = np.asarray(rows, dtype=np.float64).reshape(-1, 3, 3) if rows else np.zeros((0, 3, 3))
    return arr, n_bad


def p3d_targets(frames: np.ndarray, kind: str, up: np.ndarray) -> np.ndarray:
    out = np.full(frames.shape[0], np.nan)
    for i in range(frames.shape[0]):
        if np.isfinite(frames[i]).all():
            out[i] = target_angle_deg(frames[i, 0], frames[i, 1], frames[i, 2], kind, up)
    return out


def run_landmarker(video_path: Path, task_path: Path, mode: str = "VIDEO") -> dict[str, Any]:
    """Run the frozen Tasks PoseLandmarker over one clip.

    mode="VIDEO" is the production contract. mode="IMAGE" (no tracking/smoothing) is a
    diagnostic used only to measure MediaPipe's temporal latency; it is never a feature source.
    """
    import cv2
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError("video_unreadable")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    cap_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    orientation = float(cap.get(getattr(cv2, "CAP_PROP_ORIENTATION_META", 48)) or 0.0)
    if not (fps > 1.0 and math.isfinite(fps)):
        cap.release()
        raise RuntimeError(f"bad_fps:{fps}")

    base = mp_python.BaseOptions(model_asset_path=str(task_path),
                                 delegate=mp_python.BaseOptions.Delegate.CPU)
    opts = vision.PoseLandmarkerOptions(
        base_options=base,
        running_mode=vision.RunningMode.VIDEO if mode == "VIDEO" else vision.RunningMode.IMAGE,
        num_poses=LANDMARKER_OPTIONS["num_poses"],
        min_pose_detection_confidence=LANDMARKER_OPTIONS["min_pose_detection_confidence"],
        min_pose_presence_confidence=LANDMARKER_OPTIONS["min_pose_presence_confidence"],
        min_tracking_confidence=LANDMARKER_OPTIONS["min_tracking_confidence"],
        output_segmentation_masks=False,
    )
    world, image, vis, pres, det, ts = [], [], [], [], [], []
    t0 = time.time()
    last_ts = -1
    with vision.PoseLandmarker.create_from_options(opts) as landmarker:
        i = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            ts_ms = int(round(i * 1000.0 / fps))
            if ts_ms <= last_ts:
                ts_ms = last_ts + 1
            last_ts = ts_ms
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            res = landmarker.detect_for_video(img, ts_ms) if mode == "VIDEO" else landmarker.detect(img)
            if res.pose_world_landmarks and res.pose_landmarks:
                wl, nl = res.pose_world_landmarks[0], res.pose_landmarks[0]
                world.append([[p.x, p.y, p.z] for p in wl])
                image.append([[p.x, p.y, p.z] for p in nl])
                vis.append([float(p.visibility or 0.0) for p in nl])
                pres.append([float(p.presence or 0.0) for p in nl])
                det.append(True)
            else:
                world.append(np.full((33, 3), np.nan).tolist())
                image.append(np.full((33, 3), np.nan).tolist())
                vis.append([0.0] * 33)
                pres.append([0.0] * 33)
                det.append(False)
            ts.append(ts_ms)
            i += 1
    cap.release()
    elapsed = time.time() - t0
    return {
        "world": np.asarray(world, dtype=np.float32).reshape(-1, 33, 3),
        "image": np.asarray(image, dtype=np.float32).reshape(-1, 33, 3),
        "vis": np.asarray(vis, dtype=np.float32).reshape(-1, 33),
        "pres": np.asarray(pres, dtype=np.float32).reshape(-1, 33),
        "detected": np.asarray(det, dtype=bool),
        "ts_ms": np.asarray(ts, dtype=np.int64),
        "fps": fps,
        "width": width,
        "height": height,
        "cap_frame_count": cap_count,
        "orientation_meta": orientation,
        "elapsed_s": elapsed,
    }
