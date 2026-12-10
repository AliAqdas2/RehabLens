"""
Modal app for the MVP MediaPipe Tasks pipeline (Stage 10 MVP, train subjects only).

Steps (each a local entrypoint; all compute runs on Modal):
  modal run modal/mvp_tasks.py::fetch_models
  modal run modal/mvp_tasks.py::preflight
  modal run modal/mvp_tasks.py::probe
  modal run modal/mvp_tasks.py::extract --variant lite|full
  modal run modal/mvp_tasks.py::build --variant ...
  modal run modal/mvp_tasks.py::train_round --variant ... --round 1|2|refit
  modal run modal/mvp_tasks.py::evaluate --variant ... --round 1|2
  modal run modal/mvp_tasks.py::policy --variant ...
  modal run modal/mvp_tasks.py::export --variant ...

Never reads calibration or test subjects. No secrets are used or logged.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import modal

APP_NAME = "rehablens-mvp-tasks"
VOLUME_NAME = "rehablens-uco"
MOUNT = "/data"
PKG = Path(MOUNT) / "uco_phyrehab_modal"
ROOT = Path(MOUNT) / "artifacts" / "mvp_tasks_v1"
SPLIT_REMOTE = "/root/configs/subjects_v1.json"
CFG_REMOTE = "/root/configs/tasks_mvp_v1.json"

_HERE = Path(__file__).resolve()
# Inside a container this file is /root/mvp_tasks.py; local paths are only used locally.
_REPO = _HERE.parents[2] if len(_HERE.parents) > 2 else Path("/root")
SPLIT_LOCAL = _REPO / "configs" / "splits" / "subjects_v1.json"
CFG_LOCAL = _REPO / "configs" / "experiments" / "tasks_mvp_v1.json"
LEDGER_LOCAL = _REPO / "artifacts" / "mvp_tasks_cost_ledger.json"

# Approximate Modal list prices (USD); estimates are multiplied by SAFETY.
PRICE = {"cpu_core_s": 0.0000131, "mem_gib_s": 0.00000222, "t4_s": 0.000164}
SAFETY = 1.5
BUDGET_CAP_USD = 50.0

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME)


def _with_configs(image: modal.Image) -> modal.Image:
    return (image.add_local_file(str(SPLIT_LOCAL), SPLIT_REMOTE)
            .add_local_file(str(CFG_LOCAL), CFG_REMOTE)
            .add_local_python_source("rehablens_ml"))


mp_image = _with_configs(
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0", "libsm6", "libxext6", "ffmpeg")
    .pip_install("numpy==1.26.4", "opencv-python-headless==4.10.0.84", "mediapipe==0.10.18", "pyyaml==6.0.2")
)
train_image = _with_configs(
    modal.Image.debian_slim(python_version="3.11").pip_install("numpy==1.26.4", "torch==2.4.1", "pyyaml==6.0.2")
)
export_image = _with_configs(
    modal.Image.debian_slim(python_version="3.11")
    .pip_install("numpy==1.26.4", "tensorflow-cpu==2.15.1", "torch==2.4.1")
)

RES = {  # resources per function, used for cost estimates
    "fetch": {"cpu": 1.0, "mem_gib": 2, "gpu": None},
    "preflight": {"cpu": 1.0, "mem_gib": 2, "gpu": None},
    "extract": {"cpu": 2.0, "mem_gib": 4, "gpu": None},
    "probe": {"cpu": 4.0, "mem_gib": 16, "gpu": None},
    "build": {"cpu": 8.0, "mem_gib": 32, "gpu": None},
    "train": {"cpu": 4.0, "mem_gib": 24, "gpu": "t4"},
    "analysis": {"cpu": 8.0, "mem_gib": 32, "gpu": None},
    "export": {"cpu": 2.0, "mem_gib": 8, "gpu": None},
}


def _cost(kind: str, wall_s: float) -> float:
    r = RES[kind]
    c = wall_s * (r["cpu"] * PRICE["cpu_core_s"] + r["mem_gib"] * PRICE["mem_gib_s"])
    if r["gpu"] == "t4":
        c += wall_s * PRICE["t4_s"]
    return c * SAFETY


# ======================================================================= remote helpers
def _cfg() -> dict[str, Any]:
    return json.loads(Path(CFG_REMOTE).read_text())


def _train_subjects() -> tuple[list[str], str]:
    from rehablens_ml.mvp.catalog import load_train_subjects
    return load_train_subjects(Path(SPLIT_REMOTE))


def _preflight_doc() -> dict[str, Any]:
    return json.loads((ROOT / "preflight.json").read_text())


def _fingerprint(variant: str) -> str:
    from rehablens_ml.mvp.catalog import sha256_json
    from rehablens_ml.mvp.extract import LANDMARKER_OPTIONS
    from rehablens_ml.mvp.reference import CONTRACT_VERSION
    pf = _preflight_doc()
    models = json.loads((ROOT / "models" / "task_models.json").read_text())
    return sha256_json({"contract": CONTRACT_VERSION, "mediapipe": models["mediapipe_version"],
                        "task_sha256": models[variant]["sha256"], "options": LANDMARKER_OPTIONS,
                        "split": pf["split_hash"], "catalog": pf["catalog_hash"]})[:12]


def _cache(variant: str) -> Path:
    return ROOT / "cache" / f"{variant}_{_fingerprint(variant)}"


# ======================================================================= remote functions
@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=2048, timeout=600)
def fetch_models_remote() -> dict[str, Any]:
    import hashlib
    import urllib.request
    import mediapipe as mp
    from rehablens_ml.mvp.extract import TASK_URLS

    t0 = time.time()
    out: dict[str, Any] = {"mediapipe_version": mp.__version__}
    d = ROOT / "models"
    d.mkdir(parents=True, exist_ok=True)
    for variant, url in TASK_URLS.items():
        path = d / f"pose_landmarker_{variant}.task"
        if not path.exists():
            tmp = path.with_suffix(".tmp")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(path)
        data = path.read_bytes()
        out[variant] = {"url": url, "file": path.name, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    (d / "task_models.json").write_text(json.dumps(out, indent=2))
    volume.commit()
    out["wall_s"] = time.time() - t0
    return out


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=2048, timeout=900)
def preflight_remote() -> dict[str, Any]:
    from rehablens_ml.mvp import catalog as C
    from rehablens_ml.mvp.reference import EXERCISES

    t0 = time.time()
    train, split_hash = _train_subjects()
    targets_doc = json.loads((PKG / "exercise_targets.json").read_text())
    cat = C.build_catalog(targets_doc)
    up = C.vertical_up(targets_doc)
    rows = C.read_completeness_train(PKG / "completeness.csv", train)
    mismatches = []
    for r in rows:
        ex = str(r.get("exercise", "")).zfill(2)
        if ex not in cat:
            mismatches.append({"exercise": ex, "issue": "unknown id"})
            continue
        for key in ("side", "posture", "target"):
            v = str(r.get(key, "")).strip().lower()
            if v and v != str(cat[ex][key]).lower():
                mismatches.append({"subject": r["subject"], "exercise": ex, "field": key})
    jobs = C.list_train_jobs(PKG, train)
    C.assert_train_only({j["subject"] for j in jobs}, train)
    support = C.support_table(jobs)
    folds = C.make_folds(train)
    doc = {
        "train_subjects": train, "split_hash": split_hash, "catalog": cat, "catalog_hash": C.sha256_json(cat),
        "vertical_up": up, "folds": folds, "completeness_rows_train": len(rows),
        "completeness_mismatches": mismatches, "support": support,
        "n_jobs": len(jobs), "n_videos": sum(j["has_video"] for j in jobs),
        "n_sessions_with_p3d": len({(j["subject"], j["exercise"]) for j in jobs if j["has_p3d"]}),
        "missing_videos": [j for j in jobs if not j["has_video"]],
        "jobs": jobs, "exercises": list(EXERCISES),
    }
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / "preflight.json").write_text(json.dumps(doc, indent=2))
    volume.commit()
    summary = {k: v for k, v in doc.items() if k not in ("jobs", "catalog")}
    summary["wall_s"] = time.time() - t0
    return summary


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=2.0, memory=4096, timeout=1800, retries=1)
def extract_clip_remote(job: dict[str, Any], variant: str, cache_dir: str) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp.catalog import assert_train_only
    from rehablens_ml.mvp.extract import atomic_savez, p3d_targets, parse_p3d_preserving, run_landmarker

    t0 = time.time()
    train, _ = _train_subjects()
    assert_train_only([job["subject"]], train)
    pf = _preflight_doc()
    s, ex, cam = job["subject"], job["exercise"], int(job["camera"])
    out = Path(cache_dir) / "clips" / f"{s}_{ex}_cam{cam}.npz"
    res: dict[str, Any] = {"subject": s, "exercise": ex, "camera": cam}
    session = PKG / "clips" / s / ex
    # p3d per session (variant independent)
    p3d_path = ROOT / "cache" / "p3d" / f"{s}_{ex}.npz"
    if job["has_p3d"] and not p3d_path.exists():
        frames, n_bad = parse_p3d_preserving(session / "p3d.txt")
        kind = pf["catalog"][ex]["target"]
        tg = p3d_targets(frames, kind, np.asarray(pf["vertical_up"], dtype=np.float64))
        atomic_savez(p3d_path, frames=frames.astype(np.float32), targets=tg.astype(np.float32),
                     n_bad=np.asarray(n_bad))
    if out.exists():
        try:
            with np.load(out) as z:
                res.update({"status": "cached", "n_frames": int(z["world"].shape[0]),
                            "det_rate": float(z["detected"].mean()), "fps": float(z["fps"]),
                            "proc_s": float(z["elapsed_s"])})
            res["wall_s"] = time.time() - t0
            return res
        except Exception:  # noqa: BLE001 - corrupt cache is re-extracted
            out.unlink(missing_ok=True)
    if not job["has_video"]:
        res.update({"status": "missing_video", "wall_s": time.time() - t0})
        return res
    task = ROOT / "models" / f"pose_landmarker_{variant}.task"
    try:
        r = run_landmarker(session / f"cam{cam}.mp4", task)
    except Exception as exc:  # noqa: BLE001
        res.update({"status": f"error:{type(exc).__name__}:{str(exc)[:80]}", "wall_s": time.time() - t0})
        return res
    atomic_savez(out, **{k: np.asarray(v) for k, v in r.items()})
    volume.commit()
    n = int(r["world"].shape[0])
    res.update({"status": "ok", "n_frames": n, "det_rate": float(r["detected"].mean()) if n else 0.0,
                "fps": r["fps"], "proc_s": r["elapsed_s"], "ms_per_frame": 1000 * r["elapsed_s"] / max(n, 1),
                "cap_frame_count": r["cap_frame_count"], "width": r["width"], "height": r["height"],
                "orientation_meta": r["orientation_meta"]})
    res["wall_s"] = time.time() - t0
    return res


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=2.0, memory=4096, timeout=1800, retries=1)
def lag_clip_remote(job: dict[str, Any], variant: str, cache_dir: str) -> dict[str, Any]:
    """Diagnostic: best lag vs OptiTrack for cached VIDEO-mode landmarks and fresh IMAGE-mode ones."""
    import numpy as np
    from rehablens_ml.mvp.catalog import assert_train_only
    from rehablens_ml.mvp.dataset import best_lag, route_features_vec
    from rehablens_ml.mvp.extract import run_landmarker

    t0 = time.time()
    train, _ = _train_subjects()
    assert_train_only([job["subject"]], train)
    pf = _preflight_doc()
    s, ex, cam = job["subject"], job["exercise"], int(job["camera"])
    route = pf["catalog"][ex]["route"]
    out: dict[str, Any] = {"subject": s, "exercise": ex, "camera": cam}
    pp = ROOT / "cache" / "p3d" / f"{s}_{ex}.npz"
    vp = Path(cache_dir) / "clips" / f"{s}_{ex}_cam{cam}.npz"
    if not (pp.exists() and vp.exists()):
        out.update({"status": "missing", "wall_s": time.time() - t0})
        return out
    with np.load(pp) as z:
        tg = z["targets"].astype(np.float64)
    out["target_std"] = float(np.nanstd(tg))

    def geom_of(world, vis, det):
        f = route_features_vec(world, vis, det, route)
        return np.where(f[:, 9] > 0.5, f[:, 9], np.nan).astype(np.float64)  # ANG_GEOM_COL = 9

    with np.load(vp) as z:
        out["video"] = best_lag(geom_of(z["world"], z["vis"], z["detected"]), tg)
    r = run_landmarker(PKG / "clips" / s / ex / f"cam{cam}.mp4", ROOT / "models" / f"pose_landmarker_{variant}.task",
                       mode="IMAGE")
    out["image"] = best_lag(geom_of(r["world"], r["vis"], r["detected"]), tg)
    out["image_det_rate"] = float(r["detected"].mean())
    out["status"] = "ok"
    out["wall_s"] = time.time() - t0
    return out


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=4.0, memory=16384, timeout=3600)
def probe_report_remote(variants: list[str], jobs: list[dict[str, Any]]) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.dataset import ALIGN_ABS_FRAMES, ALIGN_REL, route_features_vec

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    cat = pf["catalog"]
    report: dict[str, Any] = {}
    for v in variants:
        cache = _cache(v)
        det, frames, errs, lags, align, by_kind, by_cam, ms = [], [], [], [], {"aligned": 0, "mismatch": 0, "no_p3d": 0}, {}, {}, []
        for j in jobs:
            p = cache / "clips" / f"{j['subject']}_{j['exercise']}_cam{j['camera']}.npz"
            if not p.exists():
                continue
            with np.load(p) as z:
                world, vis, detected = z["world"], z["vis"], z["detected"]
                elapsed = float(z["elapsed_s"])
            n = world.shape[0]
            det.append(detected.sum())
            frames.append(n)
            ms.append(1000 * elapsed / max(n, 1))
            pp = ROOT / "cache" / "p3d" / f"{j['subject']}_{j['exercise']}.npz"
            if not pp.exists():
                align["no_p3d"] += 1
                continue
            tg = np.load(pp)["targets"].astype(np.float64)
            if abs(n - tg.shape[0]) > max(ALIGN_ABS_FRAMES, ALIGN_REL * n):
                align["mismatch"] += 1
                continue
            align["aligned"] += 1
            ex = j["exercise"]
            route = cat[ex]["route"]
            feats = route_features_vec(world, vis, detected, route)  # arrays loaded once per clip
            geom = np.where(feats[:, R.ANG_VALID_COL] > 0.5, feats[:, R.ANG_GEOM_COL], np.nan).astype(np.float64)
            m = min(n, tg.shape[0])
            e = geom[:m] - tg[:m]
            ok = np.isfinite(e)
            if ok.sum() < 30:
                continue
            ae = np.abs(e[ok])
            errs.append(float(ae.mean()))
            by_kind.setdefault(cat[ex]["target"], []).append(float(ae.mean()))
            by_cam.setdefault(str(j["camera"]), []).append(float(ae.mean()))
            best, best_lag = 1e9, 0
            for lag in range(-15, 16):
                a = geom[max(0, lag): m + min(0, lag)]
                b = tg[max(0, -lag): m - max(0, lag)]
                k = min(len(a), len(b))
                d = np.abs(a[:k] - b[:k])
                d = d[np.isfinite(d)]
                if d.size > 30 and d.mean() < best:
                    best, best_lag = float(d.mean()), lag
            lags.append(best_lag)
        report[v] = {
            "n_clips": len(frames), "detection_yield": float(np.sum(det) / max(np.sum(frames), 1)),
            "geometry_clip_mae_mean": float(np.mean(errs)) if errs else None,
            "geometry_mae_by_kind": {k: float(np.mean(x)) for k, x in by_kind.items()},
            "geometry_mae_by_camera": {k: float(np.mean(x)) for k, x in sorted(by_cam.items())},
            "alignment": align, "best_lag_histogram": {str(k): lags.count(k) for k in sorted(set(lags))},
            "ms_per_frame_median": float(np.median(ms)) if ms else None,
            "frames_total": int(np.sum(frames)),
        }
    report["wall_s"] = time.time() - t0
    return report


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=8.0, memory=32768, timeout=3600)
def build_dataset_remote(variant: str) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.catalog import MIN_SUBJECTS_PER_CELL, assert_train_only
    from rehablens_ml.mvp.dataset import build_clip_steps, concat_dataset

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    train = pf["train_subjects"]
    cache = _cache(variant)
    rng = np.random.default_rng(0)
    parts, missing, worst = [], [], 0.0
    jobs = [j for j in pf["jobs"] if j["has_video"]]
    assert_train_only({j["subject"] for j in jobs}, train)
    for j in jobs:
        p = cache / "clips" / f"{j['subject']}_{j['exercise']}_cam{j['camera']}.npz"
        if not p.exists():
            missing.append(j)
            continue
        with np.load(p) as z:
            clip = {k: z[k] for k in ("world", "vis", "detected", "fps")}
        pp = ROOT / "cache" / "p3d" / f"{j['subject']}_{j['exercise']}.npz"
        p3d = None
        if pp.exists():
            with np.load(pp) as z:
                p3d = {"frames": z["frames"], "targets": z["targets"]}
        steps = build_clip_steps(clip, p3d, pf["catalog"][j["exercise"]], rng)
        worst = max(worst, steps["meta"]["feature_check_max_abs"])
        parts.append((j, steps))
    if missing:
        return {"status": "missing_clips", "n_missing": len(missing), "missing": missing[:20]}
    ds = concat_dataset(parts)
    out = cache / "dataset_train.npz"
    tmp = out.with_suffix(".tmp.npz")
    np.savez(tmp, **ds)
    tmp.replace(out)
    volume.commit()
    # ledger: label status and per-cell labeled subjects
    status = {}
    for s in ds["clip_label_status"].tolist():
        status[s] = status.get(s, 0) + 1
    cells_rec, cells_ang = {}, {}
    for c in range(len(ds["clip_subject"])):
        key = f"{ds['clip_exercise'][c]}_cam{ds['clip_camera'][c]}"
        cells_rec.setdefault(key, set()).add(str(ds["clip_subject"][c]))
        if int(ds["clip_n_labeled_steps"][c]) > 0:
            cells_ang.setdefault(key, set()).add(str(ds["clip_subject"][c]))
    short = []
    for ex in R.EXERCISES:
        for cam in range(5):
            key = f"{ex}_cam{cam}"
            if len(cells_rec.get(key, ())) < MIN_SUBJECTS_PER_CELL:
                short.append({"task": "recognition", "cell": key, "subjects": len(cells_rec.get(key, ()))})
            if len(cells_ang.get(key, ())) < MIN_SUBJECTS_PER_CELL:
                short.append({"task": "angle", "cell": key, "subjects": len(cells_ang.get(key, ()))})
    summary = {
        "status": "ok" if not short else "insufficient_support", "n_clips": int(len(ds["clip_subject"])),
        "n_steps": int(ds["rec"].shape[0]), "n_labeled_steps": int(np.isfinite(ds["target"]).sum()),
        "label_status_counts": status, "feature_check_max_abs": worst,
        "fps_values": sorted({round(float(x), 2) for x in ds["clip_fps"]}),
        "median_clip_seconds": float(np.median(ds["clip_n_steps"]) * R.STEP_S),
        "detection_rate_steps": float(ds["rec"][:, R.REC_VALID_COL].mean()),
        "insufficient_cells": short,
        "angle_subjects_per_cell": {k: len(v) for k, v in sorted(cells_ang.items())},
        "wall_s": time.time() - t0,
    }
    (cache / "dataset_summary.json").write_text(json.dumps(summary, indent=2))
    volume.commit()
    return summary


_DS_CACHE: dict[str, Any] = {}


@app.function(image=train_image, volumes={MOUNT: volume}, gpu="T4", cpu=4.0, memory=24576, timeout=3600)
def train_run_remote(spec: dict[str, Any]) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp.dataset import load_dataset
    from rehablens_ml.mvp.train import torch_numpy_parity, train_angle, train_recognition

    t0 = time.time()
    pf = _preflight_doc()
    cache = Path(spec["cache"])
    if str(cache) not in _DS_CACHE:
        _DS_CACHE.clear()
        _DS_CACHE[str(cache)] = load_dataset(cache / "dataset_train.npz")
    ds = _DS_CACHE[str(cache)]
    folds = pf["folds"]
    train = pf["train_subjects"]
    if spec["fold"] == "all":
        tr, ev = train, []
    else:
        ev = folds[int(spec["fold"])]
        tr = [s for s in train if s not in ev]
    fn = train_recognition if spec["task"] == "rec" else train_angle
    res = fn(ds, pf["catalog"], tr, ev, spec["cfg"], int(spec["seed"]), "cuda")
    run_dir = cache / "runs" / spec["run_id"]
    run_dir.mkdir(parents=True, exist_ok=True)
    np.savez(run_dir / "weights.npz", **res["weights"])
    (run_dir / "arch.json").write_text(json.dumps(res["arch"], indent=2))
    if "oof" in res:
        np.savez(run_dir / "oof.npz", **res["oof"])
    parity = torch_numpy_parity(res["arch"], res["weights"])
    log = {k: v for k, v in res.items() if k not in ("weights", "oof")}
    log.update({"spec": {k: v for k, v in spec.items() if k != "cache"}, "torch_numpy_max_abs": parity,
                "train_subjects": len(tr), "eval_subjects": len(ev)})
    (run_dir / "log.json").write_text(json.dumps(log, indent=2))
    volume.commit()
    log["wall_s"] = time.time() - t0
    return log


def _load_oof(cache: Path, run_ids: list[str], key: str, S: int, shape: tuple[int, ...]):
    import numpy as np
    from rehablens_ml.mvp.evaluate import assemble_oof
    parts = []
    for rid in run_ids:
        with np.load(cache / "runs" / rid / "oof.npz") as z:
            parts.append({"steps": z["steps"], key: z[key]})
    return assemble_oof(S, parts, key, shape)


@app.function(image=train_image, volumes={MOUNT: volume}, cpu=8.0, memory=32768, timeout=3600)
def evaluate_remote(variant: str, rec_names: list[str], ang_names: list[str], seed: int,
                    tag: str) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp import evaluate as E
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.dataset import load_dataset

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    cfg = _cfg()
    cache = _cache(variant)
    ds = load_dataset(cache / "dataset_train.npz")
    S = ds["rec"].shape[0]
    cat = pf["catalog"]
    dcfg = cfg["decision"]
    report: dict[str, Any] = {"variant": variant, "seed": seed, "tag": tag, "recognition": {}, "angle": {}}
    rec_dec = {}
    for name in rec_names:
        probs = _load_oof(cache, [f"{name}_f{k}_s{seed}" for k in range(4)], "probs", S,
                          (len(R.EXERCISES) + len(R.SIDES) + len(R.POSTURES),))
        m, dec = E.recognition_metrics(ds, cat, probs, dcfg["p_min"], dcfg["dwell_steps"])
        report["recognition"][name] = m
        rec_dec[name] = (probs, dec)
    best_rec = max(rec_names, key=lambda n: (report["recognition"][n]["clip_level"]["balanced_accuracy_abstain_is_miss"],
                                              -(report["recognition"][n]["clip_level"]["median_time_to_first_stable_s"] or 1e9)))
    report["recognition_selected"] = best_rec
    _, dec = rec_dec[best_rec]
    qs = {"geometry": E.geometry_quantiles(ds, cat, pf["folds"])}
    for name in ang_names:
        qs[name] = _load_oof(cache, [f"{name}_f{k}_s{seed}" for k in range(4)], "q", S, (len(R.ROUTES), 3))
    for name, q in qs.items():
        report["angle"][name] = {"true_route": E.angle_metrics(ds, cat, q),
                                 "predicted_route": E.angle_metrics(ds, cat, q, dec["step_route"])}
    report["angle_selection"] = E.select_angle({k: v["true_route"] for k, v in report["angle"].items()})
    out = cache / "reports"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"dev_report_{tag}.json").write_text(json.dumps(report, indent=2))
    sel = report["angle_selection"]["selected"]
    np.savez(out / f"oof_selected_{tag}.npz", q_selected=qs[sel], q_best_learned=qs[report["angle_selection"]["best_learned"]],
             rec_probs=rec_dec[best_rec][0], step_cls=dec["step_cls"], step_route=dec["step_route"],
             clip_cls=dec["clip_cls"], clip_route=dec["clip_route"], true_cls=dec["true_cls"])
    volume.commit()
    brief = {
        "recognition_selected": best_rec,
        "recognition": {n: {"clip": {k: report["recognition"][n]["clip_level"][k] for k in
                                     ("accuracy_abstain_is_miss", "balanced_accuracy_abstain_is_miss", "coverage",
                                      "route_accuracy_on_decided", "median_time_to_first_stable_s")},
                            "window_macro_f1": report["recognition"][n]["window_level"]["macro_f1"]}
                        for n in rec_names},
        "angle": {n: {"macro_mae_all": v["true_route"]["macro_mae_all"], "macro_mae_shown": v["true_route"]["macro_mae_shown"],
                      "coverage90": v["true_route"]["overall"].get("interval_coverage_90"),
                      "yield": v["true_route"]["overall"].get("yield"),
                      "pred_route_correct": v["predicted_route"]["routing"]["correctly_routed"]}
                  for n, v in report["angle"].items()},
        "angle_selection": report["angle_selection"],
        "wall_s": time.time() - t0,
    }
    return brief


@app.function(image=train_image, volumes={MOUNT: volume}, cpu=8.0, memory=32768, timeout=3600)
def policy_remote(variant: str, tag: str) -> dict[str, Any]:
    import numpy as np
    from rehablens_ml.mvp import policy as P
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.dataset import load_dataset

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    cfg = _cfg()
    cache = _cache(variant)
    ds = load_dataset(cache / "dataset_train.npz")
    cat = pf["catalog"]
    z = np.load(cache / "reports" / f"oof_selected_{tag}.npz")
    q = z["q_selected"]
    dec = {k: z[k] for k in ("step_cls", "step_route", "clip_cls", "clip_route", "true_cls")}
    main = P.reference_check(ds, cat, pf["folds"], q, dec, P.A_MIN_FRACTION, with_cues=True)
    counts_pipe = P.summarize_counts(main["rows"], "pipeline")
    counts_true = P.summarize_counts(main["rows"], "true_route")
    sens = {}
    for f in P.SENSITIVITY_FRACTIONS:
        r = P.reference_check(ds, cat, pf["folds"], q, dec, f, with_cues=False)
        s = P.summarize_counts(r["rows"], "pipeline")
        sens[str(f)] = {"overall": s["overall"], "status": s["status"]}
    # final policy from all 16 train subjects
    params = P.counter_params(ds, cat, pf["train_subjects"], P.A_MIN_FRACTION)
    ref_all: dict[str, list] = {e: [] for e in R.EXERCISES}
    seen = set()
    for c in range(len(ds["clip_subject"])):
        s, e = str(ds["clip_subject"][c]), str(ds["clip_exercise"][c])
        if (s, e) in seen:
            continue
        seen.add((s, e))
        vals, rad = P.reference_signal(ds, c, e)
        if params[e]["method"] == "wrist_circle" or params[e]["params"]:
            ref_all[e].extend(P.run_counter(params[e]["method"], params[e]["params"], vals, rad))
    bands = P.typical_bands(ref_all)
    status = {}
    for e in R.EXERCISES:
        status[e] = {"angle_display": "shown" if e in R.ANGLE_SHOWN else "diagnostic_only",
                     "counter_method": params[e]["method"], "counter": counts_pipe["status"][e],
                     "range_cues": "enabled" if e in R.ANGLE_SHOWN else "disabled (diagnostic angle)"}
    policy = {
        "contract": R.CONTRACT_VERSION, "time_base_hz": R.TIME_BASE_HZ, "decision": cfg["decision"],
        "counter": {e: {"method": params[e]["method"], "params": params[e]["params"],
                        "circle": {"min_radius": 0.25, "min_rep_s": 0.8, "max_gap_s": 1.0}
                        if params[e]["method"] == "wrist_circle" else None} for e in R.EXERCISES},
        "typical": bands, **P.POLICY_DEFAULTS, "status": status,
        "units": "degrees in package convention for angle methods; unwrapped azimuth degrees for secondary methods",
    }
    report = {
        "counter_pipeline": counts_pipe, "counter_true_route": counts_true,
        "a_min_sensitivity": sens, "reference_count_plausibility": P.reference_count_plausibility(main["rows"]),
        "cues": P.summarize_cues(main["cue_rows"]),
        "poor_tracking": P.poor_tracking_check(ds, cat, q, main["poor_flags"]),
        "wrong_side_or_exercise": P.simulated_assignment_check(dec, ds),
        "experimental_tips": P.experimental_tips(ds, cat),
        "params_note": f"a_min = {P.A_MIN_FRACTION} x median reference session range (fold-train subjects); h = a_min/2",
    }
    out = cache / "policy"
    out.mkdir(parents=True, exist_ok=True)
    (out / "policy_mvp_v1.json").write_text(json.dumps(policy, indent=2))
    (out / "policy_report.json").write_text(json.dumps(report, indent=2))
    volume.commit()
    return {"counter_pipeline_overall": counts_pipe["overall"], "status": counts_pipe["status"],
            "cues": {k: v for k, v in report["cues"].items() if isinstance(v, dict)
                     and "precision_vs_reference" in v and True},
            "wrong_side_or_exercise": report["wrong_side_or_exercise"],
            "poor_tracking": report["poor_tracking"], "wall_s": time.time() - t0}


@app.function(image=export_image, volumes={MOUNT: volume}, cpu=2.0, memory=8192, timeout=3600)
def export_remote(variant: str, rec_run: str, ang_run: str, tag: str) -> dict[str, Any]:
    import hashlib
    import shutil
    import numpy as np
    from rehablens_ml.mvp import export_tflite as X
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.extract import LANDMARKER_OPTIONS

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    cfg = _cfg()
    cache = _cache(variant)
    models = json.loads((ROOT / "models" / "task_models.json").read_text())
    rec = R.load_head(cache / "runs" / rec_run / "weights.npz", cache / "runs" / rec_run / "arch.json")
    ang = R.load_head(cache / "runs" / ang_run / "weights.npz", cache / "runs" / ang_run / "arch.json")
    rec32 = ({k: v.astype(np.float32) for k, v in rec[0].items()}, rec[1])
    ang32 = ({k: v.astype(np.float32) for k, v in ang[0].items()}, ang[1])
    blob_rec, ops_rec = X.convert(*rec32, "rec")
    blob_ang, ops_ang = X.convert(*ang32, "ang")
    policy = json.loads((cache / "policy" / "policy_mvp_v1.json").read_text())
    golden = X.golden_vectors(rec32, ang32, policy, route_idx=0, exercise="01")
    parity = X.parity_report(blob_rec, blob_ang, golden, rec32, ang32)
    dev_report = json.loads((cache / "reports" / f"dev_report_{tag}.json").read_text())

    b = ROOT / "bundle" / "final_mp_v1"
    if b.exists():
        shutil.rmtree(b)
    (b / "golden").mkdir(parents=True)
    (b / "recognizer.tflite").write_bytes(blob_rec)
    (b / "angle.tflite").write_bytes(blob_ang)
    np.savez(b / "recognizer_weights.npz", **rec32[0])
    np.savez(b / "angle_weights.npz", **ang32[0])
    X.write_json(b / "recognizer_arch.json", rec[1])
    X.write_json(b / "angle_arch.json", ang[1])
    shutil.copy(cache / "runs" / rec_run / "weights.npz", b / "recognizer_checkpoint_weights.npz")
    shutil.copy(cache / "runs" / ang_run / "weights.npz", b / "angle_checkpoint_weights.npz")
    task_file = models[variant]["file"]
    shutil.copy(ROOT / "models" / task_file, b / task_file)
    shutil.copy(R.__file__, b / "reference_inference.py")
    np.savez(b / "golden" / "golden_v1.npz", **golden["arrays"])
    X.write_json(b / "golden" / "golden_v1.json", {**golden["meta"], **{k: v for k, v in golden["arrays"].items()}})
    X.write_json(b / "catalog_v1.json", pf["catalog"])
    X.write_json(b / "policy_mvp_v1.json", policy)
    X.write_json(b / "cue_text_v1.json", cfg["cue_text"])
    X.write_json(b / "feature_scaling.json", {
        "recognizer": {"mean": rec32[0]["norm.mean"], "std": rec32[0]["norm.std"],
                       "note": "Applied inside recognizer.tflite: z = (x - mean) / std * x[:, valid_col]"},
        "angle": {"mean": ang32[0]["norm.mean"], "std": ang32[0]["norm.std"],
                  "note": "Applied inside angle.tflite (same formula)"}})
    X.write_json(b / "feature_spec.json", {
        "contract": R.CONTRACT_VERSION, "time_base_hz": R.TIME_BASE_HZ, "up_vector_mediapipe_world": R.UP.tolist(),
        "exercises": list(R.EXERCISES), "sides": list(R.SIDES), "postures": list(R.POSTURES),
        "routes": [list(r) for r in R.ROUTES], "chain_indices": {f"{k[0]}_{k[1]}": v for k, v in R.CHAIN_IDX.items()},
        "recognizer": {"input": "features", "shape": [1, int(rec[1]["window"]), R.F_REC],
                       "landmarks": list(R.REC_LANDMARKS), "layout": "[world xyz minus hip-mid x19] [visibility x19] [detected]",
                       "valid_col": R.REC_VALID_COL, "outputs": ["class_probs[1,16]", "side_probs[1,2]", "posture_probs[1,3]"],
                       "tflite_ops": ops_rec},
        "angle": {"input": "features", "shape": [1, int(ang[1]["window"]), R.F_ANG],
                  "layout": "[(j0-j1)/L xyz] [(j2-j1)/L xyz] [vis j0 j1 j2] [geometry deg] [route one-hot x6] [valid]",
                  "geom_col": R.ANG_GEOM_COL, "route_cols": list(R.ANG_ROUTE_COLS), "valid_col": R.ANG_VALID_COL,
                  "outputs": ["quantiles[1,3] = q05, q50, q95 absolute degrees (package convention)"],
                  "tflite_ops": ops_ang},
        "missing_history_row": "features of a 'not detected' frame (zeros; angle rows keep the route one-hot)",
        "landmarker": {"variant": variant, **models[variant], "mediapipe_version": models["mediapipe_version"],
                       "options": LANDMARKER_OPTIONS}})
    config = {
        "id": "final_mp_v1", "status": "MVP development artifact (train subjects only; no calibration, no locked test)",
        "variant": variant, "fingerprint": _fingerprint(variant), "split_hash": pf["split_hash"],
        "catalog_hash": pf["catalog_hash"], "recognizer_run": rec_run, "angle_run": ang_run,
        "angle_path_recommended": dev_report["angle_selection"]["selected"],
        "angle_selection": dev_report["angle_selection"], "decision": cfg["decision"],
        "parity_tflite_vs_reference": parity, "train_config": cfg,
    }
    X.write_json(b / "final_mp_v1.json", config)
    sums = []
    for p in sorted(b.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS":
            sums.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(b)}")
    (b / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    volume.commit()
    return {"parity": parity, "ops_rec": ops_rec, "ops_ang": ops_ang, "bundle": str(b),
            "golden_counter_events": len(golden["meta"]["counter_events"]), "wall_s": time.time() - t0}


@app.function(image=export_image, cpu=2.0, memory=8192, timeout=1800)
def selftest_remote() -> dict[str, Any]:
    from rehablens_ml.mvp.selftest import run
    t0 = time.time()
    out = run(with_tflite=True)
    out["wall_s"] = time.time() - t0
    return out


# ======================================================================= local orchestration
@app.local_entrypoint()
def selftest() -> None:
    r = selftest_remote.remote()
    _ledger("selftest", "export", r)
    _print(r)


def _ledger(step: str, kind: str, results: list[dict[str, Any]] | dict[str, Any]) -> float:
    items = results if isinstance(results, list) else [results]
    wall = sum(float(r.get("wall_s", 0.0)) for r in items if isinstance(r, dict))
    cost = _cost(kind, wall)
    LEDGER_LOCAL.parent.mkdir(parents=True, exist_ok=True)
    led = json.loads(LEDGER_LOCAL.read_text()) if LEDGER_LOCAL.exists() else {"entries": [], "cap_usd": BUDGET_CAP_USD}
    led["entries"].append({"step": step, "kind": kind, "calls": len(items), "wall_s": round(wall, 1),
                           "est_usd": round(cost, 4), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    led["total_est_usd"] = round(sum(e["est_usd"] for e in led["entries"]), 4)
    LEDGER_LOCAL.write_text(json.dumps(led, indent=2))
    print(f"[cost] {step}: wall={wall:.0f}s est=${cost:.3f} total_est=${led['total_est_usd']:.2f} / cap ${BUDGET_CAP_USD}")
    return led["total_est_usd"]


def _spent() -> float:
    if not LEDGER_LOCAL.exists():
        return 0.0
    return float(json.loads(LEDGER_LOCAL.read_text()).get("total_est_usd", 0.0))


def _guard(projected: float, step: str) -> None:
    if _spent() + projected > BUDGET_CAP_USD:
        raise SystemExit(f"[budget] {step}: projected ${projected:.2f} + spent ${_spent():.2f} exceeds cap; stopping.")


def _print(obj: Any) -> None:
    print(json.dumps(obj, indent=2, default=str))


@app.local_entrypoint()
def fetch_models() -> None:
    r = fetch_models_remote.remote()
    _ledger("fetch_models", "fetch", r)
    _print(r)


@app.local_entrypoint()
def preflight() -> None:
    r = preflight_remote.remote()
    _ledger("preflight", "preflight", r)
    _print(r)


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=2048, timeout=300)
def preflight_jobs_remote() -> list[dict[str, Any]]:
    volume.reload()
    return _preflight_doc()["jobs"]


def _local_preflight_jobs() -> list[dict[str, Any]]:
    return preflight_jobs_remote.remote()


def _probe_jobs(jobs: list[dict[str, Any]], n_subjects: int) -> list[dict[str, Any]]:
    by_subj: dict[str, set[str]] = {}
    for j in jobs:
        if j["has_p3d"]:
            by_subj.setdefault(j["subject"], set()).add(j["exercise"])
    ranked = sorted(by_subj, key=lambda s: (-len(by_subj[s]), s))[:n_subjects]
    return [j for j in jobs if j["subject"] in ranked and j["has_video"]]


@app.local_entrypoint()
def probe(n_subjects: int = 2) -> None:
    jobs = _probe_jobs(_local_preflight_jobs(), n_subjects)
    print(f"[probe] {len(jobs)} clips x 2 variants from {n_subjects} train subjects")
    _guard(5.0, "probe")
    results = {}
    for variant in ("lite", "full"):
        cache = None
        res = list(extract_clip_remote.map(jobs, kwargs={"variant": variant,
                                                         "cache_dir": _remote_cache(variant)},
                                           return_exceptions=True))
        ok = [r for r in res if isinstance(r, dict)]
        _ledger(f"probe_extract_{variant}", "extract", ok)
        errs = [str(r)[:120] for r in res if not isinstance(r, dict)] + \
               [r["status"] for r in ok if not str(r["status"]).startswith(("ok", "cached"))]
        results[variant] = {"n": len(res), "errors": errs[:10], "n_errors": len(errs), "cache": cache}
    rep = probe_report_remote.remote(["lite", "full"], jobs)
    _ledger("probe_report", "probe", rep)
    rep["extract"] = results
    frames = sum(r.get("frames_total", 0) for k, r in rep.items() if k in ("lite", "full")) / 2
    rep["frames_per_clip"] = frames / max(len(jobs), 1)
    _print(rep)


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=1024, timeout=300)
def cache_dir_remote(variant: str) -> str:
    return str(_cache(variant))


def _remote_cache(variant: str) -> str:
    return cache_dir_remote.remote(variant)


@app.local_entrypoint()
def lag_test(variant: str = "full", n_subjects: int = 2) -> None:
    import statistics
    jobs = _probe_jobs(_local_preflight_jobs(), n_subjects)
    _guard(2.0, "lag_test")
    cache = _remote_cache(variant)
    print(f"[lag] {len(jobs)} clips, variant={variant}")
    res = list(lag_clip_remote.map(jobs, kwargs={"variant": variant, "cache_dir": cache}, return_exceptions=True))
    ok = [r for r in res if isinstance(r, dict) and r.get("status") == "ok"]
    _ledger(f"lag_test_{variant}", "extract", [r for r in res if isinstance(r, dict)])
    summary: dict[str, Any] = {"n": len(res), "n_ok": len(ok),
                               "errors": [str(r)[:160] for r in res if not isinstance(r, dict)][:5]}
    for mode in ("video", "image"):
        moving = [r[mode] for r in ok if r["target_std"] >= 5.0 and r[mode]["lag"] is not None]
        inner = [m for m in moving if not m["edge"]]
        lags = [m["lag"] for m in inner]
        summary[mode] = {
            "n_moving_clips": len(moving), "n_edge": len(moving) - len(inner),
            "median_lag": statistics.median(lags) if lags else None,
            "histogram": {str(k): lags.count(k) for k in sorted(set(lags))},
            "mean_mae_lag0": statistics.mean(m["mae_lag0"] for m in inner if m["mae_lag0"] is not None) if inner else None,
            "mean_mae_best": statistics.mean(m["mae_best"] for m in inner) if inner else None,
        }
    summary["by_camera_video_median_lag"] = {
        str(c): statistics.median([r["video"]["lag"] for r in ok if r["camera"] == c and r["target_std"] >= 5
                                   and r["video"]["lag"] is not None and not r["video"]["edge"]] or [0])
        for c in range(5)}
    summary["by_camera_image_median_lag"] = {
        str(c): statistics.median([r["image"]["lag"] for r in ok if r["camera"] == c and r["target_std"] >= 5
                                   and r["image"]["lag"] is not None and not r["image"]["edge"]] or [0])
        for c in range(5)}
    _print(summary)


@app.local_entrypoint()
def extract(variant: str, max_usd: float = 20.0) -> None:
    jobs = [j for j in _local_preflight_jobs() if j["has_video"]]
    _guard(max_usd, "extract")
    cache = _remote_cache(variant)
    print(f"[extract] {len(jobs)} train clips, variant={variant}, cache={cache}")
    res = list(extract_clip_remote.map(jobs, kwargs={"variant": variant, "cache_dir": cache},
                                       return_exceptions=True))
    ok = [r for r in res if isinstance(r, dict)]
    _ledger(f"extract_{variant}", "extract", ok)
    status: dict[str, int] = {}
    for r in ok:
        status[str(r["status"]).split(":")[0]] = status.get(str(r["status"]).split(":")[0], 0) + 1
    errs = [str(r)[:160] for r in res if not isinstance(r, dict)] + \
           [f"{r['subject']}_{r['exercise']}_cam{r['camera']}:{r['status']}" for r in ok
            if not str(r["status"]).startswith(("ok", "cached"))]
    _print({"n": len(res), "status": status, "errors": errs[:30], "n_errors": len(errs)})


@app.local_entrypoint()
def build(variant: str) -> None:
    r = build_dataset_remote.remote(variant)
    _ledger(f"build_{variant}", "build", r)
    _print(r)


def _specs(cache: str, round_: str) -> list[dict[str, Any]]:
    cfg = json.loads(CFG_LOCAL.read_text())
    specs = []
    if round_ == "1":
        for name, c in {**cfg["recognition"], **cfg["angle"]}.items():
            task = "rec" if name in cfg["recognition"] else "angle"
            for k in range(4):
                specs.append({"task": task, "cfg": c, "fold": k, "seed": 0, "run_id": f"{name}_f{k}_s0", "cache": cache})
        return specs
    sel = json.loads(Path(LEDGER_LOCAL.parent / "mvp_tasks_selection.json").read_text())
    pairs = [("rec", sel["recognition"], cfg["recognition"][sel["recognition"]]),
             ("angle", sel["angle_learned"], cfg["angle"][sel["angle_learned"]])]
    for task, name, c in pairs:
        if round_ == "2":
            for seed in (1, 2):
                for k in range(4):
                    specs.append({"task": task, "cfg": c, "fold": k, "seed": seed, "run_id": f"{name}_f{k}_s{seed}",
                                  "cache": cache})
        else:
            specs.append({"task": task, "cfg": c, "fold": "all", "seed": 0, "run_id": f"{name}_all_s0", "cache": cache})
    return specs


@app.local_entrypoint()
def train_round(variant: str, round: str = "1", max_usd: float = 10.0) -> None:  # noqa: A002
    _guard(max_usd, f"train_round_{round}")
    cache = _remote_cache(variant)
    specs = _specs(cache, round)
    print(f"[train] round={round} jobs={len(specs)}")
    res = list(train_run_remote.map(specs, return_exceptions=True))
    ok = [r for r in res if isinstance(r, dict)]
    _ledger(f"train_round_{round}", "train", ok)
    errs = [str(r)[:300] for r in res if not isinstance(r, dict)]
    _print({"ok": len(ok), "errors": errs,
            "runs": [{"run": r["spec"]["run_id"], "n_params": r["n_params"], "final_loss": r["train_loss"][-1],
                      "torch_numpy_max_abs": r["torch_numpy_max_abs"], "seconds": round(r["seconds"])} for r in ok]})


@app.local_entrypoint()
def evaluate(variant: str, round: str = "1") -> None:  # noqa: A002
    cfg = json.loads(CFG_LOCAL.read_text())
    if round == "1":
        rec_names, ang_names, seed = list(cfg["recognition"]), list(cfg["angle"]), 0
        r = evaluate_remote.remote(variant, rec_names, ang_names, seed, "round1")
        sel = {"recognition": r["recognition_selected"], "angle_learned": r["angle_selection"]["best_learned"],
               "angle_selected": r["angle_selection"]["selected"]}
        (LEDGER_LOCAL.parent / "mvp_tasks_selection.json").write_text(json.dumps(sel, indent=2))
    else:
        sel = json.loads((LEDGER_LOCAL.parent / "mvp_tasks_selection.json").read_text())
        r = {}
        for seed in (1, 2):
            r[f"seed{seed}"] = evaluate_remote.remote(variant, [sel["recognition"]], [sel["angle_learned"]], seed,
                                                      f"round2_s{seed}")
    _ledger(f"evaluate_{round}", "analysis", r if round == "1" else list(r.values()))
    _print(r)


@app.local_entrypoint()
def policy(variant: str) -> None:
    r = policy_remote.remote(variant, "round1")
    _ledger("policy", "analysis", r)
    _print(r)


@app.local_entrypoint()
def export(variant: str) -> None:
    sel = json.loads((LEDGER_LOCAL.parent / "mvp_tasks_selection.json").read_text())
    r = export_remote.remote(variant, f"{sel['recognition']}_all_s0", f"{sel['angle_learned']}_all_s0", "round1")
    _ledger("export", "export", r)
    _print(r)


# ======================================================================= on-Modal orchestration
# The whole remaining pipeline runs inside one Modal function, so a laptop disconnect cannot break the
# chain. Start it with `modal run --detach modal/mvp_tasks.py::run_all`, check it with `::status`.
STATUS_FILE = "pipeline_status.json"
LEDGER_FILE = "cost_ledger_remote.json"
SELECTION_FILE = "selection.json"


def _rstatus(doc: dict[str, Any]) -> None:
    doc["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (ROOT / STATUS_FILE).write_text(json.dumps(doc, indent=2, default=str))
    volume.commit()


def _remote_specs(cache: str, round_: str, sel: dict[str, Any] | None) -> list[dict[str, Any]]:
    cfg = _cfg()
    specs: list[dict[str, Any]] = []
    if round_ == "1":
        for name, c in {**cfg["recognition"], **cfg["angle"]}.items():
            task = "rec" if name in cfg["recognition"] else "angle"
            for k in range(4):
                specs.append({"task": task, "cfg": c, "fold": k, "seed": 0, "run_id": f"{name}_f{k}_s0", "cache": cache})
        return specs
    assert sel is not None
    pairs = [("rec", sel["recognition"], cfg["recognition"][sel["recognition"]]),
             ("angle", sel["angle_learned"], cfg["angle"][sel["angle_learned"]])]
    for task, name, c in pairs:
        if round_ == "2":
            for seed in (1, 2):
                for k in range(4):
                    specs.append({"task": task, "cfg": c, "fold": k, "seed": seed, "run_id": f"{name}_f{k}_s{seed}",
                                  "cache": cache})
        else:
            specs.append({"task": task, "cfg": c, "fold": "all", "seed": 0, "run_id": f"{name}_all_s0", "cache": cache})
    return specs


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=2048, timeout=86400)
def pipeline_remote(variant: str, prior_spent_usd: float, cap_usd: float = BUDGET_CAP_USD) -> dict[str, Any]:
    """extract (remaining) -> build -> train r1 -> eval r1 -> train r2 -> eval r2 -> refit -> policy -> export."""
    volume.reload()
    ledger = {"prior_spent_usd": prior_spent_usd, "cap_usd": cap_usd, "entries": []}
    st: dict[str, Any] = {"variant": variant, "state": "running", "steps": {}, "current": None}

    def spent() -> float:
        return prior_spent_usd + sum(e["est_usd"] for e in ledger["entries"])

    def log(step: str, kind: str, results: Any) -> None:
        items = results if isinstance(results, list) else [results]
        wall = sum(float(r.get("wall_s", r.get("seconds", 0.0))) for r in items if isinstance(r, dict))
        ledger["entries"].append({"step": step, "kind": kind, "calls": len(items), "wall_s": round(wall, 1),
                                  "est_usd": round(_cost(kind, wall), 4)})
        ledger["total_est_usd"] = round(spent(), 4)
        (ROOT / LEDGER_FILE).write_text(json.dumps(ledger, indent=2))

    def begin(step: str, projected: float) -> None:
        if spent() + projected > cap_usd:
            raise RuntimeError(f"budget: {step} projected ${projected:.2f} + spent ${spent():.2f} > cap ${cap_usd}")
        st["current"] = step
        st["spent_est_usd"] = round(spent(), 3)
        _rstatus(st)

    def done(step: str, summary: Any) -> None:
        st["steps"][step] = summary
        st["spent_est_usd"] = round(spent(), 3)
        _rstatus(st)

    def stop(reason: str, detail: Any = None) -> dict[str, Any]:
        st.update({"state": "stopped", "reason": reason, "detail": detail, "current": None})
        _rstatus(st)
        return st

    try:
        cache = str(_cache(variant))
        # 1. extraction (cached clips are skipped)
        begin("extract", 5.0)
        jobs = [j for j in _preflight_doc()["jobs"] if j["has_video"]]
        res = list(extract_clip_remote.map(jobs, kwargs={"variant": variant, "cache_dir": cache},
                                           return_exceptions=True))
        ok = [r for r in res if isinstance(r, dict)]
        log("extract", "extract", [r for r in ok if r.get("status") != "cached"])
        bad = [str(r)[:160] for r in res if not isinstance(r, dict)] + \
              [f"{r['subject']}_{r['exercise']}_cam{r['camera']}:{r['status']}" for r in ok
               if not str(r["status"]).startswith(("ok", "cached"))]
        done("extract", {"n": len(res), "n_errors": len(bad), "errors": bad[:20]})
        if bad:
            return stop("extraction errors", bad[:20])

        # 2. dataset
        begin("build", 1.0)
        b = build_dataset_remote.remote(variant)
        log("build", "build", b)
        done("build", {k: v for k, v in b.items() if k != "angle_subjects_per_cell"})
        if b.get("status") != "ok":
            return stop(f"build: {b.get('status')}", b.get("insufficient_cells") or b.get("missing"))

        # 3. round 1 training (all candidates, 4 folds)
        specs = _remote_specs(cache, "1", None)
        begin("train_round_1", 15.0)
        res = list(train_run_remote.map(specs, return_exceptions=True))
        ok = [r for r in res if isinstance(r, dict)]
        log("train_round_1", "train", ok)
        errs = [str(r)[:300] for r in res if not isinstance(r, dict)]
        done("train_round_1", {"ok": len(ok), "errors": errs,
                               "runs": [{"run": r["spec"]["run_id"], "n_params": r["n_params"],
                                         "final_loss": r["train_loss"][-1],
                                         "torch_numpy_max_abs": r["torch_numpy_max_abs"]} for r in ok]})
        if errs:
            return stop("train round 1 errors", errs)

        cfg = _cfg()
        begin("evaluate_1", 1.0)
        e1 = evaluate_remote.remote(variant, list(cfg["recognition"]), list(cfg["angle"]), 0, "round1")
        log("evaluate_1", "analysis", e1)
        sel = {"recognition": e1["recognition_selected"], "angle_learned": e1["angle_selection"]["best_learned"],
               "angle_selected": e1["angle_selection"]["selected"]}
        (ROOT / SELECTION_FILE).write_text(json.dumps(sel, indent=2))
        done("evaluate_1", e1)

        # 4. round 2: two more seeds of the selected recipes
        specs = _remote_specs(cache, "2", sel)
        begin("train_round_2", 10.0)
        res = list(train_run_remote.map(specs, return_exceptions=True))
        ok = [r for r in res if isinstance(r, dict)]
        log("train_round_2", "train", ok)
        errs = [str(r)[:300] for r in res if not isinstance(r, dict)]
        done("train_round_2", {"ok": len(ok), "errors": errs})
        if errs:
            return stop("train round 2 errors", errs)
        begin("evaluate_2", 1.0)
        e2 = {f"seed{s}": evaluate_remote.remote(variant, [sel["recognition"]], [sel["angle_learned"]], s,
                                                 f"round2_s{s}") for s in (1, 2)}
        log("evaluate_2", "analysis", list(e2.values()))
        done("evaluate_2", e2)

        # 5. refit on all 16 train subjects
        specs = _remote_specs(cache, "refit", sel)
        begin("refit", 5.0)
        res = list(train_run_remote.map(specs, return_exceptions=True))
        ok = [r for r in res if isinstance(r, dict)]
        log("refit", "train", ok)
        errs = [str(r)[:300] for r in res if not isinstance(r, dict)]
        done("refit", {"ok": len(ok), "errors": errs,
                       "runs": [{"run": r["spec"]["run_id"], "n_params": r["n_params"],
                                 "torch_numpy_max_abs": r["torch_numpy_max_abs"]} for r in ok]})
        if errs:
            return stop("refit errors", errs)

        # 6. rule-based counter + cues (not trained)
        begin("policy", 2.0)
        p = policy_remote.remote(variant, "round1")
        log("policy", "analysis", p)
        done("policy", p)

        # 7. TFLite export + golden vectors + bundle
        begin("export", 1.0)
        x = export_remote.remote(variant, f"{sel['recognition']}_all_s0", f"{sel['angle_learned']}_all_s0", "round1")
        log("export", "export", x)
        done("export", x)

        st.update({"state": "finished", "current": None, "selection": sel})
        _rstatus(st)
        return st
    except Exception as exc:  # noqa: BLE001 - record and stop, never silently continue
        import traceback
        return stop(f"error: {type(exc).__name__}: {str(exc)[:300]}", traceback.format_exc()[-3000:])


@app.local_entrypoint()
def run_all(variant: str = "full", unlogged_usd: float = 2.5) -> None:
    """Run the whole remaining pipeline on Modal. Use with --detach."""
    prior = _spent() + unlogged_usd
    print(f"[run_all] variant={variant} prior_spent_est=${prior:.2f} cap=${BUDGET_CAP_USD}")
    r = pipeline_remote.remote(variant, prior)
    print(f"[run_all] state={r.get('state')} reason={r.get('reason')}")


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=1024, timeout=300)
def status_remote() -> dict[str, Any]:
    volume.reload()
    out: dict[str, Any] = {}
    for name in (STATUS_FILE, LEDGER_FILE, SELECTION_FILE):
        p = ROOT / name
        out[name] = json.loads(p.read_text()) if p.exists() else None
    return out


@app.local_entrypoint()
def status(full: bool = False) -> None:
    r = status_remote.remote()
    s = r.get(STATUS_FILE) or {}
    if full:
        _print(r)
        return
    _print({"state": s.get("state"), "current": s.get("current"), "updated": s.get("updated"),
            "steps_done": list((s.get("steps") or {}).keys()), "spent_est_usd": s.get("spent_est_usd"),
            "reason": s.get("reason"), "selection": r.get(SELECTION_FILE)})


@app.function(image=train_image, volumes={MOUNT: volume}, cpu=4.0, memory=16384, timeout=1800)
def counter_diag_remote(variant: str, n_traces: int = 6) -> dict[str, Any]:
    """Diagnostic: counter on OptiTrack traces vs a simple mid-line crossing count (train only)."""
    import numpy as np
    from rehablens_ml.mvp import policy as P
    from rehablens_ml.mvp import reference as R
    from rehablens_ml.mvp.dataset import load_dataset

    t0 = time.time()
    volume.reload()
    pf = _preflight_doc()
    ds = load_dataset(_cache(variant) / "dataset_train.npz")
    params = P.counter_params(ds, pf["catalog"], pf["train_subjects"])
    seen, per_ex, traces = set(), {}, []
    for c in range(len(ds["clip_subject"])):
        s, e = str(ds["clip_subject"][c]), str(ds["clip_exercise"][c])
        if (s, e) in seen or P.method_for(e) != "angle":
            continue
        vals, rad = P.reference_signal(ds, c, e)
        v = vals[np.isfinite(vals)]
        if v.size < 30:
            continue
        seen.add((s, e))
        lo, hi = np.quantile(v, 0.05), np.quantile(v, 0.95)
        mid, hys = (lo + hi) / 2, 0.15 * (hi - lo)
        above, cross = None, 0
        for x in v:
            if above is None:
                above = x > mid
            elif not above and x > mid + hys:
                above, cross = True, cross + 1
            elif above and x < mid - hys:
                above = False
        ev = P.run_counter("angle", params[e]["params"], vals, rad)
        d = per_ex.setdefault(e, {"counter": [], "crossings": [], "finite_frac": [], "range": []})
        d["counter"].append(len(ev)); d["crossings"].append(cross)
        d["finite_frac"].append(round(float(np.isfinite(vals).mean()), 3)); d["range"].append(round(float(hi - lo), 1))
        if len(traces) < n_traces and e in ("01", "03", "05", "07", "09", "13"):
            traces.append({"exercise": e, "counter": len(ev), "crossings": cross, "a_min": params[e]["params"]["a_min"],
                           "trace_1hz": [None if not np.isfinite(x) else round(float(x), 1) for x in vals[::15]],
                           "events": [(round(x.t_start, 1), round(x.t_end, 1), round(x.excursion, 1)) for x in ev]})
    summ = {e: {"mean_counter": float(np.mean(d["counter"])), "mean_crossings": float(np.mean(d["crossings"])),
                "median_range": float(np.median(d["range"])), "min_finite_frac": min(d["finite_frac"]),
                "a_min": params[e]["params"]["a_min"]} for e, d in sorted(per_ex.items())}
    return {"per_exercise": summ, "traces": traces, "wall_s": time.time() - t0}


@app.local_entrypoint()
def counter_diag(variant: str = "full") -> None:
    _print(counter_diag_remote.remote(variant))


@app.function(image=mp_image, volumes={MOUNT: volume}, cpu=1.0, memory=2048, timeout=7200)
def finish_remote(variant: str) -> dict[str, Any]:
    """Re-run policy (counter + cues) and export after a policy fix; models are not retrained."""
    volume.reload()
    st = json.loads((ROOT / STATUS_FILE).read_text())
    sel = json.loads((ROOT / SELECTION_FILE).read_text())
    led = json.loads((ROOT / LEDGER_FILE).read_text())
    try:
        st.update({"state": "running", "current": "policy"})
        _rstatus(st)
        p = policy_remote.remote(variant, "round1")
        st["steps"]["policy"] = p
        st["current"] = "export"
        _rstatus(st)
        x = export_remote.remote(variant, f"{sel['recognition']}_all_s0", f"{sel['angle_learned']}_all_s0", "round1")
        st["steps"]["export"] = x
        for step, kind, r in (("policy_rerun", "analysis", p), ("export_rerun", "export", x)):
            led["entries"].append({"step": step, "kind": kind, "calls": 1, "wall_s": round(r.get("wall_s", 0.0), 1),
                                   "est_usd": round(_cost(kind, r.get("wall_s", 0.0)), 4)})
        led["total_est_usd"] = round(led["prior_spent_usd"] + sum(e["est_usd"] for e in led["entries"]) + 0.05, 4)
        (ROOT / LEDGER_FILE).write_text(json.dumps(led, indent=2))
        st.update({"state": "finished", "current": None, "spent_est_usd": led["total_est_usd"]})
    except Exception as exc:  # noqa: BLE001
        st.update({"state": "stopped", "current": None, "reason": f"error: {type(exc).__name__}: {str(exc)[:300]}"})
    _rstatus(st)
    return st


@app.local_entrypoint()
def finish(variant: str = "full") -> None:
    r = finish_remote.remote(variant)
    print(f"[finish] state={r.get('state')} reason={r.get('reason')}")
