# Stage 03 — Data Analysis and Preprocessing

**Status:** Planned · not started  
**Authorization required:** Yes

---

## 1. Objective

Turn the audited UCO package into reproducible, subject-aware training artifacts: aligned pose targets, derived angles per exercise definition, validated multi-camera availability, and documented exploratory analysis — without data leakage.

## 2. Scope

**In scope**

- Loaders for `cam*_p2d.txt`, `p3d.txt`, and video frame counts.
- Frame alignment / length mismatch handling.
- Angle target computation from `exercise_targets.json` / PROJECT_CONTEXT.
- Exploratory summaries: per-exercise availability, camera coverage, angle ranges.
- Subject-aware split generator (train/cal/test) with fixed seeds.
- Optional MediaPipe feature extraction job definition (may start here, finish in Stage 04 if heavy).

**Out of scope**

- Final model architecture training loops (Stage 04+).
- Selective conformal calibration fitting (Stage 05/07).

## 3. Technical approach

1. Implement typed records: `SubjectId`, `ExerciseId`, `CameraId`, `SessionPaths`.
2. Parse 2D (6 floats/frame) and 3D (9 floats/frame) annotations; validate finite values.
3. Compute targets:
   - Knee exercises: joint angle at knee from hip–knee–ankle.
   - Elevation exercises: upper-arm vs OptiTrack vertical (Y-up convention documented in legacy `VERTICAL_AXIS.md`).
4. Multi-view: keep per-camera samples; do not require all five cams for inclusion unless experiment says so.
5. Build feature schema for MediaPipe landmarks + visibility + camera id / posture embeddings.
6. Persist processed tables under gitignored `data/processed/` or Modal Volume; commit schema docs + small fixtures only.
7. Split: `GroupShuffleSplit` on subject with ratios e.g. 60/15/25; persist subject ID lists as tracked JSON (IDs only).

## 4. Tasks

1. Implement annotation parsers with strict shape checks.
2. Implement angle / elevation target functions + unit tests.
3. Implement session discovery using inventory from Stage 02.
4. Analyze completeness vs usability for the initial exercise set.
5. Implement subject-aware split module; freeze split file.
6. Implement preprocessing CLI to emit processed parquet/csv (ignored) + summary markdown.
7. Document preprocessing decisions and exclusion codes.
8. Commit code, tests, split lists, docs.

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/dataset/annotations.py` | Create |
| `ml/rehablens_ml/dataset/targets.py` | Create |
| `ml/rehablens_ml/dataset/splits.py` | Create |
| `ml/rehablens_ml/preprocess/pipeline.py` | Create |
| `ml/scripts/build_processed_dataset.py` | Create |
| `configs/splits/subjects_v1.json` | Create (IDs only) |
| `documentation/preprocessing.md` | Create |
| `tests/fixtures/mini_session/` | Create (synthetic) |
| `tests/test_annotations.py` | Create |
| `tests/test_targets.py` | Create |
| `tests/test_splits.py` | Create |

## 6. Dependencies

- Stage 02 dataset on disk or Modal Volume.
- Stage 01 config/logging.

## 7. Validation

- Parser tests on synthetic fixtures.
- Target angles in plausible degree ranges on real sample sessions.
- Split disjointness assertion (no subject overlap).
- Frame alignment report for spot-checked sessions.
- No raw videos staged for commit.

## 8. Expected deliverables

- Preprocessing library + CLI.
- Frozen subject splits.
- Analysis notes informing baseline exercise subset.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(preprocessing): implement 2d pose annotation loader
feat(preprocessing): add 3d pose annotation parser
feat(preprocessing): implement kinematic target computation
feat(training): add subject-aware dataset splitting
feat(preprocessing): add processed dataset builder cli
test(preprocessing): validate annotation alignment edge cases
docs(preprocessing): document target definitions and exclusions
```

## 10. Acceptance criteria

- [ ] Loaders handle missing files without crash; return explicit status.
- [ ] Targets match documented joint chains.
- [ ] Subject splits are disjoint and seeded.
- [ ] Analysis documents which incomplete sessions remain usable.
- [ ] Processed outputs gitignored.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Frame count mismatch video vs labels | Truncate to min length; log rate |
| Wrong vertical axis for elevation | Reuse validated OptiTrack Y-up finding; unit test signs |
| JSON convenience files incomplete | Prefer per-clip txt as source of truth |

## 12. Execution log

_Filled after authorization._
