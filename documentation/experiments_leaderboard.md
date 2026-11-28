# Experiments leaderboard — `grid_v1`

Selection uses **non-test** metrics only (split=`calibration`, metric=`mae`, higher_is_better=`False`).

Test columns are reported for transparency after selection and were **not** used to choose the promoted configuration.

| Rank | experiment_id | ablation | cal MAE | cal RMSE | test MAE | test RMSE | sel@0.8 test MAE |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `ablation_window_32` | window_size | 6.070 | 13.144 | 7.135 | 16.547 | — |
| 2 | `ablation_window_8` | window_size | 6.258 | 12.868 | 7.411 | 16.423 | — |
| 3 | `ablation_hidden_32` | model_width | 6.263 | 12.847 | 7.675 | 16.721 | — |
| 4 | `ablation_hidden_128` | model_width | 6.441 | 12.939 | 7.672 | 16.510 | — |
| 5 | `ablation_baseline_w16_h64` | baseline | 6.490 | 12.883 | 7.666 | 16.573 | — |
| 6 | `ablation_cam_0_2` | cameras | 6.495 | 12.997 | 7.688 | 16.515 | — |

## Promoted configuration

- **Selected:** `ablation_window_32` (calibration `mae` = 6.070)
- **Candidates considered:** 6
- Rationale: lowest calibration MAE among pre-registered grid runs (test metrics ignored during selection).
