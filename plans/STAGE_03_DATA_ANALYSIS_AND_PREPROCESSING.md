# Stage 03 — Data Analysis and Preprocessing

**Status:** COMPLETED  
**Authorization:** Executed 2026-12-13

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

Implemented as planned: typed `SessionPaths` + annotation loaders; knee / elevation targets with OptiTrack Y-up; inventory-backed usability analysis; seeded subject splits frozen to JSON; processed CSV builder CLI; fixture tests; redacted docs. MediaPipe extraction deferred (schema documented only).

## 4. Tasks

1. Implement annotation parsers with strict shape checks — **Completed**
2. Implement angle / elevation target functions + unit tests — **Completed**
3. Implement session discovery using inventory from Stage 02 — **Completed**
4. Analyze completeness vs usability for the initial exercise set — **Completed** (Modal Volume metadata + spot-check p3d)
5. Implement subject-aware split module; freeze split file — **Completed**
6. Implement preprocessing CLI to emit processed parquet/csv (ignored) + summary markdown — **Completed** (CSV)
7. Document preprocessing decisions and exclusion codes — **Completed**
8. Commit code, tests, split lists, docs — **Completed** (push blocked: no git remote)

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/dataset/annotations.py` | Created |
| `ml/rehablens_ml/dataset/targets.py` | Created |
| `ml/rehablens_ml/dataset/splits.py` | Created |
| `ml/rehablens_ml/dataset/manifest.py` | Updated (nested `exercise_targets` unwrap) |
| `ml/rehablens_ml/preprocess/pipeline.py` | Created |
| `ml/scripts/build_processed_dataset.py` | Created |
| `configs/splits/subjects_v1.json` | Created (IDs only) |
| `documentation/preprocessing.md` | Created |
| `documentation/dataset_inventory.md` | Updated with Volume counts |
| `tests/fixtures/mini_session/` | Created (synthetic) |
| `tests/test_annotations.py` | Created |
| `tests/test_targets.py` | Created |
| `tests/test_splits.py` | Created |
| `tests/test_preprocess_pipeline.py` | Created |

## 6. Dependencies

- Stage 02 dataset on Modal Volume — **satisfied** (`rehablens-uco` / `uco_phyrehab_modal/`).
- Stage 01 config/logging — satisfied.

## 7. Validation

- Parser tests on synthetic fixtures — pass.
- Target angles in plausible degree ranges on real `subject00` samples — pass (see preprocessing.md).
- Split disjointness assertion — pass.
- Frame alignment + trailing corrupt-row handling — pass.
- No raw videos staged for commit — verified.
- Full unit suite — pass.

## 8. Expected deliverables

- Preprocessing library + CLI — **Done**
- Frozen subject splits — **Done**
- Analysis notes informing baseline exercise subset — **Done**

## 9. Git commits


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
9fcf3d8 feat(preprocessing): implement pose annotation loaders
a1d4abc feat(preprocessing): implement kinematic target computation
fff1f5c feat(training): add subject-aware dataset splitting
0fb391a feat(preprocessing): add processed dataset builder cli
dace330 fix(preprocessing): tolerate trailing corrupt annotation rows
```

(Plus docs commit for this stage log.)

## 10. Acceptance criteria

- [x] Loaders handle missing files without crash; return explicit status.
- [x] Targets match documented joint chains.
- [x] Subject splits are disjoint and seeded.
- [x] Analysis documents which incomplete sessions remain usable.
- [x] Processed outputs gitignored.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Frame count mismatch video vs labels | Truncate to min length; log on rows |
| Wrong vertical axis for elevation | Package `(0,-1,0)` + unit tests |
| JSON convenience files incomplete | Prefer per-clip txt; unwrap nested `exercises` |
| Corrupt trailing p3d rows | Skip bad-width lines; keep valid frames |

## 12. Execution log

- **Completed tasks:** 1–8.
- **Implementation notes:**
  - Real package `exercise_targets.json` is nested (`vertical` + `exercises`); loader unwraps for inventory/targets.
  - Some real `p3d.txt` files contain trailing single-token corrupt lines; loaders keep valid full-width rows.
  - MediaPipe feature extraction deferred to Stage 04+ (schema noted in summaries).
  - Full processed CSV materialization against the entire Volume tree not run on laptop (12GB remote); CLI verified on fixtures; angle/completeness analysis used Volume metadata + sample `p3d` pulls.
- **Tests / results:**
  - `PYTHONPATH=ml ml/.venv/bin/python -m pytest tests/ -v` → all passed (Stage 03 + regression).
  - CLI on fixture: `build_processed_dataset.py --root tests/fixtures/mini_session` → 1 session emitted, 1 excluded.
- **Commits:** see section 9.
- **Deviations:**
  - Emitted CSV (not parquet) to avoid adding pyarrow; still gitignored via `/data/` + `*.csv` rules with documentation exceptions.
  - Combined 2D/3D loader work into one annotations module/commit pair rather than two thin commits.
  - GitHub push not performed (no `origin` remote).
- **Remaining issues:**
  - Configure git remote for push.
  - Optional: Modal job to write full `data/processed/v1` tables onto the Volume (library ready).
  - Stage 04 may consume frozen splits + processed schema.
