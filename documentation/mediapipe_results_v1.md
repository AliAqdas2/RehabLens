# MediaPipe results — legacy diagnostic complete, Tasks training pending

Redacted aggregates only. This file tracks Stage 10 phone-path work. The GT2D
lab freeze `configs/final_v1.yaml` is unchanged and is **not** a mobile candidate.

## A. Legacy 2D diagnostic (2026-12-13) — not shippable

First Stage 10 pass used `mp.solutions.pose`, complexity 0, image-pixel joints,
exercises `01/04/05/09/13` only, Volume cache `artifacts/mediapipe/` (132/132 CSVs).
That contract does **not** match MediaPipe Tasks Pose Landmarker + world landmarks.
Numbers below are diagnostic context only. **Do not export or promote for the app.**

| Artifact | Feature | Test MAE (°) | Notes |
| --- | --- | ---: | --- |
| Geometric MP 2D | legacy CSV | 15.399 | No learning |
| Frame MLP | legacy CSV | 14.694 | Baseline suite |
| Frame GBR | legacy CSV | 13.912 | Baseline suite |
| `temporal_mp_v1` (w32, h64) | legacy CSV | 13.452 | RMSE 20.564; cal/test windows 13559/23928 |

GT2D `final_v1` reported **7.135°** on the same five exercise IDs, using lab
coordinates and a different set of valid windows. Neither run measures Tasks
Pose Landmarker accuracy or establishes a phone accuracy ceiling.

Selective@0.8 on this legacy run did not improve risk MAE (13.781° vs 13.452°
full coverage). Volume metrics: `metrics/temporal_mp_v1/evaluation_mp_v1.json`.

## B. MVP phone pipeline — development results (`final_mp_v1`, 2026-12-14)

MVP scope, not a clinical release. Every number below is **out-of-fold on the 16 train subjects**,
using 4 subject-grouped folds. Calibration and test subjects were never read. Stage 11 work is deferred:
device parity, calibration and the single locked test. So no capability is Validated, and none of these
numbers is a held-out result.

**Setup**
- **Pose:** MediaPipe Tasks `PoseLandmarker` Full (`pose_landmarker_full.task`, sha256 `5134a3aa…`),
  `mediapipe==0.10.32`, VIDEO mode, world landmarks.
  - Full was chosen over Lite on a 2-subject train probe: geometry error 9.8° vs 12.7°, detection 99.3% vs 99.7%.
  - 0.10.32 replaced 0.10.18, whose Android library is not 16 KB-aligned. Everything was re-extracted and retrained on 0.10.32.
  - Results on the two versions agree within 0.1° and 0.3 percentage points.
- **Data:** 1,280 clips (16 subjects × 16 exercises × 5 cameras) and 610,531 steps at 15 Hz.
  - 547,025 steps have an OptiTrack angle label. Clips without p3d (90 clips, from 18 sessions × 5 cameras) are used for recognition only.
  - No exercise × camera cell has fewer than 3 subjects.
- **Models:**
  - Recognizer: causal TCN, 64 steps, 57,109 parameters.
  - Angle: causal residual TCN (geometry + learned correction), 16 steps, 13,091 parameters, q05/q50/q95.
  - Both export to TFLite with builtin ops only, and match the numpy reference (largest differences 2e-6 for probabilities and 0.001° for angles).
- **Cost:** about $7 of Modal compute in total, including the first 0.10.18 run.

**Recognition** (clip level, abstain counts as a miss; 3 seeds)
- **Clip accuracy across 16 exercises:** 88.6–89.4%. The 32-step variant scored 86.7%.
- **Side and posture route correct (when decided):** 90.0–90.6%.
- **Median time to the first stable decision:** 5.1 s.

**Angle** (mean absolute error vs OptiTrack, macro over exercises)

| Method | All exercises | Shown exercises (`01–09`, `13`) | q05–q95 coverage |
|---|---|---|---|
| Plain MediaPipe geometry | 10.37° | 10.81° | 0.90 |
| Frame MLP | 8.15° | 8.29° | 0.87 |
| Residual TCN, 8 steps | 7.37° | 7.04° | 0.82 |
| **Residual TCN, 16 steps (selected)** | **7.25°** (7.33°, 7.34° other seeds) | **6.86°** | **0.80** |

- The learned model beats geometry on every exercise and every camera.
- **Weakness:** its interval is too narrow, covering 0.80 against a nominal 0.90. It is not recalibrated, because calibration subjects are reserved for Stage 11.
- MediaPipe angles trail OptiTrack by about 0.2 s (likely VIDEO-mode smoothing). Labels were not shifted.

**Rep counter** (rule-based; option A, MediaPipe signals only)
- **Method:** thresholds come from MediaPipe signal ranges of fold-train subjects. Counts are compared with the documented 4-repetition protocol, which is an instruction, not a per-clip label.
- **On the angle trace without waiting for recognition** ("true route"): exactly 4 in 67.6% of clips, within ±1 in 79.3%, mean 3.59.
- **As deployed** (counts only after recognition is stable): exactly 4 in only 5.5% of clips, within ±1 in 63.1%, mean 2.15. The most common count is 3, and 340 clips count 0.
  - **Likely cause:** the counter misses reps before the ~5 s recognition delay, and gets no counts when recognition never settles. This has not been confirmed.
- **Status:** all 16 exercises are **Experimental**. The check needs ≥ 0.70 exact.

**Cues** (descriptive only; no independent reference exists)
- **Firing rates per minute:** below typical 0.52, incomplete return 0.15, too fast 1.64.
- **Wrong side or exercise,** checked with simulated assignments against the clip labels:
  - a side swap is flagged 88.6% of the time;
  - another exercise is flagged 99.8% of the time;
  - with the true assignment it falsely fires 11.4% of the time.
- **Poor-tracking flag:** it fires on 0.7% of steps, where the angle error is 11.9° vs 7.1° on unflagged steps.

The bundle, contract and app guide are in [`mobile/README.md`](../mobile/README.md).
