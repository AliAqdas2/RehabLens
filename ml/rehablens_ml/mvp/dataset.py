"""Assemble 15 Hz step arrays (features, labels, reference joints) from extracted clips."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from rehablens_ml.mvp import reference as R

ALIGN_ABS_FRAMES = 3
ALIGN_REL = 0.02


def rec_features_vec(world: np.ndarray, vis: np.ndarray, det: np.ndarray) -> np.ndarray:
    world = world.astype(np.float64)
    n = world.shape[0]
    out = np.zeros((n, R.F_REC), dtype=np.float32)
    hip = 0.5 * (world[:, 23] + world[:, 24])
    pts = world[:, list(R.REC_LANDMARKS)] - hip[:, None, :]
    ok = det & np.isfinite(pts).all(axis=(1, 2))
    out[ok, : R.N_REC_LM * 3] = pts[ok].reshape(ok.sum(), -1)
    out[ok, R.N_REC_LM * 3 : R.N_REC_LM * 4] = vis[ok][:, list(R.REC_LANDMARKS)]
    out[ok, R.REC_VALID_COL] = 1.0
    return out


def _angles_vec(j0: np.ndarray, j1: np.ndarray, j2: np.ndarray, kind: str) -> np.ndarray:
    if kind == "knee_angle":
        u = (j0 - j1) / np.linalg.norm(j0 - j1, axis=1, keepdims=True)
        w = (j2 - j1) / np.linalg.norm(j2 - j1, axis=1, keepdims=True)
        return np.degrees(np.arccos(np.clip((u * w).sum(1), -1.0, 1.0)))
    u = (j1 - j0) / np.linalg.norm(j1 - j0, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip(u @ R.UP, -1.0, 1.0)))


def route_features_vec(world: np.ndarray, vis: np.ndarray, det: np.ndarray, route_idx: int) -> np.ndarray:
    world = world.astype(np.float64)
    n = world.shape[0]
    out = np.zeros((n, R.F_ANG), dtype=np.float32)
    out[:, R.ANG_ROUTE_COLS[route_idx]] = 1.0
    kind, side = R.ROUTES[route_idx]
    i0, i1, i2 = R.CHAIN_IDX[(R.KIND_CHAIN[kind], side)]
    j0, j1, j2 = world[:, i0], world[:, i1], world[:, i2]
    b0 = np.linalg.norm(j0 - j1, axis=1)
    b2 = np.linalg.norm(j2 - j1, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        ok = det & np.isfinite(b0) & np.isfinite(b2)
        ok &= (b0 >= R.MIN_BONE_M) & (b2 >= R.MIN_BONE_M) & ((b0 + b2) >= R.MIN_CHAIN_LEN_M)
        geom = np.full(n, np.nan)
        if ok.any():
            geom[ok] = _angles_vec(j0[ok], j1[ok], j2[ok], kind)
        ok &= np.isfinite(geom)
    scale = (b0 + b2)[ok][:, None]
    out[ok, 0:3] = (j0[ok] - j1[ok]) / scale
    out[ok, 3:6] = (j2[ok] - j1[ok]) / scale
    out[ok, 6] = vis[ok, i0]
    out[ok, 7] = vis[ok, i1]
    out[ok, 8] = vis[ok, i2]
    out[ok, R.ANG_GEOM_COL] = geom[ok]
    out[ok, R.ANG_VALID_COL] = 1.0
    return out


def check_against_reference(world: np.ndarray, vis: np.ndarray, det: np.ndarray,
                            rec: np.ndarray, ang: np.ndarray, rng: np.random.Generator,
                            n_checks: int = 25) -> float:
    """Max abs difference between vectorized and reference single-frame features."""
    worst = 0.0
    if world.shape[0] == 0:
        return worst
    for i in rng.integers(0, world.shape[0], size=n_checks):
        fr = R.rec_features(world[i], vis[i], bool(det[i]))
        worst = max(worst, float(np.abs(fr - rec[i]).max()))
        for r in range(len(R.ROUTES)):
            fa = R.route_features(world[i], vis[i], bool(det[i]), r)
            worst = max(worst, float(np.abs(fa - ang[i, r]).max()))
    return worst


def build_clip_steps(clip: dict[str, Any], p3d: dict[str, Any] | None, catalog_entry: dict[str, Any],
                     rng: np.random.Generator) -> dict[str, Any]:
    n = int(clip["world"].shape[0])
    fps = float(clip["fps"])
    idx = R.time_base_frame_indices(n, fps)
    world, vis, det = clip["world"][idx], clip["vis"][idx], clip["detected"][idx]
    rec = rec_features_vec(world, vis, det)
    ang = np.stack([route_features_vec(world, vis, det, r) for r in range(len(R.ROUTES))], axis=1)
    worst = check_against_reference(world, vis, det, rec, ang, rng)
    target = np.full(idx.shape[0], np.nan, dtype=np.float32)
    joints = np.full((idx.shape[0], 3, 3), np.nan, dtype=np.float32)
    reason = "no_p3d"
    n_p3d = 0
    if p3d is not None:
        n_p3d = int(p3d["targets"].shape[0])
        if abs(n - n_p3d) <= max(ALIGN_ABS_FRAMES, ALIGN_REL * n):
            ok = idx < n_p3d
            target[ok] = p3d["targets"][idx[ok]]
            joints[ok] = p3d["frames"][idx[ok]]
            reason = "aligned"
        else:
            reason = "length_mismatch"
    return {
        "rec": rec,
        "ang": ang.astype(np.float32),
        "target": target,
        "joints": joints,
        "frame_idx": idx.astype(np.int32),
        "meta": {
            "n_frames": n,
            "fps": fps,
            "n_p3d": n_p3d,
            "label_status": reason,
            "n_steps": int(idx.shape[0]),
            "det_rate": float(det.mean()) if det.size else 0.0,
            "n_labeled_steps": int(np.isfinite(target).sum()),
            "feature_check_max_abs": worst,
            "route": int(catalog_entry["route"]),
        },
    }


def concat_dataset(parts: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, np.ndarray]:
    """parts: list of (job, clip_steps). Returns flat arrays + clip table."""
    rec, ang, tgt, jnt, step_clip, step_pos = [], [], [], [], [], []
    clip_rows: dict[str, list[Any]] = {k: [] for k in (
        "subject", "exercise", "camera", "start", "n_steps", "fps", "n_frames", "n_p3d",
        "label_status", "det_rate", "n_labeled_steps")}
    start = 0
    for ci, (job, steps) in enumerate(parts):
        m = steps["meta"]
        k = m["n_steps"]
        rec.append(steps["rec"])
        ang.append(steps["ang"])
        tgt.append(steps["target"])
        jnt.append(steps["joints"])
        step_clip.append(np.full(k, ci, dtype=np.int32))
        step_pos.append(np.arange(k, dtype=np.int32))
        for key, val in (("subject", job["subject"]), ("exercise", job["exercise"]),
                         ("camera", job["camera"]), ("start", start), ("n_steps", k),
                         ("fps", m["fps"]), ("n_frames", m["n_frames"]), ("n_p3d", m["n_p3d"]),
                         ("label_status", m["label_status"]), ("det_rate", m["det_rate"]),
                         ("n_labeled_steps", m["n_labeled_steps"])):
            clip_rows[key].append(val)
        start += k
    out = {
        "rec": np.concatenate(rec),
        "ang": np.concatenate(ang),
        "target": np.concatenate(tgt),
        "joints": np.concatenate(jnt),
        "step_clip": np.concatenate(step_clip),
        "step_pos": np.concatenate(step_pos),
    }
    for key, vals in clip_rows.items():
        out[f"clip_{key}"] = np.asarray(vals)
    return out


def best_lag(geom: np.ndarray, target: np.ndarray, max_lag: int = 15, min_overlap: int = 30) -> dict[str, Any]:
    """Lag (frames) minimizing MAE when geom[i + lag] is compared with target[i].

    Positive lag = MediaPipe trails OptiTrack. Returns MAE at lag 0 and at the best lag.
    """
    m = min(len(geom), len(target))
    geom, target = geom[:m], target[:m]
    curve = {}
    for lag in range(-max_lag, max_lag + 1):
        a = geom[max(0, lag): m + min(0, lag)]
        b = target[max(0, -lag): m - max(0, lag)]
        k = min(len(a), len(b))
        d = np.abs(a[:k] - b[:k])
        d = d[np.isfinite(d)]
        if d.size >= min_overlap:
            curve[lag] = float(d.mean())
    if not curve:
        return {"lag": None, "mae_lag0": None, "mae_best": None, "edge": None}
    lag = min(curve, key=curve.get)
    return {"lag": int(lag), "mae_lag0": curve.get(0), "mae_best": curve[lag], "edge": abs(lag) == max_lag}


def load_dataset(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as data:
        return {k: data[k] for k in data.files}
