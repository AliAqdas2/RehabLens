# Training runbook (Stage 06)

Sanitized operator guide for reproducible RehabLens ML experiments. No dataset URLs or credentials.

## Artifact layout

Local default root: `artifacts/` (gitignored).  
Modal Volume root: `/data` on `rehablens-uco`.

```text
<root>/
  processed/                         # optional cached tables
  mediapipe/                         # MediaPipe CSV cache
  checkpoints/<experiment_id>/
    last.ckpt                        # resumable model+optimizer+RNG
    best.ckpt                        # reserved for later selection
  metrics/<experiment_id>/
    metrics.json
    loss_history.csv
```

Package data remains under `uco_phyrehab_modal/` on the Volume (Stage 02).

## Config schema

Experiments live in `configs/experiments/*.yaml` and must include:

- `experiment_id` (or `name`)
- `seed`
- `model_name`: `temporal` | `baseline_mlp` | `baseline_gbr` | `baseline_suite`

Strict mode rejects unknown top-level keys. Loader: `rehablens_ml.training.config.load_experiment_config`.

Example: `configs/experiments/temporal_v1.yaml`.

## Local training

```bash
cd /path/to/RehabLens
PYTHONPATH=ml ml/.venv/bin/python ml/scripts/train.py \
  --config configs/experiments/temporal_v1.yaml \
  --artifact-root artifacts \
  --package-root datasets/uco_phyrehab_modal
```

Useful flags:

- `--smoke` — force smoke subjects / frame caps from config
- `--resume` — continue from `checkpoints/<experiment_id>/last.ckpt`

## Modal training

```bash
cd ml
./.venv/bin/modal run modal/train_experiment.py \
  --experiment-id temporal_v1 \
  --epochs 25
```

Smoke / resume:

```bash
./.venv/bin/modal run modal/train_experiment.py --experiment-id pipeline_smoke --smoke --epochs 2
./.venv/bin/modal run modal/train_experiment.py --experiment-id pipeline_smoke --smoke --epochs 4 --resume
```

## Checkpoint resume semantics

- `last.ckpt` stores `epoch`, `global_step`, model/optimizer state, optional RNG state, and loss history.
- On `--resume`, training continues from the saved epoch until `epochs` (total target epoch count).
- CUDA nondeterminism: exact loss matching is validated on CPU in unit tests; GPU runs may differ slightly.

## Caching policy

- MediaPipe CSVs: skip-if-exists under `mediapipe/` (Stage 04 worker).
- Processed feature caches: versioned via `processed_cache_key()` (`feature_source` + exercises + cameras + window).
- Never commit checkpoints, metrics dumps, or media.

## Logging / security

- Use module loggers from `rehablens_ml.logging_utils` (URL redaction).
- Do not log `.env` values, Drive URLs, or absolute paths that embed tokens.
- `ml/scripts/check_no_secrets.py --staged` before commits.
