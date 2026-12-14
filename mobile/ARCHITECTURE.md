# RehabLens Android MVP — architecture

How the app is put together. The phases are in [PLAN.md](PLAN.md), the model contract is in [README.md](README.md), and checking is in [TESTING.md](TESTING.md).

The source of truth for every calculation is `reference_inference.py` in the bundle. If this document and that file disagree, the file wins.

---

## 1. Modules

| Module | Contains | Depends on Android? |
|---|---|---|
| `:core` | Pure Kotlin: feature maths, ring buffers, the stable decider, route lookup, rep and circle counters, cue rules and arbiter, the angle display conversion, and loading the policy, catalog and cue files. | No. It runs and is tested on the JVM. |
| `:ml` | Thin wrappers: `PoseEngine` around MediaPipe PoseLandmarker, and `RecognizerModel` / `AngleModel` around the LiteRT interpreters. | Yes |
| `:app` | CameraX, the accelerometer, the session pipeline, the Compose UI, settings and text-to-speech. | Yes |

Keeping all the logic in `:core` means the same golden tests run on a laptop with no phone, and the phone only adds camera and model execution.

## 2. Bundle assets

- The bundle files are copied from `artifacts/final_mp_v1/` into `app/src/main/assets/final_mp_v1/` by a Gradle task. That task checks every file against `SHA256SUMS` and fails the build on any mismatch.
- The bundle is tracked in git at `artifacts/final_mp_v1/`. The copied assets folder is generated, so it stays gitignored to avoid a second copy.
- At start-up, the app reads `final_mp_v1.json`, `feature_spec.json`, `catalog_v1.json`, `policy_mvp_v1.json` and `cue_text_v1.json`.
  - It refuses to run if the contract is not `mvp_tasks_v1`, or if the landmarker file hash doesn't match `feature_spec.json`.
- Thresholds, counter settings, typical ranges, cue text and capability labels all come from these files, never from constants in code. A new bundle therefore needs no code change.

## 3. Per-frame pipeline

All analysis runs on one background thread in this order, so the result is the same on every run.

1. **Camera frame (CameraX ImageAnalysis).**
   - Use the RGBA_8888 output and the "keep only latest" back-pressure strategy.
   - Rotate the frame to upright using the frame's rotation info. Do not mirror it. Front-camera analysis frames are not mirrored by CameraX; only the preview is.
2. **Pose (MediaPipe PoseLandmarker).**
   - Use **VIDEO** running mode, called synchronously with `detectForVideo` and the frame timestamp in ms, which must be strictly increasing.
   - Options as in `feature_spec.json`: 1 pose, detection, presence and tracking confidence 0.5, no segmentation, CPU delegate by default.
   - Create a new landmarker when a session starts, as training did per clip.
   - Run it on **every** camera frame, not only the 15 Hz samples, because MediaPipe tracking expects continuous frames. Training ran it on every frame of 25 fps video.
3. **15 Hz sampler.** Every 1/15 s (66.7 ms), take the most recent pose result as that step's sample. If no pose was detected, the step is a "not detected" row.
4. **Feature rows (in `:core`, using doubles for the maths and float32 for the model input):**
   - **Recognition row (77 values):** 19 world landmarks minus the hip midpoint, their visibility, and the detected flag.
   - **Angle row (17 values) for the current route:** the two normalised bone vectors, three visibilities, the geometry angle, the route one-hot and the valid flag.
5. **Ring buffers.**
   - The recognition buffer holds 64 rows. The angle buffer holds 16 rows for the current route.
   - Before the history fills, pad with "not detected" rows: zeros, except that angle padding keeps the route one-hot.
   - When the route changes, clear the angle buffer.
6. **Recognizer (LiteRT)**, every step: input `[1,64,77]`, outputs class, side and posture probabilities.
7. **Stable decider.**
   - The top class becomes the stable exercise after it holds probability ≥ 0.6 for 15 steps in a row (about 1 s).
   - After 15 low-confidence steps the stable exercise is cleared and the app shows "Not sure".
8. **Route lookup.** The stable exercise gives the joint chain via `catalog_v1.json`, for example `01` → knee, left.
9. **Angle model (LiteRT)**, every step while a route is active: input `[1,16,17]`, output q05, q50 and q95 in package degrees.
10. **Gates.** The app abstains from showing an angle when:
    - tilt is over the threshold;
    - the angle row is invalid;
    - chain visibility is below the policy minimum;
    - the poor-tracking rule fires.
11. **Rep counter.** It is fed one value per step from the policy's method for that exercise:
    - for `01–09` and `13`, the q50 angle;
    - for `10/14` and `11/15`, the arm or forearm azimuth;
    - for `12/16`, the wrist-circle signal.

    Reset it when the stable exercise changes or after a gap longer than `max_gap_s`.
12. **Cues.** After each counted rep, evaluate the rep cues (range vs typical or goal, incomplete return, too fast). Each step, evaluate poor tracking and wrong side or exercise. The arbiter shows at most one cue, applies a 10 s cooldown per cue, and stays silent when uncertain.
13. **UI state.** Publish one immutable snapshot per step (exercise, angle, reps, cue, debug values) to the Compose UI through a `StateFlow`.

## 4. Sensors and the "up" direction

- **Up vector:** `(0, -1, 0)` in MediaPipe world coordinates, taken as given, decision U1.
- **Tilt check:** the accelerometer, via the gravity sensor, measures how far the phone is from level and upright in its current orientation. Over the threshold (30°, PLAN §7), measured from upright portrait:
  - hide angles and elevation-based outputs;
  - show "Please level your phone";
  - pause range cues.

  Recognition keeps running.

## 5. Display conversion (UI only)

The models and logs use package degrees. The UI converts as described in README §5:
- **Knee flexion** = 180 − interior angle.
- **Shoulder flexion/abduction** = 180 − elevation.
- **Leg raise** = 90 − thigh elevation.

Convert q05, q50 and q95 the same way. Because the conversion flips the sign, the interval bounds swap. Goals are entered in display units and converted once.

## 6. Threading and performance

| Thread | Work |
|---|---|
| Main | Compose UI and the preview |
| Analysis (single thread) | Steps 1–12 in order |
| TTS | Spoken cues, if enabled |

- **Budget:** the pose rate must be at least 15 Hz sustained, with a target of 25–30 Hz.
  - Our models cost under 1 ms per step; MediaPipe Full is the main cost.
  - Target under 150 ms from a camera frame to the UI update, not counting MediaPipe's built-in smoothing delay of about 0.2 s.
- **Delegates:** start with the CPU delegate for MediaPipe and LiteRT, which matches training. Try the GPU only after the CPU vs GPU check in TESTING.md §4.
- **Memory:** the models total about 10 MB. Reuse the LiteRT input and output buffers, and don't allocate per frame.

## 7. Privacy

- No INTERNET permission.
- Camera frames are processed in memory and discarded.
- The session summary lives in memory and is cleared on exit.
- No analytics, logs of landmarks, or screenshots taken automatically.

## 8. Package layout (suggested)

```
mobile/android/
  settings.gradle.kts, build.gradle.kts
  core/  src/main/kotlin/.../{features,decision,counter,cues,display,bundle}/
         src/test/kotlin/...        (golden + unit tests)
  ml/    src/main/kotlin/.../{PoseEngine, RecognizerModel, AngleModel}
  app/   src/main/kotlin/.../{camera, sensors, session, ui, settings}/
         src/main/assets/final_mp_v1/   (generated, gitignored)
```
