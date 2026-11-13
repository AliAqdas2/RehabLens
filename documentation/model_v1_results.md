# Temporal model results — `model_v1`

Redacted numeric summary. Same splits/features as Stage 04 for comparison.

- Seed: `42`
- Feature source: `gt2d`
- Window size: `16`
- Train/cal/test windows: **63541** / **13869** / **24524**

## Comparison vs Stage 04 baseline (test MAE °)

| Model | Test MAE (°) |
| --- | ---: |
| Geometric GT2D (Stage 04) | 5.971 |
| MLP (Stage 04) | 7.551 |
| GBR (Stage 04) | 8.847 |
| Temporal CNN + conditioning (Stage 05) | 7.176 |

## Temporal splits

- `calibration`: n=13869 MAE=6.329710721436691 RMSE=13.137758240740974 width=34.110410499593385
- `test`: n=24524 MAE=7.175951148144982 RMSE=16.37012596557869 width=34.85962468779431
- `train`: n=63541 MAE=4.550171014155367 RMSE=10.442725568706502 width=34.1476912470933

## Selective abstention (calibration-fitted)

- Target coverage: `0.8`
- Threshold: `22.593773269653322`
- Test abstention rate: `0.2272060022834774`
- Accepted MAE: `6.441250986970392`

## Uncertainty check

- Calibration |error| vs score correlation: `0.1580480328397567`

## Reproduce

```bash
cd ml
./.venv/bin/modal run modal/train_temporal.py --no-smoke
```
