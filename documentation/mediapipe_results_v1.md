# MediaPipe results — Stage 10 (in progress)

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

Vs GT2D `final_v1` test MAE **7.135°** on the same five-exercise subset: MediaPipe
legacy 2D is ~1.9× worse, as expected for a phone front-end vs OptiTrack-aligned
lab joints.

Selective@0.8 on this legacy run did not improve risk MAE (13.781° vs 13.452°
full coverage). Volume metrics: `metrics/temporal_mp_v1/evaluation_mp_v1.json`.

## B. Phone contract (revised Stage 10) — pending

Per `plans/STAGE_10_MEDIAPIPE_TRAINING.md` (revision):

- Landmarker: MediaPipe Tasks `PoseLandmarker` (lite vs full probe).
- Features: world xyz + normalized image xy + visibility; `angle_mp3d`.
- Exercises: full catalog `01`–`16` and every `exercise_targets.json` angle kind.
- Models: geometric 3D first; residual w≤16, h≤32 only if cal MAE improves ≥ 0.5°.
- Cache: `artifacts/mediapipe_tasks/<lite|full>/` (legacy `artifacts/mediapipe/` untouched).

Results for section B will replace the shipping narrative once extraction, selection,
and the locked test complete.
