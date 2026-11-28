# RehabLens ML track

Python package and Modal entrypoints for UCO PhysRehab training experiments.

Frozen candidate: `../configs/final_v1.yaml` · Final report: `../documentation/evaluation_report_final.md` · Reproduction: `../documentation/REPRODUCTION.md`

## Layout

```text
ml/
├── rehablens_ml/     # library (data, features, models, eval, experiments, training)
├── modal/            # Modal apps (secrets by name only; no embedded URLs)
├── scripts/          # local CLIs (train, evaluate, grid, export_onnx, audits)
├── requirements.txt
└── pyproject.toml
```

## Setup

```bash
cd ml
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Copy `../.env.example` to `../.env` and set secrets locally. Never commit `.env`.

## Quick commands

```bash
# Unit tests
cd .. && PYTHONPATH=ml ml/.venv/bin/python -m pytest tests/ -q

# Locked final validation (Modal Volume must already hold the package + Stage 08 checkpoint)
cd ml && ./.venv/bin/modal run modal/validate_final.py --config-path ../configs/final_v1.yaml
```

## Security

See `../documentation/SECURITY.md` and `../documentation/LIMITATIONS.md`.
