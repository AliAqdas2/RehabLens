# Stage 08 — Optimization and Experiments

**Status:** Completed  
**Authorization required:** Yes (authorized and executed 2026-12-13)

---

## 1. Objective

Run a controlled experiment matrix to improve held-out performance and selective-assessment quality without ad-hoc notebook chaos: ablations on features, windows, cameras, and uncertainty methods.

## 2. Scope

**In scope**

- Experiment grid defined in YAML.
- Ablations: feature groups, temporal window size, camera subsets, model depth, uncertainty method.
- Early-stopping / LR schedules as needed.
- Leaderboard markdown updated from metrics summaries.
- Keep best checkpoint identifiers documented.

**Out of scope**

- Exhaustive AutoML.
- Architecture reinvention unrelated to RehabLens.
- Using test subjects for model selection (use cal/val only).

## 3. Technical approach

1. Define experiment matrix with unique `experiment_id`s.
2. Launch Modal jobs sequentially or with limited concurrency.
3. Aggregate metrics into `documentation/experiments_leaderboard.md`.
4. Promote a single “best effort” config for Stage 09.
5. Record negative results (what did not help).

## 4. Tasks

| # | Task | Status |
| --- | --- | --- |
| 1 | Author experiment grid YAML | Completed |
| 2 | Implement batch launcher / result aggregator | Completed |
| 3 | Run ablations (authorized compute budget) | Completed (6/6 ok) |
| 4 | Update leaderboard + choose final config | Completed |
| 5 | Commit configs, aggregator, docs (not heavy metrics dumps) | Completed |

## 5. Files involved

| Path | Action | Result |
| --- | --- | --- |
| `configs/experiments/grid_v1.yaml` | Create | Done |
| `configs/experiments/final_v1.yaml` | Create | Done (promoted) |
| `ml/rehablens_ml/experiments/` | Create | Done (grid + metrics_agg) |
| `ml/scripts/launch_experiments.py` | Create | Done |
| `ml/scripts/aggregate_metrics.py` | Create | Done |
| `ml/modal/run_grid.py` | Create | Done |
| `documentation/experiments_leaderboard.md` | Create | Done |
| `documentation/ablation_notes.md` | Create | Done |
| `tests/test_experiment_grid.py` | Create | Done |

## 6. Dependencies

- Stages 06–07 tooling — **satisfied**.

## 7. Validation

| Criterion | Result |
| --- | --- |
| Aggregator reads metrics JSON schema consistently | **Pass** |
| Best model selection uses non-test splits | **Pass** (calibration MAE; test rejected in policy) |
| Leaderboard reproducible from saved metric files on Volume | **Pass** (`metrics/<id>/evaluation_v1.json` + `metrics/grid_v1/grid_results.json`) |

## 8. Expected deliverables

- Documented ablation outcomes — Done.
- Final candidate configuration for validation — `configs/experiments/final_v1.yaml` (from `ablation_window_32`).

## 9. Git commits (actual)

**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.

```text
9663a63 feat(training): add experiment grid configuration
c7cf325 feat(training): implement experiment launcher
12409b7 fix(eval): quote exercise ids in final config dump
237bc17 docs(experiments): update leaderboard and ablation notes
3bc9e3d docs(stage-08): record optimization stage completion
```

## 10. Acceptance criteria

- [x] ≥1 meaningful ablation completed and documented.
- [x] Final config selected with rationale.
- [x] Test set not used for selection.
- [x] Secrets absent from experiment configs.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Compute cost overrun | Cap runs; prioritize high-value ablations (6 runs × 20 epochs) |
| Multiple testing / cherry-picking | Pre-register grid; report all runs |
| Modal job failures | Retry policy; partial aggregate |

## 12. Execution log

### Task 1 — Experiment grid YAML

- **Status:** Completed
- **File:** `configs/experiments/grid_v1.yaml`
- **Selection policy:** `split=calibration`, `metric=mae`, `higher_is_better=false`
- **Ablations:** baseline, window {8,32}, hidden {32,128}, cameras [0,2]
- **Tests:** `tests/test_experiment_grid.py` — 6 passed
- **Commit:** `9663a63`

### Task 2 — Launcher / aggregator

- **Status:** Completed
- **Files:** `ml/modal/run_grid.py`, `ml/scripts/launch_experiments.py`, `ml/scripts/aggregate_metrics.py`, `ml/rehablens_ml/experiments/*`
- **Dry-run:** lists 6 experiment IDs
- **Commit:** `c7cf325`

### Task 3 — Modal ablations

- **Status:** Completed
- **Command:** `modal run modal/run_grid.py --grid-path ../configs/experiments/grid_v1.yaml`
- **Result:** all 6 `status=ok`
- **Calibration MAE ranking (selection):**
  1. `ablation_window_32` — **6.070**
  2. `ablation_window_8` — 6.258
  3. `ablation_hidden_32` — 6.263
  4. `ablation_hidden_128` — 6.441
  5. `ablation_baseline_w16_h64` — 6.490
  6. `ablation_cam_0_2` — 6.495
- **Volume artifacts:** `checkpoints/<id>/last.ckpt`, `metrics/<id>/evaluation_v1.json`, `metrics/grid_v1/grid_results.json`

### Task 4 — Leaderboard + final config

- **Status:** Completed
- **Promoted:** `ablation_window_32` → `configs/experiments/final_v1.yaml` (`window_size: 32`)
- **Docs:** `documentation/experiments_leaderboard.md`, `documentation/ablation_notes.md`
- **Rationale:** lowest calibration MAE; test MAE reported but not used for promotion

### Task 5 — Commits / push

- **Status:** Completed (docs + stage updates in this pass)
- **Security:** no secrets in grid YAML; artifacts/ local stubs gitignored; checkpoints not committed

### Deviations

1. Added `ml/rehablens_ml/experiments/` library (not only scripts) for testable grid/selection logic.
2. Added `ml/modal/run_grid.py` (not in original file table) for sequential Volume runs.
3. Early-stopping / LR schedule ablations deferred — window/width/camera covered first within compute budget.
4. Uncertainty-method ablation deferred (Stage 07 conformal already evaluated); not in this grid.
5. Epochs capped at 20 (vs Stage 07’s 25) for budget.

### Remaining / Stage 09 readiness

- Final config ready: `configs/experiments/final_v1.yaml`
- Winning checkpoint on Volume: `checkpoints/ablation_window_32/last.ckpt`
- Stage 09 should freeze this candidate and run final validation / documentation without retuning on test.
