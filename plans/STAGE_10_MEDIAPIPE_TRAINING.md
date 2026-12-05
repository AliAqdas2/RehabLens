# Stage 10 — MediaPipe Feature Corpus and Training

**Status:** Planned · not started  
**Authorization required:** Yes

---

## 1. Objective

Close the product-critical gap left after Stages 04–09: train and evaluate angle models on **MediaPipe pose features** extracted from RGB video — the same front-end the phone app will use — instead of relying on the frozen GT2D `final_v1` lab-landmark path.

## 2. Why this stage exists

Stages 04–09 established a strong **OptiTrack-supervised** pipeline and selective-assessment tooling, but the primary reported / frozen models used **`feature_source: gt2d`**. MediaPipe was only smoke-verified.

That is insufficient for a mobile MVP:

| Artifact | Trained on | Usable as phone front-end? |
| --- | --- | --- |
| `final_v1` (GT2D) | Lab `cam*_p2d.txt` | No (domain mismatch) |
| Target of this stage | MediaPipe landmarks from `cam*.mp4` | Yes (aligned with product) |

Master-plan intent remains: RGB → **MediaPipe / BlazePose** → features → regressor → selective abstention.

## 3. Scope

**In scope**

- Full (or coverage-gated) MediaPipe extraction on Modal Volume for the Stage 04 exercise set + cam2 (expand cameras only if budget allows).
- Skip-if-exists caching under Volume `artifacts/mediapipe/` (or `mediapipe/`).
- Subject-aware train/cal/test using frozen `configs/splits/subjects_v1.json`.
- Baseline (geometric MP + MLP/GBR) and temporal model with `feature_source: mediapipe`.
- Evaluation with Stage 07 toolkit (cal ≠ test for thresholds).
- Redacted metrics docs comparing MP vs prior GT2D numbers (context only; do not retune GT2D `final_v1`).
- Experiment config(s) under `configs/experiments/` (e.g. `temporal_mp_v1.yaml`).

**Out of scope**

- Mobile UI / React Native integration (Stage 11).
- Retraining or mutating the locked GT2D `final_v1` checkpoint narrative.
- Exhaustive AutoML.
- Public weight release.

## 4. Technical approach

1. **Extract:** scale `ml/modal/run_mediapipe.py` beyond smoke — all train/cal/test subjects for exercises `01,04,05,09,13` and camera `2` (default). Log per-clip status (`ok` / `skip` / `fail`).
2. **Tables:** reuse `build_feature_matrix(..., feature_source="mediapipe")` and windowing (`window_size` start at 16 or 32; pick via small cal-only probe if needed).
3. **Train:**  
   - Geometric MP angle baseline (no learning).  
   - Frame MLP/GBR (optional, for continuity with Stage 04).  
   - Temporal CNN (`TemporalAngleRegressor`) via existing Trainer / `train_experiment` / dedicated Modal job.
4. **Evaluate:** Stage 07 runner — MAE/RMSE, risk–coverage, conformal; selection on **calibration only**.
5. **Document:** `documentation/mediapipe_results_v1.md` (redacted aggregates).
6. **Promote candidate:** write `configs/experiments/temporal_mp_v1.yaml` (and note path for Stage 11 freeze).

### Volume layout (expected)

```text
/data/
  uco_phyrehab_modal/          # existing package
  artifacts/mediapipe/         # CSV cache from run_mediapipe
  checkpoints/<experiment_id>/
  metrics/<experiment_id>/
```

### Confidentiality

- No Drive URLs, no videos, no raw CSVs in git.
- Checkpoints stay on Volume / local `artifacts/` (gitignored).
- Commit redacted markdown + configs only.

## 5. Tasks

1. Inventory existing MediaPipe CSVs on Volume; define coverage target (subjects × exercises × cam).
2. Run full MediaPipe extraction job (Modal); verify skip-if-exists + failure log.
3. Add/confirm experiment YAML `temporal_mp_v1.yaml` (`feature_source: mediapipe`).
4. Train temporal (+ optional baselines) on MP features.
5. Evaluate with subject-held-out protocol; write redacted results doc.
6. Compare honestly vs GT2D `final_v1` (expect higher error; document).
7. Commit configs/docs; do **not** overwrite `configs/final_v1.yaml` (GT2D freeze stays historical).

## 6. Files involved

| Path | Action |
| --- | --- |
| `ml/modal/run_mediapipe.py` | Extend / harden for full corpus |
| `ml/modal/train_experiment.py` or `train_temporal.py` | Run with mediapipe source |
| `ml/modal/evaluate.py` / eval runner | Eval MP models |
| `configs/experiments/temporal_mp_v1.yaml` | Create |
| `documentation/mediapipe_results_v1.md` | Create |
| `plans/STAGE_10_MEDIAPIPE_TRAINING.md` | This plan / execution log |
| `tests/` (feature + smoke) | Extend if schema gaps found |

## 7. Dependencies

- Stages 01–09 tooling and Volume package — **available**.
- Modal GPU/CPU quota for extraction + train.
- Existing MediaPipe feature schema in `rehablens_ml/features/mediapipe_feats.py`.

## 8. Validation

- Extraction coverage report: n clips ok vs failed/skipped.
- No subject leakage across splits.
- MP temporal test metrics reported with n, MAE, RMSE, selective@0.8.
- GT2D `final_v1` left unchanged as a lab baseline artifact.
- Secrets audit clean.

## 9. Expected deliverables

- Cached MediaPipe feature corpus on Volume.
- Trained MP temporal checkpoint (Volume).
- Redacted MP results documentation.
- Config ready for Stage 11 mobile freeze/export.

## 10. Git commits (expected)

**Authorship (mandatory):** sole-authored; no coding-agent `Co-authored-by` trailers.

```text
feat(mediapipe): scale extraction beyond smoke coverage
feat(training): add temporal_mp_v1 experiment config
feat(modal): train temporal model on mediapipe features
docs(mediapipe): publish redacted mediapipe_results_v1
docs(stage-10): record mediapipe training progress
```

## 11. Acceptance criteria

- [ ] MediaPipe features exist for the agreed subject/exercise/camera set (coverage documented).
- [ ] At least one temporal MP model trained under `subjects_v1` splits.
- [ ] Held-out test metrics + selective metrics documented.
- [ ] Comparison note vs GT2D `final_v1` included (no silent cherry-picking).
- [ ] No confidential media/checkpoints committed.
- [ ] Every commit sole-authored; no agent co-author trailers.

## 12. Potential risks

| Risk | Handling |
| --- | --- |
| MP extraction cost / time | Start cam2 + initial exercises; parallelize clips; skip-if-exists |
| High MP MAE vs GT2D | Expected; report honestly; selective abstention for MVP |
| Pose failures on some clips | Status CSV; train on successful rows only |
| Accidental overwrite of GT2D final_v1 | Separate experiment_id (`temporal_mp_v1`); never reuse `final_v1` id |

## 13. Execution log

_Filled after authorization._
