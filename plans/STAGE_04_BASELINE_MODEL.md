# Stage 04 — Baseline Model

**Status:** COMPLETED  
**Authorization:** Executed 2026-12-13

---

## 1. Objective

Establish a reproducible **baseline** that predicts OptiTrack kinematic targets from MediaPipe (or GT2D) features, with subject-held-out metrics. This anchors later model work and validates the data pipeline end-to-end on Modal.

## 2. Scope

**In scope**

- MediaPipe feature extraction over selected exercises/cameras (Modal workers, skip-if-exists).
- Geometric MediaPipe-angle baseline (no learning).
- Simple learned baseline: MLP and/or GradientBoosting on pose features → angle.
- Metrics JSON (redacted summaries committed; large dumps ignored).
- Config-driven exercise subset (start from prior multi-ex set: `01,04,05,09,13`).

**Out of scope**

- Temporal transformers / advanced architectures (Stage 05).
- Full conformal selective layer (introduce stubs only if trivial).
- Product ONNX mobile integration beyond optional export.

## 3. Technical approach

Implemented sklearn MLP/GBR frame-level baselines (not the legacy temporal CNN — deferred to Stage 05). Features: normalized chain landmarks + visibility + chain/side/posture/camera ids. Primary reported experiment uses **GT2D** features on cam2 across all subjects; MediaPipe runner + smoke train verified on Modal.

## 4. Tasks

1. Implement MediaPipe runner (local optional + Modal) — **Completed**
2. Implement feature matrix builder from MP CSVs + GT — **Completed**
3. Implement geometric baseline metrics — **Completed**
4. Implement MLP/GBR baseline training script — **Completed**
5. Wire Modal train entrypoint with config YAML — **Completed**
6. Run one baseline experiment; save metrics summary — **Completed** (GT2D full + MP smoke)
7. Document how to reproduce — **Completed**
8. Commit code + redacted metrics; not weights — **Completed**

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/features/mediapipe_feats.py` | Created |
| `ml/rehablens_ml/features/matrix.py` | Created |
| `ml/rehablens_ml/features/table_builder.py` | Created |
| `ml/rehablens_ml/models/baseline_mlp.py` | Created |
| `ml/rehablens_ml/models/baseline_gbr.py` | Created |
| `ml/rehablens_ml/models/evaluate.py` | Created |
| `ml/scripts/train_baseline.py` | Created |
| `ml/modal/run_mediapipe.py` | Created |
| `ml/modal/train_baseline.py` | Created |
| `configs/baseline_v1.yaml` | Created |
| `documentation/baseline_results.md` | Created |
| `tests/test_features.py` | Created |
| `tests/test_baseline_models.py` | Created |

## 6. Dependencies

- Stage 03 processed targets + splits — **satisfied** (library + frozen splits; GT2D table built on Volume).
- Modal GPU — **not required** for this baseline (CPU sufficient for sklearn).

## 7. Validation

- Subject leakage asserts in train/eval suite — pass.
- Smoke synthetic suite — pass.
- Modal GT2D full baseline — completed (n=103914, test MLP MAE≈7.55°, geometric≈5.97°).
- MediaPipe smoke extraction — 29/29 ok_or_skip; smoke train completed.
- Checkpoints/metrics JSON under `artifacts/` — gitignored.

## 8. Expected deliverables

- Runnable baseline train/eval on Modal — **Done**
- Documented metrics for comparison in Stage 05+ — **Done**

## 9. Git commits


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
aa3c8d9 feat(features): add mediapipe feature extraction utilities
ee03a3b feat(model): implement baseline mlp angle regressor
4b300c4 feat(model): add gradient boosting baseline
de6ef44 feat(training): add baseline experiment configuration
fa8f20f feat(modal): wire baseline training entrypoint
80a2e85 fix(modal): lazy-import gdrive deps for baseline workers
f6ff4a7 fix(modal): add sklearn to mediapipe worker image
```

(Plus docs commit for this stage log / baseline_results.)

## 10. Acceptance criteria

- [x] End-to-end baseline reproducible from config + split file.
- [x] Subject-aware metrics published in docs.
- [x] No dataset URLs in Modal modules.
- [x] Smoke test passes.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| MediaPipe failures on some views | Record status; train on successful rows |
| GPU quota | Used CPU sklearn baselines |
| Metric overclaim | Always compare to geometric baseline |

## 12. Execution log

- **Completed tasks:** 1–8.
- **Implementation notes:**
  - Primary metrics from GT2D+cam2 full-subject run on Modal Volume.
  - MediaPipe full-corpus extraction not required for Stage 04 acceptance; smoke verified the worker path.
  - sklearn MLP/GBR chosen over torch temporal net (Stage 05 territory).
- **Tests / results:**
  - `pytest tests/` including new feature/model tests — pass.
  - Modal GT2D: geometric MAE 5.971°, MLP test 7.551°, GBR test 8.847°.
  - Modal MP smoke: geometric 14.535°, MLP test 48.246°, GBR test 32.716° (tiny subset).
- **Commits:** see section 9.
- **Deviations:**
  - Default full train uses cam2 only (tractable); config still lists all cameras for local/expandable runs.
  - No large model weights committed (none persisted beyond Volume JSON metrics).
- **Remaining issues:**
  - Full multi-camera + full MediaPipe feature corpus for Stage 05+.
  - Learned baselines underperform geometric GT2D on cam2 — expected research gap for Stage 05.
