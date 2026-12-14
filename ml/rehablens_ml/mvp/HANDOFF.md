# MVP MediaPipe Tasks pipeline — handoff

**Audience:** the developer (and their coding agent) taking over this work.
**State on 2026-12-13:** all code is written and compiles. **Nothing has run on real data yet.** The synthetic self-test was started once and then interrupted. It may have partly run; it produced no results we know of.

Read this file first. Then follow §4 step by step. Stop and ask the project owner where §2 says to.

---

## 1. Goal (MVP, not a clinical release)

Our own small trained models plus rule-based logic, all running on top of one RGB camera stream and the **frozen** MediaPipe Tasks `PoseLandmarker`. They should:

1. Recognize the exercise (all 16), its side (left/right) and posture (seated/supine/standing), from any of the 5 camera views. Each view counts as a separate single-camera example.
2. Measure the target angle in degrees, with `q05/q50/q95` uncertainty, for every catalog target.
3. Count reps with a rule-based counter, for all 16 exercises.
4. Give small measurement-based cues. These are tips, never a verdict. Never output "correct form".

Out of scope right now:
- the app, any device harness and device testing;
- Stage 11 work: calibration fit, the locked test, device parity;
- any trained correct/incorrect form model.

## 2. Non-negotiables (from the project owner)

- **Train subjects only (16).** Never read, extract or score calibration or test subjects. The code enforces this; don't weaken the guards (`catalog.assert_train_only`).
- **All compute runs on Modal.** Locally: edit files and run syntax/lint checks only.
- **Budget:** $50 total Modal spend. Before any large extraction, post the estimated cost. Stop and ask before exceeding the cap. Estimates are logged in `artifacts/mvp_tasks_cost_ledger.json` (local, gitignored). Cross-check against the Modal usage dashboard at each step.
- **Models we must never use:**
  - legacy `mp.solutions.pose`;
  - GT2D features;
  - `temporal_mp_v1`;
  - `configs/final_v1.yaml` (leave it unchanged).
- **Labels:** never create labels from model predictions.
- **Data scope:** don't trim the catalog. If any exercise, target or camera has fewer than 3 train subjects, **report it and stop**. Don't skip it silently.
- **Git:** no secrets, keys or private media in Git or logs. Don't commit or push without asking. Commits have no co-author or agent trailers (`plans/MASTER_PLAN.md` §11.1).

## 3. What exists

| File | Purpose |
| --- | --- |
| `ml/rehablens_ml/mvp/reference.py` | **Source of truth** for the feature contract (`mvp_tasks_v1`): numpy forward pass of both heads, stable-decision rule, rep counters, cues. Numpy-only and standalone; it ships in the bundle as `reference_inference.py`. |
| `ml/rehablens_ml/mvp/catalog.py` | Catalog validation, train-only guard, 4 subject folds, support table (minimum 3 subjects per cell) |
| `ml/rehablens_ml/mvp/extract.py` | Tasks `PoseLandmarker`: VIDEO mode, one pass per clip. Stores all 33 world, image, visibility and presence values with no pixel scaling. `p3d` parser keeps row indices. Pinned `.task` URLs. |
| `ml/rehablens_ml/mvp/dataset.py` | Resamples to 15 Hz steps, vectorized features (spot-checked against `reference.py`), `p3d` alignment rule (frame-index correspondence, ≤ max(3 frames, 2%) length mismatch) |
| `ml/rehablens_ml/mvp/train.py` | PyTorch models: recognition TCN (~57k params), angle frame MLP, causal residual angle TCN (8/16 frames, < 15k params). Huber + pinball loss. Torch-vs-numpy parity check. |
| `ml/rehablens_ml/mvp/evaluate.py` | Out-of-fold (OOF) metrics. Recognition per class, per camera and clip-level. Angle per exercise, camera and kind, true vs predicted route. Learned-vs-geometry selection rule. |
| `ml/rehablens_ml/mvp/policy.py` | Counter parameters taken from OptiTrack ranges. Reference check (same counter on OptiTrack vs pipeline), cue checks, simulated wrong-side/exercise assignments, experimental tip rates. |
| `ml/rehablens_ml/mvp/export_tflite.py` | TFLite export using builtin ops only (pad/slice/matmul). Parity vs numpy. Synthetic golden vectors. |
| `ml/rehablens_ml/mvp/selftest.py` | End-to-end test on synthetic landmarks (no dataset content) |
| `ml/modal/mvp_tasks.py` | Modal app `rehablens-mvp-tasks`: every step is a `::entrypoint` (see §4) |
| `configs/experiments/tasks_mvp_v1.json` | Model configs, decision rule (`p_min` 0.6, dwell 15 steps), cue text |

**Volume layout** (`rehablens-uco`; everything under `artifacts/mvp_tasks_v1/`):
- `models/` — `.task` files and their hashes;
- `preflight.json`;
- `cache/p3d/`;
- `cache/<variant>_<fingerprint>/` — `clips/`, `dataset_train.npz`, `runs/`, `reports/`, `policy/`;
- `bundle/final_mp_v1/`.

**Plans:** `plans/STAGE_10…13` and `MASTER_PLAN.md` were rewritten before the latest scope change. They don't yet say that Stage 11 and the app are deferred (§5, task 3).

## 4. Run order

Run every command from `ml/`, using `.venv/bin/modal run modal/mvp_tasks.py::<step>`. Log output to a file. After each step, check the printed `[cost]` line and the result before moving on.

0. **Check for leftovers.** Run `modal app list`. Stop any still-running `rehablens-mvp-tasks` app left over from the interrupted self-test.
1. **`::selftest`** (≈ cents). It must show:
   - `feature_check_max_abs` ≤ 1e-5;
   - `parity_*` ≤ 1e-4;
   - `tflite_parity.ok == true` (also for `tflite_parity_mlp`);
   - `sinusoid_reps == 4` and `circle_reps` ≈ 4;
   - no exceptions.

   Fix any bug here before touching real data. If TFLite conversion fails, simplify the ops in `export_tflite.py`. TFLite export is **required**. Record what you changed.
2. **`::fetch_models`.** Downloads the Lite and Full `.task` files from pinned URLs and records their SHA-256 and the MediaPipe version (`mediapipe==0.10.32`). Heavy is excluded.
3. **`::preflight`.**
   - Check `completeness_mismatches` is empty and `missing_videos` is empty.
   - Check `support.insufficient` is empty. If any cell has fewer than 3 subjects, **stop and report**.
4. **`::probe`.**
   - Runs on 2 train subjects × 16 × 5 views, Lite and Full.
   - Choose the variant: **Full only if its geometry MAE is ≥ 1° lower and its detection yield is no more than 2 points lower; otherwise Lite.** Record the decision.
   - Check `best_lag_histogram` is centered on 0. If not, alignment is wrong: stop and report.
   - Check `alignment.mismatch` is small.
   - Use `ms_per_frame_median` × `frames_per_clip` × 1,280 clips to estimate the cost of the full extraction. **Post the estimate to the owner** before step 5.
5. **`::extract --variant <lite|full>`.** All 1,280 train clips, with skip-if-cached. Requires `n_errors == 0`; rerun to retry failures.
6. **`::build --variant …`.** Requires:
   - `status == "ok"` (no `insufficient_cells`; otherwise stop and report);
   - `feature_check_max_abs` ≤ 1e-5;
   - a single fps value or values close together.
7. **`::train_round --variant … --round 1`.** 20 GPU (T4) jobs: 2 recognition configs + 3 angle configs × 4 folds, seed 0. Each run's `torch_numpy_max_abs` must be ≤ 1e-4.
8. **`::evaluate --variant … --round 1`.** Writes `dev_report_round1.json` and the local `artifacts/mvp_tasks_selection.json`.
   - Recognition is chosen by clip-level balanced accuracy (an abstain counts as a miss).
   - The angle model is chosen by the rule in `evaluate.select_angle`: a learned model is used only if it gains ≥ 0.5° macro MAE, no exercise or camera gets > 1° worse, and yield loss is ≤ 2 points. **Otherwise geometry is recommended. Say so honestly.**
9. **`::train_round --round 2`** (seeds 1 and 2, for stability), then **`::evaluate --round 2`**.
10. **`::train_round --round refit`.** The selected recognizer and best learned angle model, trained on all 16 subjects.
11. **`::policy --variant …`.** Counter and cue reference checks. Each exercise's counter status becomes "Unvalidated, reference-checked" if it passes the provisional check (exact count ≥ 0.70 and event F1 ≥ 0.80); otherwise "Experimental". This applies to the secondary counters for `10–12` and `14–16` too.
12. **`::export --variant …`.** TFLite parity must be `ok`. Then download the bundle:
    `modal volume get rehablens-uco artifacts/mvp_tasks_v1/bundle/final_mp_v1 ../artifacts/`
    Then run locally: `python ../artifacts/final_mp_v1/reference_inference.py --bundle ../artifacts/final_mp_v1` → `"ok": true`.

**Expected cost:** probe < $2, extraction ~$2–6, training ~$2–5, everything else < $2. Well under $50, but verify after the probe.

## 5. Remaining deliverables after the runs

1. **`mobile/README.md`** (short). Cover:
   - where the model files are (`artifacts/final_mp_v1/`);
   - the input/output format: feature order from `feature_spec.json`, units, exercise/side/posture/route IDs, 15 Hz time base, missing-history rows;
   - the `.task` filename and SHA-256;
   - a minimal load-and-run example.
   
   **Angle convention:** metrics use the dataset convention. The README gives the clinical display conversion only: knee = 180 − interior; shoulder flexion = 180 − elevation; leg raise = 90 − thigh elevation.
2. **Report:** add redacted aggregates to `documentation/mediapipe_results_v1.md` §B. Include:
   - recognition per class and per camera;
   - angle MAE per exercise and per camera, learned vs geometry;
   - counter agreement, cue checks;
   - cost spent and limitations.
   
   Aggregates only: no per-subject rows, weights or `.task` files.
3. **Plans:** add a short note to `plans/STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md`, `STAGE_13_DEMO_APP.md` and `MASTER_PLAN.md` saying Stage 11 (calibration, locked test, device parity) and the app are **deferred**. No other plan rewrites. Log the runs in the Stage 10 execution log.
4. Ask the owner before any commit.

## 6. Known caveats and untested spots

- None of this has run yet. Expect small bugs; the self-test is there to catch them cheaply.
- **Alignment:** RGB↔OptiTrack alignment is assumed to be frame-index correspondence. The probe's lag check is the only verification.
- **Up direction:** elevation targets use fixed up `(0, −1, 0)` in the MediaPipe world frame (decision U1: level phone). Report per-camera elevation error; if it is large for some views, say so.
- **Pendulum counter:** `CircleCounter` for `12`/`16` counts net 360° turns. A back-and-forth swing counts 0. If its check fails it is marked Experimental, not dropped.
- **Counter thresholds:** `a_min` = 0.4 × the median OptiTrack range for that exercise, fixed rather than tuned for agreement, to avoid the "count nothing" solution. Sensitivity at 0.3 and 0.5 is reported.
- **"Typical" bands:** these come from train-subject OptiTrack reps. Their population's clinical status is undocumented.
- **Small code smells, harmless:**
  - `probe()` has an unused `cache = None`;
  - `recognition_metrics` returns a tuple despite its type hint.
- **`mediapipe==0.10.32` is pinned for Python and Android (`tasks-vision:0.10.32`).** It replaced 0.10.18 because the 0.10.18 Android library is not 16 KB-aligned and crashes on 16 KB page devices. Changing the version means a full re-extraction and retrain (the fingerprint gives a new cache folder).
