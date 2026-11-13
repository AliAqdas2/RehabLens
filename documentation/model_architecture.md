# Model architecture decision record (Stage 05)

## Intent

Improve on Stage 04 frame-level baselines for OptiTrack angle regression while staying on the RehabLens path:

`pose features → temporal regressor → uncertainty → selective abstention`

## Stage 04 gaps (inputs to this decision)

From `documentation/baseline_results.md` (GT2D, cam2, subject-held-out):

| Model | Test MAE (°) |
| --- | ---: |
| Geometric GT2D | 5.971 |
| MLP | 7.551 |
| GBR | 8.847 |

Geometric 2D is already strong on left-knee exercises; right-knee (`05`) and elevation (`09`) drive most error. Frame-level learned models did not beat geometric overall.

## Candidates considered

| ID | Idea | Pros | Cons | Decision |
| --- | --- | --- | --- | --- |
| A | Flattened-window MLP | Simple lift over Stage 04 | Weak temporal inductive bias | Rejected as primary |
| B | Temporal Conv1d / GRU | Captures short kinematics | Slightly heavier | **Selected (Conv1d)** |
| C | Chain/side/posture conditioning | Separates knee vs elevation regimes | Needs enough data per condition | **Selected (with B)** |
| D | Deep Transformer | Capacity | Overfit risk on 27 subjects | Rejected for now |

## Selected architecture (`model_v1`)

```text
window X ∈ R^{T×F}  (T=16, F=13 normalized pose+context)
  → causal Conv1d stack (hidden=64)
  → concat chain/side/posture embeddings
  → MLP head → (mu, lo, hi)
```

- **Point prediction:** `mu` (degrees)
- **Uncertainty:** asymmetric half-widths `lo`, `hi` → interval `[mu-lo, mu+hi]`
- **Selective API:** `AbstentionScorer` thresholds a width/proxy score fitted on calibration subjects (conformal risk control deferred to Stage 07)

Parameter budget: ≪ 200k trainable weights.

## Rejected for Stage 05

- End-to-end RGB video models (product constraint: on-device pose front-end)
- Replacing MediaPipe (Stage 04 did not show systematic GT2D failure on cam2; MP path remains available)
- Full hyperparameter sweeps (Stage 08)

## Decision gate (executed)

Modal `model_v1` GT2D/cam2 run (seed 42, T=16, 25 epochs, T4):

| Model | Test MAE (°) |
| --- | ---: |
| Geometric GT2D (Stage 04) | 5.971 |
| MLP (Stage 04) | 7.551 |
| GBR (Stage 04) | 8.847 |
| Temporal CNN + conditioning (Stage 05) | **7.176** |

- Beats Stage 04 MLP/GBR modestly (~0.4° vs MLP) but **does not beat geometric GT2D**.
- Calibration |error|↔uncertainty correlation ≈ **0.16** (weak positive; needs Stage 07 calibration).
- Selective accept @ ~80% target coverage: abstain ≈ **22.7%**, accepted test MAE ≈ **6.44°**.

**Gate outcome:** keep `model_v1` as the improved learned baseline / research vehicle; **do not** deepen the net further in this stage. Invest next modeling effort in selective/conformal assessment and hard exercises (`05`, `09`) rather than larger architectures.
