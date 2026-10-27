# Stage 06 — Training Pipeline

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Define `ExperimentConfig` (pydantic or dataclass) loaded from YAML.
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

1. Implement config schema + loader.
2. Implement checkpoint utilities.
3. Refactor train loops behind a common `Trainer` interface.
4. Add Modal `train_experiment` entrypoint.
5. Add resume smoke test on tiny fixture tensors.
6. Document runbook (`documentation/training_runbook.md`).
7. Commit pipeline pieces incrementally.

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/training/config.py` | Create |
| `ml/rehablens_ml/training/trainer.py` | Create |
| `ml/rehablens_ml/training/checkpointing.py` | Create |
| `ml/scripts/train.py` | Create |
| `ml/modal/train_experiment.py` | Create |
| `configs/experiments/.gitkeep` | Create |
| `documentation/training_runbook.md` | Create |
| `tests/test_checkpointing.py` | Create |
| `tests/test_config_schema.py` | Create |

## 6. Dependencies

- Stages 04–05 models exist (or baseline-only if Stage 05 deferred by decision).

## 7. Validation

- Resume continues from saved epoch on smoke run.
- Two runs with same seed produce matching loss curves within tolerance (CPU).
- Volume paths created; git clean of checkpoints.
- Config validation rejects missing required fields.

## 8. Expected deliverables

- One-command reproducible training.
- Documented artifact layout.
- Resume-capable checkpoints on Modal.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(training): introduce reproducible training configuration
feat(training): implement checkpoint save and resume
feat(training): add unified trainer interface
feat(modal): add experiment training entrypoint
docs(training): add training runbook
test(training): verify resume and seed behavior
```

## 10. Acceptance criteria

- [ ] Config-driven runs without code edits.
- [ ] Resume works.
- [ ] Artifacts outside git.
- [ ] Logs free of secrets.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Non-deterministic CUDA | Document seed limits; compare on CPU for tests |
| Volume cache staleness | Version processed feature dirs |
| Config sprawl | Single schema; reject unknown keys in strict mode |

## 12. Execution log

_Filled after authorization._
