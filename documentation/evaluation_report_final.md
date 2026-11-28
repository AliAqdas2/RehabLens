# Final evaluation report — `final_v1` (Stage 09)

Redacted aggregate metrics only. Single locked test evaluation of the Stage 08
promoted configuration. **No hyperparameter changes after reading these numbers.**

## Freeze provenance

| Item | Value |
| --- | --- |
| Config | `configs/final_v1.yaml` |
| Source run | `ablation_window_32` (Stage 08; selected by **calibration MAE**) |
| Splits | `configs/splits/subjects_v1.json` |
| Splits SHA-256 | `a2c9ee4a98ae5a990f34357272a1891db1fc66e8364ea204bee5555afb7dd846` |
| Feature / camera | GT2D · cam2 |
| Window / model | 32 · hidden=64, emb_dim=8, dropout=0.1 |
| Volume checkpoint | `checkpoints/final_v1/last.ckpt` (mirrored from `ablation_window_32`) |
| Volume metrics | `metrics/final_v1/evaluation_final.json` |

Reproduce (does not print secrets):

```bash
cd ml
./.venv/bin/modal run modal/validate_final.py --config-path ../configs/final_v1.yaml
```

## Protocol

- Thresholds / conformal quantiles fit on **calibration** only.
- Accuracy, selective risk–coverage, and conformal coverage reported on **test**.
- Cal / test windows: **13565** / **23964**

## Full-coverage accuracy

| Split | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| Calibration | 13565 | 6.070 | — |
| Test | 23964 | **7.135** | 16.547 |

Comparison context (prior stages; not re-selected here):

| Model | Test MAE (°) |
| --- | ---: |
| Geometric GT2D (Stage 04, all frames) | 5.971 |
| `final_v1` temporal (this report) | **7.135** |
| Stage 07 `model_v1` (window=16, 25 epochs) | 7.022 |
| MLP baseline (Stage 04) | 7.551 |

`final_v1` was chosen on calibration MAE among Stage 08 ablations; geometric GT2D remains stronger on cam2 overall.

### Test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4629 | 2.722 | 3.441 |
| `04` | 5744 | 1.389 | 1.694 |
| `05` | 3477 | 23.447 | 29.387 |
| `09` | 5156 | 10.363 | 25.638 |
| `13` | 4958 | 3.115 | 4.458 |

Hard slices remain `05` and `09`.

## Selective assessment (test; thresholds from calibration)

| Target coverage | Empirical coverage | Abstention rate | Accepted n | Risk MAE (°) |
| ---: | ---: | ---: | ---: | ---: |
| 0.8 | 0.770 | 0.230 | 18451 | **5.655** |

At ~80% target coverage, abstaining on ~23% of windows reduces test MAE from 7.135° → 5.655°.

## Conformal intervals (calibration-fitted)

| Nominal | Half-width (°) | Mean width (°) | Empirical coverage |
| ---: | ---: | ---: | ---: |
| 0.9 | 13.267 | 26.534 | 0.883 |

## Notes

- Locked checkpoint evaluation reproduced Stage 08 winner metrics exactly (cal MAE 6.070, test MAE 7.135).
- Do not retune on this test report. Further work belongs to a new authorized experiment stage.
