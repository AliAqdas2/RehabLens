# Stage 05 — Model Development

**Status:** COMPLETED  
**Authorization:** Executed 2026-12-13

---

## 1. Objective

Improve upon the Stage 04 baseline with architectures suited to rehab kinematics and RehabLens’s reliability goal: temporal context, chain conditioning, and an uncertainty / abstention interface — without changing the project’s intended direction.

## 2. Scope

**In scope**

- Temporal window models (e.g. 1D CNN / small Transformer / TCN) over pose features.
- Multi-task or conditioned heads for knee vs elevation targets.
- Uncertainty estimates (e.g. quantile regression, Gaussian NLL, or ensemble variance).
- Selective prediction API: score → abstain threshold interface.
- View-reliability features (visibility, landmark jitter, camera id).

**Out of scope**

- Full hyperparameter sweep (Stage 08).
- Mobile runtime integration.
- Replacing MediaPipe unless Stage 04 shows systematic failure.

## 3. Technical approach

Selected **causal Conv1d + chain/side/posture conditioning** with asymmetric interval outputs and an abstention scorer. Same GT2D/cam2 features and `subjects_v1` splits as Stage 04 for fair comparison. Decision gate: temporal MAE improved over MLP/GBR but not geometric; prioritize selective assessment next.

## 4. Tasks

1. Implement windowed dataset class — **Completed**
2. Implement temporal model module(s) — **Completed**
3. Implement uncertainty head / quantile outputs — **Completed**
4. Implement abstention scoring hook — **Completed**
5. Train compare vs baseline under identical splits — **Completed** (Modal T4)
6. Document architecture choice and rejected alternatives — **Completed**
7. Commit incrementally with tests — **Completed**

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/data/window_dataset.py` | Created |
| `ml/rehablens_ml/models/temporal.py` | Created |
| `ml/rehablens_ml/models/uncertainty.py` | Created |
| `ml/rehablens_ml/models/train_temporal.py` | Created |
| `ml/rehablens_ml/selective/scoring.py` | Created |
| `ml/scripts/train_temporal.py` | Created |
| `ml/modal/train_temporal.py` | Created |
| `configs/model_v1.yaml` | Created |
| `documentation/model_architecture.md` | Created |
| `documentation/model_v1_results.md` | Created |
| `tests/test_window_dataset.py` | Created |
| `tests/test_temporal_model.py` | Created |
| `tests/test_train_temporal.py` | Created |

## 6. Dependencies

- Stage 04 baseline metrics and training harness — **satisfied**.

## 7. Validation

- Unit tests for shapes / NaN handling — pass.
- Held-out subject MAE vs baseline — documented (temporal 7.176° vs MLP 7.551° / geom 5.971°).
- Uncertainty scores correlate weakly with error on calibration (ρ≈0.16) — documented, not overclaimed.
- No leakage in window construction across subjects — tested.

## 8. Expected deliverables

- Selected improved model code + config — **Done** (`model_v1`)
- Comparison report vs baseline — **Done**
- Abstention scoring interface ready for Stage 07 — **Done**

## 9. Git commits


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
d1d2cf2 feat(model): add temporal window dataset
415a866 feat(model): implement temporal angle regressor
1284250 feat(model): add uncertainty estimation head
d3f484f feat(selective): introduce abstention scoring interface
ccb2316 feat(training): add temporal model config and Modal trainer
```

(Plus docs commit for ADR / results / stage log.)

## 10. Acceptance criteria

- [x] Model trains reproducibly on Modal.
- [x] Comparison vs baseline documented.
- [x] Uncertainty/abstention hooks exist and are tested.
- [x] Direction remains pose-feature → angle (+ selective), not a random new task.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Overfitting 27 subjects | Small Conv1d; dropout; subject-held-out eval |
| Target-kind conflict | Chain/side/posture embeddings |
| Uncalibrated uncertainty | Documented weak corr; defer claims to Stage 07 |

## 12. Execution log

- **Completed tasks:** 1–7.
- **Implementation notes:**
  - Primary experiment: GT2D features, cam2, window T=16, 25 epochs on Modal T4.
  - Checkpoints/metrics on Volume under `artifacts/model_v1/` (gitignored locally).
- **Tests / results:**
  - New unit tests + full `pytest tests/` regression.
  - Modal: train windows 63541 / cal 13869 / test 24524; test MAE **7.176°**; selective accepted MAE **6.441°** at ~22.7% abstention.
- **Commits:** see section 9.
- **Deviations:**
  - Used asymmetric interval head (soft coverage) rather than full quantile pinball training loop; pinball helper included for Stage 07.
  - Did not train a separate Transformer candidate after Conv1d cleared the “vs MLP” bar only modestly.
- **Remaining issues:**
  - Geometric GT2D still best overall on cam2.
  - Hard exercises `05`/`09` remain high-error.
  - Uncertainty calibration for Stage 07.
