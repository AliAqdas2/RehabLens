# RehabLens Android MVP — testing and parity

How to check that the phone gives the same results as Python, and what to measure on the device. The phases are in [PLAN.md](PLAN.md) and the modules in [ARCHITECTURE.md](ARCHITECTURE.md).

No dataset videos are copied to the phone; that option was dropped. Live testing uses only the developer's own camera, and nothing is recorded.

---

## 1. Reference

- **Python reference:** `artifacts/final_mp_v1/reference_inference.py`. Run it with `--bundle artifacts/final_mp_v1`; it must print `"ok": true`.
- **Golden vectors:** `golden/golden_v1.npz` and `golden/golden_v1.json`. They contain a synthetic landmark sequence (no participant data), its feature rows, model input windows, expected model outputs, and the counter events and cues on that sequence.
- **Tolerances:** features 1e-5, probabilities 1e-4, angle 0.01°.

## 2. JVM tests (`:core`, M1, no phone)

| Test | Pass condition |
|---|---|
| Recognition features from `world`, `vis` and `detected` | Match `rec_features` within 1e-5 |
| Angle features for the golden route | Match `ang_features` within 1e-5 |
| Padding rows, and clearing on route change | Same rows as the reference `make_window` |
| Stable decider on scripted probabilities (switch, low-confidence run, recovery) | Same stable label per step as Python |
| Rep counter on the golden q50 trace | Same events (start, peak, end, complete-return) and the same cues as `counter_events` |
| Counter on synthetic traces: 4 clean reps, a hold, jitter below threshold, a partial rep, a gap over `max_gap_s` | 4 / 0 / 0 / 0 / reset, as the Python counter gives |
| Circle counter on a synthetic 3-circle trace | 3 |
| Display conversion | Knee 180→0, 90→90. Shoulder elevation 180→0. Leg raise thigh 180→−90. Interval bounds swap. |
| Bundle loader | Rejects a wrong contract, a wrong `.task` hash or a missing file |

Extra synthetic cases can be produced with the Python reference. Add them to the test resources, never by hand-computing expected values.

## 3. On-device model parity (M3)

A debug-only screen that:
1. loads `golden_v1.json`;
2. runs every `rec_windows[i]` through `recognizer.tflite` and every `ang_windows[i]` through `angle.tflite` with the phone's LiteRT;
3. reports the worst difference against `rec_*_probs` and `ang_q`.

Pass: probabilities within 1e-4 and angle within 0.01°. Run it on the CPU delegate, and again on the GPU delegate if the GPU will be used.

## 4. Pose parity on the phone (M5)

The golden vectors start from landmarks, so they don't test MediaPipe itself. On the device:
- **Version check:** the app logs the MediaPipe Tasks version and the `.task` SHA-256 at start-up, and they must match `feature_spec.json`.
- **CPU vs GPU delegate:** feed the same short live session through both delegates. Do this by buffering frames in memory only, for a few seconds, and discarding them afterwards. Compare world landmarks and geometry angles. If the median angle difference is above about 1°, keep the CPU delegate.
- **Frame rate sensitivity:** check that recognition and angle stay stable at the phone's real pose rate. Training used 25 fps video sampled at 15 Hz.

## 5. Device measurements (M5)

Record these in `mobile/DEVICE_REPORT.md` for the one test phone:

| Measure | Target |
|---|---|
| Sustained pose rate (fps) | ≥ 15, ideally 25–30 |
| MediaPipe time per frame (median, p95) | Report |
| Our two models per step (median) | ≤ a few ms |
| Frame-to-UI latency (median, p95) | < 150 ms, plus MediaPipe smoothing |
| 10-minute session: fps drop from heat, battery used | Report |
| Memory (peak) | Report |
| Time to first stable exercise | Report (about 5 s expected) |

Developer self-checks, noted as pass, fail or comments without recording video:
- all 16 exercises are recognized;
- side switching;
- the tilt warning;
- walking out of frame (the app must go silent);
- poor lighting;
- the front and rear cameras.

## 6. What these tests don't show

- They do not show real-world accuracy for other people. The dev metrics come from train-subject cross-validation only (README §8).
- They do not validate rep counts or cues against human counts. Those keep their **Experimental** or **Unvalidated** labels.
- Calibration and the locked test are Stage 11 work and are deferred.
