#!/usr/bin/env python3
"""Generate replay recordings for the live session screen: one per catalog exercise, plus edge cases.

The recordings are SYNTHETIC: a small 3D body model moves in front of a virtual camera, plus
measurement noise. No person was filmed and no dataset was read. Range and pace come from the typical
bands in policy_mvp_v1.json. They exercise the app's logic and say nothing about accuracy on people.

Writes mobile/android/replay/*.json (debug builds and tests only), then counts every clip with the
bundle's Python reference as a cross-check.
Usage (from repo root):  ml/.venv/bin/python -I ml/scripts/make_live_session_replays.py
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
BUNDLE = REPO / "artifacts" / "final_mp_v1"
OUT = REPO / "mobile" / "android" / "replay"
FPS, W, H = 15, 480, 640
LEAD_S, REPS, REST_S, TAIL_S = 4.5, 4, 0.5, 1.0  # at rest during the lead, so the app sees the start
WALK_S, SIT_S = 4.0, 1.5  # for the clip that begins with walking in
FWD, LEFT, UP = np.eye(3)  # body axes: where the chest points, the patient's left, up


def load_reference():
    spec = importlib.util.spec_from_file_location("reference_inference", BUNDLE / "reference_inference.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["reference_inference"] = mod
    spec.loader.exec_module(mod)
    return mod


def mix(a, b, deg):
    """Direction at `deg` from a toward b (both unit, at right angles)."""
    r = math.radians(deg)
    return math.cos(r) * a + math.sin(r) * b


def body(posture: str, side: str, move: str, v: float, arriving=None) -> dict[int, np.ndarray]:
    """Joint positions by MediaPipe index, in meters. `v` is the moving quantity in degrees.

    `arriving` is (how far seated, 0 to 1; walking phase in radians, or None) while the person comes in.
    """
    lie = posture == "supine"
    trunk_up, front = (FWD, UP) if lie else (UP, FWD)  # head direction, chest direction
    if lie:
        trunk_up, across = np.array([0.0, 0.0, 0.0]) + LEFT, -FWD  # lies sideways to the camera
    else:
        across = LEFT
    if move == "pendulum":
        trunk_up, front = mix(UP, FWD, 50), mix(FWD, -UP, 50)
    hip = np.zeros(3)
    p: dict[int, np.ndarray] = {}
    neck = hip + 0.50 * trunk_up
    p[0] = neck + 0.20 * trunk_up + 0.10 * front
    for s, sign in (("left", 1), ("right", -1)):
        k = 0 if s == "left" else 1
        out = sign * across
        working = s == side
        shoulder, hp = neck + 0.17 * out, hip + 0.10 * out
        p[7 + k], p[11 + k], p[23 + k] = neck + 0.20 * trunk_up + 0.07 * out, shoulder, hp

        arm = -UP if move == "pendulum" else -trunk_up
        upper = fore = mix(arm, out, 8) if not lie else arm
        if working and move == "shoulder":
            upper = fore = mix(UP, front, v)  # v = elevation from up
        elif working and move == "openings":
            upper = fore = mix(front, out, v)
        elif working and move == "rotation":
            fore = mix(front, out, v)
        elif working and move == "pendulum":
            r = math.radians(v)
            upper = fore = mix(-UP, math.cos(r) * FWD + math.sin(r) * out, 24)
        p[13 + k] = shoulder + 0.28 * upper
        p[15 + k] = p[13 + k] + 0.25 * fore

        if posture == "standing":
            thigh = shank = -UP
        elif posture == "seated":
            thigh, shank = front, -UP
        else:
            thigh = shank = -trunk_up
        if working and move == "knee_seated":
            shank = mix(-thigh, -UP, v)  # v = angle inside the knee
        elif working and move == "knee_supine":
            # the foot stays on the bed: thigh rises, shank comes back down
            a = (180 - v) / 2
            thigh, shank = mix(-trunk_up, UP, a), mix(-trunk_up, -UP, a)
        elif working and move == "leg_raise":
            thigh = shank = mix(UP, -trunk_up, v)  # v = elevation from up
        if arriving:
            seated, step = arriving
            swing = 0.0 if step is None else sign * math.sin(step)
            thigh = mix(-UP, front, 90 * seated + 25 * swing)
            # the knee bends while its leg swings forward
            shank = mix(-UP, -front, 0.0 if step is None else 25 + 30 * sign * math.cos(step))
            upper = fore = mix(-UP, front, -20 * swing)
            p[13 + k] = shoulder + 0.28 * upper
            p[15 + k] = p[13 + k] + 0.25 * fore
        p[25 + k] = hp + 0.42 * thigh
        p[27 + k] = p[25 + k] + 0.40 * shank
        toe = front if not (working and move in ("leg_raise",)) else trunk_up
        p[29 + k] = p[27 + k] + 0.05 * shank
        p[31 + k] = p[29 + k] + 0.18 * toe
    return p


MOVES = {  # exercise number (left side id) -> (movement, value at rest, sign of the movement)
    "01": ("knee_seated", 88.0, +1), "02": ("knee_seated", 88.0, +1), "03": ("leg_raise", 88.0, -1),
    "04": ("knee_supine", 172.0, -1), "09": ("shoulder", 168.0, -1), "10": ("openings", 0.0, +1),
    "11": ("rotation", -10.0, +1), "12": ("pendulum", 0.0, +1),
}


def recording(R, name: str, ex: str, catalog: dict, policy: dict, scale=1.0, speed=1.0, away=None,
              walk_in=False) -> dict:
    rng = np.random.default_rng(int(ex) * 100 + len(name))
    entry = catalog[ex]
    left_id = ex if entry["side"] == "left" else f"{int(ex) - 4:02d}"
    move, rest, sign = MOVES[left_id]
    band = policy["typical"].get(ex)
    reach = scale * (360.0 if move == "pendulum" else band["excursion_p50"])
    # The policy times a rep between counter events, which is about 60% of this smooth out-and-back cycle.
    period = (3.0 if band is None else min(band["duration_p50"] / 0.6, 6.0)) / speed
    pause = 0.0 if move == "pendulum" else REST_S
    lead = LEAD_S + (WALK_S + SIT_S if walk_in else 0.0)
    total = lead + REPS * (period + pause) + TAIL_S
    yaw = math.radians({"left": 25, "right": -25}[entry["side"]] if entry["posture"] != "supine" else 0)
    # Body to MediaPipe world (x right, y down, z away). The patient faces the camera, turned by yaw.
    c, s = math.cos(yaw), math.sin(yaw)
    to_world = np.array([[s, c, 0.0], [0.0, 0.0, -1.0], [-c, s, 0.0]])
    scale_img = 0.30 if entry["posture"] != "supine" else 0.20
    frames = []
    for i in range(int(total * FPS)):
        t = i / FPS
        rep, u = divmod(max(0.0, t - lead), period + pause)
        if move == "pendulum":
            v = 360.0 * REPS * min(1.0, max(0.0, t - lead) / (REPS * period)) * 1.02
        else:
            depth = (1 - math.cos(2 * math.pi * u / period)) / 2 if rep < REPS and u < period else 0.0
            v = rest + sign * reach * depth
        t_ms = round(t * 1000)
        if away and away[0] <= t < away[1]:
            frames.append({"t": t_ms, "image": [], "world": []})
            continue
        arriving = None
        if walk_in and t < WALK_S:
            arriving = (0.0, 2 * math.pi * t)  # one stride a second
        elif walk_in and t < WALK_S + SIT_S:
            arriving = ((1 - math.cos(math.pi * (t - WALK_S) / SIT_S)) / 2, None)
        joints = body(entry["posture"], entry["side"], move, v, arriving)
        image, world = [], []
        for lm in R.REC_LANDMARKS:
            x, y, z = to_world @ joints[lm]
            k = scale_img * 2.6 / (2.6 + z)
            px = (0.5 + x * k * H / W, 0.42 + y * k) + rng.normal(0, 0.0008, 2)
            image += [round(float(px[0]), 4), round(float(px[1]), 4), round(float(min(1, rng.normal(0.95, 0.01))), 2)]
            world += [round(float(q), 3) for q in np.array([x, y, z]) + rng.normal(0, 0.004, 3)]
        frames.append({"t": t_ms, "image": image, "world": world})
    return {
        "id": name, "exerciseId": ex,
        "description": f"Synthetic, not a person. {entry['name']}, {entry['side']}.",
        "frameSize": {"w": W, "h": H}, "luma": 120, "landmarks": [int(i) for i in R.REC_LANDMARKS],
        "frames": frames,
    }


def reference_count(R, rec: dict, catalog: dict, policy: dict) -> int:
    """Reps the Python reference counts on this clip, from plain geometry and from the first frame on."""
    ex = rec["exerciseId"]
    cfg, entry = policy["counter"][ex], catalog[ex]
    idx = rec["landmarks"]
    values, radii = [], []
    for f in rec["frames"]:
        w = np.zeros((33, 3))
        if not f["world"]:
            values.append(math.nan), radii.append(0.0)
            continue
        w[idx] = np.array(f["world"]).reshape(-1, 3)
        if cfg["method"] == "angle":
            row = R.route_features(w, np.ones(33), True, entry["route"])
            values.append(float(row[R.ANG_GEOM_COL])), radii.append(1.0)
        else:
            j = (11, 13, 15) if entry["side"] == "left" else (12, 14, 16)
            v, r = R.secondary_signal(cfg["method"], *(w[k] for k in j))
            values.append(float(v)), radii.append(float(r))
    values = np.array(values)
    if cfg["method"] == "wrist_circle":
        counter = R.CircleCounter()
        return sum(counter.update(k * R.STEP_S, v, r, math.isfinite(v)) is not None
                   for k, (v, r) in enumerate(zip(values, radii)))
    if cfg["method"] != "angle":
        values = np.where(np.array(radii) >= 0.25, R.unwrap_deg(values), np.nan)
    counter = R.RepCounter(R.CounterParams(**cfg["params"]))
    return sum(counter.update(k * R.STEP_S, float(v), bool(np.isfinite(v))) is not None for k, v in enumerate(values))


def main() -> None:
    R = load_reference()
    catalog = json.loads((BUNDLE / "catalog_v1.json").read_text())
    policy = json.loads((BUNDLE / "policy_mvp_v1.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    clips = [recording(R, f"exercise-{ex}", ex, catalog, policy) for ex in sorted(catalog)]
    clips += [
        recording(R, "small-range-01", "01", catalog, policy, scale=0.6),
        recording(R, "too-fast-09", "09", catalog, policy, speed=3.2),
        recording(R, "walk-in-01", "01", catalog, policy, walk_in=True),
        recording(R, "out-of-frame-01", "01", catalog, policy, away=(LEAD_S + 15.0, LEAD_S + 17.5)),
    ]
    for clip in clips:
        (OUT / f"{clip['id']}.json").write_text(json.dumps(clip, separators=(",", ":")) + "\n")
        print(f"{clip['id']:16s} {clip['description']:62s} reference count {reference_count(R, clip, catalog, policy)}")


if __name__ == "__main__":
    main()
