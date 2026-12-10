"""Rule-based rep counter and measurement-cue policy, reference-checked on train subjects.

Reference check: the identical counter / cue rule is run on the OptiTrack trace
of the same session (reference instrument, never model predictions) and compared
with the same rule run on the pipeline (MediaPipe-derived) trace. This checks
measurement fidelity only; it is not human verification of counts or cues.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from rehablens_ml.mvp import reference as R
from rehablens_ml.mvp.catalog import MIN_SUBJECTS_PER_CELL
from rehablens_ml.mvp.evaluate import _f

MATCH_TOL_S = 0.5
A_MIN_FRACTION = 0.4
SENSITIVITY_FRACTIONS = (0.3, 0.5)
CHECK_MIN_EXACT = 0.70   # provisional dev check (Stage 11 proposed defaults)
CHECK_MIN_F1 = 0.80
POLICY_DEFAULTS = {
    "incomplete_return_frac": 0.3,
    "poor_tracking_window_steps": 15,
    "min_chain_visibility": 0.5,
    "cue_cooldown_s": 10.0,
    "experimental": {"torso_lean_deg": 15.0, "shrug_drop": 0.15, "sustain_steps": 15,
                     "baseline_steps": 30},
}
LM_POS = {lm: i for i, lm in enumerate(R.REC_LANDMARKS)}


def world_from_rec(rec_row: np.ndarray) -> np.ndarray | None:
    if rec_row[R.REC_VALID_COL] < 0.5:
        return None
    w = np.full((33, 3), np.nan)
    pts = rec_row[: R.N_REC_LM * 3].reshape(R.N_REC_LM, 3)
    for lm, i in LM_POS.items():
        w[lm] = pts[i]
    return w


def _arm_joints_mp(rec_row: np.ndarray, side: str) -> tuple[np.ndarray, ...] | None:
    w = world_from_rec(rec_row)
    if w is None:
        return None
    s, e, wr = R.CHAIN_IDX[("upper", side)]
    return w[s], w[e], w[wr]


def method_for(ex: str) -> str:
    return R.SECONDARY_COUNTER.get(ex, "angle")


# ---------------------------------------------------------------- signals
def reference_signal(ds: dict[str, np.ndarray], c: int, ex: str) -> tuple[np.ndarray, np.ndarray]:
    """(value, radius) per step from OptiTrack; NaN when unavailable."""
    s0, n = int(ds["clip_start"][c]), int(ds["clip_n_steps"][c])
    method = method_for(ex)
    if method == "angle":
        return ds["target"][s0 : s0 + n].astype(np.float64), np.ones(n)
    vals, rad = np.full(n, np.nan), np.zeros(n)
    for k in range(n):
        j = ds["joints"][s0 + k].astype(np.float64)
        if np.isfinite(j).all():
            vals[k], rad[k] = R.secondary_signal(method, j[0], j[1], j[2])
    return vals, rad


def pipeline_signal(ds: dict[str, np.ndarray], c: int, ex: str, q: np.ndarray, catalog: dict[str, Any],
                    route: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(value, radius, band_lo, band_hi) from the pipeline for a given exercise and route."""
    s0, n = int(ds["clip_start"][c]), int(ds["clip_n_steps"][c])
    method = method_for(ex)
    if method == "angle":
        qq = q[s0 : s0 + n, route].astype(np.float64)
        return qq[:, 1], np.ones(n), qq[:, 0], qq[:, 2]
    side = catalog[ex]["side"]
    vals, rad = np.full(n, np.nan), np.zeros(n)
    for k in range(n):
        jj = _arm_joints_mp(ds["rec"][s0 + k], side)
        if jj is not None and all(np.isfinite(x).all() for x in jj):
            vals[k], rad[k] = R.secondary_signal(method, *jj)
    return vals, rad, vals.copy(), vals.copy()


def run_counter(method: str, params: dict[str, Any] | None, vals: np.ndarray, rad: np.ndarray,
                lo: np.ndarray | None = None, hi: np.ndarray | None = None,
                gate: np.ndarray | None = None) -> list[R.RepEvent]:
    events: list[R.RepEvent] = []
    if method == "wrist_circle":
        cc = R.CircleCounter()
        for k, v in enumerate(vals):
            ok = gate is None or bool(gate[k])
            ev = cc.update(k * R.STEP_S, float(v), float(rad[k]), ok)
            if ev:
                events.append(ev)
        return events
    sig = vals if method == "angle" else R.unwrap_deg(vals)
    if method != "angle":
        sig = np.where(rad >= 0.25, sig, np.nan)
    rc = R.RepCounter(R.CounterParams(**params))
    for k, v in enumerate(sig):
        ok = (gate is None or bool(gate[k])) and np.isfinite(v)
        band = None
        if lo is not None and hi is not None and np.isfinite(lo[k]) and np.isfinite(hi[k]):
            band = (float(lo[k]), float(hi[k]))
        ev = rc.update(k * R.STEP_S, float(v), ok, band)
        if ev:
            events.append(ev)
    return events


def match_events(ref: list[R.RepEvent], pipe: list[R.RepEvent], tol: float = MATCH_TOL_S):
    pairs, used = [], set()
    for i, a in enumerate(ref):
        best, bj = tol + 1e-9, None
        for j, b in enumerate(pipe):
            if j in used:
                continue
            d = abs(b.t_end - a.t_end)
            if d <= best:
                best, bj = d, j
        if bj is not None:
            used.add(bj)
            pairs.append((i, bj))
    return pairs


# ---------------------------------------------------------------- parameters
def counter_params(ds: dict[str, np.ndarray], catalog: dict[str, Any], subjects: list[str],
                   fraction: float = A_MIN_FRACTION) -> dict[str, dict[str, Any]]:
    """a_min = fraction x median session range of the reference signal (fold-train subjects)."""
    out: dict[str, dict[str, Any]] = {}
    seen: set[tuple[str, str]] = set()
    ranges: dict[str, list[float]] = {e: [] for e in R.EXERCISES}
    for c in range(len(ds["clip_subject"])):
        s, e = str(ds["clip_subject"][c]), str(ds["clip_exercise"][c])
        if s not in subjects or (s, e) in seen or method_for(e) == "wrist_circle":
            continue
        vals, rad = reference_signal(ds, c, e)
        if method_for(e) != "angle":
            vals = np.where(rad >= 0.25, R.unwrap_deg(vals), np.nan)
        v = vals[np.isfinite(vals)]
        if v.size >= 30:
            seen.add((s, e))
            ranges[e].append(float(np.quantile(v, 0.95) - np.quantile(v, 0.05)))
    for e in R.EXERCISES:
        m = method_for(e)
        if m == "wrist_circle":
            out[e] = {"method": m, "params": None, "reference_range_median": None}
            continue
        if not ranges[e]:
            out[e] = {"method": m, "params": None, "reference_range_median": None}
            continue
        rng = float(np.median(ranges[e]))
        a_min = max(fraction * rng, 3.0)
        out[e] = {"method": m, "reference_range_median": _f(rng),
                  "params": {"a_min": a_min, "h": 0.5 * a_min, "r_ret": 0.35, "min_rep_s": 0.8,
                             "refractory_s": 0.3, "max_gap_s": 1.0, "ema_alpha": 0.4}}
    return out


def typical_bands(ref_events: dict[str, list[R.RepEvent]]) -> dict[str, dict[str, Any]]:
    out = {}
    for e, evs in ref_events.items():
        if len(evs) < 10:
            continue
        exc = np.asarray([ev.excursion for ev in evs])
        dur = np.asarray([ev.duration for ev in evs])
        out[e] = {"excursion_p10": float(np.quantile(exc, 0.10)), "excursion_p50": float(np.median(exc)),
                  "excursion_p90": float(np.quantile(exc, 0.90)), "duration_p5": float(np.quantile(dur, 0.05)),
                  "duration_p50": float(np.median(dur)), "duration_p95": float(np.quantile(dur, 0.95)),
                  "n_reference_reps": int(len(evs))}
    return out


# ---------------------------------------------------------------- full check
def reference_check(ds: dict[str, np.ndarray], catalog: dict[str, Any], folds: list[list[str]],
                    q: np.ndarray, dec: dict[str, np.ndarray], fraction: float = A_MIN_FRACTION,
                    with_cues: bool = True) -> dict[str, Any]:
    """Out-of-fold counter + cue agreement. Params and bands come from the other folds."""
    n_clips = len(ds["clip_subject"])
    rows: list[dict[str, Any]] = []
    cue_rows: list[dict[str, Any]] = []
    poor_flags = np.zeros(q.shape[0], dtype=bool)
    for held in folds:
        train_s = [s for f in folds if f is not held for s in f]
        params = counter_params(ds, catalog, train_s, fraction)
        # typical bands from fold-train reference reps
        ref_train: dict[str, list[R.RepEvent]] = {e: [] for e in R.EXERCISES}
        seen: set[tuple[str, str]] = set()
        for c in range(n_clips):
            s, e = str(ds["clip_subject"][c]), str(ds["clip_exercise"][c])
            if s in train_s and (s, e) not in seen:
                seen.add((s, e))
                vals, rad = reference_signal(ds, c, e)
                if params[e]["method"] == "wrist_circle" or params[e]["params"]:
                    ref_train[e].extend(run_counter(params[e]["method"], params[e]["params"], vals, rad))
        bands = typical_bands(ref_train)
        pol = {"typical": bands, **POLICY_DEFAULTS}
        for c in range(n_clips):
            s, e = str(ds["clip_subject"][c]), str(ds["clip_exercise"][c])
            if s not in held:
                continue
            m = params[e]["method"]
            if m != "wrist_circle" and not params[e]["params"]:
                continue
            s0, n = int(ds["clip_start"][c]), int(ds["clip_n_steps"][c])
            ref_vals, ref_rad = reference_signal(ds, c, e)
            if not np.isfinite(ref_vals).any():
                continue
            ref_ev = run_counter(m, params[e]["params"], ref_vals, ref_rad)
            route_true = catalog[e]["route"]
            dur_min = n * R.STEP_S / 60.0
            for mode in ("pipeline", "true_route"):
                if mode == "pipeline":
                    # predicted exercise must be stable and equal to this exercise's method family;
                    # we score the pipeline as deployed: steps where the stable class != e are gaps.
                    sc = dec["step_cls"][s0 : s0 + n]
                    gate = sc == R.EXERCISES.index(e)
                else:
                    gate = np.ones(n, dtype=bool)
                vals, rad, lo, hi = pipeline_signal(ds, c, e, q, catalog, route_true)
                pipe_ev = run_counter(m, params[e]["params"], vals, rad, lo, hi, gate)
                pairs = match_events(ref_ev, pipe_ev)
                lat = [pipe_ev[j].t_end - ref_ev[i].t_end for i, j in pairs]
                rows.append({"subject": s, "exercise": e, "camera": int(ds["clip_camera"][c]), "mode": mode,
                             "n_ref": len(ref_ev), "n_pipe": len(pipe_ev), "tp": len(pairs),
                             "latency": lat})
                if not with_cues or mode != "pipeline":
                    continue
                # cues on matched / unmatched reps
                matched_ref = {i for i, _ in pairs}
                matched_pipe = {j: i for i, j in pairs}
                vis = ds["ang"][s0 : s0 + n, route_true, 6:9].min(axis=1)
                det = ds["rec"][s0 : s0 + n, R.REC_VALID_COL] > 0.5
                for k in range(n):
                    poor_flags[s0 + k] = R.poor_tracking(det[: k + 1], vis[: k + 1], pol)
                goals = []
                if e in bands:
                    goals = [bands[e]["excursion_p10"] + f * (bands[e]["excursion_p90"] - bands[e]["excursion_p10"])
                             for f in (0.25, 0.5, 0.75)]

                def cues_for(ev: R.RepEvent, goal: float | None) -> set[str]:
                    return set(R.rep_cues(ev, e, pol, goal)) if e in bands else set()

                for j, pev in enumerate(pipe_ev):
                    k_end = min(int(round(pev.t_end / R.STEP_S)), n - 1)
                    silent = bool(poor_flags[s0 + k_end]) or sc[k_end] < 0 if mode == "pipeline" else False
                    ref_match = ref_ev[matched_pipe[j]] if j in matched_pipe else None
                    for goal in [None, *goals]:
                        pc = set() if silent else cues_for(pev, goal)
                        rc = cues_for(ref_match, goal) if ref_match is not None else set()
                        for cue in pc | rc:
                            cue_rows.append({"exercise": e, "camera": int(ds["clip_camera"][c]), "cue": cue,
                                             "goal_mode": goal is not None, "pipe": cue in pc, "ref": cue in rc,
                                             "minutes": 0.0})
                for i, rev in enumerate(ref_ev):
                    if i in matched_ref:
                        continue
                    for goal in [None, *goals]:
                        for cue in cues_for(rev, goal):
                            cue_rows.append({"exercise": e, "camera": int(ds["clip_camera"][c]), "cue": cue,
                                             "goal_mode": goal is not None, "pipe": False, "ref": True,
                                             "minutes": 0.0})
                cue_rows.append({"exercise": e, "camera": int(ds["clip_camera"][c]), "cue": "_time",
                                 "goal_mode": False, "pipe": False, "ref": False, "minutes": dur_min})
    return {"rows": rows, "cue_rows": cue_rows, "poor_flags": poor_flags}


def summarize_counts(rows: list[dict[str, Any]], mode: str) -> dict[str, Any]:
    def agg(sel: list[dict[str, Any]]) -> dict[str, Any]:
        if not sel:
            return {"n_clips": 0}
        n_ref = np.asarray([r["n_ref"] for r in sel])
        n_pipe = np.asarray([r["n_pipe"] for r in sel])
        tp = sum(r["tp"] for r in sel)
        prec = tp / max(n_pipe.sum(), 1)
        rec = tp / max(n_ref.sum(), 1)
        lat = [x for r in sel for x in r["latency"]]
        subs = len({r["subject"] for r in sel})
        return {"n_clips": len(sel), "n_subjects": subs, "supported": subs >= MIN_SUBJECTS_PER_CELL,
                "exact_count_rate": _f((n_ref == n_pipe).mean()), "count_mae": _f(np.abs(n_ref - n_pipe).mean()),
                "count_bias": _f((n_pipe - n_ref).mean()), "event_precision": _f(prec), "event_recall": _f(rec),
                "event_f1": _f(2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0,
                "median_latency_s": _f(np.median(lat)) if lat else None,
                "mean_reference_count": _f(n_ref.mean())}

    sel = [r for r in rows if r["mode"] == mode]
    out = {"overall": agg(sel),
           "per_exercise": {e: agg([r for r in sel if r["exercise"] == e]) for e in R.EXERCISES},
           "per_camera": {str(c): agg([r for r in sel if r["camera"] == c]) for c in range(5)}}
    status = {}
    for e in R.EXERCISES:
        a = out["per_exercise"][e]
        ok = a.get("n_clips", 0) > 0 and a.get("supported") and (a.get("exact_count_rate") or 0) >= CHECK_MIN_EXACT \
            and (a.get("event_f1") or 0) >= CHECK_MIN_F1
        status[e] = "Unvalidated, reference-checked" if ok else "Experimental"
    out["status"] = status
    out["check_rule"] = (f"per exercise: exact-count agreement >= {CHECK_MIN_EXACT} and completion-event F1 >= "
                         f"{CHECK_MIN_F1} (+/-{MATCH_TOL_S} s) vs the same counter on OptiTrack, >= "
                         f"{MIN_SUBJECTS_PER_CELL} subjects; provisional dev criterion")
    return out


def reference_count_plausibility(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out = {}
    for e in R.EXERCISES:
        per_session = {}
        for r in rows:
            if r["exercise"] == e and r["mode"] == "true_route":
                per_session[r["subject"]] = r["n_ref"]
        vals = list(per_session.values())
        out[e] = {"n_sessions": len(vals), "histogram": {str(k): vals.count(k) for k in sorted(set(vals))}}
    out["note"] = "Reference counts per session; the 4-rep protocol is not a label and was not used for tuning."
    return out


def summarize_cues(cue_rows: list[dict[str, Any]]) -> dict[str, Any]:
    minutes = sum(r["minutes"] for r in cue_rows if r["cue"] == "_time")
    out = {}
    for cue in ("below_typical", "incomplete_return", "too_fast", "below_goal", "goal_reached"):
        sel = [r for r in cue_rows if r["cue"] == cue]
        pp = sum(r["pipe"] for r in sel)
        rr = sum(r["ref"] for r in sel)
        tp = sum(r["pipe"] and r["ref"] for r in sel)
        fp = pp - tp
        out[cue] = {"pipeline_fired": pp, "reference_fired": rr, "agree": tp,
                    "precision_vs_reference": _f(tp / pp) if pp else None,
                    "recall_vs_reference": _f(tp / rr) if rr else None,
                    "false_cues_per_minute": _f(fp / max(minutes, 1e-9)) if cue in ("below_typical", "incomplete_return", "too_fast") else None,
                    "per_exercise_precision": {e: _f(sum(r["pipe"] and r["ref"] for r in sel if r["exercise"] == e)
                                                     / max(sum(r["pipe"] for r in sel if r["exercise"] == e), 1))
                                               for e in sorted({r["exercise"] for r in sel})}}
    out["minutes_scored"] = _f(minutes)
    return out


def poor_tracking_check(ds: dict[str, np.ndarray], catalog: dict[str, Any], q: np.ndarray,
                        flags: np.ndarray) -> dict[str, Any]:
    from rehablens_ml.mvp.train import clip_labels
    route = clip_labels(ds, catalog)["route"][ds["step_clip"]]
    qq = q[np.arange(q.shape[0]), route, 1]
    m = np.isfinite(ds["target"]) & np.isfinite(qq)
    err = np.abs(qq - ds["target"])
    a, b = m & flags, m & ~flags
    return {"share_flagged": _f(flags[np.isfinite(ds["target"])].mean()),
            "mae_flagged": _f(err[a].mean()) if a.any() else None,
            "mae_unflagged": _f(err[b].mean()) if b.any() else None}


def simulated_assignment_check(dec: dict[str, np.ndarray], ds: dict[str, np.ndarray]) -> dict[str, Any]:
    pc, yc = dec["clip_cls"], dec["true_cls"]
    true_fa, side_det, other_det, n_other = [], [], [], 0
    for c in range(len(pc)):
        stable = None if pc[c] < 0 else int(pc[c])
        truth = R.EXERCISES[yc[c]]
        true_fa.append(R.mismatch_cue(stable, truth) is not None)
        side_det.append(R.mismatch_cue(stable, R.SIDE_TWIN[truth]) == "wrong_side")
        for e in R.EXERCISES:
            if e in (truth, R.SIDE_TWIN[truth]):
                continue
            other_det.append(R.mismatch_cue(stable, e) is not None)
            n_other += 1
    return {"false_alarm_with_true_assignment": _f(np.mean(true_fa)),
            "side_swap_detected_as_wrong_side": _f(np.mean(side_det)),
            "movement_swap_detected": _f(np.mean(other_det)),
            "n_clips": int(len(pc)),
            "note": "Silent (counted as not detected) when recognition abstains."}


def experimental_tips(ds: dict[str, np.ndarray], catalog: dict[str, Any]) -> dict[str, Any]:
    """Descriptive firing rates only (no reference exists for these tips)."""
    cfg = POLICY_DEFAULTS["experimental"]
    out = {}
    for e in R.EXERCISES:
        lean_fire, shrug_fire, n = 0, 0, 0
        for c in np.nonzero(ds["clip_exercise"] == e)[0]:
            s0, k = int(ds["clip_start"][c]), int(ds["clip_n_steps"][c])
            lean, shrug = np.full(k, np.nan), np.full(k, np.nan)
            for i in range(k):
                w = world_from_rec(ds["rec"][s0 + i])
                if w is not None:
                    lean[i] = R.trunk_lean_deg(w)
                    shrug[i] = R.shrug_ratio(w, catalog[e]["side"])
            base_l = np.nanmedian(lean[: cfg["baseline_steps"]]) if np.isfinite(lean[: cfg["baseline_steps"]]).any() else np.nan
            base_s = np.nanmedian(shrug[: cfg["baseline_steps"]]) if np.isfinite(shrug[: cfg["baseline_steps"]]).any() else np.nan
            dl = np.nan_to_num(lean - base_l) > cfg["torso_lean_deg"]
            ds_ = np.nan_to_num(base_s - shrug) > cfg["shrug_drop"]
            run = lambda x: bool(np.convolve(x.astype(int), np.ones(cfg["sustain_steps"], int), "valid").max(initial=0) >= cfg["sustain_steps"])  # noqa: E731
            n += 1
            lean_fire += run(dl)
            if catalog[e]["chain"] == "upper":
                shrug_fire += run(ds_)
        out[e] = {"clips": n, "torso_lean_fired_share": _f(lean_fire / max(n, 1)),
                  "shoulder_shrug_fired_share": _f(shrug_fire / max(n, 1)) if catalog[e]["chain"] == "upper" else None}
    return out
