#!/usr/bin/env python3
"""Regenerate the Android `:core` test resources from the frozen model bundle.

Writes mobile/android/core/src/test/resources/final_mp_v1/:
  golden_compact.json     subset of golden/golden_v1.json used by GoldenParityTest.kt
  synthetic_expected.json Python-reference results for the synthetic cases in GoldenParityTest.kt
  catalog_v1.json, cue_text_v1.json, feature_spec.json, final_mp_v1.json, policy_mvp_v1.json (copies)

Everything is computed with the bundle's own reference_inference.py (no dataset access).
Usage (from repo root):  ml/.venv/bin/python -I ml/scripts/make_android_test_resources.py
"""

from __future__ import annotations

import importlib.util
import json
import math
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BUNDLE = REPO / "artifacts" / "final_mp_v1"
OUT = REPO / "mobile" / "android" / "core" / "src" / "test" / "resources" / "final_mp_v1"
COMPACT_KEYS = ("route", "exercise_for_counter", "world", "vis", "detected", "rec_features", "ang_features",
                "q50_trace", "counter_events")
COPIES = ("catalog_v1.json", "cue_text_v1.json", "feature_spec.json", "final_mp_v1.json", "policy_mvp_v1.json")


def load_reference():
    spec = importlib.util.spec_from_file_location("reference_inference", BUNDLE / "reference_inference.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["reference_inference"] = mod
    spec.loader.exec_module(mod)
    return mod


def synthetic_expected(R) -> dict:
    """Mirror of the synthetic cases in GoldenParityTest.kt, computed with the Python reference."""
    p = R.CounterParams(a_min=20.0, h=10.0)
    step = R.STEP_S

    four, n, t = R.RepCounter(p), 0, 0.0
    for _ in range(4):
        for i in range(30):
            n += four.update(t, 180.0 - 90.0 * (i + 1) / 30.0) is not None
            t += step
        for i in range(30):
            n += four.update(t, 90.0 + 90.0 * (i + 1) / 30.0) is not None
            t += step

    hold = R.RepCounter(p)
    n_hold = sum(hold.update(i * step, 180.0) is not None for i in range(90))

    jitter = R.RepCounter(p)
    n_jit = sum(jitter.update(i * step, 180.0 + 5.0 * math.sin(float(i))) is not None for i in range(90))

    part, n_part = R.RepCounter(p), 0
    for i in range(8):
        n_part += part.update(i * step, 180.0 - 40.0 * (i + 1) / 8.0) is not None
    for i in range(8):
        n_part += part.update((8 + i) * step, 140.0 + 40.0 * (i + 1) / 8.0) is not None

    gap, n_gap = R.RepCounter(p), 0
    for i in range(20):
        n_gap += gap.update(i * step, 180.0 - 3.0 * i) is not None
    for i in range(20):
        n_gap += gap.update((20 + i) * step, float("nan"), False) is not None
    for i in range(40):
        v = 180.0 - 90.0 * i / 20.0 if i < 20 else 90.0 + 90.0 * (i - 20) / 20.0
        n_gap += gap.update((40 + i) * step, v) is not None

    circle = R.CircleCounter()
    n_c = sum(circle.update(i * step, (i * 6.5) % 360.0, 0.5) is not None for i in range(180))

    import numpy as np
    d = R.StableDecider()
    decider = []
    for probs in [(0.7, 0.2, 0.1)] * 20 + [(0.2, 0.7, 0.1)] * 20 + [(0.3, 0.3, 0.4)] * 20:
        decider.append(d.update(np.asarray(probs)))
    return {"four_reps_count": int(n), "hold_count": int(n_hold), "jitter_count": int(n_jit),
            "partial_count": int(n_part), "gap_count": int(n_gap), "circle_count": int(n_c), "decider": decider}


def main() -> None:
    R = load_reference()
    golden = json.loads((BUNDLE / "golden" / "golden_v1.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "golden_compact.json").write_text(json.dumps({k: golden[k] for k in COMPACT_KEYS}))
    (OUT / "synthetic_expected.json").write_text(json.dumps(synthetic_expected(R), indent=2))
    for name in COPIES:
        shutil.copy(BUNDLE / name, OUT / name)
    print(f"wrote {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
