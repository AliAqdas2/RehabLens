# ablation_baseline_w16_h64

**Role:** Stage 08 reference temporal settings (window=16, hidden=64).  
**Origin:** grid_v1 baseline.  
**Promoted / frozen:** no

## Local artifacts (gitignored)

| File | Path |
| --- | --- |
| Checkpoint | `artifacts/models/ablation_baseline_w16_h64/last.ckpt` (95 KB) |
| Metrics JSON | `artifacts/models/ablation_baseline_w16_h64/evaluation_v1.json` |
| Volume mirror | `/data/checkpoints/ablation_baseline_w16_h64/last.ckpt` on Modal Volume `rehablens-uco` |

Do **not** commit checkpoints. Keep under `artifacts/`.

## Architecture / config

| Field | Value |
| --- | --- |
| Model | Temporal CNN + chain/side/posture conditioning (`TemporalAngleRegressor`) |
| Feature source | GT2D |
| Seed | 42 |
| Window size | 16 |
| Cameras | [2] |
| Hidden / emb / dropout | 64 / 8 / 0.1 |
| Epochs (train) | 20 |
| Code | `ml/rehablens_ml/models/temporal.py` |

## Metrics (subject-held-out)

Thresholds / conformal quantiles fit on **calibration**; table reports both splits.

| Split | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Calibration | 13869 | 6.490 | 12.883 |
| Test | 24524 | 7.666 | 16.573 |

### Selective @ 0.8 target coverage (test)

| Abstention rate | Empirical coverage | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: |
| 0.221 | 0.779 | 19111 | 6.874 |

### Conformal @ 0.9 (test)

| Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: |
| 13.294 | 26.588 | 0.881 |

### Test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4741 | 4.387 | 5.200 |
| `04` | 5856 | 1.838 | 2.207 |
| `05` | 3589 | 23.260 | 29.289 |
| `09` | 5268 | 10.826 | 25.357 |
| `13` | 5070 | 3.143 | 4.722 |

## How to load

```bash
PYTHONPATH=ml ml/.venv/bin/python - <<'PY'
from pathlib import Path
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint

ckpt = Path('artifacts/models/ablation_baseline_w16_h64/last.ckpt')
loaded = load_checkpoint(ckpt, map_location='cpu')
weight = loaded.model_state.get('conv.0.weight')
n_features = int(weight.shape[1]) if weight is not None else 13
model = build_temporal_model({
    'n_features': n_features, 'hidden': 64,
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
