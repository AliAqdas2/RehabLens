# Reproduction guide — RehabLens ML track

Commands and layout for reproducing the confidential UCO PhysRehab training track.
**Secrets stay in local `.env` / Modal Secrets — never paste URLs or tokens here.**

## Prerequisites

1. Python 3.11+ (local venv under `ml/.venv`).
2. Modal CLI authenticated for GPU jobs.
3. Local `.env` created from `.env.example` with:
   - `UCO_PHYREHAB_GDRIVE_URL` (local only)
   - optional `MODAL_UCO_SECRET_NAME` (default `uco-phyrehab`)
4. Modal Volume `rehablens-uco` populated with `uco_phyrehab_modal/` (Stage 02).

```bash
cd ml
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Frozen candidate

| Artifact | Location |
| --- | --- |
| Config | `configs/final_v1.yaml` |
| Splits | `configs/splits/subjects_v1.json` |
| Checkpoint (Volume) | `checkpoints/final_v1/last.ckpt` |
| Metrics (Volume) | `metrics/final_v1/evaluation_final.json` |
| Report (git) | `documentation/evaluation_report_final.md` |

## Core commands (no secrets in argv)

### Tests

```bash
cd /path/to/RehabLens
PYTHONPATH=ml ml/.venv/bin/python -m pytest tests/ -q
python ml/scripts/check_no_secrets.py --tree
```

### Dataset (Stage 02; requires `.env`)

```bash
# Local helper reads UCO_PHYREHAB_GDRIVE_URL from environment — do not echo it.
cd ml
./.venv/bin/python scripts/download_uco_dataset.py --help
./.venv/bin/modal run modal/download_dataset.py --help
```

### Training pipeline (Stage 06)

```bash
cd ml
./.venv/bin/modal run modal/train_experiment.py --experiment-id temporal_v1 --epochs 25
```

### Evaluation (Stage 07)

```bash
cd ml
./.venv/bin/modal run modal/evaluate.py --experiment-id model_v1 --epochs 25
```

### Experiment grid (Stage 08)

```bash
PYTHONPATH=ml ml/.venv/bin/python ml/scripts/launch_experiments.py --dry-run
cd ml
./.venv/bin/modal run modal/run_grid.py --grid-path ../configs/experiments/grid_v1.yaml
```

### Final locked validation (Stage 09)

```bash
cd ml
./.venv/bin/modal run modal/validate_final.py --config-path ../configs/final_v1.yaml
```

### Optional ONNX export (local checkpoint copy)

```bash
# Optional deps for export (not required for train/eval):
#   ml/.venv/bin/pip install onnx onnxscript
# Copy last.ckpt from the Volume to a local gitignored path first.
PYTHONPATH=ml ml/.venv/bin/python ml/scripts/export_onnx.py \
  --config configs/final_v1.yaml \
  --checkpoint artifacts/final_v1/last.ckpt \
  --output artifacts/final_v1/temporal_final_v1.onnx
```

ONNX and checkpoints must remain outside git (`artifacts/`, `*.onnx`, `*.ckpt`).
Weights trained on confidential data are not for public release without advisor approval.

## Documentation map

| Doc | Purpose |
| --- | --- |
| `plans/MASTER_PLAN.md` | Stage map and decisions |
| `documentation/SECURITY.md` | Confidentiality rules |
| `documentation/training_runbook.md` | Train/resume artifact layout |
| `documentation/evaluation_report_final.md` | Locked final metrics |
| `documentation/LIMITATIONS.md` | Model card / disclaimers |
| `documentation/experiments_leaderboard.md` | Stage 08 ablation ranks |

## Dry-run checklist (non-secret)

- [ ] `pytest tests/` passes
- [ ] `check_no_secrets.py --tree` exits 0
- [ ] `launch_experiments.py --dry-run` lists six `grid_v1` IDs
- [ ] `configs/final_v1.yaml` loads via `load_experiment_config`
- [ ] Modal apps resolve without embedding Drive URLs in source
