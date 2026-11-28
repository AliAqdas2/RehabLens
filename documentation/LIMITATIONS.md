# Limitations — RehabLens ML track (`final_v1`)

Model-card style caveats for the frozen temporal angle regressor and selective
assessment stack. Aligned with the FYDP proposal disclaimer.

## Not a medical device

RehabLens is a **research and educational** monitoring/assessment aid. It does
**not** diagnose injury, prescribe treatment, or replace a physiotherapist.
Clinical decisions remain with qualified clinicians.

## Data and privacy

- Training uses a **confidential** UCO PhysRehab package. Dataset URLs,
  archives, videos, and raw annotations are never published in this repository.
- Results in git are **redacted aggregates** only.
- Do not redistribute third-party rehab datasets beyond their license terms.

## View and camera sensitivity

- Reported `final_v1` numbers use **monocular cam2** GT2D features.
- Geometric GT2D still outperforms the learned temporal model on overall cam2 MAE.
- Multi-camera training (`cam0+cam2`) did **not** improve calibration MAE in
  Stage 08 under the pre-registered grid.
- Phone deployment will face harder conditions (MediaPipe noise, lighting,
  framing) than OptiTrack-aligned lab cameras.

## Exercise / posture difficulty

- Exercises `05` (right knee) and `09` (elevation) remain high-error slices
  (test MAE ≫ easy knee flexion IDs).
- Aggregate MAE can hide clinically important failure modes on hard exercises.

## Selective abstention

- Abstention uses interval-width uncertainty scores with thresholds fit on
  **calibration** subjects only.
- At ~80% target coverage, `final_v1` abstains on ~23% of test windows and
  reduces accepted MAE (7.135° → 5.655°). Coverage is approximate, not guaranteed.
- Correlation between uncertainty and error is modest; abstention is a risk
  control tool, not a perfect oracle.

## Conformal intervals

- Split-conformal absolute residual intervals aim for nominal coverage on
  exchangeable test points. Empirical coverage at 90% was ~0.88 on the locked run.
- Intervals can be wide; usefulness depends on the clinical tolerance for ROM error.

## Sample size and leakage controls

- Only **27 subjects**; subject-held-out splits are mandatory.
- Small N implies high variance across seeds and sites.
- Stage 08 selection used calibration MAE only; the Stage 09 test report is a
  **single locked readout** and must not be used to retune.

## Export / on-device path

- Optional ONNX export is supported for the temporal module (`ml/scripts/export_onnx.py`).
- Weights trained on confidential data are **not** released publicly without
  advisor approval.
- Mobile product integration (MediaPipe live loop, UX) is out of scope for this
  ML training track.

## What this track does claim

- A reproducible Modal pipeline from confidential package → features → temporal
  model → selective/conformal evaluation under subject-aware splits.
- Documented ablations and a frozen `final_v1` candidate with explicit
  limitations for FYDP review.
