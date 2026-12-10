# Stage 11 — MediaPipe Mobile Freeze and Export

**Status:** Planned · not started  
**Authorization required:** Yes  
**Depends on:** Stage 10 completed under the revised phone contract (Tasks landmarker, world landmarks, calibration-selected winner)

---

## 1. Objective

Freeze the Stage 10 winner so the phone runs the **same landmarker file, the same feature function, and the same angle head** that produced the reported metrics. The frozen model covers exercises **`01`–`16` and every angle target** those exercises use. Export the smallest runtime that preserves that accuracy.

## 2. What this stage ships

```text
camera frame
  → Pose Landmarker VIDEO  (pinned .task, lite or full from Stage 10)
  → world xyz + normalized xy + visibility   (mediapipe_feats.py)
  → angle for that exercise’s target kind
       knee_angle | thigh_elevation_vs_vertical | upper_arm_elevation_vs_vertical
  → optional residual δ, ŷ = angle + δ  (only if Stage 10 promoted it)
  → abstain or show degrees
```

The head is one model. Assigned exercise selects chain, side, posture, and which angle formula runs. Knee bends (`01`, `02`, `04`, `05`, `06`, `08`), straight-leg raises (`03`, `07`), and upper-limb movements (`09`–`16`, including standing) are all in the freeze. A build that only embeds `01, 04, 05, 09, 13` is not `final_mp_v1`.

GT2D `final_v1` stays documented as the lab baseline. It is not bundled in the app.

## 3. Scope

**In scope**

- `configs/final_mp_v1.yaml` distinct from `configs/final_v1.yaml`, with exercises `01`–`16` and every target kind from `exercise_targets.json`.
- Locked evaluation of that id (calibration thresholds, one test readout).
- Runtime artifact:
  - Geometric-only winner: no neural net. The contract is the angle function.
  - Residual winner: **TFLite float32** primary (float16 only after a numeric parity check). ONNX secondary, for desktop parity, under gitignored `artifacts/final_mp_v1/`.
- `documentation/mobile_inference_contract.md` matched line-for-line to the feature code.
- `documentation/evaluation_report_final_mp.md`.
- Short updates to `documentation/REPRODUCTION.md` and `documentation/LIMITATIONS.md` for the MediaPipe path.
- A fixture parity check: Tasks landmarks → shared feature code → angle within **0.1°** of the training row for the same frame.

**Out of scope**

- React Native screens, navigation, clinician dashboard.
- Retraining, changing the landmarker, or retuning thresholds after the test readout.
- Quantizing to int8 unless float TFLite already misses a stated CPU budget (the regressor is tiny; pose dominates).
- Shipping `pose_landmarker_heavy` or the GT2D checkpoint.
- A freeze, report, or phone contract that omits any exercise `01`–`16` or any of `knee_angle`, `thigh_elevation_vs_vertical`, `upper_arm_elevation_vs_vertical`.

## 4. Technical approach

1. Copy the Stage 10 winner into `final_mp_v1` only after calibration selection is closed on the full catalog. Record landmarker file name, SHA-256, MediaPipe version, window, hidden, whether the head is geometric or residual, the exercise list `01`–`16`, and the target kind per id.
2. Run a `validate_final`-style job for `final_mp_v1`. Write the redacted report. Stop. Do not edit the config after reading test MAE.
3. Export.
   - Residual: PyTorch → TFLite, with ONNX as the debug twin. Inputs `(1, T, 13)` features plus chain, side, posture ids. Outputs `mu`, `lo`, `hi` where `mu` is the correction or the absolute angle — the contract must say which, and it must match training.
   - Geometric: export nothing heavier than the documented function `geometric_target_from_joints` on world xyz.
4. Parity fixture (no dataset video in git): a handful of synthetic landmark objects run through the shared helper, plus one local smoke clip if a developer already has it on disk. Assert the phone formula does not multiply by image size.
5. Contract document, one section per exercise `01`–`16`:
   - Name, posture, side, chain, BlazePose indices, and the angle formula (`knee_angle`, `thigh_elevation_vs_vertical`, or `upper_arm_elevation_vs_vertical`).
   - World landmarks are hip-origin meters; image landmarks stay in `[0, 1]`.
   - Normalization: proximal origin, scale by proximal–distal length, 3D.
   - Tensor shape and id maps (`chain`, `side`, `posture`) identical to training.
   - Abstain score and the calibration threshold (the numeric threshold from the locked run, not a new fit).
   - Live loop: VIDEO mode, one landmarker, GPU delegate when the OS provides it, regressor on CPU, target camera rate 15–30 fps. Window 8 or 16 frames, causal (no future frames).
   - Model size: landmarker `.task` size and, if present, TFLite size in KB.

## 5. Tasks

1. Freeze `configs/final_mp_v1.yaml` and the Volume checkpoint path (or “no checkpoint” if geometric won).
2. Locked eval → `documentation/evaluation_report_final_mp.md`.
3. Export TFLite and/or record the geometric function. Smoke-load the file offline.
4. Write the inference contract. Update REPRODUCTION and LIMITATIONS.
5. Commit configs and docs. Leave weights and `.task` binaries gitignored unless a later product decision says otherwise. The contract must still name the exact file hash so the app build can fetch it out of band.

## 6. Files involved

| Path | Action |
| --- | --- |
| `configs/final_mp_v1.yaml` | Create |
| `ml/scripts/export_onnx.py` | Reuse for the residual debug export |
| `ml/scripts/export_tflite.py` | Create when a residual model ships |
| `documentation/evaluation_report_final_mp.md` | Create |
| `documentation/mobile_inference_contract.md` | Create |
| `documentation/REPRODUCTION.md` | Point the phone path at `final_mp_v1` |
| `documentation/LIMITATIONS.md` | State GT2D vs MediaPipe scope |
| `plans/STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md` | This plan |
| `tests/` | Parity: normalized coords, world angle, export I/O names |

## 7. Acceptance criteria

- [ ] `final_mp_v1` is a MediaPipe Tasks model and is not `final_v1`.
- [ ] Config, locked report, and phone contract include exercises `01`–`16` and every angle kind, with test MAE per exercise and per target.
- [ ] Landmarker file name and SHA-256 are in the config.
- [ ] Locked test metrics exist and were not used to retune.
- [ ] Runtime matches the winner: geometric function, or TFLite under gitignored `artifacts/final_mp_v1/` with an ONNX twin.
- [ ] Contract uses world landmarks and normalized image coordinates. No pixel scaling.
- [ ] Parity check ≤ 0.1° against the training feature code.
- [ ] Learned export, if any, is window ≤ 16 and hidden ≤ 32.
- [ ] Confidentiality audit clean. Commits sole-authored.

## 8. Git commits (expected)

```text
feat(training): freeze final_mp_v1 mediapipe configuration
docs(eval): add final_mp evaluation report
docs(mobile): add mediapipe inference contract
docs(stage-11): record mediapipe mobile export completion
```

## 9. Risks

| Risk | Handling |
| --- | --- |
| TFLite numerics drift | Fail the stage if smoke frames differ by > 0.1° from PyTorch; keep float32 |
| App team swaps in a different `.task` | Contract treats hash mismatch as a different model; do not reuse these metrics |
| Geometric winner feels “too simple” to export | It is the intended result when the residual misses +0.5°. Document it as the runtime |
| ONNX-only export repeated from Stage 09 | ONNX is the debug twin. The phone artifact is TFLite or the geometric function |

## 10. Execution log

_Filled after authorization. Stage 10’s legacy 2D cache and `temporal_mp_v1` are not inputs to this freeze._
