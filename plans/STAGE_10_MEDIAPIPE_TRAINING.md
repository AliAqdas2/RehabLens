# Stage 10 — Phone-aligned MediaPipe Training

**Status:** Revised · ready to execute  
**Authorization required:** Yes (original 2D extraction authorized 2026-12-13; this revision supersedes that training target)  
**Depends on:** Stages 01–09 tooling and Volume package

---

## 1. Objective

Train one angle model on the **same pose front-end the phone will run**: MediaPipe Tasks Pose Landmarker, world landmarks in, small regressor or pure geometry out. The fit covers the **full exercise catalog `01`–`16` and every angle target** in the package, not the five-exercise lab subset. Maximize held-out angle accuracy inside a live-feedback latency budget.

`configs/final_v1.yaml` stays the GT2D lab freeze. It is not a candidate for the app.

## 2. What already happened, and why it does not ship

Stages 04–09 fit and froze a temporal CNN on lab `cam*_p2d.txt` joints (`feature_source: gt2d`).

| Model | Feature source | Test MAE (°) |
| --- | --- | ---: |
| Geometric angle | GT2D cam2 | 5.971 |
| `final_v1` temporal, window 32, hidden 64 | GT2D cam2 | 7.135 |

On clean lab joints, the geometric angle beat the learned net. The product front-end was always MediaPipe. That path was only smoke-tested.

The first Stage 10 pass then extracted a corpus the phone cannot consume:

| Choice in the 2026-12-13 run | What the phone actually does |
| --- | --- |
| `mp.solutions.pose` (legacy graph) | MediaPipe Tasks `PoseLandmarker` (`.task` file) |
| `model_complexity=0` hardcoded (lite) | A pinned lite **or** full `.task`, chosen by measurement |
| 3 joints, image **pixels** (`x * width`, `y * height`) | Normalized image coords plus **world** landmarks in meters |
| `pose_world_landmarks` dropped | World landmarks come from the same pose pass and are the angle signal |
| `temporal_mp_v1`: window 32, hidden 64, copied from GT2D | Short window; geometric 3D angle first; a small residual only if it earns its keep |

Extraction itself finished: `n_jobs=132`, `ok_or_skip=132`, **132/132 full CSVs** under Volume `artifacts/mediapipe/` for cam2 × exercises `01,04,05,09,13`. Those files are a legacy 2D-lite cache. **Do not train `temporal_mp_v1` on them and do not promote that run.** The older `dl/pipeline` already stored world landmarks (`mpw_*`) at complexity 1; V2 dropped both.

## 3. Accuracy and efficiency decisions (pre-registered)

Selection uses **calibration MAE only**. Test is read once after the winner is frozen.

**Landmarker.** Probe `pose_landmarker_lite` and `pose_landmarker_full` on the smoke subjects already listed in `temporal_mp_v1.yaml`, camera 2. The probe must include at least one exercise of **each** target kind below (knee, thigh elevation, upper-arm elevation), not only `01/04/05/09/13`. Score = geometric angle MAE from **world** landmarks vs OptiTrack, on calibration subjects in that probe, plus the fraction of frames with all three chain landmarks visible (`visibility ≥ 0.5`). The probe chooses the landmarker. It does not choose which exercises are trained.

- Ship **full** when it beats lite by **≥ 1.0°** calibration MAE or lifts visible-frame rate by **≥ 5 points**.
- Otherwise ship **lite** (cheaper live loop).
- Do not extract the corpus with **heavy**. Heavy is a one-clip sanity check only if full visibility collapses.

Pin the chosen `.task` file name and SHA-256 in the experiment notes. Training and the app must load that exact file. Bump the MediaPipe Python package to a Tasks-capable release and record the version (the current image pins `mediapipe==0.10.18` for the legacy graph).

**Full exercise and angle set.** One model, one feature contract, every movement the package defines. Stages 04–09 and the legacy 132-CSV extract used only `01, 04, 05, 09, 13` and only `knee_angle` plus `upper_arm_elevation_vs_vertical`. `thigh_elevation_vs_vertical` was never trained. That subset is retired for this stage.

Labels come from package `exercise_targets.json`. Every id `01`–`16` is extracted, fit, and scored. The `target` string on each id is the angle that id is trained on. All three kinds are in the model:

| Target kind | Angle | Exercises |
| --- | --- | --- |
| `knee_angle` | Interior angle at the knee | `01`, `02`, `04`, `05`, `06`, `08` |
| `thigh_elevation_vs_vertical` | Thigh vs vertical up | `03`, `07` |
| `upper_arm_elevation_vs_vertical` | Upper arm vs vertical up | `09`, `10`, `11`, `12`, `13`, `14`, `15`, `16` |

If the JSON assigns a different kind to an id, the file wins and that id stays in the fit. If it names an angle the code does not compute yet, add that angle in this stage and train it. Do not drop an exercise because it is standing, a straight-leg raise, or outside the old five.

| ID | Movement | Posture | Side | Chain |
| --- | --- | --- | --- | --- |
| 01 | Knee bend, no support | Seated | Left | hip → knee → ankle |
| 02 | Knee bend, with support | Seated | Left | hip → knee → ankle |
| 03 | Lift the extended leg | Supine | Left | hip → knee → ankle |
| 04 | Knee bend, bed support | Supine | Left | hip → knee → ankle |
| 05 | Knee bend, no support | Seated | Right | hip → knee → ankle |
| 06 | Knee bend, with support | Seated | Right | hip → knee → ankle |
| 07 | Lift the extended leg | Supine | Right | hip → knee → ankle |
| 08 | Knee bend, bed support | Supine | Right | hip → knee → ankle |
| 09 | Shoulder flexion | Seated | Left | shoulder → elbow → wrist |
| 10 | Horizontal weighted openings | Standing | Left | shoulder → elbow → wrist |
| 11 | External rotation, elastic band | Standing | Left | shoulder → elbow → wrist |
| 12 | Circular pendulum | Standing | Left | shoulder → elbow → wrist |
| 13 | Shoulder flexion | Seated | Right | shoulder → elbow → wrist |
| 14 | Horizontal weighted openings | Standing | Right | shoulder → elbow → wrist |
| 15 | External rotation, elastic band | Standing | Right | shoulder → elbow → wrist |
| 16 | Circular pendulum | Standing | Right | shoulder → elbow → wrist |

`posture_id` must include standing (`10`–`12`, `14`–`16`) as well as seated and supine. Chain indices stay the four BlazePose triplets (lower/upper × left/right). Camera stays **cam2** (phone frontal view). A clip with no `p3d` or no video is logged with a reason and left out of the gradient step. The exercise id is still in the spec, the coverage table, and the results doc. Expected jobs: 27 subjects × 16 exercises × cam2 (432), minus logged gaps.

Geometric `angle_mp3d` and the OptiTrack label use the **same** kind for that exercise: knee interior angle, or segment vs vertical. A row from `03` is a thigh-elevation sample. A row from `11` is an upper-arm sample. They are not filtered out and not relabeled as knee angle.

**Features (phone-identical).** For that exercise’s three-joint chain:

| Field | Source | Notes |
| --- | --- | --- |
| `mpw_j{0,1,2}_{x,y,z}` | `pose_world_landmarks` | Hip-origin meters. Primary geometry. |
| `mp2d_j{0,1,2}_{x,y}` | `pose_landmarks` | **Normalized [0, 1].** Do not multiply by image width/height. |
| `mp2d_j{0,1,2}_vis` | landmark visibility | Abstain cue. |
| `angle_mp3d` | world xyz, existing `geometric_target_from_joints(..., dims=3)` | No learned weights. |
| `angle_mp2d` | normalized xy | Diagnostic only. |
| `target_deg` | OptiTrack `p3d.txt` | Train label. Never a phone input. |

Drop `camera_id` from the model. Training is cam2-only, and the phone has no lab camera index. Keep `chain_id`, `side_id`, `posture_id` (known from the assigned exercise).

Normalize world joints the same way as `normalize_chain_xy`: subtract the proximal joint, divide by the proximal–distal length, and extend that helper to 3D. The geometric angle is already scale-invariant.

**Cache path.** `artifacts/mediapipe_tasks/<lite|full>/`. Skip-if-exists must not treat `artifacts/mediapipe/*.csv` as a hit.

**Models, smallest first.**

1. **Geometric 3D** — `angle_mp3d` with no network. This is the efficiency ceiling and, given the GT2D result, the accuracy baseline to beat.
2. **Residual temporal** — predict a correction `δ` so `ŷ = angle_mp3d + δ`.
   - Window **8** and **16** only. Window 32 is about one second of lag at 30 fps and lost to geometry on GT2D.
   - `hidden=32`, `emb_dim=8`, dropout `0.1`. Wider nets stay off unless window 8 and 16 both miss the promotion bar.
   - Per-frame features: 9 normalized world coords + 3 visibilities + `angle_mp3d` (13) plus the three embeddings.
3. Promote the residual only when its **calibration MAE is at least 0.5° lower** than geometric 3D on the **full** `01`–`16` mix, and it does not raise calibration MAE by more than 1.0° on any target kind. Otherwise freeze geometric 3D plus abstention. Either winner is scored on every exercise and every angle.

**Abstention.** Fit on calibration only. Score = interval half-width when a residual model exists; otherwise `1 - min(chain visibility)`. Report selective MAE at target coverage 0.8 on test, once.

**Latency budget (documented, not a second vision model).** One Pose Landmarker in VIDEO mode. The regressor, if any, stays under 100k parameters and is meant to run on CPU in well under a millisecond. Pose is the cost. No RGB angle network.

## 4. Scope

**In scope**

- Tasks Pose Landmarker probe (lite vs full) on the smoke subject set, with every target kind represented.
- Full re-extraction for all subjects × exercises `01`–`16` × camera `2`, chosen variant only. Every angle kind in `exercise_targets.json` is in the tables.
- Subject splits: frozen `configs/splits/subjects_v1.json`.
- Geometric 3D baseline and the residual grid above.
- Stage 07 metrics (cal ≠ test).
- Redacted `documentation/mediapipe_results_v1.md` with the landmarker id, coverage per exercise, geometric vs residual, MAE overall and **per exercise and per target kind**, and a short comparison to GT2D `final_v1` as context (that lab number is the five-exercise subset only).
- Experiment YAMLs under `configs/experiments/` (`temporal_mp_geom_v1`, `temporal_mp_w8_h32`, `temporal_mp_w16_h32`). Retire `temporal_mp_v1.yaml` as a non-shipping reference or point it at the new feature contract. Do not launch it on the legacy CSVs.

**Out of scope**

- React Native UI (Stage 11 owns the runtime contract and export).
- Editing `configs/final_v1.yaml` or retraining the GT2D freeze.
- Heavy-landmarker corpus, window 32, hidden 64, end-to-end RGB models.
- Training or exporting a checkpoint fit only on `01, 04, 05, 09, 13`, or only on `knee_angle`.
- Public weight release.

## 5. Tasks

1. Leave `artifacts/mediapipe/` in place as the legacy 2D cache. Do not delete it. Do not train on it.
2. Add a Tasks extractor that writes world xyz, normalized xy, visibility, `angle_mp3d`, and the OptiTrack target. Share landmark indices and the angle function with `mediapipe_feats.py` so Stage 11 calls the same code.
3. Run the lite vs full probe. Record the winner and file hash.
4. Extract the full cam2 corpus for that winner: exercises `01`–`16`, all three angle kinds. Log `ok` / `skip` / `fail` and visibility rate per exercise.
5. Score geometric 3D on train/cal/test for every exercise and every target kind (fit nothing on test).
6. Train the two residual configs on that same full mix. Select on calibration with the 0.5° bar and the per-kind cap.
7. One locked test readout, with a row per exercise and a row per target kind. Write the redacted results doc.
8. Commit configs and docs only.

## 6. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/features/mediapipe_feats.py` | 3D normalize; stop pixel scaling for the phone contract |
| `ml/rehablens_ml/features/table_builder.py` | Tasks extraction; world landmarks; new columns |
| `ml/modal/run_mediapipe.py` | New output dir; lite/full probe; stop hardcoding complexity 0 as the corpus |
| `ml/rehablens_ml/models/temporal.py` | Residual head option (`ŷ = angle_mp3d + δ`) or an equivalent input feature |
| `configs/experiments/temporal_mp_*.yaml` | Geom + w8/h32 + w16/h32 |
| `configs/experiments/temporal_mp_v1.yaml` | Mark superseded; do not train |
| `documentation/mediapipe_results_v1.md` | Create |
| `tests/` | Feature schema, normalized coords, world-angle fixture |

## 7. Volume layout

```text
/data/
  uco_phyrehab_modal/
  artifacts/mediapipe/                 # legacy 2D lite cache — do not train
  artifacts/mediapipe_tasks/lite/      # probe, maybe unused after selection
  artifacts/mediapipe_tasks/full/      # probe and/or full corpus
  checkpoints/<experiment_id>/
  metrics/<experiment_id>/
```

No Drive URLs, videos, raw CSVs, or checkpoints in git.

## 8. Validation

- Probe table: lite vs full, calibration geometric MAE, visibility rate, chosen variant + SHA-256.
- Corpus coverage: clips ok / failed for every id `01`–`16`, frames with finite `angle_mp3d`, counts per target kind.
- No subject leakage. Windows stay inside one clip.
- Winner documented with n, MAE, RMSE, selective@0.8, plus the same metrics per exercise and per target kind. `03` and `07` (thigh elevation) and `10`–`12`, `14`–`16` (standing upper limb) appear in that table.
- `configs/final_v1.yaml` byte-stable.
- Phone feature row does not depend on image width or height.

## 9. Expected deliverables

- Tasks feature corpus on the Volume for the chosen landmarker, exercises `01`–`16`.
- Calibration-selected candidate trained on every exercise and every angle: geometric 3D, or residual window 8/16 hidden 32.
- Redacted results doc and configs for the Stage 11 freeze.

## 10. Git commits (expected)

**Authorship:** sole-authored; no coding-agent `Co-authored-by` trailers.

```text
feat(mediapipe): extract tasks pose world landmarks
feat(training): add phone-aligned mediapipe experiment configs
docs(mediapipe): publish redacted mediapipe_results_v1
docs(stage-10): record phone-aligned mediapipe training
```

## 11. Acceptance criteria

- [ ] Corpus is Tasks Pose Landmarker output, not `mp.solutions.pose`.
- [ ] Chosen variant is lite or full, justified by the pre-registered probe.
- [ ] Rows contain world xyz and normalized image xy (no pixel scaling).
- [ ] Training, selection, and the locked test use exercises `01`–`16` and every target kind (`knee_angle`, `thigh_elevation_vs_vertical`, `upper_arm_elevation_vs_vertical`, plus any other kind named in `exercise_targets.json`).
- [ ] Geometric 3D is scored on that full set; a residual model is kept only if it clears +0.5° overall calibration MAE and stays within +1.0° on each target kind.
- [ ] Window ≤ 16 and hidden ≤ 32 on any learned model that ships.
- [ ] Held-out test metrics and selective@0.8 written once, overall and per exercise and per target kind.
- [ ] GT2D `final_v1` unchanged. Legacy `artifacts/mediapipe/` not used as the training source.
- [ ] No confidential media or checkpoints committed. Commits sole-authored.

## 12. Risks

| Risk | Handling |
| --- | --- |
| Tasks API differs across MediaPipe versions | Pin package version and `.task` SHA-256 |
| Full landmarker too slow on device | Probe prefers lite inside 1.0°; Stage 11 records the delegate and fps |
| World-landmark MAE high on standing upper-limb or straight-leg raise | Report every exercise and every angle; abstain on low visibility; do not drop the id from the model |
| Someone resumes `temporal_mp_v1` on the old CSVs | Config marked superseded; new directory; separate experiment ids |
| Pose failures | Status CSV; train on finite `angle_mp3d` rows; count drops |

## 13. Execution log

### 2026-12-13 — Legacy extraction (superseded)

- Inventory before the run: 132 expected jobs, 0 full CSVs, 29 truncated smoke CSVs, 103 missing.
- `modal run modal/run_mediapipe.py --no-smoke` with hardcoded `model_complexity=0`.
- Summary: `n_jobs=132`, `ok_or_skip=132`, `status_counts={skipped_exists:75, ok:57}`.
- Post-extract: **132/132** full CSVs, 0 truncated, under `artifacts/mediapipe/`.
- Commits on that path: `bcf0b76`, `42f3500`, `828122f`.
- Those CSVs stay on the Volume as a diagnostic cache. They are not the Stage 10 training set after this revision.

### 2026-12-13 — Plan revision

- Training target moved to Tasks Pose Landmarker + world landmarks + geometric 3D, with a small residual only if calibration MAE improves by ≥ 0.5°.
- `temporal_mp_v1` (window 32, hidden 64, legacy 2D pixels) is not the phone model.

### 2026-12-13 — Full catalog

- Phone model scope set to exercises `01`–`16` and every angle target in `exercise_targets.json`, including `thigh_elevation_vs_vertical` (`03`, `07`) and standing upper-limb ids `10`–`12`, `14`–`16`.
- The five-exercise subset remains the historical GT2D lab track only.

### 2026-12-13 — Legacy diagnostic train (deviation; not promoted)

- Before the revision was applied as the active training target, `temporal_mp_v1` was trained and evaluated on the legacy `artifacts/mediapipe/` CSVs.
- Train: 20/20 epochs; Volume `checkpoints/temporal_mp_v1/last.ckpt`. Client heartbeat dropped once after epoch 20; `--resume` confirmed epoch 20 and rewrote metrics (`test_mae≈13.452`).
- Eval (Stage 07): `metrics/temporal_mp_v1/evaluation_mp_v1.json` — test MAE **13.452°**, RMSE 20.564°, geometric MP 15.399°, selective@0.8 risk MAE 13.781° (no gain vs full coverage).
- Baselines on same CSVs: GBR 13.912°, MLP 14.694°.
- Config marked `SUPERSEDED`; results recorded in `documentation/mediapipe_results_v1.md` §A as diagnostic only.
- **Revised Stage 10 tasks (Tasks landmarker, world landmarks, `01`–`16`) remain Pending.** Execution stopped for explicit confirmation before starting the Tasks rewrite under the revised acceptance criteria.
