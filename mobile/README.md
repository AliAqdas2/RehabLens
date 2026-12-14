# RehabLens MVP model bundle (`final_mp_v1`, contract `mvp_tasks_v1`)

This README is for the app developer. It covers which model files there are, what goes in and comes out of them, and how to check that the phone matches Python. It doesn't cover the app itself, which hasn't been built yet. The phone checks, calibration and the locked test are deferred (Stage 11).

**App plans:** native Android. See [PLAN.md](PLAN.md), [ARCHITECTURE.md](ARCHITECTURE.md) and [TESTING.md](TESTING.md).

**Status:** MVP development artifact. It was trained on the 16 train subjects only and evaluated by subject-grouped cross-validation inside that set. It has not been calibrated or tested on held-out subjects, and it is not a clinical device. It never says whether form is "correct".

## 1. Where the files are

The bundle is produced on Modal and is tracked in git at `artifacts/final_mp_v1/`. It is the only tracked folder under `artifacts/`; everything else there stays gitignored.

| File | What it is |
|---|---|
| `pose_landmarker_full.task` | The frozen MediaPipe Tasks PoseLandmarker that the models were trained on. It is never retrained. |
| `recognizer.tflite` | Exercise, side and posture recognizer (causal temporal network, 64-step window). |
| `angle.tflite` | Joint angle with q05/q50/q95. A residual network: geometry plus a learned correction, 16-step window. |
| `feature_spec.json` | The full input/output contract: feature layout, column indices, IDs, landmarker options and hashes. |
| `feature_scaling.json` | Feature means and standard deviations. Already applied inside both `.tflite` files, so don't normalize again. |
| `catalog_v1.json` | Exercise ID → name, target angle kind, side, posture and angle route. Which exercises show the angle is `ANGLE_SHOWN` in `reference_inference.py` (§4). |
| `policy_mvp_v1.json` | Rep counter parameters per exercise, typical ranges, cue thresholds and capability labels. |
| `cue_text_v1.json` | Text of the user-facing cues. None of it says "correct form". |
| `final_mp_v1.json` | Run IDs, selection, dev metrics summary, hashes, and the TFLite-vs-Python check. |
| `reference_inference.py` | Pure-Python (numpy) reference: features, both models, decision rule, counter and cues. |
| `golden/golden_v1.npz` + `.json` | Golden test vectors: a synthetic landmark sequence, its features, model windows and expected outputs. |
| `*_weights.npz`, `*_arch.json` | Weights used by the reference script. `*_checkpoint_weights.npz` are the raw training checkpoints. |
| `SHA256SUMS` | SHA-256 of every file in the bundle. |

## 2. MediaPipe (pinned, must match exactly)

- SDK `mediapipe==0.10.32` (Python) and `com.google.mediapipe:tasks-vision:0.10.32` (Android), Tasks `PoseLandmarker`, model `pose_landmarker_full.task` (float16, v1). The bundle was retrained on 0.10.32 landmarks. 0.10.32 is the first release that is on both PyPI and Maven and ships 16 KB-aligned Android libraries; 0.10.18 crashes on Android 15+ devices that use 16 KB memory pages.
- LiteRT `com.google.ai.edge.litert:litert:1.4.0` (16 KB-aligned on all ABIs).
- Model SHA-256: `5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1` (9,398,198 bytes).
  Source: `https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task`
- Options:
  - `VIDEO` running mode, `num_poses=1`, detection, presence and tracking confidence `0.5`, no segmentation masks, CPU.
  - Timestamps are strictly increasing, in milliseconds.
  - Input is upright, unmirrored RGB. Don't mirror the front camera before MediaPipe.
- Use **world landmarks** (meters) and **visibility** for all 33 landmarks.
  - Don't scale them, clamp them or fill in missing joints.
  - If no pose is detected, the frame is a "not detected" row (§3).
- Lite and Heavy are not supported by these models, and the variants must not be mixed.

**Vertical "up":** the model assumes `(0, -1, 0)` in MediaPipe's world frame. This only holds when the phone is level and upright. The app must check the accelerometer and abstain (show no angle) when the phone is tilted. The tilt threshold is not set yet; it's a Stage 11 item.

## 3. Inputs

The time base is **15 Hz**. Sample one pose result every 1/15 s, using the nearest camera frame. The models see a causal history of the most recent steps.

### Recognizer: `features` float32 `[1, 64, 77]`
Each row is one step:

| Columns | Content |
|---|---|
| 0–56 | World xyz of 19 landmarks `(0, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32)` minus the hip midpoint `(lm23+lm24)/2`, as x,y,z per landmark in that order. Meters. |
| 57–75 | Visibility of the same 19 landmarks. |
| 76 | 1 if a pose was detected, else 0. |

- A "not detected" step is all zeros.
- Before 64 steps of history exist, pad at the start with all-zero rows.

Outputs:
- `class_probs [1,16]`, for exercises `01`…`16` in order;
- `side_probs [1,2]`, for `left`, `right`;
- `posture_probs [1,3]`, for `seated`, `supine`, `standing`.

### Angle model: `features` float32 `[1, 16, 17]`
The route says which joint chain to measure. There are 6 routes, in this order:
0. knee, left
1. knee, right
2. thigh, left
3. thigh, right
4. upper arm, left
5. upper arm, right

The route comes from the stable recognized exercise, via `catalog_v1.json`.

Joints `(j0, j1, j2)` are landmarks `(23,25,27)` or `(24,26,28)` for legs, and `(11,13,15)` or `(12,14,16)` for arms. Here `L = |j0-j1| + |j2-j1|`.

| Columns | Content |
|---|---|
| 0–2 | `(j0 - j1) / L` |
| 3–5 | `(j2 - j1) / L` |
| 6–8 | Visibility of j0, j1, j2 |
| 9 | Geometry angle in degrees (package convention, §5) |
| 10–15 | Route one-hot |
| 16 | 1 if valid, else 0 |

- A step is invalid if there's no detection, a bone is shorter than 0.02 m, or the chain is shorter than 0.05 m. An invalid step is all zeros except the route one-hot.
- Pad missing history the same way.

Output: `quantiles [1,3]`, the q05, q50 and q95 of the angle in absolute degrees. Use q50 as the estimate and q05–q95 as the interval.

`reference_inference.py` (`rec_features`, `route_features`) is the exact definition. If this table and the code disagree, the code wins.

## 4. Decision rule, counting and cues

- **Stable exercise:** the top class must have probability ≥ 0.6 for 15 steps in a row (1 s). Until then, and whenever the probability is low, the app abstains. Recognition takes about 5 s to settle on a new exercise.
- **Rep counter:** rule-based, not trained, with per-exercise parameters in `policy_mvp_v1.json`.
  - For `01–09` and `13`, it runs on the q50 angle.
  - For `10–12` and `14–16`, it uses arm azimuth or wrist-circle signals.
  - Capability labels per exercise are in the policy file. "Unvalidated, protocol-checked" means at least 70% of train clips counted exactly 4 reps, the number in the documented recording protocol. The protocol is an instruction, not a per-clip label, and no human counted the reps. "Experimental" means it failed that check. Counter thresholds and typical ranges come from MediaPipe signals only; OptiTrack is used only as training labels for the angle model.
- **Cues** are measurement tips only:
  - range below typical (in the MediaPipe recordings of train subjects) or below a user-set goal;
  - incomplete return;
  - rep too fast;
  - poor tracking;
  - wrong side or exercise.

  Torso lean and shoulder shrug are experimental tips. Stay silent when tracking or recognition is uncertain.
- **Angle shown** only for `01–09` and `13`. For `10–12` and `14–16` it's diagnostic only, with no range cues.

## 5. Angle convention

Metrics and model outputs use the dataset (package) convention:

| Target | Package convention |
|---|---|
| `knee_angle` | Interior angle at the knee (≈180° straight) |
| `thigh_elevation_vs_vertical` | Hip→knee vs vertical up (0° = up, 180° = down) |
| `upper_arm_elevation_vs_vertical` | Shoulder→elbow vs vertical up (0° = up, 180° = down) |

For display, the app may convert to clinical-style angles:
- **Knee flexion** = 180 − interior angle.
- **Shoulder flexion/abduction** = 180 − upper-arm elevation.
- **Leg raise** = 90 − thigh elevation, for a supine leg raise, where 180° (pointing down) maps to −90°. Check the sign for each exercise against `catalog_v1.json` before showing it.

Apply the conversion to q05/q50/q95 alike. Because the conversion flips the sign, the interval bounds swap.

## 6. Minimal load-and-run (Python)

```python
import numpy as np, tensorflow as tf   # or tflite_runtime / ai_edge_litert
import reference_inference as R

rec = tf.lite.Interpreter("artifacts/final_mp_v1/recognizer.tflite"); rec.allocate_tensors()
ang = tf.lite.Interpreter("artifacts/final_mp_v1/angle.tflite"); ang.allocate_tensors()

def run(interp, x):
    interp.set_tensor(interp.get_input_details()[0]["index"], x.astype(np.float32))
    interp.invoke()
    return {d["name"]: interp.get_tensor(d["index"]) for d in interp.get_output_details()}

# per 15 Hz step: world (33,3) meters, vis (33,), detected bool -> feature rows
rec_hist = np.zeros((64, R.F_REC), np.float32)
ang_hist = np.stack([R.route_features(np.zeros((33, 3)), np.zeros(33), False, 0)] * 16)

def step(world, vis, detected, route_idx):
    global rec_hist, ang_hist
    rec_hist = np.vstack([rec_hist[1:], R.rec_features(world, vis, detected)])
    ang_hist = np.vstack([ang_hist[1:], R.route_features(world, vis, detected, route_idx)])
    probs = run(rec, rec_hist[None])          # class_probs / side_probs / posture_probs
    q05_q50_q95 = run(ang, ang_hist[None])    # quantiles, degrees
    return probs, q05_q50_q95
```

If the route changes, clear the angle history, since the one-hot column changes. On Android, use the TFLite Interpreter with the same `[1, T, F]` float32 input. Both models use only builtin ops (listed in `feature_spec.json`), so no Flex delegate is needed.

## 7. Checking the phone against Python

```bash
python artifacts/final_mp_v1/reference_inference.py --bundle artifacts/final_mp_v1
```

This recomputes the golden vectors and prints `ok` with the worst differences. The tolerances are: features 1e-5, probabilities 1e-4, and angle 0.01°.

To check the phone:
1. Feed `golden/golden_v1.npz` → `rec_windows` and `ang_windows` into the phone's TFLite.
2. Compare the results with `rec_class_probs`, `rec_side_probs`, `rec_posture_probs` and `ang_q`, using the same tolerances.
3. Compute features on the phone from `world`, `vis` and `detected`, and compare them with `rec_features` and `ang_features`.

The golden sequence is synthetic, so it contains no participant data.

## 8. Known limitations (dev metrics, train-subject cross-validation)

All numbers are out-of-fold on train subjects only. The full table is in `documentation/mediapipe_results_v1.md` §B.

- **Recognition:** about 89% clip accuracy over 16 exercises, and about 90% correct side and posture route. It takes about 5 s to settle.
- **Angle:** the learned model has about 7.3° mean absolute error against OptiTrack, compared with about 10.4° for plain geometry.
  - Its q05–q95 interval covers the truth about 80% of the time, not the nominal 90%: it is too narrow.
  - It has not been recalibrated, because calibration subjects are off-limits until Stage 11.
- **Rep counter:** Experimental for every exercise.
  - On the raw angle trace it counts the protocol's 4 reps in 68% of clips.
  - Gated by recognition, as deployed, that drops to 5.5% (mean 2.2 reps), most likely because reps before recognition settles are missed.
- **Cues:** only descriptive firing rates exist, with no independent reference. "Too fast" fires about 1.6 times per minute.
- **Timing:** MediaPipe angles trail OptiTrack by about 0.2 s, which is most likely VIDEO-mode smoothing. Labels were not shifted.
- **Untested conditions:** tested only on the dataset's 5 fixed camera views and 25 fps videos. Phone latency, the tilt threshold and real-world lighting are untested.
