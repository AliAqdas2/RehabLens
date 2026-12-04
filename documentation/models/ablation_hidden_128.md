# ablation_hidden_128

**Role:** Wider CNN width ablation.  
**Origin:** grid_v1 model_width hidden=128.  
**Promoted / frozen:** no

## Local artifacts (gitignored)

| File | Path |
| --- | --- |
| Checkpoint | `artifacts/models/ablation_hidden_128/last.ckpt` (266 KB) |
| Metrics JSON | `artifacts/models/ablation_hidden_128/evaluation_v1.json` |
| Volume mirror | `/data/checkpoints/ablation_hidden_128/last.ckpt` on Modal Volume `rehablens-uco` |

Do **not** commit checkpoints. Keep under `artifacts/`.

## Architecture / config

| Field | Value |
| --- | --- |
| Model | Temporal CNN + chain/side/posture conditioning (`TemporalAngleRegressor`) |
| Feature source | GT2D |
| Seed | 42 |
| Window size | 16 |
| Cameras | [2] |
| Hidden / emb / dropout | 128 / 8 / 0.1 |
| Epochs (train) | 20 |
| Code | `ml/rehablens_ml/models/temporal.py` |

## Metrics (subject-held-out)

Thresholds / conformal quantiles fit on **calibration**; table reports both splits.

| Split | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Calibration | 13869 | 6.441 | 12.939 |
| Test | 24524 | 7.672 | 16.510 |

### Selective @ 0.8 target coverage (test)

| Abstention rate | Empirical coverage | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: |
| 0.224 | 0.776 | 19022 | 6.404 |

### Conformal @ 0.9 (test)

| Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: |
| 12.302 | 24.604 | 0.881 |

### Test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4741 | 3.791 | 4.418 |
| `04` | 5856 | 3.034 | 3.425 |
| `05` | 3589 | 23.099 | 29.253 |
| `09` | 5268 | 10.144 | 25.228 |
| `13` | 5070 | 3.168 | 4.432 |

## How to load

```bash
PYTHONPATH=ml ml/.venv/bin/python - <<'PY'
from pathlib import Path
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint

ckpt = Path('artifacts/models/ablation_hidden_128/last.ckpt')
loaded = load_checkpoint(ckpt, map_location='cpu')
weight = loaded.model_state.get('conv.0.weight')
n_features = int(weight.shape[1]) if weight is not None else 13
model = build_temporal_model({
    'n_features': n_features, 'hidden': 128,
    'emb_dim': 8, 'dropout': 0.1,
})
model.load_state_dict(loaded.model_state)
model.eval()
print('loaded', ckpt, 'epoch', loaded.epoch)
PY
```

## Related docs

- Leaderboard: `documentation/experiments_leaderboard.md`
- Final locked report: `documentation/evaluation_report_final.md`
- Limitations: `documentation/LIMITATIONS.md`
- Config (frozen): `configs/final_v1.yaml`
