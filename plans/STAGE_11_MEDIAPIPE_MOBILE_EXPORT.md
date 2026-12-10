# Stage 11 — Export, device parity, calibration and the locked test (MVP release R1)

**Status:** **Deferred (2026-12-13).** Device parity, calibration fit, the locked test and the app are on hold while the MVP models are trained on train subjects only (see [Stage 10](./STAGE_10_MEDIAPIPE_TRAINING.md) and `ml/rehablens_ml/mvp/HANDOFF.md`). The plan below is kept for later.
**Depends on:** the [Stage 10](./STAGE_10_MEDIAPIPE_TRAINING.md) handoff bundle and the frozen [Stage 12](./STAGE_12_REP_COUNTER_AND_CUES.md) policy.
**Authorization required:**
- **STOP C** before calibration subjects are touched.
- **STOP D** before the single test read.

See [master plan §9](./MASTER_PLAN.md).
**Modal budget slice:** ≤ $7.

**Release unit:** one pinned MediaPipe Tasks `.task`, the trained recognizer (TFLite), the selected angle path (TFLite head or documented geometry), calibration values, the Stage 12 policy, cue text and a **capability registry** that gives each output its status. Each capability passes or fails its own gate. A failing capability is disabled in the app and does not block the others.

---

## 1. Verify the handoff

Before any export work, check the Stage 10 `handoff_manifest.json` against the authoritative catalog, split file and Stage 12 policy:

- The `.task` SHA-256, SDK version, options, schema, catalog, split hash, `T` and variant match across checkpoint, policy and manifest.
- The coverage ledger covers all 16 exercises and five views for recognition. It also covers angle support for every exercise that has `p3d`. Unsupported cells (< 3 subjects) are listed as such.
- Cache provenance: no smoke, legacy (`mp.solutions.pose`), GT2D, calibration or test inputs.

Any mismatch stops the stage.

## 2. Export

1. `ml/scripts/export_tflite.py`: pinned converter versions and batch-one eval-mode wrappers.
   - Export the recognizer, plus the angle head only if Stage 10 selected a learned one.
   - Use float32 first and smoke-load each model in the TFLite interpreter.
   - Reject unsupported ops.
   - float16 is allowed only if it passes §4.1; int8 is out of scope for the MVP.
2. If geometry won, export no angle model. The angle path is the documented function plus its interval table in `angle_geometry.json`.
3. Freeze tensor names, shapes, dtypes, history lengths, masks, time base and reset rules in `documentation/mobile_inference_contract.md`.
   - The recognizer takes landmarks only. It never receives an assignment, true ID or camera.
   - The angle output is `q05/q50/q95` in absolute degrees in the package convention (Stage 10 §3.3).
   - The display conversion belongs to Stage 13.

## 3. Android reference implementation

The target is one recent mid-range Android phone, the **reference device**, recorded by model, OS and SoC. "Supported" means this device only.

`mobile/android/` (Kotlin):

| Module | Content |
| --- | --- |
| `core` | MediaPipe Tasks `PoseLandmarker` (VIDEO mode, same pinned SDK and options), upright unmirrored input, strictly increasing timestamps, accelerometer tilt gate (`T`), feature builder, TFLite runners, angle routing from the **predicted** route, Kotlin port of the Stage 12 counter and cues, reset and gap rules |
| `harness` | No product UI. File-replay mode (MP4 or landmark fixtures → outputs log) and live-camera benchmark mode |

Rules:
- Use a bounded latest-frame queue, one landmarker and one interpreter per model, with reused buffers.
- Mirror only the preview.
- Reset on tracking loss, discontinuities, camera switches and route changes. Never show an old angle as current.
- No network calls, no frame storage.

## 4. Parity and device budget (train-partition data and synthetic fixtures only)

### 4.1 Numerical parity (host)

Golden sequences:
- synthetic landmark fixtures (committed);
- landmark sequences from a few train-subject clips (kept on the Volume or gitignored locally, never committed).

Run them through the Python reference, the TFLite interpreter and the Kotlin `core` (JVM unit tests). Requirements:
- Angle estimates and interval endpoints agree to ≤ 0.1°.
- Class probabilities agree within 1e-4.
- Identical stable decisions, rep events, counts and cues.

Cover extreme angles, tilt over `T`, mirrored preview, frame drops, tracking loss and recovery, partial cycles and route switches.

### 4.2 Same-RGB parity (device)

Replay a small set of train-subject clips (open question Q2: copying them temporarily to the phone) through Python Tasks and Android Tasks with identical timestamps. Measure:
- pose misses;
- world-landmark differences;
- angle drift: ≤ 0.5° increase in matched macro MAE, no exercise > 1° worse, ≤ 2 points yield loss;
- count and cue differences.

Delete the clips afterwards and record the deletion.

### 4.3 Live budget (device)

On the reference device, warm up, then run 5 minutes continuously with the full pipeline (landmarker + recognizer + angle + policy). Requirements:
- ≥ 15 processed fps;
- p95 capture-to-result latency ≤ 100 ms over the final 2 minutes.

Also report:
- per-component p50/p95 latency;
- dropped frames and peak memory;
- whether thermal throttling occurred;
- combined artifact size;
- CPU vs GPU delegate for the landmarker.

These are engineering numbers for one device, not a device-class claim.

If §4 fails and a cheaper option exists (Lite, float16 or a lower processing rate that still meets 15 fps), it may be tried **once** on train data. A changed fingerprint means re-checking §1 and §4.1. Otherwise stop and report.

## 5. Preregistration (frozen at STOP C, before calibration data is read)

Commit (with your approval) `configs/mvp_gates_v1.yaml`, containing:
- the gate values in §7;
- the clip-decision definition (§6);
- the 3-subject support floor;
- the list of shown vs diagnostic-only exercises;
- the disclosure text from Stage 10 §2.2.

Nothing in this file changes after calibration starts.

## 6. Calibration (after STOP C)

1. Extract the four calibration subjects, all views, with the frozen fingerprint. Follow Stage 10 accounting.
2. Run the **exported** pipeline as a host replay (TFLite interpreter + Python policy, parity-checked in §4.1).
3. Fit only:
   - the recognizer probability threshold `p_min`, as the smallest value giving route accuracy ≥ 0.95 on accepted decisions;
   - an angle interval correction per target kind (split conformal, nominal 90%), pooled across exercises within a kind because there are only four subjects.
4. `T`, the counter and cue parameters, `t_dwell` and the typical bands stay frozen from Stages 10 and 12.
5. Report calibration support per exercise. Pooled-frame coverage is not a per-subject guarantee, and the report says so.
6. **Clip decision definition** (used in calibration and test): the clip's outcome is the **last stable decision** before clip end, or "abstain" if none occurred. Time to first stable decision and the number of switches are also reported.
7. Save `configs/final_mp_v1.yaml` with hashes of:
   - `.task`, TFLite files, geometry table, catalog, schema, split;
   - policy, cue text, gates and calibration values;
   - SDK version, reference-device profile and git commit.

   A private manifest goes to `artifacts/final_mp_v1/` (gitignored) and the Volume.

## 7. Gates (proposed defaults; confirm at STOP C)

All gates use the **predicted** route and apply per exercise and per camera margins. The 80 cells are reported with the worst listed but not individually gated. Any margin with < 3 distinct test subjects with valid reference is **unsupported**: reported, not gated, and the related output stays Unvalidated for that exercise.

| Capability | Reference | Gate to earn the status | Status if passed | If failed |
| --- | --- | --- | --- | --- |
| 1. Recognition (closed set) | Clip ID, side, posture | Route accuracy on decided clips ≥ 0.95 and decision coverage ≥ 0.80 overall; per exercise: recall (abstain = miss) ≥ 0.60 and side accuracy ≥ 0.90; per camera: route accuracy ≥ 0.90 | **Validated** for passing exercises; open-set behavior (rest, other movements) always Unvalidated | That exercise's detection is shown as Unvalidated |
| 2. Angle + interval (`01`–`09`, `13`) | OptiTrack | Per exercise and per camera: 90% interval coverage ≥ 0.85; MAE on correctly routed accepted frames ≤ 15°; yield over all aligned labeled frames ≥ 0.50. Overall selective MAE ≤ unfiltered MAE | **Validated** (level phone, tested views) | Angle hidden for that exercise |
| 2b. Angle (`10`–`12`, `14`–`16`) | OptiTrack | Metrics reported only | Diagnostic (debug overlay) | — |
| 3. Rep count | Same counter on test OptiTrack traces | Per exercise: exact-count agreement ≥ 0.70, count MAE ≤ 0.5, completion-event F1 ≥ 0.80 within ±0.5 s | **Unvalidated — reference-checked, not human-verified** | Counting disabled for that exercise |
| 4a. Range vs goal/typical, incomplete return, too fast | Same rule on test OptiTrack traces | Per cue, per exercise: precision ≥ 0.80 and false cues ≤ 1 per minute | **Unvalidated — reference-checked** | Cue disabled for that exercise |
| 4b. Wrong side / exercise | Clip labels via simulated assignments | False alarm with the true assignment ≤ 0.05 per clip; detection ≥ 0.80 for side swaps and for movement swaps | **Validated** | Cue disabled |
| 4c. Poor tracking | Risk–coverage on test angle error | Reported: flagged frames have higher error than unflagged | Unvalidated (always on) | — |
| 4d. Torso lean, shoulder shrug | None | Firing rates reported, descriptive only | **Experimental**, off by default | — |
| Device | Reference device | §4.3 | Supported on that device | Demo labeled "below budget" |

**Simulated assignments:** for each test clip, pair its stable prediction once with the true exercise (the cue must stay silent) and with every other exercise (movement swap) and with its side twin (side swap). The cue must fire. Assignment never changes recognition output.

## 8. One locked test (after STOP D)

1. Extract the seven test subjects with the frozen fingerprint. Test clips never leave Modal and are never put on a device.
2. `ml/modal/validate_tasks.py` (new; does not reuse the GT2D `validate_final.py` data path):
   - verifies `final_mp_v1.yaml` and `mvp_gates_v1.yaml` hashes;
   - refuses to run if a completed test-run record exists;
   - replays each stream chronologically with predicted routing.

   In the same run it computes:
   - true-route and geometry diagnostics (never fed to the live path);
   - the OptiTrack reference counter and cues;
   - the simulated assignments.

   All metrics are computed before anything is written. If the job crashes before the report is written, a rerun is allowed and logged. Once the report exists, no rerun.
3. Apply §7 mechanically and write `configs/capability_registry_mvp_v1.yaml`. Each capability and exercise gets its status, enabled flag and the evidence pointer. No threshold, checkpoint, exercise list or gate changes after the read. A follow-up needs a new version and new subjects.

## 9. Report and contract

`documentation/evaluation_report_final_mp.md`:
- the disclosure of prior test and calibration exposure (Stage 10 §2.2);
- counts of subjects, clips, labeled frames, detected poses, predicted and accepted frames, and rejection reasons;
- all §7 metrics per exercise and per camera, the worst 80-cell entries, unsupported cells, failures and zeros;
- device results, with the explicit note that these are engineering results on one device and not clinical validity;
- cam2 separately for context.

Historical lab and legacy numbers are not matched controls.

`documentation/mobile_inference_contract.md`, organized per exercise:
- indices, formulas and the display conversion pointer;
- tensors, history and reset rules, the tilt gate, decision rules;
- policy parameters, cue priority, capability registry format and timing.

Also update `REPRODUCTION.md`, `LIMITATIONS.md`, the MediaPipe results doc and the master plan.

## 10. Files

| Path | Action |
| --- | --- |
| `ml/scripts/export_tflite.py` | Create |
| `ml/modal/calibrate_tasks.py`, `ml/modal/validate_tasks.py` | Create |
| `mobile/android/core`, `mobile/android/harness` | Create |
| `configs/mvp_gates_v1.yaml`, `configs/final_mp_v1.yaml`, `configs/capability_registry_mvp_v1.yaml` | Create (commit with approval) |
| `documentation/mobile_inference_contract.md`, `documentation/evaluation_report_final_mp.md` | Create |
| `tests/test_export_parity.py`, `tests/test_validate_tasks_lock.py` | Create |
| Model binaries, `.task`, landmark fixtures from the dataset | Never committed (gitignored `artifacts/final_mp_v1/`, Volume) |

## 11. Completion checklist

- [ ] Handoff verified (§1); export loads; contract written.
- [ ] Numerical, same-RGB and live-budget parity on the reference device (§4).
- [ ] Gates file committed before calibration (§5); calibration fitted and frozen (§6).
- [ ] One locked test run; capability registry written mechanically (§8).
- [ ] Report and contract published, with disclosure. Cost ledger within the $7 slice. No private media, per-subject predictions, binaries or credentials in Git. `configs/final_v1.yaml` unchanged.

## 12. Execution log

_Empty. Filled after authorization._
