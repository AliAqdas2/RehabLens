# Stage 11 — MediaPipe Mobile Freeze and Export

**Status:** Planned · not started  
**Authorization required:** Yes  
**Depends on:** Stage 10 completed (MediaPipe-trained candidate)

---

## 1. Objective

Freeze a **MediaPipe-trained** model for on-device MVP use: lock config + checkpoint references, export a mobile-friendly runtime artifact (ONNX and/or TFLite), and document a minimal phone inference contract (MediaPipe landmarks → features → window → angle + abstain).

## 2. Scope

**In scope**

- Freeze config e.g. `configs/final_mp_v1.yaml` (distinct from GT2D `configs/final_v1.yaml`).
- Locked Modal validation of the MP model (cal ≠ test).
- Export ONNX from the MP checkpoint; optional TFLite/Core ML conversion notes.
- Inference contract doc for React Native MVP (landmark indices, feature vector, window= N, abstain threshold).
- Update limitations / reproduction for the MP path.

**Out of scope**

- Full React Native product UI (separate product track).
- Retraining GT2D models.
- Clinician dashboard / backend.

## 3. Technical approach

1. Promote Stage 10 winner → `final_mp_v1` (calibration-only selection if multiple MP runs).
2. `modal/validate_final`-style locked eval for MP experiment id.
3. `ml/scripts/export_onnx.py` (or MP-specific wrapper) → `artifacts/final_mp_v1/*.onnx` (gitignored).
4. Write `documentation/mobile_inference_contract.md`:
   - MediaPipe landmark indices per exercise
   - Normalization matching `mediapipe_feats.py`
   - Tensor shapes `(1, T, F)`, chain/side/posture ids
   - Abstention score = `0.5 * (lo + hi)` vs calibration threshold
5. Keep GT2D `final_v1` documented as **lab baseline only**.

## 4. Tasks

1. Freeze `configs/final_mp_v1.yaml` + Volume checkpoint path.
2. Run locked MP evaluation; write `documentation/evaluation_report_final_mp.md`.
3. Export ONNX; verify load/smoke inference offline.
4. Author mobile inference contract + update REPRODUCTION/LIMITATIONS.
5. Commit docs/configs; push; stop.

## 5. Files involved

| Path | Action |
| --- | --- |
| `configs/final_mp_v1.yaml` | Create |
| `ml/scripts/export_onnx.py` | Reuse / extend |
| `documentation/evaluation_report_final_mp.md` | Create |
| `documentation/mobile_inference_contract.md` | Create |
| `documentation/REPRODUCTION.md` | Update |
| `documentation/LIMITATIONS.md` | Update |
| `plans/STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md` | This plan |

## 6. Acceptance criteria

- [ ] MP frozen config exists and is distinct from GT2D `final_v1`.
- [ ] Locked test metrics documented once (no retune after peek).
- [ ] ONNX export produced under gitignored `artifacts/`.
- [ ] Mobile inference contract matches training feature code.
- [ ] Confidentiality audit clean; sole-authored commits.

## 7. Git commits (expected)

```text
feat(training): freeze final_mp_v1 mediapipe configuration
docs(eval): add final_mp evaluation report
docs(mobile): add mediapipe inference contract
docs(stage-11): record mediapipe mobile export completion
```

## 8. Execution log

_Filled after authorization._
