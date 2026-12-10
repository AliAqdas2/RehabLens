#!/usr/bin/env python3
"""
RehabLens MVP reference implementation (contract ``mvp_tasks_v1``).

Standalone, numpy-only. This single file is the source of truth for:

* the per-frame feature contract computed from MediaPipe Tasks PoseLandmarker
  outputs (world landmarks in meters, visibility, detection flag);
* the numpy forward pass of the exported recognition and angle heads;
* the stable-decision rule, rule-based rep counters and measurement cues.

Training imports it, and it is shipped next to the TFLite files so an app
developer can reproduce phone outputs in Python. It never reads dataset files.

Angle convention (package convention, used for all metrics):
  knee_angle                       interior angle at the knee (~180 deg straight)
  thigh_elevation_vs_vertical      hip->knee vs vertical up (0 = up, 180 = down)
  upper_arm_elevation_vs_vertical  shoulder->elbow vs vertical up (0 = up, 180 = down)
Vertical up in the MediaPipe world frame is fixed to (0, -1, 0) (y points down);
valid only with a level camera (decision U1; the phone gates on its accelerometer).

Usage (golden-vector check):
  python reference_inference.py --bundle artifacts/final_mp_v1
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

CONTRACT_VERSION = "mvp_tasks_v1"

# ---------------------------------------------------------------- catalog ids
EXERCISES: tuple[str, ...] = tuple(f"{i:02d}" for i in range(1, 17))
SIDES: tuple[str, ...] = ("left", "right")
POSTURES: tuple[str, ...] = ("seated", "supine", "standing")
KINDS: tuple[str, ...] = (
    "knee_angle",
    "thigh_elevation_vs_vertical",
    "upper_arm_elevation_vs_vertical",
)
# Route = (target kind, anatomical side). Angle routing needs only the route.
ROUTES: tuple[tuple[str, str], ...] = tuple((k, s) for k in KINDS for s in SIDES)
KIND_CHAIN = {
    "knee_angle": "lower",
    "thigh_elevation_vs_vertical": "lower",
    "upper_arm_elevation_vs_vertical": "upper",
}
# MediaPipe BlazePose indices (anatomical side of the person, unmirrored input).
CHAIN_IDX = {
    ("lower", "left"): (23, 25, 27),
    ("lower", "right"): (24, 26, 28),
    ("upper", "left"): (11, 13, 15),
    ("upper", "right"): (12, 14, 16),
}
# Exercises whose angle is shown to the user; others are diagnostic only.
ANGLE_SHOWN: tuple[str, ...] = ("01", "02", "03", "04", "05", "06", "07", "08", "09", "13")
SECONDARY_COUNTER = {  # exercise -> secondary signal used for rep counting
    "10": "upper_arm_azimuth",
    "14": "upper_arm_azimuth",
    "11": "forearm_azimuth",
    "15": "forearm_azimuth",
    "12": "wrist_circle",
    "16": "wrist_circle",
}

UP = np.asarray([0.0, -1.0, 0.0], dtype=np.float64)

# ---------------------------------------------------------------- time base
TIME_BASE_HZ = 15.0
STEP_S = 1.0 / TIME_BASE_HZ

# ---------------------------------------------------------------- features
REC_LANDMARKS: tuple[int, ...] = (
    0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32,
)
N_REC_LM = len(REC_LANDMARKS)
# [world xyz (hip-mid centered) x 19] + [visibility x 19] + [detected]
F_REC = N_REC_LM * 3 + N_REC_LM + 1
REC_VALID_COL = F_REC - 1

# [u0 xyz, u2 xyz] + [vis j0,j1,j2] + [geometry deg] + [route one-hot x 6] + [valid]
F_ANG = 6 + 3 + 1 + len(ROUTES) + 1
ANG_GEOM_COL = 9
ANG_ROUTE_COLS = tuple(range(10, 10 + len(ROUTES)))
ANG_VALID_COL = F_ANG - 1
MIN_CHAIN_LEN_M = 0.05
MIN_BONE_M = 0.02


def _unit(v: np.ndarray) -> np.ndarray | None:
    n = float(np.linalg.norm(v))
    if not math.isfinite(n) or n < 1e-9:
        return None
    return v / n


def interior_angle_deg(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    u, w = _unit(a - b), _unit(c - b)
    if u is None or w is None:
        return float("nan")
    return float(np.degrees(np.arccos(np.clip(float(np.dot(u, w)), -1.0, 1.0))))


def elevation_deg(proximal: np.ndarray, distal: np.ndarray, up: np.ndarray = UP) -> float:
    u = _unit(distal - proximal)
    if u is None:
        return float("nan")
    return float(np.degrees(np.arccos(np.clip(float(np.dot(u, up)), -1.0, 1.0))))


def target_angle_deg(j0: np.ndarray, j1: np.ndarray, j2: np.ndarray, kind: str,
                     up: np.ndarray = UP) -> float:
    """Package-convention target from (proximal, middle, distal) joints."""
    if kind == "knee_angle":
        return interior_angle_deg(j0, j1, j2)
    return elevation_deg(j0, j1, up)


def rec_features(world: np.ndarray, vis: np.ndarray, detected: bool) -> np.ndarray:
    """Recognition features for one frame. world: (33, 3) meters; vis: (33,)."""
    out = np.zeros(F_REC, dtype=np.float32)
    if not detected:
        return out
    world = np.asarray(world, dtype=np.float64)
    hip_mid = 0.5 * (world[23] + world[24])
    pts = world[list(REC_LANDMARKS)] - hip_mid
    if not np.isfinite(pts).all():
        return out
    out[: N_REC_LM * 3] = pts.reshape(-1)
    out[N_REC_LM * 3 : N_REC_LM * 4] = np.asarray(vis, dtype=np.float64)[list(REC_LANDMARKS)]
    out[REC_VALID_COL] = 1.0
    return out


def route_features(world: np.ndarray, vis: np.ndarray, detected: bool,
                   route_idx: int) -> np.ndarray:
    """Angle-head features for one frame and one candidate route."""
    out = np.zeros(F_ANG, dtype=np.float32)
    out[ANG_ROUTE_COLS[route_idx]] = 1.0
    if not detected:
        return out
    kind, side = ROUTES[route_idx]
    i0, i1, i2 = CHAIN_IDX[(KIND_CHAIN[kind], side)]
    world = np.asarray(world, dtype=np.float64)
    j0, j1, j2 = world[i0], world[i1], world[i2]
    b0, b2 = float(np.linalg.norm(j0 - j1)), float(np.linalg.norm(j2 - j1))
    if not (math.isfinite(b0) and math.isfinite(b2)):
        return out
    if b0 < MIN_BONE_M or b2 < MIN_BONE_M or (b0 + b2) < MIN_CHAIN_LEN_M:
        return out
    geom = target_angle_deg(j0, j1, j2, kind)
    if not math.isfinite(geom):
        return out
    scale = b0 + b2
    out[0:3] = (j0 - j1) / scale
    out[3:6] = (j2 - j1) / scale
    v = np.asarray(vis, dtype=np.float64)
    out[6:9] = (v[i0], v[i1], v[i2])
    out[ANG_GEOM_COL] = geom
    out[ANG_VALID_COL] = 1.0
    return out


def time_base_frame_indices(n_frames: int, fps: float) -> np.ndarray:
    """Source frame index for each 15 Hz step (nearest frame, causal-safe)."""
    if n_frames <= 0 or fps <= 0:
        return np.zeros(0, dtype=np.int64)
    duration = (n_frames - 1) / fps
    n_steps = int(math.floor(duration * TIME_BASE_HZ)) + 1
    idx = np.rint(np.arange(n_steps) * fps / TIME_BASE_HZ).astype(np.int64)
    return idx[idx < n_frames]


# ---------------------------------------------------------------- secondary signals
def horizontal_azimuth(vec: np.ndarray, up: np.ndarray = UP) -> tuple[float, float]:
    """(azimuth deg about vertical, horizontal fraction of |vec|)."""
    n = float(np.linalg.norm(vec))
    if not math.isfinite(n) or n < 1e-9:
        return float("nan"), 0.0
    h = vec - float(np.dot(vec, up)) * up
    # basis of the horizontal plane for up = (0, -1, 0): x and z axes
    az = math.degrees(math.atan2(float(h[2]), float(h[0])))
    return az, float(np.linalg.norm(h)) / n


def secondary_signal(kind: str, shoulder: np.ndarray, elbow: np.ndarray,
                     wrist: np.ndarray, up: np.ndarray = UP) -> tuple[float, float]:
    if kind == "upper_arm_azimuth":
        return horizontal_azimuth(elbow - shoulder, up)
    if kind == "forearm_azimuth":
        return horizontal_azimuth(wrist - elbow, up)
    if kind == "wrist_circle":
        return horizontal_azimuth(wrist - shoulder, up)
    raise ValueError(kind)


def unwrap_deg(values: np.ndarray) -> np.ndarray:
    out = np.array(values, dtype=np.float64)
    finite = np.isfinite(out)
    if finite.sum() > 1:
        out[finite] = np.degrees(np.unwrap(np.radians(out[finite])))
    return out


# ---------------------------------------------------------------- numpy forward
def softplus(x: np.ndarray) -> np.ndarray:
    return np.maximum(x, 0.0) + np.log1p(np.exp(-np.abs(x)))


def _causal_conv(x: np.ndarray, w: np.ndarray, b: np.ndarray, dilation: int) -> np.ndarray:
    """x: (T, Cin); w: (Cout, Cin, k) torch layout; returns (T, Cout)."""
    t_len = x.shape[0]
    k = w.shape[2]
    pad = dilation * (k - 1)
    xp = np.concatenate([np.zeros((pad, x.shape[1]), dtype=x.dtype), x], axis=0)
    y = np.broadcast_to(b, (t_len, w.shape[0])).astype(np.float64).copy()
    for j in range(k):
        y += xp[j * dilation : j * dilation + t_len] @ w[:, :, j].T
    return y


def _normalize(x: np.ndarray, mean: np.ndarray, std: np.ndarray, valid_col: int) -> np.ndarray:
    z = (x.astype(np.float64) - mean) / std
    return z * x[:, valid_col : valid_col + 1].astype(np.float64)


def _softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def _tcn_trunk(z: np.ndarray, W: dict[str, np.ndarray], dilations: list[int]) -> np.ndarray:
    h = np.maximum(z @ W["inp.w"][:, :, 0].T + W["inp.b"], 0.0)
    for i, d in enumerate(dilations):
        h = h + np.maximum(_causal_conv(h, W[f"blocks.{i}.w"], W[f"blocks.{i}.b"], d), 0.0)
    return h


def rec_forward(W: dict[str, np.ndarray], arch: dict[str, Any], window: np.ndarray) -> dict[str, np.ndarray]:
    """window: (W_rec, F_REC) raw features, oldest first. Returns probabilities."""
    z = _normalize(window, W["norm.mean"], W["norm.std"], REC_VALID_COL)
    h = _tcn_trunk(z, W, arch["dilations"])
    pooled = np.concatenate([h.mean(axis=0), h[-1]])
    return {
        "class_probs": _softmax(pooled @ W["head_cls.w"].T + W["head_cls.b"]),
        "side_probs": _softmax(pooled @ W["head_side.w"].T + W["head_side.b"]),
        "posture_probs": _softmax(pooled @ W["head_post.w"].T + W["head_post.b"]),
    }


def angle_forward(W: dict[str, np.ndarray], arch: dict[str, Any], window: np.ndarray) -> np.ndarray:
    """window: (W_ang, F_ANG) raw features for one route. Returns [q05, q50, q95] deg."""
    z = _normalize(window, W["norm.mean"], W["norm.std"], ANG_VALID_COL)
    if arch["type"] == "angle_mlp":
        h = z[-1]
        for i in range(arch["n_hidden"]):
            h = np.maximum(h @ W[f"mlp.{i}.w"].T + W[f"mlp.{i}.b"], 0.0)
    else:
        h = _tcn_trunk(z, W, arch["dilations"])[-1]
    o = h @ W["head.w"].T + W["head.b"]
    scale = float(arch["out_scale"])
    if arch.get("residual", True):
        q50 = float(window[-1, ANG_GEOM_COL]) + scale * o[0]
    else:
        q50 = float(arch["out_center"]) + scale * o[0]
    q05 = q50 - scale * softplus(o[1])
    q95 = q50 + scale * softplus(o[2])
    return np.asarray([q05, q50, q95], dtype=np.float64)


def load_head(npz_path: Path, arch_path: Path) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    with np.load(npz_path) as data:
        W = {k: data[k].astype(np.float64) for k in data.files}
    return W, json.loads(Path(arch_path).read_text())


# ---------------------------------------------------------------- decisions
@dataclass
class StableDecider:
    """Stable label when one label holds prob >= p_min for dwell_steps in a row."""

    p_min: float = 0.6
    dwell_steps: int = 15
    stable: int | None = None
    _cand: int | None = None
    _run: int = 0
    _low: int = 0

    def reset(self) -> None:
        self.stable, self._cand, self._run, self._low = None, None, 0, 0

    def update(self, probs: np.ndarray | None) -> int | None:
        if probs is None:
            self._low += 1
            self._cand, self._run = None, 0
            if self._low >= self.dwell_steps:
                self.stable = None
            return self.stable
        top = int(np.argmax(probs))
        if float(probs[top]) < self.p_min:
            self._low += 1
            self._cand, self._run = None, 0
            if self._low >= self.dwell_steps:
                self.stable = None
            return self.stable
        self._low = 0
        if top == self._cand:
            self._run += 1
        else:
            self._cand, self._run = top, 1
        if self._run >= self.dwell_steps:
            self.stable = top
        return self.stable


def route_probs_from_class(class_probs: np.ndarray, ex_route: list[int]) -> np.ndarray:
    out = np.zeros(len(ROUTES), dtype=np.float64)
    for ci, ri in enumerate(ex_route):
        out[ri] += class_probs[ci]
    return out


# ---------------------------------------------------------------- rep counters
@dataclass
class CounterParams:
    a_min: float          # minimum excursion from baseline to start a rep (signal units)
    h: float              # reversal hysteresis (signal units)
    r_ret: float = 0.35   # rep completes when back within r_ret * excursion of baseline
    min_rep_s: float = 0.8
    refractory_s: float = 0.3
    max_gap_s: float = 1.0
    ema_alpha: float = 0.4
    baseline_drift: float = 0.005  # per-step rest drift; must be slow vs a rep (0.005 at 15 Hz ~ 13 s)


@dataclass
class RepEvent:
    t_start: float
    t_peak: float
    t_end: float
    baseline: float
    peak: float
    end_value: float
    direction: int
    complete_return: bool
    peak_lo: float = float("nan")
    peak_hi: float = float("nan")
    end_lo: float = float("nan")
    end_hi: float = float("nan")

    @property
    def duration(self) -> float:
        return self.t_end - self.t_start

    @property
    def excursion(self) -> float:
        return (self.peak - self.baseline) * self.direction


class RepCounter:
    """Causal hysteresis cycle counter over a scalar signal.

    States: READY -> OUTBOUND (excursion >= a_min) -> RETURN (reversal >= h)
    -> count when back within r_ret * excursion of baseline. A renewed outbound
    movement before returning counts the rep with ``complete_return=False``.
    Gaps longer than max_gap_s cancel the open cycle and reset the baseline.
    """

    def __init__(self, params: CounterParams):
        self.p = params
        self.reset()
        self.direction = 0

    def reset(self) -> None:
        self.state = "READY"
        self.s: float | None = None
        self.baseline: float | None = None
        self.peak = self.trough = 0.0
        self.t_start = self.t_peak = self.t_trough = 0.0
        self.peak_band = (float("nan"), float("nan"))
        self.trough_band = (float("nan"), float("nan"))
        self.gap = 0.0
        self.last_count_t = -1e9

    def _emit(self, t_end: float, end_value: float, end_band: tuple[float, float],
              complete: bool) -> RepEvent | None:
        ok = (t_end - self.t_start) >= self.p.min_rep_s and (t_end - self.last_count_t) >= self.p.refractory_s
        ev = None
        if ok:
            ev = RepEvent(self.t_start, self.t_peak, t_end, float(self.baseline), self.peak,
                          end_value, self.direction, complete,
                          self.peak_band[0], self.peak_band[1], end_band[0], end_band[1])
            self.last_count_t = t_end
        return ev

    def update(self, t: float, value: float, valid: bool = True,
               band: tuple[float, float] | None = None) -> RepEvent | None:
        if not valid or not math.isfinite(value):
            self.gap += STEP_S
            if self.gap > self.p.max_gap_s:
                d = self.direction
                self.reset()
                self.direction = d
            return None
        self.gap = 0.0
        band = band if band is not None else (value, value)
        a = self.p.ema_alpha
        self.s = value if self.s is None else a * value + (1 - a) * self.s
        s = self.s
        # interval follows the smoothed value with the raw interval half-widths
        b = (s - (value - band[0]), s + (band[1] - value))
        if self.baseline is None:
            self.baseline = s
            return None
        if self.state == "READY":
            dev = s - self.baseline
            if self.direction == 0 and abs(dev) >= self.p.a_min:
                self.direction = 1 if dev > 0 else -1
            if self.direction != 0 and dev * self.direction >= self.p.a_min:
                self.state, self.peak, self.t_peak, self.peak_band = "OUTBOUND", s, t, b
                self.t_start = t
            elif abs(dev) < self.p.a_min:
                k = self.p.baseline_drift  # slow rest drift; a fast drift chases the rep and never counts
                self.baseline = (1 - k) * self.baseline + k * s
            return None
        d = self.direction
        if self.state == "OUTBOUND":
            if (s - self.peak) * d > 0:
                self.peak, self.t_peak, self.peak_band = s, t, b
            elif (self.peak - s) * d >= self.p.h:
                self.state, self.trough, self.t_trough, self.trough_band = "RETURN", s, t, b
            return None
        # RETURN
        if (s - self.peak) * d > 0:
            self.state, self.peak, self.t_peak, self.peak_band = "OUTBOUND", s, t, b
            return None
        if (self.trough - s) * d > 0:
            self.trough, self.t_trough, self.trough_band = s, t, b
        excursion = (self.peak - self.baseline) * d
        if (s - self.baseline) * d <= self.p.r_ret * excursion:
            ev = self._emit(t, s, b, True)
            self.state = "READY"  # keep the rest baseline; only the slow drift moves it
            return ev
        if (s - self.trough) * d >= self.p.h:
            ev = self._emit(self.t_trough, self.trough, self.trough_band, False)
            self.state, self.peak, self.t_peak, self.peak_band = "OUTBOUND", s, t, b
            self.t_start = self.t_trough
            return ev
        return None


class CircleCounter:
    """Counts full 360-degree circles of an azimuth signal (pendulum)."""

    def __init__(self, min_radius: float = 0.25, min_rep_s: float = 0.8, max_gap_s: float = 1.0):
        self.min_radius, self.min_rep_s, self.max_gap_s = min_radius, min_rep_s, max_gap_s
        self.reset()

    def reset(self) -> None:
        self.prev: float | None = None
        self.cum = 0.0
        self.cum_last = 0.0
        self.t_last = 0.0
        self.gap = 0.0

    def update(self, t: float, az: float, radius: float, valid: bool = True) -> RepEvent | None:
        if not valid or not math.isfinite(az) or radius < self.min_radius:
            self.gap += STEP_S
            if self.gap > self.max_gap_s:
                self.reset()
                self.t_last = t
            return None
        self.gap = 0.0
        if self.prev is None:
            self.prev, self.t_last = az, t
            return None
        delta = (az - self.prev + 180.0) % 360.0 - 180.0
        self.prev = az
        self.cum += delta
        if abs(self.cum - self.cum_last) >= 360.0:
            ev = None
            if t - self.t_last >= self.min_rep_s:
                ev = RepEvent(self.t_last, t, t, 0.0, 360.0, 0.0, 1, True)
            self.cum_last += 360.0 * np.sign(self.cum - self.cum_last)
            self.t_last = t
            return ev
        return None


# ---------------------------------------------------------------- cues
CUE_PRIORITY = (
    "poor_tracking",
    "wrong_side",
    "wrong_exercise",
    "below_goal",
    "goal_reached",
    "incomplete_return",
    "below_typical",
    "too_fast",
    "tip_torso_lean",
    "tip_shoulder_shrug",
)
EXPERIMENTAL_CUES = ("tip_torso_lean", "tip_shoulder_shrug")


def excursion_interval(ev: RepEvent) -> tuple[float, float]:
    """Range-of-motion interval for one rep from the peak interval."""
    if not (math.isfinite(ev.peak_lo) and math.isfinite(ev.peak_hi)):
        x = ev.excursion
        return x, x
    a = (ev.peak_lo - ev.baseline) * ev.direction
    b = (ev.peak_hi - ev.baseline) * ev.direction
    return min(a, b), max(a, b)


def return_residual_interval(ev: RepEvent) -> tuple[float, float]:
    if not (math.isfinite(ev.end_lo) and math.isfinite(ev.end_hi)):
        x = (ev.end_value - ev.baseline) * ev.direction
        return x, x
    a = (ev.end_lo - ev.baseline) * ev.direction
    b = (ev.end_hi - ev.baseline) * ev.direction
    return min(a, b), max(a, b)


def rep_cues(ev: RepEvent, exercise: str, policy: dict[str, Any],
             goal_excursion: float | None = None) -> list[str]:
    """Measurement cues for one completed rep. Silent when an interval straddles a threshold."""
    cues: list[str] = []
    bands = policy["typical"].get(exercise)
    if exercise in ANGLE_SHOWN and bands is not None:
        lo, hi = excursion_interval(ev)
        if goal_excursion is not None:
            if hi < goal_excursion:
                cues.append("below_goal")
            elif lo >= goal_excursion:
                cues.append("goal_reached")
        elif hi < bands["excursion_p10"]:
            cues.append("below_typical")
        r_lo, _ = return_residual_interval(ev)
        if r_lo > policy["incomplete_return_frac"] * max(ev.excursion, 1e-6):
            cues.append("incomplete_return")
    if bands is not None and ev.duration < bands["duration_p5"]:
        cues.append("too_fast")
    return cues


SIDE_TWIN = {  # same movement, opposite side (verified against the catalog at preflight)
    "01": "05", "02": "06", "03": "07", "04": "08", "09": "13", "10": "14", "11": "15", "12": "16",
}
SIDE_TWIN.update({v: k for k, v in list(SIDE_TWIN.items())})


def mismatch_cue(stable_ex: int | None, assigned_ex: str | None) -> str | None:
    """Wrong side / wrong exercise vs an optional assignment. Silent without both."""
    if stable_ex is None or not assigned_ex:
        return None
    pred = EXERCISES[stable_ex]
    if pred == assigned_ex:
        return None
    return "wrong_side" if SIDE_TWIN.get(assigned_ex) == pred else "wrong_exercise"


def poor_tracking(detected_recent: np.ndarray, chain_vis_recent: np.ndarray,
                  policy: dict[str, Any]) -> bool:
    """True when detection is missing for >= 1 s or chain visibility is low."""
    n = int(policy["poor_tracking_window_steps"])
    det = np.asarray(detected_recent[-n:], dtype=bool)
    vis = np.asarray(chain_vis_recent[-n:], dtype=np.float64)
    if det.size and (~det).all():
        return True
    good = vis[det] if det.any() else vis
    return bool(good.size and float(np.median(good)) < policy["min_chain_visibility"])


def trunk_lean_deg(world: np.ndarray) -> float:
    hip_mid = 0.5 * (world[23] + world[24])
    sh_mid = 0.5 * (world[11] + world[12])
    return elevation_deg(hip_mid, sh_mid)


def shrug_ratio(world: np.ndarray, side: str) -> float:
    """Vertical shoulder-to-ear distance divided by shoulder width."""
    ear, sh = (7, 11) if side == "left" else (8, 12)
    width = float(np.linalg.norm(world[11] - world[12]))
    if width < 1e-6:
        return float("nan")
    return float(np.dot(world[ear] - world[sh], UP)) / width


@dataclass
class CueArbiter:
    """One cue at a time by priority, with per-cue cooldown."""

    cooldown_s: float = 10.0
    last: dict[str, float] = field(default_factory=dict)

    def pick(self, t: float, candidates: list[str], experimental_enabled: bool = False) -> str | None:
        for cue in CUE_PRIORITY:
            if cue not in candidates:
                continue
            if cue in EXPERIMENTAL_CUES and not experimental_enabled:
                continue
            if t - self.last.get(cue, -1e9) < self.cooldown_s:
                continue
            self.last[cue] = t
            return cue
        return None


# ---------------------------------------------------------------- golden check
def run_golden(bundle: Path, tol_prob: float = 1e-4, tol_deg: float = 0.01) -> dict[str, Any]:
    bundle = Path(bundle)
    rec_W, rec_arch = load_head(bundle / "recognizer_weights.npz", bundle / "recognizer_arch.json")
    ang_W, ang_arch = load_head(bundle / "angle_weights.npz", bundle / "angle_arch.json")
    g = np.load(bundle / "golden" / "golden_v1.npz")
    worst = {"rec_prob": 0.0, "angle_deg": 0.0, "features": 0.0}
    # features from raw landmarks
    for i in range(g["world"].shape[0]):
        fr = rec_features(g["world"][i], g["vis"][i], bool(g["detected"][i]))
        fa = route_features(g["world"][i], g["vis"][i], bool(g["detected"][i]), int(g["route"]))
        worst["features"] = max(worst["features"], float(np.abs(fr - g["rec_features"][i]).max()),
                                float(np.abs(fa - g["ang_features"][i]).max()))
    for i in range(g["rec_windows"].shape[0]):
        out = rec_forward(rec_W, rec_arch, g["rec_windows"][i])
        diff = max(float(np.abs(out["class_probs"] - g["rec_class_probs"][i]).max()),
                   float(np.abs(out["side_probs"] - g["rec_side_probs"][i]).max()),
                   float(np.abs(out["posture_probs"] - g["rec_posture_probs"][i]).max()))
        worst["rec_prob"] = max(worst["rec_prob"], diff)
    for i in range(g["ang_windows"].shape[0]):
        q = angle_forward(ang_W, ang_arch, g["ang_windows"][i])
        worst["angle_deg"] = max(worst["angle_deg"], float(np.abs(q - g["ang_q"][i]).max()))
    ok = worst["rec_prob"] <= tol_prob and worst["angle_deg"] <= tol_deg and worst["features"] <= 1e-5
    return {"ok": bool(ok), "worst_abs_diff": worst}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--bundle", required=True, help="Path to artifacts/final_mp_v1")
    args = parser.parse_args()
    print(json.dumps(run_golden(Path(args.bundle)), indent=2))


if __name__ == "__main__":
    main()
