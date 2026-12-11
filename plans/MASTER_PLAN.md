# RehabLens — Master Implementation Plan

**Status:**
- Done: lab baseline (Stages 01–09), legacy MediaPipe diagnostic, package metadata audit.
- Pending: MVP Stages 10–13 (Tasks features, recognition and angle; rep counter and cues; export and locked test; demo app).
- **2026-12-13 priority change:** train the MVP models on Modal (train subjects only), following `ml/rehablens_ml/mvp/HANDOFF.md`. **Stage 11 (device parity, calibration fit, locked test) and Stage 13 (app) are deferred.**
- Scope: **MVP, not a clinical release.**

**Last updated:** 2026-12-13
**Branch:** `master`
**Scope of this document:** ML and app track on the confidential UCO PhysRehab package (`uco_phyrehab_modal`).

---

## 1. Objectives and MVP scope

RehabLens uses **one RGB phone camera** and the frozen MediaPipe Tasks `PoseLandmarker` to recognize a rehabilitation exercise, measure its joint angle, count reps and give measurement-based cues. It abstains whenever the evidence is not good enough.

### 1.1 MVP capabilities and status labels

| # | Capability | Reference available | Target status |
| --- | --- | --- | --- |
| 1 | Recognize exercise, side and posture from one stream, without being told | Clip metadata (2,160 clips) | **Validated** (closed set) per exercise if its gate passes. Open-set behavior is Unvalidated. |
| 2 | Angle with uncertainty interval, OptiTrack-referenced (`01`–`09`, `13`) | OptiTrack `p3d` (395/432 sessions) | **Validated** under level-phone conditions on tested views. `10`–`12`, `14`–`16`: diagnostic only. |
| 3 | Rule-based rep counting | Same counter on OptiTrack traces | **Unvalidated — reference-checked, not human-verified** |
| 4 | Measurement cues: range vs goal/typical, incomplete return, rep too fast, poor tracking, wrong side/exercise | OptiTrack-driven rule (range, return, speed); clip labels (wrong side/exercise) | Range/return/speed: **Unvalidated (reference-checked)**. Wrong side/exercise: **Validated** if its gate passes. Poor tracking: Unvalidated. |
| 4e | Torso lean, shoulder shrug tips | None | **Experimental**, off by default |

**Label definitions:**
- **Validated:** passed a gate preregistered in `configs/mvp_gates_v1.yaml` on the single locked test, against an independent reference that defines the output itself.
- **Unvalidated:** shipped, but nothing independent confirms its meaning. Where marked "reference-checked", the phone output agrees with the same rule run on OptiTrack. A failed gate disables the output instead.
- **Experimental:** no reference of any kind; off by default; worded as a tip.

### 1.2 Hard rules

- Never say "correct form" or equivalent. There is no trained or clinical form verdict.
- Stay silent when the measurement interval does not support a cue.
- Never create labels from model predictions.

### 1.3 Non-goals

- Clinical validation, form correctness judgments, diagnosis or prescription.
- Annotation, clinician input, new recordings, ethics process (see [Appendix A](#appendix-a--future-work-out-of-mvp-scope)).
- iOS, multiple devices, product-grade UI, backend or clinician dashboard.
- Training or fine-tuning the pose model; end-to-end video models.
- Redistributing the confidential dataset.

---

## 2. Dataset overview

### Confidential package layout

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

### Facts from the [metadata audit](../documentation/dataset_inventory.md)

- 27 subjects, 16 exercise IDs, 5 RGB cameras. All **2,160** video slots exist with consistent ID, side and posture.
- OptiTrack `p3d` (3 joints of the exercised limb) exists for **395/432** sessions (1,975 views). The other 185 views feed recognition only. Exercises `10` (16 subjects) and `14` (15) have the least angle support.
- There are no form ratings, rep events, rest/other labels or prescriptions.

### Local legacy copy

`dl/` is legacy reference material and is gitignored in full. The authoritative package lives on Modal Volume `rehablens-uco`. The Drive URL exists only in the local `.env`.

### Confidentiality posture

| Rule | Enforcement |
| --- | --- |
| Share URL only in local `.env` | `.gitignore` covers `.env` / `.env.*` |
| No URL in code, docs, commits, CI | Code reads env / Modal Secret; logging redacts |
| Archives, videos, annotations, landmarks and experiment weights untracked. Exception, by owner decision (2026-12-14): the frozen MVP bundle `artifacts/final_mp_v1/` (final weights, TFLite, `.task`, policy and synthetic golden vectors; no participant media or landmarks) is tracked in the private repo | `.gitignore` (media, zips, `uco_phyrehab*`, `dl/`, `/artifacts/*` except `final_mp_v1/`) |
| Dataset clips never on a phone except temporary train-subject parity replays (pending Q2); test clips never leave Modal | Stage 11 §4.2, §8 |

---

## 3. Architecture

```text
RGB frame (phone, upright, unmirrored) + accelerometer tilt gate
  → MediaPipe Tasks PoseLandmarker (pinned .task, VIDEO mode, 1 pose)
  → 33 world + image landmarks, visibility, presence, causal history
  → recognizer: route (6) and exercise (16) + side/posture, or abstain      [Stage 10]
  → predicted route → angle q05/q50/q95 (learned head or geometry)          [Stage 10]
  → rule-based rep counter + measurement cue policy                          [Stage 12]
  → capability registry decides what is shown                               [Stage 11]
  → demo app: exercise, angle ± interval, reps, cues                        [Stage 13]
```

**Up direction (decision U1):**
- Elevation uses a fixed up `(0, −1, 0)` in the MediaPipe world frame.
- The phone accelerometer gates it: when tilt > `T`, elevation outputs, elevation counts and elevation cues abstain.
- Knee angles do not depend on gravity.
- `T` and the camera-aligned frame assumption are checked on train data (Stage 10 §5.4).

**Training views:** each lab camera is a separate monocular example. All views of a subject share one split. No view fusion or lab-only inputs on the phone.

---

## 4. System architecture

```text
Developer laptop                     Modal                                Reference Android phone
─────────────────                    ─────────────────────────────        ────────────────────────
.env (secret URL)  ──Secret──►       Volume: raw clips + Tasks cache      mobile/android (core, harness, app)
plans/, ml/        ──deploy──►       CPU extraction, small training       side-loaded .task + .tflite
configs/           ──run────►        calibration, locked test             no network, no storage
                                     checkpoints + cost ledger
```

Git holds code, configs, plans, redacted aggregate metrics and tests. Git never holds:
- videos, archives, annotations or landmark dumps;
- `.env`, checkpoints, `.task` or `.tflite` files;
- secrets.

---

## 5. Modal compute and budget

**Cap: $50 total Modal spend for Stages 10–13**, counted from 2026-12-13. Earlier spend is excluded. Stop and ask before exceeding it, or before any stage exceeds its slice.

| Slice | Cap | Content |
| --- | ---: | --- |
| Stage 10 | $25 | Support table, tilt diagnostic, train-only extraction (Lite + Full), out-of-fold development, refit |
| Stage 12 | $3 | Counter and cue tuning and reference checks over cached traces |
| Stage 11 | $7 | Calibration + test extraction (one variant, 11 subjects × 80 clips), calibration fit, locked test |
| Reserve | $15 | Only with explicit approval |

- Every Modal job appends to a cost ledger (function, wall time, resources, estimated cost). Totals are checked against the Modal usage page at each stop point.
- Extraction runs on CPU workers. A GPU is used only if a training job exceeds 30 CPU-minutes.
- Smoke runs use a separate cache prefix and never feed a handoff.
- Resume reuses only complete, fingerprint-matched shards and checkpoints.

---

## 6. Data strategy

1. The metadata support table per split and exercise comes first (Stage 10 §4). Exercises with < 3 test subjects with `p3d` are marked unsupported for angle claims before any model exists.
2. Extract MediaPipe Tasks landmarks for every available view of **train subjects** in Stage 10. Calibration and test are extracted only in Stage 11, after STOP C and STOP D respectively.
3. Align RGB and `p3d` preserving source indices. Mask invalid slots, never compress gaps. Missing `p2d` never removes a clip. Missing `p3d` removes only the angle loss.
4. Keep a coverage ledger with reason codes from discovery to loss contribution or scored prediction.

---

## 7. Training and evaluation methodology

| Split | Role |
| --- | --- |
| Train (16) | Four subject-grouped folds for recognition, angle, counter and cue development; refit on all 16 |
| Calibration (4) | Stage 11 only: recognizer threshold and angle interval correction |
| Test (7) | Stage 11 only: one locked read of the frozen pipeline |

**Disclosure:** the calibration and test subjects were used by the lab track:
- Stage 08 selected on calibration.
- Stages 07–09 and the legacy MediaPipe evaluation scored the test subjects.

By decision (2026-12-13) they are treated as unused **for the Tasks pipeline**. Stage 10 code refuses to read them. The final report states this history.

**Gates:**
- Applied per exercise and per camera; the 80 exercise × camera cells are reported with the worst listed but not individually gated.
- Any margin with < 3 distinct subjects with valid reference is unsupported.
- Proposed values are in Stage 11 §7. They are frozen in `configs/mvp_gates_v1.yaml` at STOP C, before calibration data is read.

**Leakage controls:**
- Group by subject everywhere.
- Windows never cross clips and never use future frames.
- Recognition never sees assignment, camera ID or reference data.
- Angles are routed by prediction, not by the true label.

---

## 8. Deliverables

- Tasks feature pipeline with tests, plus development results on train subjects (Stage 10).
- Rule-based counter and cue policy with reference checks (Stage 12).
- Exported bundle, Android `core` and harness, parity and device results, calibration, the single locked test report and the capability registry (Stage 11).
- Android demo app showing exercise, angle, reps and cues with status labels (Stage 13).
- Redacted documentation for FYDP review.

---

## 9. Stage map, execution order and stop points

| Stage | Document | Depends on | Status |
| --- | --- | --- | --- |
| 01–09 | `STAGE_01` … `STAGE_09` | — | Completed (lab GT2D track) |
| 10 | [STAGE_10_MEDIAPIPE_TRAINING.md](./STAGE_10_MEDIAPIPE_TRAINING.md) | 02–03 inventory, 04–09 tooling | Metadata audit done; implementation pending |
| 12 | [STAGE_12_REP_COUNTER_AND_CUES.md](./STAGE_12_REP_COUNTER_AND_CUES.md) | 10 handoff | Planned |
| 11 | [STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md](./STAGE_11_MEDIAPIPE_MOBILE_EXPORT.md) | 10 handoff, 12 frozen policy | Planned |
| 13 | [STAGE_13_DEMO_APP.md](./STAGE_13_DEMO_APP.md) | 11 `core`; final build needs `final_mp_v1` + registry | Planned (shell can start in P1) |

**Execution order:** 10 → 12 → 11 → 13 (stage numbers do not follow execution order). Stage 13's shell runs in parallel from P1.

| Phase | Work | Paid compute | Stop after |
| --- | --- | --- | --- |
| **P0** | Review and approve these plans; answer open questions | None | You approve plans |
| **P1** | Local only: Tasks extraction code, schemas, guards and tests on synthetic fixtures; exact SDK pin and `.task` hash; local timing of Tasks on a few train-subject clips → Modal cost estimate; Android shell with stock landmarker, live Lite/Full/(Heavy) latency probe and tilt gate (developer's live camera, nothing stored); `.gitignore` | None | **STOP A:** approve Stage 10 Modal spend (≤ $25) using the cost estimate |
| **P2** | Stage 10 on Modal: support table, tilt diagnostic, train-only extraction, out-of-fold development, Lite/Full choice, refit, handoff bundle | ≤ $25 | **STOP B:** approve handoff and start Stage 12 |
| **P3** | Stage 12: counter and cue tuning and reference checks on train traces; freeze policy | ≤ $3 | **STOP C:** approve gates file, export and device work, and reading calibration subjects |
| **P4** | Stage 11 §1–§6: export, Android `core` and harness, parity, device budget, calibration, `final_mp_v1` freeze; Stage 13 app integration on the frozen bundle | ≤ $5 of the $7 slice | **STOP D:** approve the single locked test |
| **P5** | Stage 11 §8–§9: locked test, capability registry, report | Remainder of $7 | Results review |
| **P6** | Stage 13 final build with registry; demo checklist | None | MVP complete |

**Execution rule:**
- Implement only the stage and phase explicitly authorized.
- After each one, update that stage doc, this plan and the cost ledger, then stop.
- Do not commit without approval.

---

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| MediaPipe world frame not camera-aligned, or lab views tilted | Elevation angles biased | Stage 10 §5.4 diagnostic; elevation-only abstention; stop and report if the assumption fails |
| Low angle support for `10`, `14` and small test split | Unsupported cells | 3-subject floor; report as unsupported; those angles are diagnostic-only anyway |
| `01/02`, `05/06` indistinguishable from landmarks | Low per-exercise recall | Angle routing needs only the 6-way route; report per-exercise status honestly |
| Rep reference check shares the rule's own blind spots | Overstated counting quality | Label "reference-checked, not human-verified"; report reference plausibility |
| "Typical" bands come from an undocumented population | Misleading cue | Aggregates only; neutral wording; user goal takes precedence |
| Modal overspend | Budget breach | Slices, cost ledger, stop-and-ask |
| Device misses 15 fps | Demo below budget | P1 early probe; Lite or float16 fallback tried once |
| Test read repeated or tuned after | Invalid claims | Lock record in `validate_tasks.py`; gates frozen before calibration |
| Confidential data leakage via repo or phone | Breach | `.gitignore` (`dl/`, `artifacts/`); test clips never leave Modal; temporary train-clip replays deleted and logged |
| Legacy `solutions.pose` cache or GT2D freeze used on device | Domain shift | Fingerprint checks; production mode rejects other sources |

---

## 11. Acceptance criteria (MVP)

- Dataset URL never appears in git history, tracked files or logs.
- Subject-grouped splits in every experiment; calibration and test read only in Stage 11, test exactly once.
- Pinned SDK and `.task` hash identical across training, export and app, with parity checks passing.
- Each capability has a status (Validated, Unvalidated, Experimental) derived mechanically from preregistered gates. Disabled outputs are hidden in the app.
- No on-screen or documented claim of "correct form"; banned-words test passes.
- Device budget met on the reference device, or the demo is labeled below budget.
- Total Modal spend ≤ $50, or explicitly approved otherwise.
- Stage docs updated to match reality; Conventional Commits; no editor/agent attribution in repository contents.

---

## 11.1 Commit authorship (mandatory)

All commits in this repository must be **yours alone**.

- Author and committer identity remain the existing repository owner identity.
- Do **not** add `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any other coding-agent co-author trailer.
- Do **not** credit editors or agents in commit messages, tags, or release notes.
- Before every push, verify: `git log --format='%B' -N` shows no agent co-author trailers.
- If a trailer is injected automatically, strip it (amend only when still local/unpushed and allowed; otherwise rewrite only with explicit authorization) before pushing.

---

## 12. Decisions log

| Date | Decision |
| --- | --- |
| 2026-12-13 | MVP scope. No clinician, annotation, new recordings or ethics process. No form verdict. |
| 2026-12-13 | Test and calibration subjects treated as unused for the Tasks pipeline; prior exposure disclosed; test read once at the end. |
| 2026-12-13 | Up direction U1: level phone plus accelerometer, abstain otherwise. |
| 2026-12-13 | `10`–`12`, `14`–`16`: angle diagnostic only, no range-of-motion feedback. |
| 2026-12-13 | Gates per exercise and per camera; worst cells reported; unsupported if < 3 subjects. |
| 2026-12-13 | One recent mid-range Android reference device; "supported" = tested device. |
| 2026-12-13 | Modal cap $50 total. |
| 2026-12-13 | Minimal demo app added as Stage 13. `dl/` gitignored. |

## 13. Immediate next step

**P0:** review Stages 10–13 and answer the open questions. After approval, P1 (local, no paid compute) starts with Stage 10 code and the Stage 13 shell. Existing GT2D docs remain valid for the lab track: `evaluation_report_final.md`, `REPRODUCTION.md`, `LIMITATIONS.md`.

---

## Appendix A — Future work (out of MVP scope)

These are recorded so the MVP's limits are clear. None is planned.

- **Rep annotation:** human rep events (start, turn, end, partials) and active/rest spans on the existing UCO sessions. About 2–3 min per session; test subjects annotated by someone outside development and sealed. This would let rep counting become Validated (human-verified).
- **Clinician rubric:** per exercise, define rep definitions, the clinical angle convention, the goal format, faults observable from one camera, and feedback wording.
- **Form data:** new consented phone recordings with correct and scripted-fault reps, wrong-side reps and non-exercise movement. New subjects get a preregistered disjoint split. Two clinician raters label each rep and fault, with agreement measured. This requires ethics approval.
- **Form release:** per-fault detection gated on its own locked test. Only then could a correct/incorrect verdict or fault-specific coaching be considered.
- **Also deferred:** open-set evaluation (rest, other movements); clinically relevant angles for `10`–`12` and `14`–`16`, which need additional reference markers; more devices and iOS.
