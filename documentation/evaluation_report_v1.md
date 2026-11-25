# Evaluation report — `model_v1` (Stage 07)

Redacted aggregate metrics only. No dataset URLs, credentials, raw predictions, or media.

## Protocol

| Item | Value |
| --- | --- |
| Experiment | `model_v1` |
| Feature source | GT2D landmarks, camera **2** |
| Exercises | `01`, `04`, `05`, `09`, `13` |
| Splits | `configs/splits/subjects_v1.json` (seed 42) |
| Window size | 16 |
| Model source | Trained on Volume for this eval (25 epochs; no prior `last.ckpt`) |
| Threshold fit | **calibration only** |
| Reported accuracy / selective / conformal | **test only** |
| Cal / test windows | **13869** / **24524** |

Reproduce:

```bash
cd ml
./.venv/bin/modal run modal/evaluate.py --experiment-id model_v1 --epochs 25
```

Artifact (Volume, not git): `metrics/model_v1/evaluation_v1.json`.

## Full-coverage accuracy (test)

| Model | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Geometric GT2D (all finite frames) | 103914 | 5.971 | 14.200 |
| Temporal CNN + conditioning | 24524 | 7.022 | 16.465 |
| Temporal (Stage 05 prior run) | 24524 | 7.176 | 16.370 |
| MLP baseline (Stage 04) | 25049 | 7.551 | 17.957 |
| GBR baseline (Stage 04) | 25049 | 8.847 | 16.885 |

Temporal remains better than frame MLP/GBR but does not beat geometric GT2D on cam2 overall.

### Temporal test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4741 | 2.579 | 3.356 |
| `04` | 5856 | 1.463 | 1.850 |
| `05` | 3589 | 23.184 | 29.381 |
| `09` | 5268 | 9.970 | 25.309 |
| `13` | 5070 | 3.093 | 4.496 |

Hard slices remain `05` (right knee) and `09` (elevation).

### Temporal test MAE by posture id

| posture_id | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `0` | 18668 | 8.766 | 18.843 |
| `2` | 5856 | 1.463 | 1.850 |

Camera slice is single-view (`cam2` only) for this report.

## Selective assessment (risk–coverage)

Uncertainty score = mean residual half-width from the temporal interval head. Thresholds fit on calibration scores; risk measured on test.

| Target coverage | Empirical coverage | Abstention rate | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: | ---: |
| 0.5 | 0.461 | 0.539 | 11317 | 5.751 |
| 0.6 | 0.573 | 0.427 | 14058 | 6.180 |
| 0.7 | 0.685 | 0.315 | 16799 | 6.218 |
| 0.8 | 0.773 | 0.227 | 18951 | 6.234 |
| 0.9 | 0.879 | 0.121 | 21550 | 6.611 |
| 1.0 | 1.000 | 0.000 | 24524 | 7.022 |

At ~80% target coverage, abstaining on ~23% of test windows reduces MAE from **7.022° → 6.234°**.

## Conformal intervals (calibration-fitted)

Split-conformal absolute residual quantiles fitted on calibration; coverage measured on test.

| Nominal | Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: | ---: |
| 0.8 | 6.143 | 12.287 | 0.790 |
| 0.9 | 13.133 | 26.266 | 0.884 |

Raw model intervals (pre-conformal) at nominal 0.9: empirical coverage **0.884**, mean width **35.490°** (wider than conformal).

## View-recommendation proxy

**Not enabled** for this run (`single_camera_eval`, cameras=`[2]`). The helper exists in `rehablens_ml.eval.runner.view_recommendation_proxy` for multi-camera lab analysis in later experiments.

## Notes / limits

- Subject lists are frozen; no test subjects used for threshold or conformal quantile fitting.
- CUDA nondeterminism: this Stage 07 retrain is close to Stage 05 MAE (7.022 vs 7.176) but not bit-identical.
- Large prediction dumps stay on the Volume; only aggregates are committed here.
