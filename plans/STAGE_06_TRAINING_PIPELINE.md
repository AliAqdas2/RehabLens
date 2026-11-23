# Stage 06 — Training Pipeline

**Status:** Completed  
**Authorization required:** Yes (authorized and executed 2026-12-13)

---

## 1. Objective

Harden training into a modular, resumable, config-driven pipeline suitable for repeated experiments: single entrypoints, deterministic seeds, checkpointing, artifact layout on Modal Volumes, and sanitized logs.

## 2. Scope

**In scope**

- Unified train CLI / Modal function.
- Checkpoint save/load + resume.
- Experiment config schema (YAML) with validation.
- Seed control, device selection, mixed precision optional.
- Metrics logging to JSON/CSV under ignored paths; summary hooks.
- Caching policies for MediaPipe / processed features.

**Out of scope**

- New model architectures (use Stage 04/05).
- Full evaluation dashboards (Stage 07).
- Public dataset hosting.

## 3. Technical approach

1. Define `ExperimentConfig` (dataclass) loaded from YAML.
2. Pipeline stages: resolve data → build loaders → train loop → checkpoint → eval smoke.
3. Modal Volume layout:

```text
/volume/
  raw/
  processed/
  mediapipe/
  checkpoints/<experiment_id>/
  metrics/<experiment_id>/
```

4. Resume: if `last.ckpt` exists and `--resume`, continue epoch/optimizer.
5. Logging: structured events; redact env; never print paths containing tokens.

## 4. Tasks

| # | Task | Status |
| --- | --- | --- |
| 1 | Implement config schema + loader | Completed |
| 2 | Implement checkpoint utilities | Completed |
| 3 | Refactor train loops behind a common `Trainer` interface | Completed |
| 4 | Add Modal `train_experiment` entrypoint | Completed |
| 5 | Add resume smoke test on tiny fixture tensors | Completed |
| 6 | Document runbook (`documentation/training_runbook.md`) | Completed |
| 7 | Commit pipeline pieces incrementally | Completed |

## 5. Files involved

| Path | Action | Result |
| --- | --- | --- |
| `ml/rehablens_ml/training/config.py` | Create | Done |
| `ml/rehablens_ml/training/checkpointing.py` | Create | Done (+ RNG ByteTensor restore fix) |
| `ml/rehablens_ml/training/trainer.py` | Create | Done |
| `ml/rehablens_ml/training/artifacts.py` | Create | Done |
| `ml/rehablens_ml/training/__init__.py` | Create / update | Done (lazy exports) |
| `ml/scripts/train.py` | Create | Done |
| `ml/modal/train_experiment.py` | Create | Done |
| `configs/experiments/.gitkeep` | Create | Done |
| `configs/experiments/temporal_v1.yaml` | Create | Done |
| `documentation/training_runbook.md` | Create | Done |
| `tests/test_config_schema.py` | Create | Done |
| `tests/test_checkpointing.py` | Create | Done |
| `tests/test_trainer_resume.py` | Create | Done |

## 6. Dependencies

- Stages 04–05 models exist — **satisfied** (baseline suite + temporal model_v1 + selective hooks).

## 7. Validation

| Criterion | Result |
| --- | --- |
| Resume continues from saved epoch on smoke run | **Pass** — Modal `pipeline_smoke` resumed epoch 2 → 4 |
| Same seed matching loss curves (CPU) | **Pass** — `test_same_seed_matching_loss_curve` |
| Volume paths created; git clean of checkpoints | **Pass** — `*.ckpt` / `artifacts/` gitignored |
| Config validation rejects missing / unknown fields | **Pass** — `test_config_schema.py` |

## 8. Expected deliverables

- One-command reproducible training — local `ml/scripts/train.py` + Modal `train_experiment.py`.
- Documented artifact layout — `documentation/training_runbook.md`.
- Resume-capable checkpoints on Modal — verified with `--resume` smoke.

## 9. Git commits (actual)

**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.

```text
7523e3c feat(training): introduce reproducible training configuration
a793046 feat(training): implement checkpoint save and resume
2417373 feat(training): add unified trainer interface
e292be0 feat(modal): add experiment training entrypoint
f9e5932 fix(training): restore torch RNG byte tensors after load
bcacc1d docs(training): add training runbook
38ce8ab docs(stage-06): record training pipeline completion
```

## 10. Acceptance criteria

- [x] Config-driven runs without code edits.
- [x] Resume works.
- [x] Artifacts outside git.
- [x] Logs free of secrets.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Non-deterministic CUDA | Document seed limits; compare on CPU for tests |
| Volume cache staleness | Version processed feature dirs via `processed_cache_key()` |
| Config sprawl | Single schema; reject unknown keys in strict mode |
| torch RNG restore type after pickle | Coerce via `_as_byte_tensor` before `set_rng_state` (fixed in `f9e5932`) |

## 12. Execution log

### Task 1 — Config schema

- **Status:** Completed
- **Implementation:** `ExperimentConfig` + nested `ArtifactPaths` / `SmokeConfig`; YAML loader with required fields and strict unknown-key rejection; `ALLOWED_MODELS` / feature sources.
- **Files:** `ml/rehablens_ml/training/config.py`, `ml/rehablens_ml/training/__init__.py`, `tests/test_config_schema.py`
- **Tests:** `pytest tests/test_config_schema.py` — passed (included in full suite)
- **Commit:** `7523e3c`

### Task 2 — Checkpointing

- **Status:** Completed
- **Implementation:** save/load `last.ckpt` with model, optimizer, epoch, global_step, loss history, RNG; resume helpers.
- **Deviation / fix:** Modal resume initially failed (`TypeError: RNG state must be a ByteTensor`). Added `_as_byte_tensor` coercion on restore + roundtrip unit test.
- **Files:** `ml/rehablens_ml/training/checkpointing.py`, `tests/test_checkpointing.py`
- **Tests:** `pytest tests/test_checkpointing.py` — 4 passed
- **Commits:** `a793046`, `f9e5932`

### Task 3 — Unified Trainer

- **Status:** Completed
- **Implementation:** `Trainer` wraps temporal PyTorch loop and baseline sklearn/MLP paths; seed control; optional AMP; metrics JSON/CSV writers via `artifacts.py`.
- **Files:** `ml/rehablens_ml/training/trainer.py`, `ml/rehablens_ml/training/artifacts.py`, `tests/test_trainer_resume.py`
- **Tests:** `pytest tests/test_trainer_resume.py` — 2 passed
- **Commit:** `2417373`

### Task 4 — Local CLI + Modal entrypoint

- **Status:** Completed
- **Implementation:** `ml/scripts/train.py` (config + `--smoke` / `--resume`); `ml/modal/train_experiment.py` on Volume `rehablens-uco`; example `configs/experiments/temporal_v1.yaml`.
- **Files:** `ml/scripts/train.py`, `ml/modal/train_experiment.py`, `configs/experiments/*`
- **Modal smoke:** `--experiment-id pipeline_smoke --smoke --epochs 2` — ok  
- **Modal resume:** `--experiment-id pipeline_smoke --smoke --epochs 4 --resume` — ok (`resumed_from_epoch=2`, `final_epoch=4`, `status=ok`)
- **Commit:** `e292be0`

### Task 5 — Resume / seed unit tests

- **Status:** Completed (covered under Tasks 2–3)
- **Tests executed:**
  - `tests/test_checkpointing.py` (4)
  - `tests/test_trainer_resume.py` (2)
  - Full regression: `pytest tests/ -q` → **71 passed**, 1 sklearn ConvergenceWarning (benign)

### Task 6 — Runbook

- **Status:** Completed
- **File:** `documentation/training_runbook.md`
- **Contents:** artifact layout, config schema, local/Modal commands, resume semantics, caching, logging/security.

### Task 7 — Incremental commits + docs + push

- **Status:** Completed (this documentation update + push)
- **Security review:** no `.env`, Drive URLs, checkpoints, or dataset files staged; `dl/` remains untracked.

### Deviations from plan

1. Added `artifacts.py` (not listed in original file table) for metrics path helpers — small, in-scope.
2. RNG ByteTensor restore fix required after first Modal resume attempt — in-scope hardening.
3. Plan listed `configs/experiments/.gitkeep` only; also shipped `temporal_v1.yaml` as the runnable Stage 05-aligned experiment.

### Remaining issues / Stage 07 readiness

- Full evaluation dashboards, risk–coverage reporting, and conformal calibration remain Stage 07.
- Modal smoke MAE on tiny subject subset is not a reported experiment metric (pipeline verification only).
- Next stage can consume `last.ckpt` + `metrics.json` layout as-is.
