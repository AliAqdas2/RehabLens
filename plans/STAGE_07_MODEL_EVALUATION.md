# Stage 07 — Model Evaluation

**Status:** Completed  
**Authorization required:** Yes (authorized and executed 2026-12-13)

---

## 1. Objective

Evaluate models with subject-held-out protocols that match RehabLens claims: angle accuracy, calibration quality, and selective-assessment risk–coverage — sliced by exercise, camera, and posture.

## 2. Scope

**In scope**

- Offline evaluation scripts on frozen test subjects.
- Metrics: MAE, RMSE, per-slice tables, calibration, selective risk/coverage.
- Comparison: geometric MP baseline vs learned models.
- Optional view-recommendation proxy: “if abstain, would another camera on same session have been accepted?” (lab-only multi-view analysis).
- Redacted evaluation report for docs/.

**Out of scope**

- Live mobile UX studies.
- Changing train splits after peeking at test (forbidden).

## 3. Technical approach

1. Load checkpoint + config + subject split file.
2. Predict on test subjects only.
3. Calibration subjects used solely to fit thresholds / conformal intervals.
4. Report:
   - Accuracy at full coverage.
   - Risk–coverage curve for abstention scores.
   - Coverage of prediction intervals at nominal levels (e.g. 90%).
5. Multi-view analysis: for each test session, compare camera-wise errors vs visibility features.
6. Store large prediction dumps ignored; commit summary markdown/json with aggregate numbers.

## 4. Tasks

| # | Task | Status |
| --- | --- | --- |
| 1 | Implement metrics library | Completed |
| 2 | Implement selective evaluation (risk–coverage) | Completed |
| 3 | Implement conformal / interval evaluation helpers | Completed |
| 4 | Implement eval CLI + Modal eval job | Completed |
| 5 | Generate `documentation/evaluation_report_v1.md` | Completed |
| 6 | Tests with synthetic predictions | Completed |
| 7 | Commit | Completed |

## 5. Files involved

| Path | Action | Result |
| --- | --- | --- |
| `ml/rehablens_ml/eval/metrics.py` | Create | Done |
| `ml/rehablens_ml/eval/selective.py` | Create | Done |
| `ml/rehablens_ml/eval/calibration.py` | Create | Done |
| `ml/rehablens_ml/eval/runner.py` | Create | Done (orchestration + view proxy) |
| `ml/rehablens_ml/eval/__init__.py` | Create | Done |
| `ml/scripts/evaluate.py` | Create | Done |
| `ml/modal/evaluate.py` | Create | Done |
| `documentation/evaluation_report_v1.md` | Create | Done |
| `tests/test_metrics.py` | Create | Done |
| `tests/test_selective.py` | Create | Done |
| `tests/test_eval_runner.py` | Create | Done |

## 6. Dependencies

- Stage 06 trained checkpoints on Volume/local ignored path — **satisfied** (eval falls back to train-if-missing; `model_v1` retrained for this report).
- Frozen splits from Stage 03 — **satisfied** (`subjects_v1`).

## 7. Validation

| Criterion | Result |
| --- | --- |
| Metric unit tests (known toy arrays) | **Pass** |
| Eval refuses to use test subjects for threshold fitting | **Pass** (subject disjoint assert + shared-memory refusal) |
| Report includes slice tables and selective curves summary | **Pass** |
| No raw subject videos attached | **Pass** |

## 8. Expected deliverables

- Evaluation toolkit — Done.
- Versioned report comparing models — Done (`documentation/evaluation_report_v1.md`).

## 9. Git commits (actual)

**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.

```text
52b6792 feat(eval): add angle regression metrics
121e42c feat(eval): implement selective risk coverage curves
a348866 feat(eval): add calibration evaluation helpers
85eaa94 feat(modal): add remote evaluation job
d218cdb docs(eval): publish redacted evaluation report
5036b31 docs(stage-07): record model evaluation completion
```

## 10. Acceptance criteria

- [x] Subject-held-out evaluation only.
- [x] Selective metrics computed with cal ≠ test.
- [x] Report committed without confidential URLs or raw data.
- [x] Reproducible from checkpoint id + config.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Test set peeking during model choice | Freeze eval protocol; Stage 08 uses cal/val only for selection |
| Empty slices (rare camera/exercise) | Report N; avoid noisy percentages |
| Overconfident narrative | Always show abstention rate with risk |
| Missing checkpoint on Volume | `load_or_train_temporal` trains with logged seed/epochs |

## 12. Execution log

### Task 1 — Metrics library

- **Status:** Completed
- **Files:** `ml/rehablens_ml/eval/metrics.py`, `tests/test_metrics.py`
- **Tests:** 5 passed
- **Commit:** `52b6792`

### Task 2 — Selective risk–coverage

- **Status:** Completed
- **Files:** `ml/rehablens_ml/eval/selective.py`, `tests/test_selective.py` (selective cases)
- **Tests:** thresholds from calibration quantile only; shared-memory refuse
- **Commit:** `121e42c`

### Task 3 — Conformal / interval helpers

- **Status:** Completed
- **Files:** `ml/rehablens_ml/eval/calibration.py`
- **Tests:** interval coverage + conformal quantile cases in `tests/test_selective.py`
- **Commit:** `a348866`

### Task 4 — CLI + Modal

- **Status:** Completed
- **Files:** `ml/rehablens_ml/eval/runner.py`, `ml/scripts/evaluate.py`, `ml/modal/evaluate.py`, `tests/test_eval_runner.py`
- **Modal command:** `modal run modal/evaluate.py --experiment-id model_v1 --epochs 25`
- **Result:** `status=ok`; test MAE **7.022°**; selective@0.8 risk MAE **6.234°** (abstention 0.227); conformal@0.9 empirical coverage **0.884**
- **Volume artifact:** `metrics/model_v1/evaluation_v1.json` (not committed)
- **Commit:** `85eaa94`

### Task 5 — Redacted report

- **Status:** Completed
- **File:** `documentation/evaluation_report_v1.md`
- **Includes:** full-coverage comparison vs Stage 04/05, exercise/posture slices, risk–coverage table, conformal coverage, view-proxy deferral note

### Task 6 — Synthetic tests

- **Status:** Completed
- **Suite:** `pytest tests/test_metrics.py tests/test_selective.py tests/test_eval_runner.py` → 14 passed  
- **Regression:** `pytest tests/` → **85 passed** (1 benign sklearn warning)

### Task 7 — Docs + push

- **Status:** Completed (this documentation update)
- **Security:** no `.env`, Drive URLs, checkpoints, prediction dumps, or `dl/` committed

### Deviations

1. Added `eval/runner.py` and `tests/test_eval_runner.py` (not in original file table) to share protocol between CLI and Modal.
2. View-recommendation proxy implemented but **disabled** on cam2-only eval; multi-cam re-run deferred to Stage 08 experiments.
3. No pre-existing `checkpoints/model_v1/last.ckpt` — evaluation trained a fresh temporal model (25 epochs) and logged `model_source=trained`.

### Remaining / Stage 08 readiness

- Toolkit and report are ready for hyperparameter / multi-camera experiments.
- Stage 08 should select models using calibration metrics only (do not retune on test).
- Optional: persist a canonical `last.ckpt` under `checkpoints/model_v1/` during training so eval loads instead of retraining.
