"""Out-of-fold development metrics and model selection (train subjects only)."""

from __future__ import annotations

from typing import Any

import numpy as np

from rehablens_ml.mvp import reference as R
from rehablens_ml.mvp.catalog import MIN_SUBJECTS_PER_CELL
from rehablens_ml.mvp.train import clip_labels

N_CLS = len(R.EXERCISES)


def _f(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if not np.isfinite(v) else round(v, 4)


def assemble_oof(S: int, parts: list[dict[str, np.ndarray]], key: str, shape: tuple[int, ...]) -> np.ndarray:
    out = np.full((S, *shape), np.nan, dtype=np.float32)
    for p in parts:
        out[p["steps"]] = p[key]
    return out


# ---------------------------------------------------------------- recognition
def _prf(conf: np.ndarray) -> dict[str, Any]:
    tp = np.diag(conf).astype(np.float64)
    support = conf.sum(1).astype(np.float64)
    predicted = conf.sum(0).astype(np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        recall = tp / support
        precision = tp / predicted
        f1 = 2 * precision * recall / (precision + recall)
    f1 = np.nan_to_num(f1)
    return {
        "per_class": {ex: {"recall": _f(recall[i]), "precision": _f(precision[i]), "f1": _f(f1[i]),
                           "support": int(support[i])} for i, ex in enumerate(R.EXERCISES)},
        "accuracy": _f(tp.sum() / max(support.sum(), 1)),
        "balanced_accuracy": _f(np.nanmean(recall)),
        "macro_f1": _f(f1.mean()),
    }


def clip_decisions(ds: dict[str, np.ndarray], probs: np.ndarray, catalog: dict[str, Any],
                   p_min: float, dwell: int) -> dict[str, np.ndarray]:
    """Run the causal stable-decision rule over every clip (class and route level)."""
    lab = clip_labels(ds, catalog)
    ex_route = [catalog[e]["route"] for e in R.EXERCISES]
    n_clips = len(ds["clip_subject"])
    last_cls = np.full(n_clips, -1)
    last_route = np.full(n_clips, -1)
    first_t = np.full(n_clips, np.nan)
    step_route = np.full(probs.shape[0], -1, dtype=np.int16)
    step_cls = np.full(probs.shape[0], -1, dtype=np.int16)
    for c in range(n_clips):
        s0, n = int(ds["clip_start"][c]), int(ds["clip_n_steps"][c])
        dc, dr = R.StableDecider(p_min, dwell), R.StableDecider(p_min, dwell)
        for k in range(n):
            p = probs[s0 + k, :N_CLS]
            if not np.isfinite(p).all():
                sc, sr = dc.update(None), dr.update(None)
            else:
                sc = dc.update(p)
                sr = dr.update(R.route_probs_from_class(p, ex_route))
            if sc is not None and not np.isfinite(first_t[c]):
                first_t[c] = k * R.STEP_S
            step_cls[s0 + k] = -1 if sc is None else sc
            step_route[s0 + k] = -1 if sr is None else sr
        last_cls[c] = step_cls[s0 + n - 1]
        last_route[c] = step_route[s0 + n - 1]
    return {"clip_cls": last_cls, "clip_route": last_route, "first_stable_s": first_t,
            "step_cls": step_cls, "step_route": step_route, "true_cls": lab["cls"],
            "true_route": lab["route"]}


def recognition_metrics(ds: dict[str, np.ndarray], catalog: dict[str, Any], probs: np.ndarray,
                        p_min: float, dwell: int) -> dict[str, Any]:
    lab = clip_labels(ds, catalog)
    have = np.isfinite(probs[:, 0])
    sc = ds["step_clip"][have]
    y = lab["cls"][sc]
    yhat = probs[have, :N_CLS].argmax(1)
    conf = np.zeros((N_CLS, N_CLS), dtype=np.int64)
    np.add.at(conf, (y, yhat), 1)
    win = _prf(conf)
    side_head = probs[have, N_CLS : N_CLS + 2].argmax(1)
    post_head = probs[have, N_CLS + 2 :].argmax(1)
    side_from_cls = np.asarray([R.SIDES.index(catalog[R.EXERCISES[i]]["side"]) for i in range(N_CLS)])
    post_from_cls = np.asarray([R.POSTURES.index(catalog[R.EXERCISES[i]]["posture"]) for i in range(N_CLS)])
    win.update({
        "n_windows": int(have.sum()),
        "side_accuracy_head": _f((side_head == lab["side"][sc]).mean()),
        "side_accuracy_from_class": _f((side_from_cls[yhat] == lab["side"][sc]).mean()),
        "posture_accuracy_head": _f((post_head == lab["post"][sc]).mean()),
        "posture_accuracy_from_class": _f((post_from_cls[yhat] == lab["post"][sc]).mean()),
        "confusion": conf.tolist(),
    })
    cams = ds["clip_camera"][sc]
    win["per_camera"] = {}
    for cam in sorted(set(cams.tolist())):
        m = cams == cam
        cc = np.zeros((N_CLS, N_CLS), dtype=np.int64)
        np.add.at(cc, (y[m], yhat[m]), 1)
        pr = _prf(cc)
        win["per_camera"][str(cam)] = {"accuracy": pr["accuracy"], "macro_f1": pr["macro_f1"]}

    dec = clip_decisions(ds, probs, catalog, p_min, dwell)
    yc, pc = dec["true_cls"], dec["clip_cls"]
    decided = pc >= 0
    conf_c = np.zeros((N_CLS, N_CLS + 1), dtype=np.int64)
    np.add.at(conf_c, (yc, np.where(decided, pc, N_CLS)), 1)
    per_class = {}
    for i, ex in enumerate(R.EXERCISES):
        m = yc == i
        per_class[ex] = {"recall_abstain_is_miss": _f((pc[m] == i).mean()),
                         "coverage": _f(decided[m].mean()), "n_clips": int(m.sum()),
                         "n_subjects": int(len(set(ds["clip_subject"][m].tolist())))}
    per_cam = {}
    for cam in sorted(set(ds["clip_camera"].tolist())):
        m = ds["clip_camera"] == cam
        per_cam[str(cam)] = {
            "accuracy_abstain_is_miss": _f((pc[m] == yc[m]).mean()),
            "coverage": _f(decided[m].mean()),
            "route_accuracy_on_decided": _f((dec["clip_route"][m & (dec["clip_route"] >= 0)]
                                             == dec["true_route"][m & (dec["clip_route"] >= 0)]).mean()),
        }
    rd = dec["clip_route"] >= 0
    side_c = np.asarray([R.SIDES.index(catalog[R.EXERCISES[i]]["side"]) for i in range(N_CLS)])
    clip = {
        "rule": {"p_min": p_min, "dwell_steps": dwell, "outcome": "last stable decision at clip end"},
        "n_clips": int(len(yc)),
        "accuracy_abstain_is_miss": _f((pc == yc).mean()),
        "balanced_accuracy_abstain_is_miss": _f(np.mean([(pc[yc == i] == i).mean() for i in range(N_CLS)])),
        "coverage": _f(decided.mean()),
        "accuracy_on_decided": _f((pc[decided] == yc[decided]).mean()),
        "side_accuracy_on_decided": _f((side_c[pc[decided]] == side_c[yc[decided]]).mean()),
        "route_coverage": _f(rd.mean()),
        "route_accuracy_on_decided": _f((dec["clip_route"][rd] == dec["true_route"][rd]).mean()),
        "median_time_to_first_stable_s": _f(np.nanmedian(dec["first_stable_s"])),
        "per_class": per_class,
        "per_camera": per_cam,
        "confusion_with_abstain": conf_c.tolist(),
    }
    return {"window_level": win, "clip_level": clip}, dec


# ---------------------------------------------------------------- angle
def geometry_quantiles(ds: dict[str, np.ndarray], catalog: dict[str, Any],
                       folds: list[list[str]] | None) -> np.ndarray:
    """Geometry q50 = world geometry; interval from train-fold residual quantiles per kind."""
    S, nr = ds["ang"].shape[0], len(R.ROUTES)
    geom = ds["ang"][:, :, R.ANG_GEOM_COL].astype(np.float64)
    valid = ds["ang"][:, :, R.ANG_VALID_COL] > 0.5
    lab = clip_labels(ds, catalog)
    route = lab["route"][ds["step_clip"]]
    g_true = geom[np.arange(S), route]
    v_true = valid[np.arange(S), route] & np.isfinite(ds["target"])
    resid = ds["target"] - g_true
    subj = ds["clip_subject"][ds["step_clip"]]
    out = np.full((S, nr, 3), np.nan, dtype=np.float32)
    groups = folds if folds else [[]]
    for held in groups:
        tr = v_true & ~np.isin(subj, held)
        target_rows = np.isin(subj, held) if held else np.ones(S, bool)
        for r, (kind, _side) in enumerate(R.ROUTES):
            kind_rows = tr & np.isin(route, [i for i, (k, _) in enumerate(R.ROUTES) if k == kind])
            lo, hi = np.quantile(resid[kind_rows], [0.05, 0.95])
            m = target_rows & valid[:, r]
            out[m, r, 0] = geom[m, r] + lo
            out[m, r, 1] = geom[m, r]
            out[m, r, 2] = geom[m, r] + hi
    return out


def _err_stats(err: np.ndarray, covered: np.ndarray, width: np.ndarray) -> dict[str, Any]:
    if err.size == 0:
        return {"n": 0}
    a = np.abs(err)
    return {"n": int(err.size), "mae": _f(a.mean()), "rmse": _f(np.sqrt((err ** 2).mean())),
            "bias": _f(err.mean()), "p95_abs": _f(np.quantile(a, 0.95)),
            "interval_coverage_90": _f(covered.mean()), "interval_width": _f(width.mean())}


def angle_metrics(ds: dict[str, np.ndarray], catalog: dict[str, Any], q: np.ndarray,
                  route_by_step: np.ndarray | None = None) -> dict[str, Any]:
    """Metrics on all aligned labeled steps. route_by_step=None means true-route routing."""
    S = q.shape[0]
    lab = clip_labels(ds, catalog)
    true_route = lab["route"][ds["step_clip"]]
    labeled = np.isfinite(ds["target"])
    use_route = true_route if route_by_step is None else route_by_step.astype(np.int64)
    correct = use_route == true_route
    r_safe = np.where(use_route >= 0, use_route, 0)
    qs = q[np.arange(S), r_safe]
    pred = labeled & correct & np.isfinite(qs[:, 1])
    y = ds["target"].astype(np.float64)
    err = qs[:, 1].astype(np.float64) - y
    covered = (y >= qs[:, 0]) & (y <= qs[:, 2])
    width = (qs[:, 2] - qs[:, 0]).astype(np.float64)
    subj = ds["clip_subject"][ds["step_clip"]]
    ex = ds["clip_exercise"][ds["step_clip"]]
    cam = ds["clip_camera"][ds["step_clip"]]

    def block(mask_lab: np.ndarray) -> dict[str, Any]:
        m = mask_lab & pred
        st = _err_stats(err[m], covered[m], width[m])
        st["yield"] = _f(m.sum() / max(mask_lab.sum(), 1))
        st["n_labeled"] = int(mask_lab.sum())
        subs = sorted(set(subj[m].tolist()))
        st["n_subjects"] = len(subs)
        st["subject_macro_mae"] = _f(np.mean([np.abs(err[m & (subj == s)]).mean() for s in subs])) if subs else None
        st["supported"] = len(subs) >= MIN_SUBJECTS_PER_CELL
        return st

    out: dict[str, Any] = {"overall": block(labeled)}
    if route_by_step is not None:
        out["routing"] = {
            "correctly_routed": _f((labeled & correct & (use_route >= 0)).sum() / max(labeled.sum(), 1)),
            "misrouted": _f((labeled & (use_route >= 0) & ~correct).sum() / max(labeled.sum(), 1)),
            "abstained": _f((labeled & (use_route < 0)).sum() / max(labeled.sum(), 1)),
            "within_10deg_of_all_labeled": _f((pred & (np.abs(err) <= 10)).sum() / max(labeled.sum(), 1)),
        }
    out["per_exercise"] = {e: block(labeled & (ex == e)) for e in R.EXERCISES}
    out["per_camera"] = {str(c): block(labeled & (cam == c)) for c in sorted(set(cam.tolist()))}
    out["per_kind"] = {k: block(labeled & np.isin(true_route, [i for i, (kk, _) in enumerate(R.ROUTES) if kk == k]))
                       for k in R.KINDS}
    cells = []
    for e in R.EXERCISES:
        for c in sorted(set(cam.tolist())):
            b = block(labeled & (ex == e) & (cam == c))
            cells.append({"exercise": e, "camera": int(c), **{k: b.get(k) for k in
                          ("mae", "n_subjects", "supported", "yield", "n_labeled")}})
    out["cells"] = cells
    sup = [c for c in cells if c["supported"] and c["mae"] is not None]
    out["worst_cells"] = sorted(sup, key=lambda c: -c["mae"])[:10]
    out["unsupported_cells"] = [c for c in cells if not c["supported"]]
    shown = [out["per_exercise"][e]["subject_macro_mae"] for e in R.ANGLE_SHOWN]
    diag = [out["per_exercise"][e]["subject_macro_mae"] for e in R.EXERCISES if e not in R.ANGLE_SHOWN]
    out["macro_mae_shown"] = _f(np.mean([v for v in shown if v is not None])) if any(v is not None for v in shown) else None
    out["macro_mae_diagnostic"] = _f(np.mean([v for v in diag if v is not None])) if any(v is not None for v in diag) else None
    out["macro_mae_all"] = _f(np.mean([out["per_exercise"][e]["subject_macro_mae"] for e in R.EXERCISES
                                       if out["per_exercise"][e]["subject_macro_mae"] is not None]))
    return out


def select_angle(results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Stage 10 §6.2 rule: learned replaces geometry only with a clear, non-regressing gain."""
    geo = results["geometry"]
    learned = {k: v for k, v in results.items() if k != "geometry"}
    best = min(learned, key=lambda k: learned[k]["macro_mae_all"])
    b = learned[best]
    gain = geo["macro_mae_all"] - b["macro_mae_all"]
    worst_ex = max((b["per_exercise"][e]["subject_macro_mae"] or 0) - (geo["per_exercise"][e]["subject_macro_mae"] or 0)
                   for e in R.EXERCISES if b["per_exercise"][e]["supported"])
    worst_cam = max((b["per_camera"][c]["mae"] or 0) - (geo["per_camera"][c]["mae"] or 0) for c in b["per_camera"])
    yield_loss = (geo["overall"]["yield"] or 0) - (b["overall"]["yield"] or 0)
    passes = gain >= 0.5 and worst_ex <= 1.0 and worst_cam <= 1.0 and yield_loss <= 0.02
    return {
        "best_learned": best,
        "macro_mae_gain_vs_geometry": _f(gain),
        "worst_exercise_regression": _f(worst_ex),
        "worst_camera_regression": _f(worst_cam),
        "yield_loss": _f(yield_loss),
        "learned_beats_geometry": bool(passes),
        "selected": best if passes else "geometry",
        "rule": "learned if macro MAE gain >= 0.5 deg, no exercise or camera > 1 deg worse, yield loss <= 2 pts",
    }
