# Downloaded models — local catalog

Checkpoints live under `artifacts/models/` (**gitignored**).
Each model has a card in this folder and a copy as `artifacts/models/<id>/MODEL.md`.

| Model | Cal MAE (°) | Test MAE (°) | Size | Card |
| --- | ---: | ---: | ---: | --- |
| `final_v1` ✅ | 6.070 | 7.135 | 86 KB | [final_v1.md](./final_v1.md) |
| `ablation_window_32` ✅ | 6.070 | 7.135 | 95 KB | [ablation_window_32.md](./ablation_window_32.md) |
| `ablation_window_8` | 6.258 | 7.411 | 95 KB | [ablation_window_8.md](./ablation_window_8.md) |
| `ablation_baseline_w16_h64` | 6.490 | 7.666 | 95 KB | [ablation_baseline_w16_h64.md](./ablation_baseline_w16_h64.md) |
| `ablation_hidden_32` | 6.263 | 7.675 | 46 KB | [ablation_hidden_32.md](./ablation_hidden_32.md) |
| `ablation_hidden_128` | 6.441 | 7.672 | 266 KB | [ablation_hidden_128.md](./ablation_hidden_128.md) |
| `ablation_cam_0_2` | 6.495 | 7.688 | 95 KB | [ablation_cam_0_2.md](./ablation_cam_0_2.md) |

## Download again

```bash
cd ml
mkdir -p ../artifacts/models/final_v1
./.venv/bin/modal volume get rehablens-uco checkpoints/final_v1/last.ckpt ../artifacts/models/final_v1/last.ckpt
```

## Confidentiality

- Never commit `*.ckpt` or raw evaluation dumps with subject-level predictions.
- These weights were trained on the confidential UCO PhysRehab package; do not publish without advisor approval.
