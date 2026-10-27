# Stage 05 — Model Development

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Keep the same features/targets/splits as baseline for fair comparison.
2. Add windowed dataset (`T` frames → predict center or last frame angle).
3. Model candidates (choose after baseline gaps):
   - **A:** MLP on window-flattened features (simple lift).
   - **B:** Temporal conv / GRU over landmarks.
   - **C:** Shared backbone + target-kind conditioning.
4. Uncertainty: start with residual std on calibration set or pinball loss quantiles for conformal wrapping in Stage 07.
5. Export ONNX optional for later mobile.

**Decision gate:** If temporal models do not beat baseline MAE on held-out subjects by a meaningful margin, keep MLP and invest in selective assessment instead of deeper nets.

## 4. Tasks

1. Implement windowed dataset class.
2. Implement temporal model module(s).
3. Implement uncertainty head / quantile outputs.
4. Implement abstention scoring hook.
5. Train compare vs baseline under identical splits.
6. Document architecture choice and rejected alternatives.
7. Commit incrementally with tests.

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/data/window_dataset.py` | Create |
| `ml/rehablens_ml/models/temporal.py` | Create |
| `ml/rehablens_ml/models/uncertainty.py` | Create |
| `ml/rehablens_ml/selective/scoring.py` | Create |
| `configs/model_v1.yaml` | Create |
| `documentation/model_architecture.md` | Create |
| `tests/test_window_dataset.py` | Create |
| `tests/test_temporal_model.py` | Create |

## 6. Dependencies

- Stage 04 baseline metrics and training harness.

## 7. Validation

- Unit tests for shapes / NaN handling.
- Held-out subject MAE vs baseline table.
- Uncertainty scores correlate with error on calibration subjects (basic check).
- No leakage in window construction across subjects.

## 8. Expected deliverables

- Selected improved model code + config.
- Comparison report vs baseline.
- Abstention scoring interface ready for Stage 07.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(model): add temporal window dataset
feat(model): implement temporal angle regressor
feat(model): add uncertainty estimation head
feat(selective): introduce abstention scoring interface
docs(model): document architecture decision record
test(model): validate temporal tensor shapes
```

## 10. Acceptance criteria

- [ ] Model trains reproducibly on Modal.
- [ ] Comparison vs baseline documented.
- [ ] Uncertainty/abstention hooks exist and are tested.
- [ ] Direction remains pose-feature → angle (+ selective), not a random new task.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Overfitting 27 subjects | Strong regularization; prefer simpler model |
| Target-kind conflict | Conditioning features or separate heads |
| Uncalibrated uncertainty | Defer hard claims until Stage 07 |

## 12. Execution log

_Filled after authorization._
