# Stage 04 — Baseline Model

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Port sanitized ideas from legacy `dl/pipeline/modal_multi_exercise.py` **without** hardcoded download URLs.
2. Features: landmark coords (normalized), visibility, derived MP angles, camera one-hot / id, chain/side/posture flags.
3. Target: `angle_gt3d` from Stage 03.
4. Train with subject groups; report MAE overall and sliced by exercise/camera.
5. Persist checkpoints on Modal Volume + gitignored local pull path.

## 4. Tasks

1. Implement MediaPipe runner (local optional + Modal).
2. Implement feature matrix builder from MP CSVs + GT.
3. Implement geometric baseline metrics.
4. Implement MLP/GBR baseline training script.
5. Wire Modal train entrypoint with config YAML.
6. Run one baseline experiment; save metrics summary.
7. Document how to reproduce.
8. Commit code + redacted metrics; not weights if large (or gitignore weights).

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/features/mediapipe_feats.py` | Create |
| `ml/rehablens_ml/models/baseline_mlp.py` | Create |
| `ml/rehablens_ml/models/baseline_gbr.py` | Create |
| `ml/scripts/train_baseline.py` | Create |
| `ml/modal/run_mediapipe.py` | Create |
| `ml/modal/train_baseline.py` | Create |
| `configs/baseline_v1.yaml` | Create |
| `documentation/baseline_results.md` | Create (numbers only) |
| `tests/test_features.py` | Create |

## 6. Dependencies

- Stage 03 processed targets + splits.
- Modal GPU access for training job.

## 7. Validation

- Training job completes on a smoke subset (few subjects) then full set.
- Subject leakage asserts in dataloader.
- Baseline MAE reported; geometric baseline also reported.
- Checkpoints absent from `git status`.

## 8. Expected deliverables

- Runnable baseline train/eval on Modal.
- Documented metrics for comparison in Stage 05+.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(features): add mediapipe feature extraction utilities
feat(model): implement baseline mlp angle regressor
feat(model): add gradient boosting baseline
feat(modal): wire baseline training entrypoint
feat(training): add baseline experiment configuration
docs(training): record baseline evaluation metrics
test(features): validate feature schema and leakage guards
```

## 10. Acceptance criteria

- [ ] End-to-end baseline reproducible from config + split file.
- [ ] Subject-aware metrics published in docs.
- [ ] No dataset URLs in Modal modules.
- [ ] Smoke test passes.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| MediaPipe failures on some views | Record status; train on successful rows |
| GPU quota | Fall back CPU for tiny smoke; queue GPU for full |
| Metric overclaim | Always compare to geometric MP angle baseline |

## 12. Execution log

_Filled after authorization._
