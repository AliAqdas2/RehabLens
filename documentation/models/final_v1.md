# final_v1 (frozen Stage 09)

**Role:** Canonical frozen candidate for FYDP ML track.  
**Origin:** Mirrored weights from ablation_window_32; locked eval via modal/validate_final.py.  
**Promoted / frozen:** yes

## Local artifacts (gitignored)

| File | Path |
| --- | --- |
| Checkpoint | `artifacts/models/final_v1/last.ckpt` (86 KB) |
| Metrics JSON | `artifacts/models/final_v1/evaluation_final.json` |
| Volume mirror | `/data/checkpoints/final_v1/last.ckpt` on Modal Volume `rehablens-uco` |

Do **not** commit checkpoints. Keep under `artifacts/`.

## Architecture / config

| Field | Value |
| --- | --- |
| Model | Temporal CNN + chain/side/posture conditioning (`TemporalAngleRegressor`) |
| Feature source | GT2D |
| Seed | 42 |
| Window size | 32 |
| Cameras | [2] |
| Hidden / emb / dropout | 64 / 8 / 0.1 |
| Epochs (train) | 20 |
| Code | `ml/rehablens_ml/models/temporal.py` |

## Metrics (subject-held-out)

Thresholds / conformal quantiles fit on **calibration**; table reports both splits.

| Split | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Calibration | 13565 | 6.070 | 13.144 |
| Test | 23964 | 7.135 | 16.547 |

### Selective @ 0.8 target coverage (test)

| Abstention rate | Empirical coverage | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: |
| 0.230 | 0.770 | 18451 | 5.655 |

### Conformal @ 0.9 (test)

| Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: |
| 13.267 | 26.534 | 0.883 |

### Test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4629 | 2.722 | 3.441 |
| `04` | 5744 | 1.389 | 1.694 |
| `05` | 3477 | 23.447 | 29.387 |
| `09` | 5156 | 10.363 | 25.638 |
| `13` | 4958 | 3.115 | 4.458 |

## How to load

```bash
PYTHONPATH=ml ml/.venv/bin/python - <<'PY'
from pathlib import Path
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint

ckpt = Path('artifacts/models/final_v1/last.ckpt')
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
