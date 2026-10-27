# Stage 07 — Model Evaluation

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Implement metrics library.
2. Implement selective evaluation (risk–coverage).
3. Implement conformal / interval evaluation helpers.
4. Implement eval CLI + Modal eval job.
5. Generate `documentation/evaluation_report_v1.md`.
6. Tests with synthetic predictions.
7. Commit.

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/eval/metrics.py` | Create |
| `ml/rehablens_ml/eval/selective.py` | Create |
| `ml/rehablens_ml/eval/calibration.py` | Create |
| `ml/scripts/evaluate.py` | Create |
| `ml/modal/evaluate.py` | Create |
| `documentation/evaluation_report_v1.md` | Create |
| `tests/test_metrics.py` | Create |
| `tests/test_selective.py` | Create |

## 6. Dependencies

- Stage 06 trained checkpoints on Volume/local ignored path.
- Frozen splits from Stage 03.

## 7. Validation

- Metric unit tests (known toy arrays).
- Eval refuses to use test subjects for threshold fitting.
- Report includes slice tables and selective curves summary.
- No raw subject videos attached.

## 8. Expected deliverables

- Evaluation toolkit.
- Versioned report comparing models.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(eval): add angle regression metrics
feat(eval): implement selective risk coverage curves
feat(eval): add calibration evaluation helpers
feat(modal): add remote evaluation job
docs(eval): publish redacted evaluation report
test(eval): cover metrics and selective helpers
```

## 10. Acceptance criteria

- [ ] Subject-held-out evaluation only.
- [ ] Selective metrics computed with cal ≠ test.
- [ ] Report committed without confidential URLs or raw data.
- [ ] Reproducible from checkpoint id + config.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Test set peeking during model choice | Freeze eval protocol; Stage 08 uses cal/val only for selection |
| Empty slices (rare camera/exercise) | Report N; avoid noisy percentages |
| Overconfident narrative | Always show abstention rate with risk |

## 12. Execution log

_Filled after authorization._
