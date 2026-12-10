# Stage 10 — MediaPipe Tasks features, recognition and angle (MVP, train subjects only)

**Status:** Metadata audit complete. Tasks pipeline not implemented. Legacy diagnostic recorded and superseded (§2).
**Authorization required:** Yes. Local work (P1) and paid Modal work (P2) are approved separately. See [master plan §9](./MASTER_PLAN.md) for stop points.
**Scope:** MVP, not a clinical release. This stage covers MVP capabilities 1 (recognition) and 2 (angle with interval). Rep counting and cues are in [Stage 12](./STAGE_12_REP_COUNTER_AND_CUES.md). Export, calibration and the locked test are in [Stage 11](./STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md). The demo app is in [Stage 13](./STAGE_13_DEMO_APP.md).
**Data:** the 16 train subjects only. Calibration and test subjects are not decoded, extracted or scored here.
**Modal budget slice:** ≤ $25 of the $50 project cap (§9).

---

## 1. Objective

Build one causal pipeline on the **frozen** MediaPipe Tasks `PoseLandmarker`, the same `.task` the phone runs. Train only our own small heads on its outputs. From one RGB stream:

1. **Recognize** the exercise (`01`–`16`), anatomical side and posture without being told, or abstain.
2. **Measure** the target angle in degrees with an uncertainty interval, referenced to OptiTrack, for the exercises where the angle is meaningful (§3.2). Abstain outside validated conditions (§5.4).

Stage 10 delivers the feature contract, development results computed on held-out folds of the 16 train subjects (out-of-fold) and the handoff bundle (§8). It makes **no** claims. Claims are earned only on the Stage 11 locked test.

`configs/final_v1.yaml` (GT2D lab freeze) and the legacy artifacts stay unchanged and are not app candidates.

## 2. History and disclosure

### 2.1 What exists

Stages 04–09 trained and froze a temporal CNN on lab `cam*_p2d.txt` joints (`feature_source: gt2d`), five exercises (`01, 04, 05, 09, 13`), cam2 only. Test MAE was 7.135° (geometry 5.971°). This is lab context, not a phone result.

The first Stage 10 pass (2026-12-13) used the legacy `mp.solutions.pose` API, `model_complexity=0`, three joints in image **pixels** and no world landmarks. It covered the same five exercises on cam2 for all 27 subjects. `temporal_mp_v1` trained on it reached test MAE 13.452° vs 15.399° for 2D geometry ([results §A](../documentation/mediapipe_results_v1.md)). `artifacts/mediapipe/` and `temporal_mp_v1` are **historical only**: do not resume, fine-tune, export or compare them as a matched control.

### 2.2 Prior exposure of the held-out subjects (must be disclosed in the Stage 11 report)

- **Test subjects (7)** were scored in Stage 07, in Stage 08 (test MAE published for all six grid runs), in the Stage 09 locked run and in the legacy MediaPipe evaluation (per-exercise test MAE for `01, 04, 05, 09, 13`). `ml/modal/train_temporal.py` also logs test MAE during training. The legacy extraction ran pose estimation on their cam2 clips.
- **Calibration subjects (4)** were used for model selection in Stage 08.
- **Decision (2026-12-13):** treat both groups as unused **for the Tasks pipeline**. No Tasks extraction, feature, prediction or metric has touched them. Stage 10 code must refuse to read them (§4). The Stage 11 report states this exposure history verbatim.

### 2.3 Implementation gaps (verified in code, 2026-12-13)

| Location | Current behavior | Required change |
| --- | --- | --- |
| `ml/modal/run_mediapipe.py` | `INITIAL_EXERCISES`, cam2 default, requires `p2d` **and** `p3d`, >95 rows = complete, probe list includes test `subject00` | New entrypoint `ml/modal/extract_tasks.py`; legacy file left as is |
| `features/table_builder.py`, `features/mediapipe_feats.py` | `mp.solutions.pose`; multiplies by width/height; 3 joints | New `features/tasks_landmarks.py`; no pixel scaling |
| `training/config.py` | `feature_source ∈ {gt2d, mediapipe, pose}` | Add `mediapipe_tasks` with strict schema; production mode rejects others |
| `ml/modal/train_experiment.py`, `validate_final.py` | Non-legacy sources fall back to GT2D | New `train_tasks.py` and Stage 11 `validate_tasks.py`; unknown source = error |
| `data/window_dataset.py` | Sorts frames; does not require consecutive indices | Explicit gap masks and resets |
| `models/temporal.py` | Two stride-1, width-3 convs, last output: 5-frame receptive field | New causal model with stated receptive field (§6) |
| `dataset/annotations.py` | Skips malformed lines, which can shift later labels | Preserve source indices; mask bad rows |
| `ml/requirements.txt` | `mediapipe>=0.10.14` (unpinned) | Exact pin (§5.1) |

## 3. Catalog and labels

Read `exercise_targets.json`, `MANIFEST.json` and `completeness.csv` from Volume `rehablens-uco`. The local mini fixture is not the catalog. Persist a hashed catalog `(exercise_id, target_kind, chain, side, posture, formula, units)`. Preserve two-digit IDs. Fail on duplicates, missing entries or unknown target kinds.

| ID | Movement | Posture | Side | Target kind | MVP angle use |
| --- | --- | --- | --- | --- | --- |
| 01 | Knee bend, no support | Seated | Left | `knee_angle` | Shown |
| 02 | Knee bend, with support | Seated | Left | `knee_angle` | Shown |
| 03 | Lift the extended leg | Supine | Left | `thigh_elevation_vs_vertical` | Shown |
| 04 | Knee bend, bed support | Supine | Left | `knee_angle` | Shown |
| 05 | Knee bend, no support | Seated | Right | `knee_angle` | Shown |
| 06 | Knee bend, with support | Seated | Right | `knee_angle` | Shown |
| 07 | Lift the extended leg | Supine | Right | `thigh_elevation_vs_vertical` | Shown |
| 08 | Knee bend, bed support | Supine | Right | `knee_angle` | Shown |
| 09 | Shoulder flexion | Seated | Left | `upper_arm_elevation_vs_vertical` | Shown |
| 10 | Horizontal weighted openings | Standing | Left | `upper_arm_elevation_vs_vertical` | Diagnostic only |
| 11 | External rotation, elastic band | Standing | Left | `upper_arm_elevation_vs_vertical` | Diagnostic only |
| 12 | Circular pendulum | Standing | Left | `upper_arm_elevation_vs_vertical` | Diagnostic only |
| 13 | Shoulder flexion | Seated | Right | `upper_arm_elevation_vs_vertical` | Shown |
| 14 | Horizontal weighted openings | Standing | Right | `upper_arm_elevation_vs_vertical` | Diagnostic only |
| 15 | External rotation, elastic band | Standing | Right | `upper_arm_elevation_vs_vertical` | Diagnostic only |
| 16 | Circular pendulum | Standing | Right | `upper_arm_elevation_vs_vertical` | Diagnostic only |

Chains: knee and thigh use hip → knee → ankle; arm uses shoulder → elbow → wrist.

### 3.1 Labels that exist (and those that do not)

- **Recognition:** ID, side and posture for all **2,160** clips (27 subjects × 16 × 5 views), from the [audit](../documentation/dataset_inventory.md). Labels are clip-level and describe the recorded task, not every frame.
- **Angle:** OptiTrack `p3d` for **395/432** sessions (1,975 views). The other 37 sessions (185 views) feed recognition only. Missing angles get no loss, never a zero.
- **Not available:** form ratings, fault tags, rep events, rest/other-movement labels, prescriptions. The MVP does not collect them ([future work](./MASTER_PLAN.md#appendix-a--future-work-out-of-mvp-scope)). Never create labels from MediaPipe outputs, confidence, file completeness or the four-rep protocol.

### 3.2 Why some angles are diagnostic only

For `10–12` and `14–16`, upper-arm elevation is not the clinically relevant motion (horizontal abduction, axial rotation, circumduction) and may barely change. Stage 10 still trains and reports these angles, and Stage 11 still scores them, but the app shows them only in a debug overlay. No range-of-motion cue is ever derived from them.

### 3.3 Angle conventions

Training and evaluation use the package definitions:

- **Knee:** interior angle at the knee (≈180° straight).
- **Elevation:** angle between proximal → middle segment and vertical up (0° = pointing up, 180° = pointing down).

How these are shown to the user is a display decision owned by [Stage 13](./STAGE_13_DEMO_APP.md) (open question Q1 in the master plan). Metrics are always reported in the package convention.

## 4. Splits, support and coverage ledger

1. **Split:** `configs/splits/subjects_v1.json` (train 16, calibration 4, test 7), hash recorded. All views and windows of one subject stay together. Every Stage 10 entrypoint loads only train subjects and **fails** if a calibration or test subject ID appears in any input list, cache path or manifest. The only exception is the metadata support table in step 2, which reads `completeness.csv` rows only.
2. **Support table (metadata only, P2 first step):** count distinct subjects with `p3d` per exercise for each split. Publish it in `documentation/dataset_inventory.md`. Any exercise with < 3 subjects in the test split is marked **unsupported** for angle claims now, before any model exists.
3. **Coverage ledger:** for each train `(subject, exercise, camera)` slot, record discovered → decoded → pose detected → aligned `p3d` → valid endpoint → loss-contributing, with reason codes. Missing `p2d` never removes a clip. Unresolved processing errors block the handoff.
4. **Reporting cells:** gates and summaries are **per exercise (16) and per camera (5)**. The 80 exercise × camera cells are reported, with the worst cells listed, but are not individually gated. A cell or margin with < 3 distinct subjects contributing valid references is **unsupported**: reported, excluded from gating, never shown as a perfect score.

## 5. Phone feature contract

### 5.1 MediaPipe Tasks (non-negotiable)

- Pose source: MediaPipe Tasks `PoseLandmarker` from a `.task` file. Never `mp.solutions.pose` or `model_complexity`. Never trained or fine-tuned.
- Pin and record in every manifest: SDK version (exact, same on Python and Android), `.task` file name and SHA-256, `running_mode=VIDEO`, `num_poses=1`, detection/presence/tracking confidences, `output_segmentation_masks=False`, input resize/rotation policy and delegate.
- Variants: **Lite** and **Full** compared on train clips. **Heavy** is excluded unless the P1 device probe (§9) shows it meets the device budget. Variants are never mixed in one checkpoint, cache or bundle.
- One pose pass per clip. Store per frame: all 33 world landmarks (meters, hip-centered), 33 normalized image xy (+ z), visibility and presence, timestamp (ms), source frame index and detection status. No pixel scaling, no clamping to [0, 1], no filling of missing joints, no visibility overrides.
- Input: decoded RGB, upright and unmirrored, strictly increasing timestamps from validated video timing, fresh landmarker state per clip.

### 5.2 Alignment

Check RGB vs OptiTrack frame rate, start offset and index correspondence on train clips. Preserve source indices for malformed annotation rows and mask only known-invalid slots. Never compress gaps. Carry masks through windowing, reset history on gaps longer than a fixed limit, and never let a window cross clips or use future frames. The same warm-up, gap and reset rules are written into the mobile contract (Stage 11).

### 5.3 Geometry

Indices: left hip/knee/ankle `23/25/27`, right `24/26/28`; left shoulder/elbow/wrist `11/13/15`, right `12/14/16`. Labels come from `p3d` with the package vertical `vertical_up_from_package` (OptiTrack `(0, −1, 0)`). `p3d` never enters a feature tensor.

### 5.4 Up direction (decision U1: level phone plus accelerometer, abstain otherwise)

- **Knee angle** does not depend on gravity. It is unaffected by tilt.
- **Elevation features and geometry** use a fixed up vector `(0, −1, 0)` in the MediaPipe world frame. This assumes the world frame is camera-aligned and the camera is level.
- **On the phone:** the accelerometer gives camera pitch and roll relative to the upright image. When `max(|pitch|, |roll|) > T` or the accelerometer is unavailable, the app withholds elevation angles, elevation-based rep counts and elevation-based cues, and asks the user to level the phone. Knee outputs and recognition continue. The accelerometer only gates; it is not a model input and does not rotate landmarks, so the phone matches training exactly.
- **Setting T and validating the assumption (train subjects only, diagnostic, never a model input):**
  1. Estimate each lab camera's orientation from `p2d`↔`p3d` correspondences (direct linear transform), giving its tilt relative to OptiTrack vertical.
  2. Measure elevation geometry error vs estimated tilt per camera.
  3. Check the frame assumption directly: for standing and seated trunk-upright frames, compare MediaPipe world hip-mid → shoulder-mid direction with `(0, −1, 0)`.
  4. Choose `T` (default 10°) as the largest tilt whose added elevation error stays ≤ 2°. Train and score elevation targets only on lab views with estimated tilt ≤ `T`; report the excluded views. Knee targets and recognition use all views.
  5. If the world frame turns out not to be camera-aligned (median trunk-vertical deviation > `T` on level views), stop and report. Elevation outputs become Unvalidated and the plan returns to you.
- Image orientation: portrait and landscape are both accepted; frames are rotated upright before the landmarker, and tilt is measured relative to the upright image axes.

### 5.5 Inputs allowed and forbidden

**Recognition input:** both sides and torso from all 33 landmarks (world xyz, image xy, visibility, presence, masks) plus causal motion features. **Forbidden:** true ID/side/posture, prescription, camera ID, file path, subject, clip duration, future frames and `p3d`.

**Angle input:** per candidate chain (left and right, leg and arm): 9 centered world coordinates scaled by summed bone length, 3 visibilities and the geometric angle. Degenerate chains (bone length < floor, collinear) are masked.

### 5.6 Cache

`artifacts/mediapipe_tasks/<fingerprint>/train/` on the private Volume. The fingerprint covers SDK, `.task` hash, options, schema, alignment policy, catalog and split hash. Writes are atomic with checksums and a completion manifest. Smoke and probe runs use a separate `_smoke/` prefix and can never feed the handoff.

## 6. Models and development protocol

**Folds:** four subject-grouped folds over the 16 train subjects, shared by recognition and angle. Report out-of-fold (OOF) results aggregated over all 16 subjects. Seeds, versions, split hash and config are logged.

### 6.1 Recognition (two levels)

- **Route (6 classes):** `{knee, thigh, arm} × {left, right}`. This is all the angle needs. Only `03/04` and `07/08` (thigh vs knee, same side and posture) are route-critical.
- **Exercise (16 classes)** plus side and posture, derived from class probabilities. Pairs that may be indistinguishable from landmarks (`01/02`, `05/06`: support vs no support) are reported as such. Classes are not merged in metrics.
- **Model:** one small causal temporal encoder (dilated causal conv or GRU, about 2–4 s of history at the processed frame rate, receptive field stated and unit-tested) with route and exercise heads. Clip-level loss on causally pooled features. Compare against a pooled-features baseline (logistic regression or GBM).
- **Decision rule:** a decision is stable when the same class has had probability ≥ `p_min` for ≥ `t_dwell` seconds. Below that, or during a switch, abstain. `p_min` and `t_dwell` are chosen on OOF results; Stage 11 recalibrates the probability threshold on calibration subjects.
- **Report:** route accuracy and coverage, 16-class balanced accuracy, macro-F1, per-class recall/precision, 16×16 confusion with an abstain column, side/posture accuracy and time to stable decision. All per exercise and per camera.

### 6.2 Angle

- **Candidates:**
  - (a) world-landmark geometry;
  - (b) a frame-level MLP on §5.5 inputs;
  - (c) a causal residual network over 8 or 16 frames, width 32, dilations covering the window.

  Each predicts `q05, q50, q95` (pinball loss + Huber on `q50`). Geometry gets its interval from OOF residual quantiles per target kind.
- **Routing:** evaluate with true route (diagnostic) and with **predicted** route (what ships). Misroutes and abstentions count against predicted-route coverage. Degrees from different targets are never subtracted.
- **Selection:** a learned candidate replaces geometry only if its OOF macro MAE (predicted route) is ≥ 0.5° lower, no exercise or camera margin is > 1° worse, and yield is not > 2 points lower. Otherwise geometry ships, with an empirical interval. Both outcomes are valid handoffs.
- **Report:** MAE, RMSE, bias, p95 error, per-rep range-of-motion error (rep extremes from the OptiTrack trace; method shared with Stage 12), jitter, yield, interval coverage and width. Results are frame-weighted and subject-macro, per exercise and per camera, with the worst 80-cell entries listed. Diagnostic-only exercises (§3.2) are reported in a separate block.

### 6.3 Compute discipline

Per variant (Lite, Full): geometry + MLP + one temporal config × 4 folds × 1 seed. Only the selected recipe is repeated with 3 seeds and refit on all 16 train subjects. No grid beyond this without a new budget approval. CPU workers for extraction; a T4 only if a training job exceeds 30 CPU-minutes.

## 7. Variant choice (Lite vs Full)

Pick the cheaper variant unless the other gives ≥ 1° lower OOF macro MAE (predicted route) **and** passes the device probe from P1 (≥ 15 fps sustained on the reference phone with the landmarker alone). Record the decision and the losing variant's numbers. The choice is final before Stage 12 starts.

## 8. Handoff bundle (consumed by Stage 12 and Stage 11)

Written to `artifacts/mediapipe_tasks/<fingerprint>/handoff_v1/` on the Volume. Stage 11 §1 checks every item.

| File | Content |
| --- | --- |
| `handoff_manifest.json` | Fingerprint, SDK version, `.task` name and SHA-256, options, split hash, catalog hash, schema version, `T`, variant, git commit |
| `catalog_v1.json` | Hashed catalog (§3) with the MVP angle-use column |
| `feature_schema_v1.json` | Ordered feature names, shapes, masks, history lengths, gap and reset rules |
| `recognizer.ckpt` | Recognition model refit on all train subjects, with `p_min` and `t_dwell` |
| `angle_head.ckpt` or `angle_geometry.json` | Selected angle path; geometry carries its OOF interval table |
| `oof_traces/` | Per train clip: OOF predicted route, angle `q05/q50/q95`, aligned OptiTrack angle, masks. **Stage 12 input** |
| `coverage_ledger.csv`, `support_table.csv` | §4 ledgers |
| `dev_report.json` | §6 metrics, variant decision, tilt diagnostic |
| `cost_ledger.json` | Every Modal job: function, wall time, resources, estimated cost |

A redacted summary goes into [MediaPipe results §B](../documentation/mediapipe_results_v1.md): aggregates only, no per-subject rows, no weights, no `.task`.

## 9. Budget and compute plan

The project Modal cap is **$50 total** ([master plan §5](./MASTER_PLAN.md)). This stage's slice is **≤ $25**:

| Step | Cap |
| --- | ---: |
| Metadata support table, DLT tilt diagnostic | $1 |
| Extraction: 16 train subjects × 16 × 5 views = 1,280 clips, Lite + Full | $8 |
| OOF development (§6.3) | $12 |
| Refit, 3 seeds, handoff | $4 |

Before STOP A, P1 times the Tasks landmarker locally on a few train-subject clips and produces a cost estimate. Every Modal job writes to `cost_ledger.json`. If projected spend for this stage exceeds $25, or cumulative project spend would exceed $50, stop and ask. No retries of a failed job beyond one without reporting.

## 10. Completion checklist

- [x] Metadata audit: catalog and 2,160 video slots reconciled; missing supervision identified.
- [ ] Code: Tasks extraction, schema, alignment, gap masks, two-level recognizer, angle candidates, train-only guard. Unit tests cover all 16 IDs, every formula, mirrored sides, degenerate chains, absent `p2d`, malformed middle rows, gaps, receptive field and no future leakage.
- [ ] Negative tests: a calibration/test subject in any input fails; `mp.solutions.pose` caches, GT2D fallback and smoke caches cannot produce a handoff.
- [ ] Exact SDK pin and `.task` SHA-256 recorded; Lite vs Full decided (§7).
- [ ] Support table published; tilt threshold `T` and frame-alignment check done (§5.4).
- [ ] OOF results for recognition and angle per exercise and per camera, worst cells listed, unsupported cells marked.
- [ ] Handoff bundle (§8) complete; cost ledger within the $25 slice.
- [ ] `mediapipe_results_v1.md` §B updated with redacted development aggregates. `configs/final_v1.yaml` unchanged.

## 11. Execution log

### 2026-12-13 — Legacy extraction (superseded)

- Inventory before the run: 132 expected jobs, 0 full CSVs, 29 truncated smoke CSVs, 103 missing.
- `modal run modal/run_mediapipe.py --no-smoke`, hardcoded `model_complexity=0`, cam2, `01/04/05/09/13`, all 27 subjects.
- Result: `n_jobs=132`, `status_counts={skipped_exists:75, ok:57}`; 132/132 CSVs under `artifacts/mediapipe/`.
- Commits: `bcf0b76`, `42f3500`, `828122f`, `9b7a574`.

### 2026-12-13 — Legacy diagnostic train (deviation; not promoted)

- `temporal_mp_v1` (window 32, hidden 64), 20/20 epochs; one heartbeat drop, resumed at epoch 20.
- Stage 07 evaluation on calibration and **test** subjects: test MAE 13.452°, RMSE 20.564°, geometry 15.399°, selective@0.8 13.781°. Baselines: GBR 13.912°, MLP 14.694°.
- Config marked `SUPERSEDED`; results in `mediapipe_results_v1.md` §A. Exposure recorded in §2.2.

### 2026-12-13 — Plan revisions

- Full catalog `01`–`16` and five views adopted; cam2/five-exercise scope kept only as the historical lab track.
- Scope reset to MVP: no annotation, clinician or new recordings. Rep counting and cues moved to Stage 12, demo app to Stage 13. Up direction decision U1. Gates per exercise and per camera with a 3-subject support floor. Modal cap $50.
