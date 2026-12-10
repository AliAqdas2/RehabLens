# Stage 13 — Minimal Android demo app (MVP)

**Status:** **Deferred (2026-12-13).** The app is out of scope for now; `mobile/README.md` documents the model bundle for a later app build.
**Depends on:** [Stage 11](./STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md) `mobile/android/core`. The final build needs the frozen `final_mp_v1` bundle and the capability registry.
**Can start early:** a shell with the stock landmarker, the tilt gate and a geometry-only overlay can be built in P1, before any trained head exists (see [master plan §9](./MASTER_PLAN.md)).
**Data and compute:** no dataset media, no Modal spend. Development uses only the developer's own live camera. Nothing is recorded or stored.

---

## 1. Objective

A single-screen Android app that shows, live, on the reference device:
- the detected exercise, side and posture (or "Detecting…" / "Not sure");
- the angle with its interval;
- the rep count;
- measurement cues.

Every output carries the status from the capability registry. This is a demo of the MVP, not a medical device. It never judges form as correct or incorrect.

## 2. Screens and behavior

**Live screen**

| Element | Content |
| --- | --- |
| Camera preview | Mirrored preview only, with a skeleton overlay. Analysis runs on the unmirrored upright frame (Stage 11 `core`). |
| Level indicator | From the accelerometer. When tilt > `T`: "Level your phone". Elevation outputs are hidden, knee outputs continue. |
| Exercise | Stable prediction with a status badge, or "Detecting…" / "Not sure". Never the assigned exercise substituted for the prediction. |
| Angle | `q50` with interval, e.g. "72° (65–79°)", for shown exercises (`01`–`09`, `13`) only. Hidden when abstaining. Diagnostic-only angles appear only in the debug overlay. |
| Reps | Count with the label "reference-checked, not human-verified" in the info sheet. Hidden for exercises where counting is disabled. |
| Cue banner | Highest-priority cue from the Stage 12 policy and `cue_text_v1.yaml`. Experimental tips are prefixed "Tip (experimental)". |
| Session summary | Reps, per-rep peak range with interval, cues shown. Kept in memory only and cleared on exit. |

**Settings**
- Optional assigned exercise. This enables the wrong side/exercise cue only. Routing always uses the prediction.
- Optional range-of-motion goal per shown exercise.
- Experimental tips toggle (default off).
- Debug overlay: diagnostic angles, fps, latency, tilt, route probabilities.

**Info sheet**
- What each status means:
  - Validated, with what it was validated against;
  - Unvalidated (reference-checked, not human-verified);
  - Experimental.
- The one tested device.
- The level-phone requirement.
- Setup guidance based on the Stage 11 per-camera results: distance, height and which side of the body faces the camera.
- "Not a medical device; does not assess whether you are doing an exercise correctly."

## 3. Display convention

Metrics stay in the package convention (Stage 10 §3.3). The screen uses the convention chosen in open question Q1. Default if unanswered:

| Target | Display |
| --- | --- |
| Knee | Flexion = 180° − interior angle |
| Shoulder flexion (`09`, `13`) | 180° − elevation |
| Straight-leg raise (`03`, `07`) | 90° − thigh elevation |

The conversion is a fixed, unit-tested function. Goals are entered and compared in display units, and converted once.

## 4. Rules

- Outputs and their visibility come only from `capability_registry_mvp_v1.yaml`. A disabled capability is hidden, not grayed with a number.
- No network permission, no analytics, no frame or landmark storage, no export.
- The `.task` and `.tflite` files are side-loaded into app-private storage from a local build step. They are gitignored and the app checks their SHA-256 against `final_mp_v1.yaml` at startup.
- The UI must not change numbers. A file replay through the app produces the same output log as the Stage 11 harness.

## 5. Acceptance

- [ ] On the reference device, with the UI running, the Stage 11 §4.3 budget still holds (≥ 15 fps, p95 ≤ 100 ms over 5 min).
- [ ] Replay output log identical to the harness.
- [ ] Banned-words test passes on all on-screen strings (Stage 12 §4.3).
- [ ] Registry-driven visibility tested: a disabled capability never renders.
- [ ] Tilt gate hides elevation outputs and shows "Level your phone".
- [ ] Manual demo checklist (developer only, nothing recorded): each shown exercise performed live; detection, angle, count and one cue observed. Results noted as a demo, not as evidence.
- [ ] `README` section with build steps that keep binaries out of Git.

## 6. Files

| Path | Action |
| --- | --- |
| `mobile/android/app` | Create (depends on `core`) |
| `mobile/android/app/src/test` | Unit tests: display conversion, registry visibility, banned words |
| `documentation/demo_app.md` | Create: build, side-loading, limitations |

## 7. Execution log

_Empty. Filled after authorization._
