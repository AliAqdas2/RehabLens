# RehabLens — Master Implementation Plan

**Status:** Stages 01–09 complete (GT2D lab path) · MediaPipe product path planned as Stages 10–11 · awaiting Stage 10 authorization  
**Last updated:** 2026-12-13  
**Branch:** `master`  
**Scope of this document:** ML training track on the confidential UCO PhysRehab package (`uco_phyrehab_modal`), aligned with RehabLens selective-assessment goals.

---

## 1. Project objectives and intended model

RehabLens assesses clinician-assigned rehabilitation exercises from a single RGB phone camera. The research contribution is **calibrated, selective assessment**: report joint/phase findings only when view quality and joint visibility support them; otherwise abstain and (where possible) ask the user to reposition the camera.

For the UCO PhysRehab training track, the measurable ML objective is:

> Predict **OptiTrack-referenced kinematic targets** (primarily limb flexion / elevation angles) from **monocular pose features**, under **subject-aware splits**, with an explicit **uncertainty / abstention** layer.

This continues the existing local direction in `dl/pipeline/` (MediaPipe landmarks → angle regression → subject-grouped evaluation → ONNX/export path), rather than introducing an unrelated architecture.

### Primary prediction task

| Item | Decision |
| --- | --- |
| Input | Per-frame (and optionally short temporal windows of) 2D pose landmarks from RGB, plus camera/view metadata |
| Target | Ground-truth angles derived from OptiTrack `p3d.txt` (and optionally consistency checks vs `cam*_p2d.txt`) |
| Exercises (initial) | Chain-conditioned set already used in prior work: `01`, `04`, `05` (knee) and `09`, `13` (upper-arm elevation vs vertical); expand after audit |
| Front-end pose | MediaPipe / BlazePose (on-device-friendly); not the research novelty |
| Learnable model | Baseline regressor → temporal / chain-conditioned network → selective prediction head |
| Reliability layer | Calibration set + conformal / selective risk control (aligned with FYDP proposal) |

### Explicit non-goals (for this ML track)

- Full clinical product UI (patient app / clinician dashboard) — separate tracks.
- Diagnosing injury or prescribing treatment.
- Training a foundation vision model from raw pixels as the default path.
- Redistributing or publishing the confidential dataset.

---

## 2. Dataset overview

### Expected confidential package layout

```text
uco_phyrehab_modal/
├── README.txt
├── MANIFEST.json
├── completeness.csv
├── exercise_targets.json
├── PROJECT_CONTEXT.md
└── clips/
    ├── subject00/…/subject26/
    │   └── 01/…/16/
    │       ├── cam0.mp4 … cam4.mp4
    │       ├── cam0_p2d.txt … cam4_p2d.txt
    │       └── p3d.txt
```

### Known facts from local documentation (`dl/DATASET.md`)

- 27 subjects (`0`–`26` / `subject00`–`subject26`), 16 exercise IDs, 5 RGB cameras.
- Labels are **pose coordinates** for the exercised limb (3 joints), not exercise class labels.
- Annotation completeness is **not uniform**; some sequences lack `p2d`/`p3d`.
- Multi-view is available; frontal views are historically more reliable for angles.

### Local legacy copy (do not commit)

Untracked `dl/` already contains `clips_mp4/`, large JSON dumps, Modal scripts, and exports. Treat it as reference only. The authoritative training package for this workflow is the Google Drive `uco_phyrehab_modal` archive referenced via local `.env` (never committed).

### Confidentiality posture

| Rule | Enforcement |
| --- | --- |
| Share URL only in local `.env` | `.gitignore` covers `.env` / `.env.*` |
| No URL in code, docs, commits, CI | Code reads env / Modal Secret; logging redacts |
| Archives, videos, annotations untracked | Strengthened `.gitignore` for media, zips, `uco_phyrehab*`, `dl/` data |
| Modal download uses Secret / env | Stage 01 + Stage 02 |

**Acquisition note:** Stage 02 tooling + detached Modal download/extract completed. Authoritative package lives on Modal Volume `rehablens-uco` (`uco_phyrehab_modal/`). Local `.env` holds `UCO_PHYREHAB_GDRIVE_URL` only on disk (never committed).

---

## 3. Proposed model architecture and rationale

### Recommended stack (justified)

```text
RGB frame
  → MediaPipe Pose (33 landmarks, visibility)
  → kinematic features (joint angles, bone lengths ratios, view cues)
  → [optional short temporal window]
  → regressor (baseline MLP / GBR → PyTorch temporal model)
  → angle estimate ŷ
  → uncertainty / conformal gate → {emit ŷ, abstain, request reposition}
```

**Why this, not a new end-to-end video CNN by default?**

1. Matches RehabLens product constraint: on-device live cues need a lightweight pose front-end.
2. Matches available GT: limb-local OptiTrack joints → angles, not dense mesh supervision.
3. Prior V1 Modal pipeline already proved subject-grouped MediaPipe→angle training on this corpus.
4. Research novelty sits in **view-conditioned reliability / selective assessment**, not reinventing pose estimation.

### Alternatives considered (defer unless Stage 04–05 evidence demands change)

| Alternative | Pros | Cons | When to revisit |
| --- | --- | --- | --- |
| End-to-end RGB → angle CNN/Transformer | May reduce MediaPipe bias | Heavy, harder on-device, needs more data/compute | If MediaPipe MAE plateaus and compute allows |
| Direct 3D lifting network | Closer to OptiTrack space | Overkill if 2D angles suffice for selected views | If view-robust 3D error is primary metric |
| Pure multi-view fusion at train+test | Best lab accuracy | Phone product is monocular at inference | Train with multi-view consistency; infer monocular |

**Decision for roadmap:** monocular inference; use multi-view during training/evaluation for robustness and view-reliability analysis. Keep MediaPipe as default front-end through baseline; revisit only with measured failure analysis.

---

## 4. System architecture (ML track)

```text
Developer laptop                     Modal
─────────────────                    ─────────────────────────────
.env (secret URL)  ──Secret──►       Volume: raw clips + derived
plans/, src/ml/    ──deploy──►       MediaPipe workers
configs/           ──run────►        GPU train / eval
                                     Checkpoints on Volume (not git)
```

Git holds: code, configs, plans, redacted metrics summaries, tests.  
Git never holds: videos, archives, raw annotations dumps, `.env`, checkpoints, secrets.

---

## 5. Modal infrastructure and compute strategy

| Concern | Approach |
| --- | --- |
| Dataset download | One-time (or checksum-gated) download into Modal Volume / private local cache |
| Extraction | Remote extract; persist under Volume paths |
| MediaPipe | CPU/GPU workers; skip-if-exists caching per subject/exercise/camera |
| Training | T4 (or better) GPU jobs; seed + config logged |
| Checkpoints | Modal Volume + optional local `artifacts/` (gitignored) |
| Secrets | Modal Secret for Drive URL / cookies if required; never inline |
| Resume | Skip completed MediaPipe CSVs; checkpoint resume for longer trains |

Existing apps/volumes referenced in legacy code (`uco-ex01`, `uco-multi-ex`) inform naming; Stage 01 will define a clean V2 naming scheme (e.g. `rehablens-uco`) without embedding credentials.

---

## 6. Data acquisition and preprocessing strategy

1. Secure download from Drive using env-sourced URL → confirm token / large-file flow → extract privately.
2. Parse `MANIFEST.json`, `completeness.csv`, `exercise_targets.json`, `PROJECT_CONTEXT.md`.
3. Build a **subject-aware inventory** (which cams/annotations exist).
4. Derive angle targets per `exercise_targets.json` / documented joint chains.
5. Align frames across video, `p2d`, `p3d` (drop or flag misaligned frames; do not silently train on mismatches).
6. Run MediaPipe where needed; store derived features, not raw videos, in training tables.
7. Split **by subject** (train / calibration / test), never by random frames.

Incomplete sessions: keep in inventory; include in training only when required modality for that experiment is present; document exclusion reasons.

---

## 7. Training and evaluation methodology

| Split | Role |
| --- | --- |
| Train subjects | Fit regressor |
| Calibration subjects | Temperature / conformal thresholds for selective prediction |
| Test subjects | Report MAE/RMSE, coverage, selective risk |

**Metrics**

- Angle MAE / RMSE (degrees), overall and per exercise / camera / posture.
- Calibration: expected calibration error or interval coverage vs nominal level.
- Selective prediction: risk–coverage curve; abstention rate at target risk.
- MediaPipe-only geometric baseline vs learned model.
- Optional: agreement with GT2D-derived angles as a secondary check.

**Leakage controls**

- Group by `subject` for all splits and CV folds.
- No subject appears in more than one of {train, cal, test}.
- Temporal windows stay within the same subject/session/camera clip.

---

## 8. Expected deliverables

- Hardened repository hygiene for confidential data.
- Secure dataset acquisition + audited inventory.
- Preprocessing and feature pipelines with tests.
- Baseline and improved models with reproducible Modal configs.
- Evaluation reports (redacted) and selective-assessment results.
- Documentation suitable for FYDP mid-year / final review.

---

## 9. Stage map and dependencies

| Stage | Document | Depends on | Complexity | Status |
| --- | --- | --- | --- | --- |
| 01 | [STAGE_01_ENVIRONMENT_AND_SECURITY.md](./STAGE_01_ENVIRONMENT_AND_SECURITY.md) | — | Low–Med | Completed |
| 02 | [STAGE_02_DATASET_ACQUISITION_AND_AUDIT.md](./STAGE_02_DATASET_ACQUISITION_AND_AUDIT.md) | 01 + populated `.env` | Med | Completed on Modal Volume (local inventory docs refreshed in Stage 03) |
| 03 | [STAGE_03_DATA_ANALYSIS_AND_PREPROCESSING.md](./STAGE_03_DATA_ANALYSIS_AND_PREPROCESSING.md) | 02 | Med–High | Completed |
| 04 | [STAGE_04_BASELINE_MODEL.md](./STAGE_04_BASELINE_MODEL.md) | 03 | Med | Completed |
| 05 | [STAGE_05_MODEL_DEVELOPMENT.md](./STAGE_05_MODEL_DEVELOPMENT.md) | 04 | High | Completed |
| 06 | [STAGE_06_TRAINING_PIPELINE.md](./STAGE_06_TRAINING_PIPELINE.md) | 04–05 | Med–High | Completed |
| 07 | [STAGE_07_MODEL_EVALUATION.md](./STAGE_07_MODEL_EVALUATION.md) | 06 | Med | Completed |
| 08 | [STAGE_08_OPTIMIZATION_AND_EXPERIMENTS.md](./STAGE_08_OPTIMIZATION_AND_EXPERIMENTS.md) | 07 | Med | Completed |
| 09 | [STAGE_09_FINAL_VALIDATION_AND_DOCUMENTATION.md](./STAGE_09_FINAL_VALIDATION_AND_DOCUMENTATION.md) | 07–08 | Low–Med | Completed |
| 10 | [STAGE_10_MEDIAPIPE_TRAINING.md](./STAGE_10_MEDIAPIPE_TRAINING.md) | 09 | High | Planned |
| 11 | [STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md](./STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md) | 10 | Med | Planned |

**Execution rule:** implement only the stage explicitly authorized. After each stage, update that stage doc + this master plan, then stop.

### Known gap (Stages 04–09 vs product intent)

The master-plan **product** front-end is MediaPipe / BlazePose. Stages 04–09 delivered a complete GT2D lab-landmark pipeline and froze `configs/final_v1.yaml` on that path. MediaPipe extraction was only smoke-tested. **`final_v1` is not the phone-ready model.** Stages 10–11 exist to extract a full MediaPipe corpus, train/evaluate under the same subject splits, freeze `final_mp_v1`, and export a mobile runtime artifact.

---

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Empty `.env` / missing Drive access | Cannot acquire package | User supplies URL locally; Stage 02 gated |
| Drive confirmation / quota / auth walls | Download fails | Robust downloader; fallback Volume upload of local archive |
| Incomplete annotations | Biased training | Inventory-driven inclusion rules; never silent drop without log |
| Subject leakage | Inflated metrics | GroupKFold / GroupShuffleSplit by subject only |
| Hardcoded legacy Dropbox URLs in `dl/pipeline` | Secret exposure if tracked | Do not commit those URLs; migrate to Secrets before promoting code |
| No Git remote configured | Cannot push | User connects GitHub remote before push workflow |
| Overfitting small N (27 subjects) | Weak generalization | Subject-held-out eval; simple baselines first; report confidence |
| Accidental commit of media | Confidentiality breach | Strengthened `.gitignore`; pre-commit status/diff review |
| GT2D-trained freeze used on phone MediaPipe | Domain shift / unusable MVP | Stages 10–11: train + freeze MediaPipe models separately (`final_mp_v1`) |

---

## 11. Acceptance criteria (project-level)

- Dataset URL never appears in git history, tracked files, or logs.
- Subject-aware splits enforced in all reported experiments.
- Reproducible Modal training entrypoints with config + seed.
- Baseline and at least one improved model with redacted metrics docs.
- Selective-assessment evaluation (risk–coverage) reported.
- Stage docs updated to match reality; Conventional Commits throughout.
- No editor/agent attribution in repository contents.
- Every commit is sole-authored by the repository owner; no `Co-authored-by` trailers for Cursor or any coding agent.

---

## 11.1 Commit authorship (mandatory)

All commits in this repository must be **yours alone**.

- Author and committer identity remain the existing repository owner identity.
- Do **not** add `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any other coding-agent co-author trailer.
- Do **not** credit editors or agents in commit messages, tags, or release notes.
- Before every push, verify: `git log --format='%B' -N` shows no agent co-author trailers.
- If a trailer is injected automatically, strip it (amend only when still local/unpushed and allowed; otherwise rewrite only with explicit authorization) before pushing.

---

## 12. Immediate next step

**Authorize Stage 10** ([STAGE_10_MEDIAPIPE_TRAINING.md](./STAGE_10_MEDIAPIPE_TRAINING.md)): full MediaPipe feature extraction on the Volume, then train/eval temporal (+ baselines) with `feature_source: mediapipe`.

Do **not** treat GT2D `configs/final_v1.yaml` as the mobile model. Keep it as the lab baseline. After Stage 10, authorize Stage 11 to freeze `final_mp_v1` and export ONNX for a minimal MediaPipe MVP.

Existing GT2D docs remain valid for the lab track: `documentation/evaluation_report_final.md`, `documentation/REPRODUCTION.md`, `documentation/LIMITATIONS.md`.
