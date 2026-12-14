# RehabLens Android MVP — plan

**Status:** In progress. Android project lives in `mobile/android/`. M0–M4 code is in; M5 device measurements are not.
**Stack:** Native Android: Kotlin, CameraX, MediaPipe Tasks Vision, LiteRT (TFLite) and Jetpack Compose.
**Inputs:** the model bundle `artifacts/final_mp_v1/`, described in [README.md](README.md).
**Related docs:**
- [ARCHITECTURE.md](ARCHITECTURE.md): modules, data flow and threading.
- [TESTING.md](TESTING.md): checking the phone against Python, and device checks.
- The older demo-app stage plan, [plans/STAGE_13_DEMO_APP.md](../plans/STAGE_13_DEMO_APP.md), covers the same screens. This folder is the working plan for the build.

---

## 1. Goal

A single-screen Android app that runs on the phone only, from one camera, and shows live:
- the recognized exercise (1 of 16), side and posture, or "Detecting…" / "Not sure";
- the joint angle with its range, for exercises `01–09` and `13`;
- the rep count;
- short measurement tips.

It is an MVP demo. It is not a medical device and never says a movement is "correct".

## 2. Scope

**In scope**
- One tested phone: a recent mid-range Android phone. "Supported" means that phone only.
- Live camera analysis on the device. No network, no account, no recording, no storage of video or landmarks.
- The frozen bundle: MediaPipe `pose_landmarker_full.task`, `recognizer.tflite`, `angle.tflite`, and the policy, catalog and cue-text files.
- A debug overlay: fps, latency, tilt, class probabilities and diagnostic angles.

**Out of scope for the MVP**
- iOS.
- Cloud features, user accounts and history across sessions.
- Retraining or changing the models.
- A "correct/incorrect form" verdict.
- Manual exercise selection as a fallback when recognition abstains. You decided "not now".
- Calibration, the locked test and clinical claims. These are deferred to Stage 11.

## 3. How it works (summary)

```
Camera (CameraX) ──► MediaPipe PoseLandmarker (frozen .task, VIDEO mode)
                        │  33 world landmarks (m) + visibility, every camera frame
                        ▼
                 15 Hz sampler ──► feature rows (same maths as reference_inference.py)
                        │
         ┌──────────────┴───────────────┐
         ▼                              ▼
 recognizer.tflite [1,64,77]     angle.tflite [1,16,17] (route from stable exercise)
         │                              │
 stable decision (p≥0.6, 1 s)    q05 / q50 / q95 degrees
         └──────────────┬───────────────┘
                        ▼
        rep counter + cues (rules from policy_mvp_v1.json)
                        ▼
        Compose UI: skeleton, exercise, angle, reps, tip
```

The details are in [ARCHITECTURE.md](ARCHITECTURE.md).

## 4. Phases

Each phase ends with a check that must pass before the next phase starts.

| Phase | Work | Done when |
|---|---|---|
| **M0 Project setup** | Gradle project with modules `:core`, `:ml`, `:app`. Pin MediaPipe Tasks Vision `0.10.32` and LiteRT `1.4.0` (both ship 16 KB-aligned native libraries; 0.10.18 crashed on 16 KB page devices). Add a script that copies the bundle from `artifacts/final_mp_v1/` into app assets and checks `SHA256SUMS`. The copied assets are generated and stay gitignored; the source bundle is tracked in git. | **Done.** `:app:assembleDebug` succeeds; hash mismatch fails `syncFinalMpBundle`. |
| **M1 Core logic (no camera)** | Port `reference_inference.py` to pure Kotlin in `:core`: features, the stable decider, the route lookup, the rep counter, the circle counter, cues and the angle display conversion. | JVM unit tests pass against `golden_v1.json` ([TESTING.md](TESTING.md) §2). |
| **M2 Camera + pose** | CameraX preview and analysis, PoseLandmarker in VIDEO mode, skeleton overlay, accelerometer tilt gate, and fps/latency in the debug overlay. | The skeleton tracks the developer live. Sustained pose rate is at least 15 Hz on the phone. Tilt warning works. |
| **M3 Models on device** | LiteRT runs both models. Ring buffers at 15 Hz, recognition plus the stable decision, and angle routing. Add a debug "run golden" button that feeds the golden windows through the phone's LiteRT. | On-device golden check passes. Exercise and angle appear live. |
| **M4 Counter + cues + UI** | Rep counter, cue arbiter with cooldown, cue text, an optional goal setting, a session summary held in memory only, and an info sheet showing capability labels. Tips may optionally be spoken with text-to-speech. | All UI elements in §5 work. Silent when tracking or recognition is uncertain. |
| **M5 Device check** | Measure on the one phone: frame rate, latency, thermal behaviour over 10 minutes, and memory. Compare CPU and GPU delegates. Developer self-tests live; nothing is recorded. | Numbers recorded in `mobile/DEVICE_REPORT.md`, with the known issues listed. |
| **M6 Package** | Release-signed APK, plus a short user guide covering setup, phone position and what the labels mean. | APK runs on the test phone from a clean install. |

M0–M1 need no phone. M2 onward needs the test phone.

## 5. Screen

**Live screen**
- **Camera preview:** mirrored for the user's comfort if the front camera is used, with the skeleton overlay. Analysis always uses the unmirrored frame.
- **Level indicator:** "Please level your phone" when tilt is over the threshold. Angles are hidden while it shows.
- **Exercise:** the stable prediction, side and posture, or "Detecting…" / "Not sure".
- **Angle:** for `01–09` and `13` only, in the clinical display convention (README §5), for example "Knee flexion 88° (81–95°)".
- **Reps:** the count, with its capability label (currently **Experimental** for all exercises).
- **Tip banner:** one cue at a time, from `cue_text_v1.json`, with a 10 s cooldown per cue. Experimental tips (torso lean, shoulder shrug) are off by default.

**Settings:** optional goal per exercise, experimental tips on/off, front or rear camera, and the debug overlay.

**Info sheet:**
- what Validated, Unvalidated and Experimental mean;
- the tested phone;
- the level-phone requirement;
- "Not a medical device; does not judge whether you are doing an exercise correctly."

## 6. Rules the app must keep

- **Pose source:** only the bundled `pose_landmarker_full.task`. Never Lite or Heavy, and never a different MediaPipe version without re-running the parity checks.
- **Preprocessing:** same as training. Upright, unmirrored RGB, no resizing beyond what MediaPipe does itself. World landmarks are not scaled, clamped or filled in.
- **Up direction:** "up" is `(0, -1, 0)` in MediaPipe's world frame, and is only valid with a level phone. When the phone is tilted, the app abstains from showing angles.
- **Recognition:** routing uses the recognized exercise, never a guess.
- **Cues:** they are tips from measurements. Never say "correct form". Stay silent when uncertain.
- **Privacy:** no video, frames or landmarks leave the phone or are saved. The app does not request the INTERNET permission.
- **Bundle files:** the frozen bundle is tracked in git at `artifacts/final_mp_v1/`. Change it only by re-exporting it, and then update `SHA256SUMS`.

## 7. Open decisions (for the project owner)

1. **OptiTrack use: decided, option A (2026-12-14).** OptiTrack is used only as training labels for the angle model. Counter thresholds and "typical range" bands come from MediaPipe signals of train subjects, and the counter is checked against the documented 4-rep protocol. The app reads all of this from `policy_mvp_v1.json`, so no app code depends on it.
2. **Tilt threshold: decided, 30° (2026-12-14).** Angles hide when the phone leans more than 30° from upright portrait. Knee angles are not affected by tilt, but elevation angles (thigh, upper arm) can be off by up to the tilt angle, because the models assume "up" is the phone's vertical. A gravity-based correction is a possible later improvement.
3. **Orientation: decided, portrait (2026-12-14).** Rear camera by default, with front-camera switching in the app. Preview and analysis both use 4:3, and the preview box matches the analysis frame, so the skeleton lines up with the video.
4. **Minimum Android version.** Suggest Android 8.0 (API 26) or newer.
5. **Spoken cues.** On or off by default.
6. **Test phone model.** Which exact phone counts as "the tested device".

## 8. Risks

| Risk | Mitigation |
|---|---|
| The phone can't run MediaPipe Full at 25–30 fps. | Measure in M2. Try the GPU delegate (check parity first). The minimum is 15 Hz, because tracking quality drops at lower rates. |
| The GPU delegate gives slightly different landmarks from the CPU used in training. | Compare CPU and GPU in M5 (TESTING.md §4). Default to CPU if differences matter. |
| LIVE_STREAM mode drops frames differently from training. | Use VIDEO mode synchronously on the analysis thread, as in training. |
| Real users and phone cameras differ from the dataset. | Labels stay honest (Experimental or Unvalidated). Real-world validation is Stage 11. |
| Rep counter undercounts (currently Experimental). | The app reads counter settings from the policy file, so an improved bundle drops in without code changes. |
