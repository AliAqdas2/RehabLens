"""TFLite export of the recognition and angle heads, parity checks and golden vectors.

The graphs are rebuilt from plain TF ops (pad, strided slice, matmul, relu, mean,
softmax, exp/log) from the exported numpy weights, so only TFLite builtin ops are
needed. Golden vectors use synthetic landmarks only (no dataset content).
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from rehablens_ml.mvp import reference as R


# ---------------------------------------------------------------- TF graphs
def _tf_graph(W: dict[str, np.ndarray], arch: dict[str, Any], kind: str):
    import tensorflow as tf

    Wf = {k: v.astype(np.float32) for k, v in W.items()}
    T = int(arch["window"])
    f_in = R.F_REC if kind == "rec" else R.F_ANG
    vcol = R.REC_VALID_COL if kind == "rec" else R.ANG_VALID_COL

    def conv(h, w, b, d):
        k = w.shape[2]
        pad = d * (k - 1)
        hp = tf.pad(h, [[pad, 0], [0, 0]])
        y = tf.constant(b)[None, :]
        for j in range(k):
            y = y + tf.matmul(hp[j * d : j * d + T], tf.constant(np.ascontiguousarray(w[:, :, j].T)))
        return y

    def trunk(z):
        h = tf.nn.relu(tf.matmul(z, tf.constant(np.ascontiguousarray(Wf["inp.w"][:, :, 0].T))) + Wf["inp.b"])
        for i, d in enumerate(arch["dilations"]):
            h = h + tf.nn.relu(conv(h, Wf[f"blocks.{i}.w"], Wf[f"blocks.{i}.b"], d))
        return h

    def softplus(x):
        return tf.nn.relu(x) + tf.math.log(1.0 + tf.math.exp(-tf.abs(x)))

    class Head(tf.Module):
        @tf.function(input_signature=[tf.TensorSpec([1, T, f_in], tf.float32, name="features")])
        def __call__(self, features):
            x = features[0]
            z = (x - Wf["norm.mean"]) / Wf["norm.std"] * x[:, vcol : vcol + 1]
            if kind == "rec":
                h = trunk(z)
                pooled = tf.concat([tf.reduce_mean(h, axis=0, keepdims=True), h[T - 1 : T]], axis=1)
                lin = lambda n: tf.matmul(pooled, tf.constant(np.ascontiguousarray(Wf[f"{n}.w"].T))) + Wf[f"{n}.b"]  # noqa: E731
                return {"class_probs": tf.nn.softmax(lin("head_cls")),
                        "side_probs": tf.nn.softmax(lin("head_side")),
                        "posture_probs": tf.nn.softmax(lin("head_post"))}
            if arch["type"] == "angle_mlp":
                h = z[T - 1 : T]
                for i in range(arch["n_hidden"]):
                    h = tf.nn.relu(tf.matmul(h, tf.constant(np.ascontiguousarray(Wf[f"mlp.{i}.w"].T))) + Wf[f"mlp.{i}.b"])
            else:
                h = trunk(z)[T - 1 : T]
            o = tf.matmul(h, tf.constant(np.ascontiguousarray(Wf["head.w"].T))) + Wf["head.b"]
            s = float(arch["out_scale"])
            base = x[T - 1 : T, R.ANG_GEOM_COL] if arch.get("residual", True) else tf.constant([float(arch["out_center"])])
            q50 = base + s * o[:, 0]
            q05 = q50 - s * softplus(o[:, 1])
            q95 = q50 + s * softplus(o[:, 2])
            return {"quantiles": tf.stack([q05, q50, q95], axis=1)}

    return Head()


def convert(W: dict[str, np.ndarray], arch: dict[str, Any], kind: str) -> tuple[bytes, list[str]]:
    import tensorflow as tf

    module = _tf_graph(W, arch, kind)
    with tempfile.TemporaryDirectory() as tmp:
        tf.saved_model.save(module, tmp, signatures={"serving_default": module.__call__.get_concrete_function()})
        conv = tf.lite.TFLiteConverter.from_saved_model(tmp)
        conv.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS]
        blob = conv.convert()
    interp = tf.lite.Interpreter(model_content=blob)
    ops = sorted({d["op_name"] for d in interp._get_ops_details()})
    return blob, ops


def run_tflite(blob: bytes, window: np.ndarray) -> dict[str, np.ndarray]:
    import tensorflow as tf

    interp = tf.lite.Interpreter(model_content=blob)
    runner = interp.get_signature_runner("serving_default")
    out = runner(features=window[None].astype(np.float32))
    return {k: np.asarray(v)[0] for k, v in out.items()}


# ---------------------------------------------------------------- synthetic golden data
_TEMPLATE = {
    0: (0.0, -0.65, -0.05), 1: (0.02, -0.68, -0.05), 2: (0.03, -0.68, -0.05), 3: (0.04, -0.68, -0.05),
    4: (-0.02, -0.68, -0.05), 5: (-0.03, -0.68, -0.05), 6: (-0.04, -0.68, -0.05), 7: (0.07, -0.66, 0.02),
    8: (-0.07, -0.66, 0.02), 9: (0.02, -0.62, -0.05), 10: (-0.02, -0.62, -0.05),
    11: (0.18, -0.50, 0.0), 12: (-0.18, -0.50, 0.0), 13: (0.20, -0.22, 0.0), 14: (-0.20, -0.22, 0.0),
    15: (0.21, 0.03, 0.0), 16: (-0.21, 0.03, 0.0), 17: (0.22, 0.10, 0.0), 18: (-0.22, 0.10, 0.0),
    19: (0.21, 0.11, -0.02), 20: (-0.21, 0.11, -0.02), 21: (0.20, 0.08, -0.03), 22: (-0.20, 0.08, -0.03),
    23: (0.10, 0.0, 0.0), 24: (-0.10, 0.0, 0.0), 25: (0.10, 0.45, 0.0), 26: (-0.10, 0.45, 0.0),
    27: (0.10, 0.88, 0.0), 28: (-0.10, 0.88, 0.0), 29: (0.10, 0.92, 0.05), 30: (-0.10, 0.92, 0.05),
    31: (0.10, 0.93, -0.12), 32: (-0.10, 0.93, -0.12),
}
_FOLLOWERS = {13: (15, 17, 19, 21), 14: (16, 18, 20, 22), 25: (27, 29, 31), 26: (28, 30, 32),
              15: (17, 19, 21), 16: (18, 20, 22), 27: (29, 31), 28: (30, 32)}


def _rot_x(p: np.ndarray, pivot: np.ndarray, deg: float) -> np.ndarray:
    a = np.radians(deg)
    m = np.asarray([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    return (p - pivot) @ m.T + pivot


def synthetic_sequence(route_idx: int, n_steps: int = 150, seed: int = 7) -> dict[str, np.ndarray]:
    """Synthetic landmark sequence with ~3 s cycles on one route, plus dropouts."""
    rng = np.random.default_rng(seed)
    base = np.asarray([_TEMPLATE[i] for i in range(33)], dtype=np.float64)
    kind, side = R.ROUTES[route_idx]
    i0, i1, _ = R.CHAIN_IDX[(R.KIND_CHAIN[kind], side)]
    world = np.zeros((n_steps, 33, 3))
    vis = np.clip(0.9 + 0.05 * rng.standard_normal((n_steps, 33)), 0, 1)
    det = np.ones(n_steps, dtype=bool)
    det[[40, 41, 42, 100]] = False
    for k in range(n_steps):
        phase = 0.5 * (1 - np.cos(2 * np.pi * k * R.STEP_S / 3.0))
        p = base.copy()
        if kind == "knee_angle":
            pivot, moving, amp = p[i1].copy(), (i1 + 2,) + _FOLLOWERS.get(i1 + 2, ()), -80.0
        elif kind == "thigh_elevation_vs_vertical":
            pivot, moving, amp = p[i0].copy(), (i1,) + _FOLLOWERS[i1], -60.0
        else:
            pivot, moving, amp = p[i0].copy(), (i1,) + _FOLLOWERS[i1], -120.0
        for j in moving:
            p[j] = _rot_x(p[j], pivot, amp * phase)
        world[k] = p + 0.003 * rng.standard_normal((33, 3))
        if not det[k]:
            world[k] = np.nan
            vis[k] = 0.0
    return {"world": world.astype(np.float32), "vis": vis.astype(np.float32), "detected": det}


def make_window(feats: np.ndarray, end: int, W: int, pad_row: np.ndarray) -> np.ndarray:
    """History window ending at `end` (inclusive); missing history = pad_row."""
    rows = [feats[i] if i >= 0 else pad_row for i in range(end - W + 1, end + 1)]
    return np.stack(rows).astype(np.float32)


def golden_vectors(rec: tuple[dict[str, np.ndarray], dict[str, Any]],
                   ang: tuple[dict[str, np.ndarray], dict[str, Any]],
                   policy: dict[str, Any], route_idx: int = 0, exercise: str = "01") -> dict[str, Any]:
    rW, rA = rec
    aW, aA = ang
    rW64 = {k: v.astype(np.float64) for k, v in rW.items()}
    aW64 = {k: v.astype(np.float64) for k, v in aW.items()}
    seq = synthetic_sequence(route_idx)
    n = seq["world"].shape[0]
    fr = np.stack([R.rec_features(seq["world"][i], seq["vis"][i], bool(seq["detected"][i])) for i in range(n)])
    fa = np.stack([R.route_features(seq["world"][i], seq["vis"][i], bool(seq["detected"][i]), route_idx)
                   for i in range(n)])
    Wr, Wa = int(rA["window"]), int(aA["window"])
    pad_rec = np.zeros(R.F_REC, dtype=np.float32)
    pad_ang = R.route_features(np.zeros((33, 3)), np.zeros(33), False, route_idx)
    rec_ends = list(range(Wr - 1, n, 10))
    ang_ends = [i for i in range(0, n, 3) if fa[i, R.ANG_VALID_COL] > 0.5]
    rec_w = np.stack([make_window(fr, e, Wr, pad_rec) for e in rec_ends])
    ang_w = np.stack([make_window(fa, e, Wa, pad_ang) for e in ang_ends])
    rec_out = [R.rec_forward(rW64, rA, w) for w in rec_w]
    ang_q = np.stack([R.angle_forward(aW64, aA, w) for w in ang_w])
    # counter on the q50 trace at every valid step
    q50 = np.full(n, np.nan)
    band = np.full((n, 2), np.nan)
    for i in range(n):
        if fa[i, R.ANG_VALID_COL] > 0.5:
            q = R.angle_forward(aW64, aA, make_window(fa, i, Wa, pad_ang))
            q50[i], band[i] = q[1], (q[0], q[2])
    cp = policy["counter"][exercise]
    rc = R.RepCounter(R.CounterParams(**cp["params"]))
    events = []
    for i in range(n):
        ok = bool(np.isfinite(q50[i]))
        ev = rc.update(i * R.STEP_S, float(q50[i]) if ok else float("nan"), ok,
                       (float(band[i, 0]), float(band[i, 1])) if ok else None)
        if ev:
            events.append({"t_start": ev.t_start, "t_peak": ev.t_peak, "t_end": ev.t_end, "baseline": ev.baseline,
                           "peak": ev.peak, "excursion": ev.excursion, "complete_return": ev.complete_return,
                           "cues": R.rep_cues(ev, exercise, policy)})
    arrays = {
        "world": seq["world"], "vis": seq["vis"], "detected": seq["detected"], "route": np.asarray(route_idx),
        "rec_features": fr, "ang_features": fa,
        "rec_ends": np.asarray(rec_ends), "rec_windows": rec_w,
        "rec_class_probs": np.stack([o["class_probs"] for o in rec_out]),
        "rec_side_probs": np.stack([o["side_probs"] for o in rec_out]),
        "rec_posture_probs": np.stack([o["posture_probs"] for o in rec_out]),
        "ang_ends": np.asarray(ang_ends), "ang_windows": ang_w, "ang_q": ang_q, "q50_trace": q50,
    }
    meta = {"exercise_for_counter": exercise, "route": list(R.ROUTES[route_idx]), "counter_events": events,
            "note": "Synthetic landmarks only. Windows are oldest-first; missing history rows are the "
                    "'not detected' feature row (zeros, plus the route one-hot for angle features)."}
    return {"arrays": arrays, "meta": meta}


def parity_report(blob_rec: bytes, blob_ang: bytes, golden: dict[str, Any],
                  rec: tuple[dict[str, np.ndarray], dict[str, Any]],
                  ang: tuple[dict[str, np.ndarray], dict[str, Any]], n_random: int = 100) -> dict[str, Any]:
    g = golden["arrays"]
    worst_p, worst_q = 0.0, 0.0
    for i, w in enumerate(g["rec_windows"]):
        o = run_tflite(blob_rec, w)
        worst_p = max(worst_p, float(np.abs(o["class_probs"] - g["rec_class_probs"][i]).max()),
                      float(np.abs(o["side_probs"] - g["rec_side_probs"][i]).max()),
                      float(np.abs(o["posture_probs"] - g["rec_posture_probs"][i]).max()))
    for i, w in enumerate(g["ang_windows"]):
        worst_q = max(worst_q, float(np.abs(run_tflite(blob_ang, w)["quantiles"] - g["ang_q"][i]).max()))
    # random windows covering every route
    rng = np.random.default_rng(1)
    rW = {k: v.astype(np.float64) for k, v in rec[0].items()}
    aW = {k: v.astype(np.float64) for k, v in ang[0].items()}
    for _ in range(n_random):
        x = rng.normal(size=(int(rec[1]["window"]), R.F_REC)).astype(np.float32)
        x[:, R.REC_VALID_COL] = (rng.random(x.shape[0]) > 0.2)
        o, ref = run_tflite(blob_rec, x), R.rec_forward(rW, rec[1], x)
        worst_p = max(worst_p, float(np.abs(o["class_probs"] - ref["class_probs"]).max()))
        r = int(rng.integers(0, len(R.ROUTES)))
        xa = rng.normal(size=(int(ang[1]["window"]), R.F_ANG)).astype(np.float32) * 0.3
        xa[:, list(R.ANG_ROUTE_COLS)] = 0.0
        xa[:, R.ANG_ROUTE_COLS[r]] = 1.0
        xa[:, R.ANG_GEOM_COL] = rng.uniform(10, 175, size=xa.shape[0])
        xa[:, R.ANG_VALID_COL] = 1.0
        worst_q = max(worst_q, float(np.abs(run_tflite(blob_ang, xa)["quantiles"] - R.angle_forward(aW, ang[1], xa)).max()))
    return {"max_abs_prob_diff": worst_p, "max_abs_angle_diff_deg": worst_q,
            "ok": bool(worst_p <= 1e-4 and worst_q <= 0.01),
            "tolerance": {"prob": 1e-4, "angle_deg": 0.01}}


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
