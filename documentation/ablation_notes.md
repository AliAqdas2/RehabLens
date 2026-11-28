# Ablation notes — `grid_v1` (Stage 08)

Controlled temporal GT2D experiments on Modal Volume `rehablens-uco`.  
**Selection rule:** lowest **calibration** MAE. Test metrics are reported only after selection.

## Grid

| experiment_id | Ablation factor | Key change |
| --- | --- | --- |
| `ablation_baseline_w16_h64` | reference | window=16, hidden=64, cam2 |
| `ablation_window_8` | window_size | window=8 |
| `ablation_window_32` | window_size | window=32 |
| `ablation_hidden_32` | model_width | hidden=32 |
| `ablation_hidden_128` | model_width | hidden=128 |
| `ablation_cam_0_2` | cameras | cameras=[0, 2] |

Shared: seed 42, `subjects_v1` splits, exercises `01/04/05/09/13`, 20 epochs, GT2D features.

Reproduce:

```bash
cd ml
../ml/.venv/bin/python ../ml/scripts/launch_experiments.py --dry-run
./.venv/bin/modal run modal/run_grid.py --grid-path ../configs/experiments/grid_v1.yaml
```

## Outcomes (calibration MAE)

| Rank | Run | cal MAE | test MAE (held out, not used for selection) |
| ---: | --- | ---: | ---: |
| 1 | `ablation_window_32` | **6.070** | 7.135 |
| 2 | `ablation_window_8` | 6.258 | 7.411 |
| 3 | `ablation_hidden_32` | 6.263 | 7.675 |
| 4 | `ablation_hidden_128` | 6.441 | 7.672 |
| 5 | `ablation_baseline_w16_h64` | 6.490 | 7.666 |
| 6 | `ablation_cam_0_2` | 6.495 | 7.688 |

## What helped

- **Longer windows (32)** beat the window=16 reference on calibration MAE and also showed the lowest reported test MAE among the six runs (observed after selection; not used to choose).
- **Shorter windows (8)** also beat the reference on calibration, suggesting the baseline window=16 is not uniquely optimal.

## What did not help

- **Wider model (hidden=128)** did not beat the reference on calibration MAE.
- **Narrower model (hidden=32)** improved calibration slightly vs reference but lagged the best window setting.
- **Adding cam0** (`ablation_cam_0_2`) increased sample count but did **not** improve calibration MAE vs cam2-only; multi-view alone is not a free win under this protocol.

## Negative / caution notes

- Epochs were capped at **20** for compute budget (Stage 07 full eval used 25); absolute MAE levels are not bit-identical to Stage 07 `model_v1`.
- Window size changes the number of windows (cal/test n differ slightly); compare MAE, not raw loss sums.
- CUDA nondeterminism: ranks are based on a single seed (42). Stage 09 should re-validate the promoted config.

## Promoted configuration for Stage 09

- Source run: `ablation_window_32`
- Written config: `configs/experiments/final_v1.yaml` (`experiment_id: final_v1`, `window_size: 32`)
- Volume checkpoint from the winning run: `checkpoints/ablation_window_32/last.ckpt` (not in git)
- Leaderboard: `documentation/experiments_leaderboard.md`
