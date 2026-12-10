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

## B. MVP phone pipeline (Stages 10–13) — pending

MVP scope, not a clinical release. [Stage 10](../plans/STAGE_10_MEDIAPIPE_TRAINING.md)
develops recognition and the predicted-route angle on MediaPipe Tasks world
landmarks for all exercises `01`–`16` and every view `cam0`–`cam4`, using train
subjects only. Geometry is a matched control.
[Stage 12](../plans/STAGE_12_REP_COUNTER_AND_CUES.md) adds a rule-based rep
counter and measurement cues, checked against the same rules on OptiTrack
traces (reference-checked, not human-verified). No form verdict is produced:
the [metadata audit](./dataset_inventory.md) found no form ratings or rep events.

[Stage 11](../plans/STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md) owns export, device
parity, calibration and the single locked test, and assigns each capability
Validated / Unvalidated / Experimental. Development aggregates (train subjects,
out-of-fold) will be added here. No Tasks accuracy, counting agreement or phone
latency has been established yet.
