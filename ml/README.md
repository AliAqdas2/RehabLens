# RehabLens ML track

Python package and Modal entrypoints for UCO PhysRehab training experiments.

## Layout

```text
ml/
├── rehablens_ml/     # importable library (config, logging, later data/models)
├── modal/            # Modal apps (secrets by name only; no embedded URLs)
├── scripts/          # local CLIs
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

## Security

See `../documentation/SECURITY.md`. Dataset download belongs to Stage 02; this stage only provides secret-safe configuration and Modal stubs.
