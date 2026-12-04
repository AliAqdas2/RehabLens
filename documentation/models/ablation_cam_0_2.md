# ablation_cam_0_2

**Role:** Multi-camera ablation (cam0 + cam2).  
**Origin:** grid_v1 cameras=[0,2].  
**Promoted / frozen:** no

## Local artifacts (gitignored)

| File | Path |
| --- | --- |
| Checkpoint | `artifacts/models/ablation_cam_0_2/last.ckpt` (95 KB) |
| Metrics JSON | `artifacts/models/ablation_cam_0_2/evaluation_v1.json` |
| Volume mirror | `/data/checkpoints/ablation_cam_0_2/last.ckpt` on Modal Volume `rehablens-uco` |

Do **not** commit checkpoints. Keep under `artifacts/`.

## Architecture / config

| Field | Value |
| --- | --- |
| Model | Temporal CNN + chain/side/posture conditioning (`TemporalAngleRegressor`) |
| Feature source | GT2D |
| Seed | 42 |
| Window size | 16 |
| Cameras | [0, 2] |
| Hidden / emb / dropout | 64 / 8 / 0.1 |
| Epochs (train) | 20 |
| Code | `ml/rehablens_ml/models/temporal.py` |

## Metrics (subject-held-out)

Thresholds / conformal quantiles fit on **calibration**; table reports both splits.

| Split | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Calibration | 27738 | 6.495 | 12.997 |
| Test | 49051 | 7.688 | 16.515 |

### Selective @ 0.8 target coverage (test)

| Abstention rate | Empirical coverage | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: |
| 0.229 | 0.771 | 37825 | 6.555 |

### Conformal @ 0.9 (test)

| Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: |
| 12.707 | 25.415 | 0.881 |

### Test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 9483 | 4.248 | 4.721 |
| `04` | 11712 | 1.842 | 2.180 |
| `05` | 7178 | 23.107 | 29.521 |
| `09` | 10537 | 10.611 | 25.008 |
| `13` | 10141 | 3.708 | 5.126 |

## How to load

```bash
PYTHONPATH=ml ml/.venv/bin/python - <<'PY'
from pathlib import Path
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint

ckpt = Path('artifacts/models/ablation_cam_0_2/last.ckpt')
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
