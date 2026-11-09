# Baseline results — `baseline_v1`

Redacted numeric summary only. No dataset URLs, confidential paths, or raw annotations.

## Experiment

- Config: `configs/baseline_v1.yaml`
- Feature source: **GT2D** landmarks (`cam*_p2d.txt`) → normalized pose features
- Camera: **cam2** (frontal)
- Exercises: `01`, `04`, `05`, `09`, `13`
- Splits: `configs/splits/subjects_v1.json` (seed 42; 16 / 4 / 7 subjects)
- Frame rows after filtering: **103914**
- Runtime: Modal Volume `rehablens-uco` (CPU train job)

## Overall metrics

| Model | Split | n | MAE (°) | RMSE (°) |
| --- | --- | ---: | ---: | ---: |
| Geometric GT2D | all finite | 103914 | 5.971 | 14.200 |
| MLP | train | 64711 | 3.283 | 7.995 |
| MLP | calibration | 14154 | 6.009 | 14.404 |
| MLP | test | 25049 | 7.551 | 17.957 |
| GBR | train | 64711 | 5.514 | 9.965 |
| GBR | calibration | 14154 | 7.400 | 12.311 |
| GBR | test | 25049 | 8.847 | 16.885 |

## Geometric MAE by exercise (all splits)

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 19431 | 0.835 | 1.230 |
| `04` | 23550 | 0.311 | 0.440 |
| `05` | 14648 | 16.681 | 26.784 |
| `09` | 23272 | 9.169 | 19.414 |
| `13` | 23013 | 6.049 | 8.443 |

## MLP test MAE by exercise

| Exercise | n | MAE (°) | RMSE (°) |
| --- | ---: | ---: | ---: |
| `01` | 4846 | 0.887 | 1.044 |
| `04` | 5961 | 0.822 | 0.953 |
| `05` | 3694 | 21.584 | 27.303 |
| `09` | 5373 | 15.336 | 31.084 |
| `13` | 5175 | 3.444 | 4.833 |

## MediaPipe smoke (sanity)

Smoke extraction: 6 subjects × initial exercises × cam2 × 45 frames (`ok_or_skip=29/29`).  
Smoke train on those CSVs (small n; not comparable to the GT2D full run):

| Model | MAE (°) |
| --- | ---: |
| Geometric MP2D | 14.535 |
| MLP (test) | 48.246 |
| GBR (test) | 32.716 |

## Notes

- Geometric GT2D is strong on cam2 for left-knee exercises (`01`, `04`); right-knee (`05`) and elevation (`09`) remain harder.
- Frame-level MLP/GBR do not beat geometric overall on this GT2D+cam2 setup; Stage 05 should focus on view/exercise conditioning and richer MediaPipe features / temporal models.
- MediaPipe extraction entrypoint: `ml/modal/run_mediapipe.py` (skip-if-exists). Full MP feature training can reuse `modal/train_baseline.py --feature-source mediapipe`.

## Reproduce

```bash
cd ml
./.venv/bin/modal run modal/train_baseline.py --feature-source gt2d --no-smoke
./.venv/bin/modal run modal/run_mediapipe.py --smoke --camera 2 --max-frames 45
./.venv/bin/modal run modal/train_baseline.py --feature-source mediapipe --smoke
```

