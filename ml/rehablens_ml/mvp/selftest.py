"""End-to-end self-test on synthetic landmarks only (no dataset content)."""

from __future__ import annotations

from typing import Any

import numpy as np

from rehablens_ml.mvp import reference as R
from rehablens_ml.mvp.catalog import build_catalog
from rehablens_ml.mvp.dataset import build_clip_steps, concat_dataset
from rehablens_ml.mvp.export_tflite import synthetic_sequence

_FAKE_TARGETS = {
    "vertical": {"up": [0.0, -1.0, 0.0]},
    "exercises": {
        ex: {"target": t, "side": s, "posture": p, "name": f"m{ex}"}
        for ex, (t, s, p) in {
            "01": ("knee_angle", "left", "seated"), "02": ("knee_angle", "left", "seated"),
            "03": ("thigh_elevation_vs_vertical", "left", "supine"), "04": ("knee_angle", "left", "supine"),
            "05": ("knee_angle", "right", "seated"), "06": ("knee_angle", "right", "seated"),
            "07": ("thigh_elevation_vs_vertical", "right", "supine"), "08": ("knee_angle", "right", "supine"),
            "09": ("upper_arm_elevation_vs_vertical", "left", "seated"),
            "10": ("upper_arm_elevation_vs_vertical", "left", "standing"),
            "11": ("upper_arm_elevation_vs_vertical", "left", "standing"),
            "12": ("upper_arm_elevation_vs_vertical", "left", "standing"),
            "13": ("upper_arm_elevation_vs_vertical", "right", "seated"),
            "14": ("upper_arm_elevation_vs_vertical", "right", "standing"),
            "15": ("upper_arm_elevation_vs_vertical", "right", "standing"),
            "16": ("upper_arm_elevation_vs_vertical", "right", "standing"),
        }.items()
    },
}


def run(with_tflite: bool = True) -> dict[str, Any]:
    from rehablens_ml.mvp import evaluate as E
    from rehablens_ml.mvp import policy as P
    from rehablens_ml.mvp.train import torch_numpy_parity, train_angle, train_recognition

    out: dict[str, Any] = {}
    cat = build_catalog(_FAKE_TARGETS)
    subjects = [f"subject{i:02d}" for i in (1, 2, 3, 4)]
    folds = [[s] for s in subjects]
    rng = np.random.default_rng(0)
    parts = []
    worst = 0.0
    for si, s in enumerate(subjects):
        for ei, ex in enumerate(R.EXERCISES):
            seq = synthetic_sequence(cat[ex]["route"], n_steps=120, seed=100 * si + ei)
            seq["world"][:, 0, 0] += 0.01 * ei  # make classes separable
            clip = {"world": seq["world"], "vis": seq["vis"], "detected": seq["detected"], "fps": np.asarray(15.0)}
            i0, i1, i2 = R.CHAIN_IDX[(cat[ex]["chain"], cat[ex]["side"])]
            w = np.nan_to_num(seq["world"].astype(np.float64))
            frames = np.stack([w[:, i0], w[:, i1], w[:, i2]], axis=1)
            tg = np.asarray([R.target_angle_deg(f[0], f[1], f[2], cat[ex]["target"]) + 2.0 for f in frames])
            tg[~seq["detected"]] = np.nan
            steps = build_clip_steps(clip, {"frames": frames, "targets": tg}, cat[ex], rng)
            worst = max(worst, steps["meta"]["feature_check_max_abs"])
            parts.append(({"subject": s, "exercise": ex, "camera": 0}, steps))
    ds = concat_dataset(parts)
    out["feature_check_max_abs"] = worst
    rec_cfg = {"arch": {"type": "rec_tcn", "window": 16, "channels": 16, "dilations": [1, 2], "dropout": 0.0},
               "epochs": 2, "batch_size": 256, "lr": 0.003, "weight_decay": 0.0, "train_stride": 1}
    ang_cfg = {"arch": {"type": "angle_tcn", "window": 8, "channels": 8, "dilations": [1, 2], "residual": True,
                        "out_scale": 10.0}, "epochs": 2, "batch_size": 256, "lr": 0.003, "weight_decay": 0.0}
    mlp_cfg = {"arch": {"type": "angle_mlp", "window": 1, "hidden": 16, "n_hidden": 2, "residual": False,
                        "out_center": 90.0, "out_scale": 10.0}, "epochs": 2, "batch_size": 256, "lr": 0.003,
               "weight_decay": 0.0}
    probs_parts, q_parts, m_parts = [], [], []
    for held in folds:
        tr = [s for s in subjects if s not in held]
        r = train_recognition(ds, cat, tr, held, rec_cfg, 0, "cpu")
        a = train_angle(ds, cat, tr, held, ang_cfg, 0, "cpu")
        m = train_angle(ds, cat, tr, held, mlp_cfg, 0, "cpu")
        probs_parts.append(r["oof"])
        q_parts.append(a["oof"])
        m_parts.append(m["oof"])
    out["parity_rec"] = torch_numpy_parity(r["arch"], r["weights"])
    out["parity_ang"] = torch_numpy_parity(a["arch"], a["weights"])
    out["parity_mlp"] = torch_numpy_parity(m["arch"], m["weights"])
    S = ds["rec"].shape[0]
    probs = E.assemble_oof(S, probs_parts, "probs", (21,))
    q = E.assemble_oof(S, q_parts, "q", (6, 3))
    qm = E.assemble_oof(S, m_parts, "q", (6, 3))
    rm, dec = E.recognition_metrics(ds, cat, probs, 0.3, 5)
    out["rec_clip_acc"] = rm["clip_level"]["accuracy_abstain_is_miss"]
    qg = E.geometry_quantiles(ds, cat, folds)
    res = {"geometry": E.angle_metrics(ds, cat, qg), "tcn": E.angle_metrics(ds, cat, q),
           "mlp": E.angle_metrics(ds, cat, qm)}
    out["angle_mae"] = {k: v["overall"].get("mae") for k, v in res.items()}
    out["pred_route"] = E.angle_metrics(ds, cat, q, dec["step_route"])["routing"]
    out["selection"] = E.select_angle(res)
    chk = P.reference_check(ds, cat, folds, qg, dec, 0.4, with_cues=True)
    out["counter_true_route"] = P.summarize_counts(chk["rows"], "true_route")["overall"]
    out["cues"] = {k: v for k, v in P.summarize_cues(chk["cue_rows"]).items() if isinstance(v, dict)}
    out["sim_assign"] = P.simulated_assignment_check(dec, ds)
    out["tips"] = P.experimental_tips(ds, cat)["09"]
    params = P.counter_params(ds, cat, subjects)
    policy = {"counter": {e: {"method": params[e]["method"], "params": params[e]["params"]} for e in R.EXERCISES},
              "typical": {}, **P.POLICY_DEFAULTS}
    if with_tflite:
        from rehablens_ml.mvp import export_tflite as X
        rec = ({k: v.astype(np.float32) for k, v in r["weights"].items()}, r["arch"])
        ang = ({k: v.astype(np.float32) for k, v in a["weights"].items()}, a["arch"])
        mlp = ({k: v.astype(np.float32) for k, v in m["weights"].items()}, m["arch"])
        br, ops_r = X.convert(*rec, "rec")
        ba, ops_a = X.convert(*ang, "ang")
        bm, _ = X.convert(*mlp, "ang")
        g = X.golden_vectors(rec, ang, policy)
        out["tflite_parity"] = X.parity_report(br, ba, g, rec, ang, n_random=20)
        out["tflite_parity_mlp"] = X.parity_report(br, bm, X.golden_vectors(rec, mlp, policy), rec, mlp, n_random=20)
        out["ops"] = {"rec": ops_r, "ang": ops_a}
        out["golden_counter_events"] = len(g["meta"]["counter_events"])
    # counter sanity on a clean sinusoid: 4 cycles of 60 deg
    t = np.arange(0, 16, R.STEP_S)
    sig = 90 + 30 * (1 - np.cos(2 * np.pi * t / 4.0))
    rc = R.RepCounter(R.CounterParams(a_min=20, h=10))
    out["sinusoid_reps"] = sum(1 for k, v in enumerate(sig) if rc.update(k * R.STEP_S, float(v)))
    cc = R.CircleCounter()
    out["circle_reps"] = sum(1 for k, tt in enumerate(t) if cc.update(k * R.STEP_S, float((tt * 90) % 360 - 180), 1.0))
    return out
