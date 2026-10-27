# Stage 08 — Optimization and Experiments

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Author experiment grid YAML.
2. Implement batch launcher / result aggregator.
3. Run ablations (authorized compute budget).
4. Update leaderboard + choose final config.
5. Commit configs, aggregator, docs (not heavy metrics dumps).

## 5. Files involved

| Path | Action |
| --- | --- |
| `configs/experiments/grid_v1.yaml` | Create |
| `ml/scripts/launch_experiments.py` | Create |
| `ml/scripts/aggregate_metrics.py` | Create |
| `documentation/experiments_leaderboard.md` | Create |
| `documentation/ablation_notes.md` | Create |

## 6. Dependencies

- Stages 06–07 tooling.

## 7. Validation

- Aggregator reads metrics JSON schema consistently.
- Best model selection uses non-test splits.
- Leaderboard reproducible from saved metric files on Volume.

## 8. Expected deliverables

- Documented ablation outcomes.
- Final candidate configuration for validation.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(training): add experiment grid configuration
feat(training): implement experiment launcher
feat(eval): add metrics aggregation utility
docs(experiments): update leaderboard and ablation notes
```

## 10. Acceptance criteria

- [ ] ≥1 meaningful ablation completed and documented.
- [ ] Final config selected with rationale.
- [ ] Test set not used for selection.
- [ ] Secrets absent from experiment configs.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Compute cost overrun | Cap runs; prioritize high-value ablations |
| Multiple testing / cherry-picking | Pre-register grid; report all runs |
| Modal job failures | Retry policy; partial aggregate |

## 12. Execution log

_Filled after authorization._
