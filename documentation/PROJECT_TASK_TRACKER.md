# RehabLens: Project Task Tracker

| | |
|---|---|
| Project | RehabLens: An Uncertainty-Aware Vision System for Physiotherapy Exercise Assessment (FYDP, SEECS, NUST, 2026–2027) |
| Board status date | 2026-12-17 |
| Code baseline | `master` at `4f8042f` |
| Epics | 32 (22 done, 3 in progress, 7 to do) |
| Tickets | 186 (141 completed, 8 in progress, 37 pending) · 303 story points |
| Team | Ali Aqdas, Muhammad Raza Khan, Ahmad Shahmeer · Supervisor: Dr Bilal Ali |

## Contents

- [A. Project task tracker overview](#a-project-task-tracker-overview)
- [B. Team members](#b-team-members)
- [C. Task summary](#c-task-summary)
- [D. Master task register](#d-master-task-register)
- [E. Detailed task breakdown](#e-detailed-task-breakdown)
- [F. Development timeline](#f-development-timeline)
- [G. Team workload distribution](#g-team-workload-distribution)
- [H. Delivery performance](#h-delivery-performance)

---

## A. Project task tracker overview

### Purpose

This board tracks RehabLens work the way a Jira or Trello board would. **Epics** group the work (one ML stage, one redesign step or one document), and **tickets** are the units people actually pick up: one class, one screen, one test suite or one bug, usually half a day to two days of effort. The board was reconstructed from the repository's history. From 2026-12-17 it is kept up to date directly.

### Ticket conventions

| Field | Values |
|---|---|
| Type | **Story** (a user-visible or model capability), **Task** (supporting or technical work), **Bug** (a defect found during development), **Spike** (a time-boxed investigation), **Test** (a test suite or a test session) |
| Priority | Critical · High · Medium · Low |
| Status | Completed · In Progress · Pending |
| Story points | Fibonacci, from estimated effort: ½ day = 1, 1 day = 2, 2 days = 3, 3 days = 5, 5 days = 8 |
| Sprint | One-week sprints starting on Mondays. A ticket's sprint is the sprint that contains its due date. Sprint 1 starts 2026-11-09; tickets due after Sprint 11 (ends 2027-01-24) are in the Backlog |
| Delivery | Early, On Time or Delayed against the **original** due date; Open, or Open (overdue), for unfinished tickets |

### Project development timeline

| Period | Sprint | What happened | Evidence |
|---|---|---|---|
| October 2026 | — | Proposal defended | `README.md` |
| 2026-11-09 → 2026-12-06 | 1–4 | Planning; ML-track tickets created, assigned and worked locally | Reconstructed |
| 2026-12-07 → 2026-12-13 | 5 | Redesign planning starts | Reconstructed |
| 2026-12-08 → 2026-12-11 | 5 | Repository, security and dataset download; Drive quota problems | Commits |
| 2026-12-13 | 5 | Preprocessing, models, training, evaluation, experiments, legacy MediaPipe pass, MVP pipeline; Stage 11 and app deferred | Commits, `plans/MASTER_PLAN.md` |
| 2026-12-14 | 6 | Rep counter fix, frozen bundle, first Android app, MediaPipe upgrade | Commits |
| 2026-12-16 | 6 | Contributor setup, redesign plans, baseline B1–B4, Steps 1–6 | Commits, `plans/New_UI/05_EXECUTION_TESTING_COMMITS.md` |
| 2026-12-17 (status date) | 6 | Phone tests, SRS/SDS and Raza's push access in progress; Steps 7–12, Stage 11, backend and presentation pending | Working tree, plans |

### Reconstruction methodology

1. **Evidence.** All 96 commits on `master`, with the files each one changed. Also: the stage plans, the redesign plans and their step files (each lists its numbered tasks), `README.md` for the team tracks, the MVP handoff and the SRS/SDS drafts not yet committed.
2. **Splitting into tickets.** A ticket is one deliverable a person would pick up: one module (`ReadyCheck.kt`), one script, one test suite, one bug or one document. Most early commits map to one ticket. Large commits are split into several tickets, using their file lists and the step files' task lists, so several tickets can share one commit hash. For example, `2985ede` holds the whole MVP pipeline and is split into 9 tickets; each Android step commit is split into 4–7. Every ticket lists the files that deliver it. Tickets not started yet come from the plans' task lists and acceptance boxes.
3. **Dates.**
   - **Completed date:** the date of the last commit that delivers the ticket (verified).
   - **Assigned date:** estimated, always on or before the ticket's first commit.
   - **Due date:** estimated from size and dependencies. It is never changed, even when the ticket finished late.
4. **Checks (automated).** Every commit exists and is linked to at least one ticket (96 of 96). Completed dates equal the last linked commit's date. No ticket is assigned after its first commit. No completed ticket depends on an open one or finished before its dependency. Every *verified* owner is an author of the ticket's commits. Every *inferred* owner is someone other than the commit author.

### Date and ownership caveats

> - **Verified:** commit hashes, commit dates and commit authors, and therefore every *Completed* date.
> - **Estimated:** every *Assigned date*, *Due date*, *Estimated duration*, story point value and sprint. No ticket records existed before this board, so these are plausible planning values, not history.
> - **Derived:** *Delivery* labels compare a verified completion date with an estimated due date.
> - **Commit dates show when work was committed, not when it started.** Most of the ML track was committed on Sunday 2026-12-13 and the redesign on 2026-12-16. The work took longer than those single days, so assigned dates fall earlier.
> - **Ownership has three bases.** *Verified*: the assignee authored the commit. *Inferred*: the work was committed from Ali's account (`AqdasAli009`, every commit before 2026-12-16) but belongs to another member's track in `README.md`; the team should confirm it. *Planned*: owner assigned in the redesign plan (05 §1) for work not yet started.

---

## B. Team members

| Member | Git identity | Track (README) | Owns |
|---|---|---|---|
| **Ali Aqdas** | `AqdasAli009` | Vision and biomechanical analysis | Planning, environment and confidentiality, dataset acquisition, preprocessing, features, baseline and temporal models, legacy MediaPipe pass, MVP extraction/recognizer/angle/export, model bundle, Kotlin port of the core logic and its parity test, phone testing, SRS/SDS review, presentation |
| **Muhammad Raza Khan** | `muhammadraza2005` | Product platform and interfaces | Training pipeline, Modal image fixes, Stage 09 release, first Android app shell and camera pipeline *(inferred)*; contributor access, redesign plans, live screen baseline, design system, navigation and Today, live sequence, Steps 7, 9 and 11 *(planned)*, SRS *(inferred)*, backend and dashboard *(backlog)* |
| **Ahmad Shahmeer** | `Sys-Omertosa` | Assessment, uncertainty and evaluation | Uncertainty head, abstention, evaluation, experiments, result write-ups and final reports, rep counter and cue policy *(inferred)*; live session engine, local database, exercises, selected-exercise counting, Steps 8, 10 and 12 *(planned)*, Stage 11 *(deferred)*, SDS *(inferred)* |

The ML track is mostly Ali's, as the commits show; it was not rebalanced artificially. Raza and Shahmeer alternate the redesign steps by agreement (05 §1).

---

## C. Task summary

**Total: 186 tickets in 32 epics, 303 story points.**

### Tickets per assignee

| Assignee | Tickets | Points | Completed | In Progress | Pending | Critical | High | Medium | Low | Verified / inferred / planned |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Ali | 59 | 89 | 52 | 1 | 6 | 6 | 35 | 16 | 2 | 52 / 7 / 0 |
| Raza | 67 | 125 | 47 | 4 | 16 | 2 | 43 | 18 | 4 | 32 / 23 / 12 |
| Shahmeer | 60 | 89 | 42 | 3 | 15 | 6 | 31 | 20 | 3 | 21 / 28 / 11 |
| **Total** | 186 | 303 | 141 | 8 | 37 | 14 | 109 | 54 | 9 | 105 / 58 / 23 |

### Tickets by priority

| Priority | Tickets | Points | Share |
|---|---:|---:|---:|
| Critical | 14 | 26 | 8% |
| High | 109 | 173 | 59% |
| Medium | 54 | 95 | 29% |
| Low | 9 | 9 | 5% |
| **Total** | **186** | **303** | 100% |

### Tickets by status

| Status | Tickets | Points | Share |
|---|---:|---:|---:|
| Completed | 141 | 184 | 76% |
| In Progress | 8 | 16 | 4% |
| Pending | 37 | 103 | 20% |
| **Total** | **186** | **303** | 100% |

### Tickets by type

| Type | Tickets | Points | Share |
|---|---:|---:|---:|
| Story | 63 | 140 | 34% |
| Task | 87 | 114 | 47% |
| Bug | 13 | 13 | 7% |
| Spike | 4 | 5 | 2% |
| Test | 19 | 31 | 10% |
| **Total** | **186** | **303** | 100% |

### Tickets by category

| Category | Tickets | Points | Share |
|---|---:|---:|---:|
| Feature Development | 31 | 46 | 17% |
| Frontend Development | 23 | 42 | 12% |
| Backend Development | 7 | 25 | 4% |
| Database | 5 | 9 | 3% |
| API & Integrations | 4 | 12 | 2% |
| UI/UX | 9 | 14 | 5% |
| Bug Fixes | 14 | 16 | 8% |
| Testing & Quality Assurance | 26 | 38 | 14% |
| DevOps & Infrastructure | 17 | 18 | 9% |
| Documentation | 33 | 54 | 18% |
| Research & Technical Improvements | 17 | 29 | 9% |
| **Total** | **186** | **303** | 100% |

### Delivery of completed tickets

| Delivery | Tickets | Share of completed |
|---|---:|---:|
| Early | 68 | 48% |
| On Time | 45 | 32% |
| Delayed | 28 | 20% |
| **Completed** | **141** | 100% |

Open tickets: 45, of which 1 are past their due date.


### Epics

| Epic | Name | Owner(s) | Tickets | Points | Status | Start | End / target | Delayed tickets |
|---|---|---|---:|---:|---|---|---|---:|
| [EPIC-01](#epic-01) | Project planning and governance | Ali | 3 | 9 | Done | 2026-11-09 | 2026-12-11 | 1 |
| [EPIC-02](#epic-02) | Environment and confidentiality (Stage 01) | Ali | 7 | 8 | Done | 2026-11-16 | 2026-12-11 | 3 |
| [EPIC-03](#epic-03) | Dataset acquisition and audit (Stage 02) | Ali | 12 | 14 | Done | 2026-11-23 | 2026-12-13 | 2 |
| [EPIC-04](#epic-04) | Data preprocessing (Stage 03) | Ali | 6 | 9 | Done | 2026-11-25 | 2026-12-13 | 2 |
| [EPIC-05](#epic-05) | Baseline models (Stage 04) | Ali, Raza, Shahmeer | 8 | 9 | Done | 2026-12-01 | 2026-12-13 | 0 |
| [EPIC-06](#epic-06) | Temporal model and uncertainty (Stage 05) | Ali, Raza, Shahmeer | 6 | 12 | Done | 2026-11-16 | 2026-12-13 | 4 |
| [EPIC-07](#epic-07) | Training pipeline (Stage 06) | Raza | 6 | 9 | Done | 2026-11-16 | 2026-12-13 | 4 |
| [EPIC-08](#epic-08) | Model evaluation (Stage 07) | Shahmeer | 5 | 7 | Done | 2026-11-23 | 2026-12-13 | 1 |
| [EPIC-09](#epic-09) | Optimisation and experiments (Stage 08) | Shahmeer | 4 | 4 | Done | 2026-12-02 | 2026-12-13 | 1 |
| [EPIC-10](#epic-10) | Final validation and ML documentation (Stage 09) | Ali, Raza, Shahmeer | 6 | 6 | Done | 2026-12-07 | 2026-12-13 | 0 |
| [EPIC-11](#epic-11) | Legacy MediaPipe pass (Stage 10, legacy) | Ali, Raza, Shahmeer | 6 | 8 | Done | 2026-12-09 | 2026-12-13 | 3 |
| [EPIC-12](#epic-12) | MVP MediaPipe Tasks pipeline (Stages 10 and 12) | Ali, Shahmeer | 11 | 16 | Done | 2026-12-01 | 2026-12-14 | 1 |
| [EPIC-13](#epic-13) | MVP model bundle | Ali | 3 | 3 | Done | 2026-12-12 | 2026-12-14 | 0 |
| [EPIC-14](#epic-14) | Native Android MVP app | Ali, Raza | 6 | 9 | Done | 2026-12-07 | 2026-12-14 | 1 |
| [EPIC-15](#epic-15) | Team workflow and contributor access | Raza, Shahmeer | 4 | 4 | In Progress | 2026-12-15 | 2026-12-17 | 0 |
| [EPIC-16](#epic-16) | UI redesign planning | Raza | 4 | 7 | Done | 2026-12-07 | 2026-12-16 | 2 |
| [EPIC-17](#epic-17) | Live session baseline (B2–B4) | Raza, Shahmeer | 11 | 14 | Done | 2026-12-09 | 2026-12-16 | 2 |
| [EPIC-18](#epic-18) | Design system (Step 1) | Raza | 5 | 6 | Done | 2026-12-10 | 2026-12-16 | 0 |
| [EPIC-19](#epic-19) | Local data (Step 2) | Shahmeer | 5 | 6 | Done | 2026-12-10 | 2026-12-16 | 1 |
| [EPIC-20](#epic-20) | Navigation and Today (Step 3) | Raza | 7 | 8 | Done | 2026-12-11 | 2026-12-16 | 0 |
| [EPIC-21](#epic-21) | Exercises (Step 4) | Shahmeer | 4 | 4 | Done | 2026-12-11 | 2026-12-16 | 0 |
| [EPIC-22](#epic-22) | Live sequence and targets (Step 5) | Raza | 7 | 7 | Done | 2026-12-15 | 2026-12-16 | 0 |
| [EPIC-23](#epic-23) | Selected-exercise counting (Step 6) | Shahmeer | 6 | 6 | Done | 2026-12-14 | 2026-12-16 | 0 |
| [EPIC-24](#epic-24) | Real-phone acceptance testing | Ali | 5 | 9 | In Progress | 2026-12-16 | 2026-12-23 | 0 |
| [EPIC-25](#epic-25) | Live screen and camera area (Step 7) | Raza | 7 | 11 | To Do | 2026-12-16 | 2026-12-23 | 0 |
| [EPIC-26](#epic-26) | Saved sessions and Summary (Step 8) | Shahmeer | 5 | 11 | To Do | 2026-12-16 | 2026-12-31 | 0 |
| [EPIC-27](#epic-27) | Progress and history (Step 9) | Raza | 3 | 8 | To Do | 2026-12-16 | 2027-01-08 | 0 |
| [EPIC-28](#epic-28) | Care team, settings and about (Step 10) | Shahmeer | 4 | 7 | To Do | 2026-12-16 | 2027-01-14 | 0 |
| [EPIC-29](#epic-29) | Device test and mobile documentation (Steps 11–12) | Raza, Shahmeer | 4 | 12 | To Do | 2026-12-16 | 2027-01-22 | 0 |
| [EPIC-30](#epic-30) | Calibration and locked test (Stage 11, deferred) | Shahmeer | 4 | 8 | To Do | 2026-12-07 | 2026-12-18 | 0 |
| [EPIC-31](#epic-31) | Requirements, design and presentation documents | Ali, Raza, Shahmeer | 8 | 20 | In Progress | 2026-12-14 | 2027-01-08 | 0 |
| [EPIC-32](#epic-32) | Backend and clinician dashboard (backlog) | Raza | 4 | 32 | To Do | 2026-12-16 | 2027-03-05 | 0 |

---

## D. Master task register

*Assigned* and *Due* are estimates; *Completed* is the verified date of the last delivering commit. `*` = owner inferred, `†` = owner planned (see §A).

| Task ID | Epic | Type | Task Title | Assignee | Category | Priority | Status | Assigned Date | Due Date | Completed Date | Delivery |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [TASK-001](#task-001) | EPIC-01 | Task | Draft MASTER_PLAN.md from the defended proposal | Ali | Documentation | High | Completed | 2026-11-09 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-002](#task-002) | EPIC-01 | Task | Write the Stage 01–09 implementation plans | Ali | Documentation | High | Completed | 2026-11-11 | 2026-12-09 | 2026-12-11 | Delayed (2d) |
| [TASK-003](#task-003) | EPIC-01 | Task | Add the sole-authorship commit rule to the plans | Ali | Documentation | Medium | Completed | 2026-12-10 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-004](#task-004) | EPIC-02 | Task | Create the repository and harden .gitignore for confidential data | Ali | DevOps & Infrastructure | Critical | Completed | 2026-11-16 | 2026-12-09 | 2026-12-11 | Delayed (2d) |
| [TASK-005](#task-005) | EPIC-02 | Task | Add .env.example with key names only | Ali | DevOps & Infrastructure | High | Completed | 2026-12-07 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-006](#task-006) | EPIC-02 | Task | Document pre-commit confidentiality checks | Ali | Documentation | High | Completed | 2026-12-07 | 2026-12-10 | 2026-12-11 | Delayed (1d) |
| [TASK-007](#task-007) | EPIC-02 | Task | Scaffold the ML package and dependencies | Ali | DevOps & Infrastructure | High | Completed | 2026-11-16 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-008](#task-008) | EPIC-02 | Story | Environment-based configuration loader with log redaction | Ali | Backend Development | High | Completed | 2026-11-18 | 2026-12-12 | 2026-12-11 | Early (1d) |
| [TASK-009](#task-009) | EPIC-02 | Task | Secret-aware Modal app stub | Ali | DevOps & Infrastructure | High | Completed | 2026-11-18 | 2026-12-10 | 2026-12-11 | Delayed (1d) |
| [TASK-010](#task-010) | EPIC-02 | Test | Test that a missing secret fails closed; add a secrets scanner | Ali | Testing & Quality Assurance | High | Completed | 2026-12-07 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-011](#task-011) | EPIC-03 | Task | Parse .env and the Drive share URL safely | Ali | API & Integrations | High | Completed | 2026-11-23 | 2026-12-10 | 2026-12-11 | Delayed (1d) |
| [TASK-012](#task-012) | EPIC-03 | Story | Subject/session inventory and audit script | Ali | Database | High | Completed | 2026-11-23 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-013](#task-013) | EPIC-03 | Story | Volume-backed dataset download job on Modal | Ali | API & Integrations | High | Completed | 2026-11-25 | 2026-12-12 | 2026-12-11 | Early (1d) |
| [TASK-014](#task-014) | EPIC-03 | Test | Fixture tests for the Drive confirm flow and inventory | Ali | Testing & Quality Assurance | Medium | Completed | 2026-12-07 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-015](#task-015) | EPIC-03 | Bug | .gitignore blocks the ml/rehablens_ml/dataset package | Ali | Bug Fixes | High | Completed | 2026-12-11 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-016](#task-016) | EPIC-03 | Task | Publish a redacted dataset inventory summary | Ali | Documentation | Medium | Completed | 2026-12-08 | 2026-12-12 | 2026-12-11 | Early (1d) |
| [TASK-017](#task-017) | EPIC-03 | Bug | Drive large-file confirm form breaks the download | Ali | Bug Fixes | High | Completed | 2026-12-11 | 2026-12-12 | 2026-12-11 | Early (1d) |
| [TASK-018](#task-018) | EPIC-03 | Spike | Investigate the Drive download quota block | Ali | Research & Technical Improvements | High | Completed | 2026-12-11 | 2026-12-11 | 2026-12-11 | On Time |
| [TASK-019](#task-019) | EPIC-03 | Bug | Download stalls on retries; use a single-shot steady path | Ali | Bug Fixes | High | Completed | 2026-12-11 | 2026-12-12 | 2026-12-11 | Early (1d) |
| [TASK-020](#task-020) | EPIC-03 | Story | Switch the download backend to gdown | Ali | API & Integrations | High | Completed | 2026-12-11 | 2026-12-14 | 2026-12-11 | Early (3d) |
| [TASK-021](#task-021) | EPIC-03 | Task | Run gdown downloads as detached Modal volume jobs | Ali | DevOps & Infrastructure | High | Completed | 2026-12-11 | 2026-12-14 | 2026-12-11 | Early (3d) |
| [TASK-022](#task-022) | EPIC-03 | Task | Remove the gdown throttle for full-speed downloads | Ali | Research & Technical Improvements | Low | Completed | 2026-12-12 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-023](#task-023) | EPIC-04 | Story | Pose annotation loaders with a mini fixture | Ali | Feature Development | High | Completed | 2026-11-25 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-024](#task-024) | EPIC-04 | Story | Compute kinematic angle targets | Ali | Feature Development | High | Completed | 2026-11-25 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-025](#task-025) | EPIC-04 | Task | Subject-aware train/calibration/test split v1 | Ali | Feature Development | Critical | Completed | 2026-11-30 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-026](#task-026) | EPIC-04 | Story | Processed dataset builder CLI | Ali | Feature Development | Medium | Completed | 2026-12-01 | 2026-12-15 | 2026-12-13 | Early (2d) |
| [TASK-027](#task-027) | EPIC-04 | Bug | Loader fails on trailing corrupt annotation rows | Ali | Bug Fixes | Medium | Completed | 2026-12-13 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-028](#task-028) | EPIC-04 | Task | Document preprocessing decisions and data analysis | Ali | Documentation | Medium | Completed | 2026-12-09 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-029](#task-029) | EPIC-05 | Story | MediaPipe feature extraction utilities | Ali | Feature Development | High | Completed | 2026-12-01 | 2026-12-15 | 2026-12-13 | Early (2d) |
| [TASK-030](#task-030) | EPIC-05 | Task | Baseline MLP angle regressor | Ali | Research & Technical Improvements | Medium | Completed | 2026-12-03 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-031](#task-031) | EPIC-05 | Task | Gradient-boosting baseline and shared evaluation | Ali | Research & Technical Improvements | Medium | Completed | 2026-12-03 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-032](#task-032) | EPIC-05 | Task | Baseline experiment config and feature table builder | Ali | Feature Development | Medium | Completed | 2026-12-10 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-033](#task-033) | EPIC-05 | Task | Modal entrypoints for MediaPipe extraction and baseline training | Ali | DevOps & Infrastructure | Medium | Completed | 2026-12-10 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-034](#task-034) | EPIC-05 | Bug | Baseline workers crash importing Drive dependencies | Raza* | Bug Fixes | Medium | Completed | 2026-12-13 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-035](#task-035) | EPIC-05 | Bug | MediaPipe worker image is missing scikit-learn | Raza* | Bug Fixes | Medium | Completed | 2026-12-13 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-036](#task-036) | EPIC-05 | Task | Record baseline evaluation metrics | Shahmeer* | Documentation | Medium | Completed | 2026-12-11 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-037](#task-037) | EPIC-06 | Story | Temporal window dataset without leakage | Ali | Feature Development | High | Completed | 2026-12-01 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-038](#task-038) | EPIC-06 | Story | Temporal angle regressor | Ali | Research & Technical Improvements | High | Completed | 2026-12-02 | 2026-12-15 | 2026-12-13 | Early (2d) |
| [TASK-039](#task-039) | EPIC-06 | Story | Uncertainty estimation head | Shahmeer* | Research & Technical Improvements | Critical | Completed | 2026-11-16 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-040](#task-040) | EPIC-06 | Story | Selective abstention scoring interface | Shahmeer* | Research & Technical Improvements | Critical | Completed | 2026-11-18 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-041](#task-041) | EPIC-06 | Task | Temporal model config and Modal trainer | Raza* | DevOps & Infrastructure | High | Completed | 2026-11-30 | 2026-12-09 | 2026-12-13 | Delayed (4d) |
| [TASK-042](#task-042) | EPIC-06 | Task | Architecture decision record for the model | Ali | Documentation | Medium | Completed | 2026-12-10 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-043](#task-043) | EPIC-07 | Story | Reproducible training configuration schema | Raza* | Backend Development | High | Completed | 2026-11-16 | 2026-12-08 | 2026-12-13 | Delayed (5d) |
| [TASK-044](#task-044) | EPIC-07 | Story | Checkpoint save and resume | Raza* | Backend Development | High | Completed | 2026-11-18 | 2026-12-09 | 2026-12-13 | Delayed (4d) |
| [TASK-045](#task-045) | EPIC-07 | Story | Unified trainer interface | Raza* | Backend Development | High | Completed | 2026-11-23 | 2026-12-10 | 2026-12-13 | Delayed (3d) |
| [TASK-046](#task-046) | EPIC-07 | Task | Modal entrypoint for experiment training | Raza* | DevOps & Infrastructure | High | Completed | 2026-12-01 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-047](#task-047) | EPIC-07 | Bug | Torch RNG byte tensors not restored after checkpoint load | Raza* | Bug Fixes | High | Completed | 2026-12-13 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-048](#task-048) | EPIC-07 | Task | Training runbook and Stage 06 completion record | Raza* | Documentation | Medium | Completed | 2026-12-09 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-049](#task-049) | EPIC-08 | Story | Angle regression metrics | Shahmeer* | Testing & Quality Assurance | High | Completed | 2026-11-23 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-050](#task-050) | EPIC-08 | Story | Selective risk–coverage curves | Shahmeer* | Research & Technical Improvements | Critical | Completed | 2026-11-25 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-051](#task-051) | EPIC-08 | Story | Calibration evaluation helpers | Shahmeer* | Research & Technical Improvements | High | Completed | 2026-11-25 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-052](#task-052) | EPIC-08 | Task | Remote evaluation job on Modal | Shahmeer* | DevOps & Infrastructure | High | Completed | 2026-12-01 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-053](#task-053) | EPIC-08 | Task | Publish the redacted evaluation report v1 | Shahmeer* | Documentation | Medium | Completed | 2026-12-07 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-054](#task-054) | EPIC-09 | Story | Experiment grid configuration and metric aggregation | Shahmeer* | Research & Technical Improvements | Medium | Completed | 2026-12-02 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-055](#task-055) | EPIC-09 | Task | Experiment launcher and Modal grid runner | Shahmeer* | DevOps & Infrastructure | Medium | Completed | 2026-12-03 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-056](#task-056) | EPIC-09 | Bug | Exercise IDs unquoted in the final config dump | Shahmeer* | Bug Fixes | Medium | Completed | 2026-12-13 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-057](#task-057) | EPIC-09 | Task | Leaderboard, ablation notes and Stage 08 record | Shahmeer* | Documentation | Medium | Completed | 2026-12-10 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-058](#task-058) | EPIC-10 | Task | Freeze final_v1, add final validation and ONNX export | Raza* | DevOps & Infrastructure | High | Completed | 2026-12-07 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-059](#task-059) | EPIC-10 | Task | Confidentiality audit clean-up | Raza* | DevOps & Infrastructure | Critical | Completed | 2026-12-07 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-060](#task-060) | EPIC-10 | Task | Final evaluation report | Shahmeer* | Documentation | High | Completed | 2026-12-08 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-061](#task-061) | EPIC-10 | Task | Reproduction and limitations guides | Shahmeer* | Documentation | Medium | Completed | 2026-12-11 | 2026-12-15 | 2026-12-13 | Early (2d) |
| [TASK-062](#task-062) | EPIC-10 | Task | Mark ML stages complete and record Stage 09 | Ali | Documentation | Low | Completed | 2026-12-12 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-063](#task-063) | EPIC-10 | Task | Local model catalogue cards | Shahmeer* | Documentation | Low | Completed | 2026-12-11 | 2026-12-16 | 2026-12-13 | Early (3d) |
| [TASK-064](#task-064) | EPIC-11 | Task | Plan the MediaPipe training and mobile export stages | Ali | Documentation | High | Completed | 2026-12-09 | 2026-12-11 | 2026-12-13 | Delayed (2d) |
| [TASK-065](#task-065) | EPIC-11 | Story | Scale MediaPipe extraction beyond smoke coverage | Ali | Feature Development | High | Completed | 2026-12-09 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-066](#task-066) | EPIC-11 | Task | temporal_mp_v1 experiment config | Ali | Research & Technical Improvements | Medium | Completed | 2026-12-10 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-067](#task-067) | EPIC-11 | Story | Train and evaluate temporal models on MediaPipe in Modal | Ali | Research & Technical Improvements | High | Completed | 2026-12-10 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-068](#task-068) | EPIC-11 | Bug | MediaPipe baseline image is missing torch | Raza* | Bug Fixes | Medium | Completed | 2026-12-13 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-069](#task-069) | EPIC-11 | Task | Publish the MediaPipe diagnostic and the revised phone contract | Shahmeer* | Documentation | High | Completed | 2026-12-11 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-070](#task-070) | EPIC-12 | Story | Exercise catalogue from exercise_targets.json | Ali | Feature Development | High | Completed | 2026-12-07 | 2026-12-15 | 2026-12-13 | Early (2d) |
| [TASK-071](#task-071) | EPIC-12 | Story | Train-only Tasks landmark extraction on Modal | Ali | Feature Development | Critical | Completed | 2026-12-07 | 2026-12-16 | 2026-12-13 | Early (3d) |
| [TASK-072](#task-072) | EPIC-12 | Story | Recognizer and angle head training | Ali | Research & Technical Improvements | Critical | Completed | 2026-12-07 | 2026-12-17 | 2026-12-13 | Early (4d) |
| [TASK-073](#task-073) | EPIC-12 | Task | TFLite export and self-test | Ali | Feature Development | High | Completed | 2026-12-11 | 2026-12-18 | 2026-12-13 | Early (5d) |
| [TASK-074](#task-074) | EPIC-12 | Task | MVP evaluation on train folds | Shahmeer* | Testing & Quality Assurance | High | Completed | 2026-12-07 | 2026-12-16 | 2026-12-13 | Early (3d) |
| [TASK-075](#task-075) | EPIC-12 | Story | Rule-based rep counter | Shahmeer* | Feature Development | High | Completed | 2026-12-01 | 2026-12-14 | 2026-12-13 | Early (1d) |
| [TASK-076](#task-076) | EPIC-12 | Story | Measurement cue policy and cue text | Shahmeer* | Feature Development | High | Completed | 2026-12-02 | 2026-12-12 | 2026-12-13 | Delayed (1d) |
| [TASK-077](#task-077) | EPIC-12 | Task | OptiTrack reference implementation for counter and cue checks | Shahmeer* | Testing & Quality Assurance | High | Completed | 2026-12-03 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-078](#task-078) | EPIC-12 | Task | Rewrite plans 10–13 and write the MVP handoff | Ali | Documentation | High | Completed | 2026-12-12 | 2026-12-13 | 2026-12-13 | On Time |
| [TASK-079](#task-079) | EPIC-12 | Spike | Camera-to-pose lag diagnostic; document the bundle in mobile/README | Ali | Research & Technical Improvements | Medium | Completed | 2026-12-13 | 2026-12-15 | 2026-12-14 | Early (1d) |
| [TASK-080](#task-080) | EPIC-12 | Bug | Rep counter drifts on long clips | Shahmeer* | Bug Fixes | High | Completed | 2026-12-13 | 2026-12-14 | 2026-12-14 | On Time |
| [TASK-081](#task-081) | EPIC-13 | Task | Freeze the final_mp_v1 bundle with checksums and golden vectors | Ali | DevOps & Infrastructure | Critical | Completed | 2026-12-12 | 2026-12-14 | 2026-12-14 | On Time |
| [TASK-082](#task-082) | EPIC-13 | Task | Upgrade MediaPipe to 0.10.32 and regenerate the bundle | Ali | DevOps & Infrastructure | High | Completed | 2026-12-13 | 2026-12-16 | 2026-12-14 | Early (2d) |
| [TASK-083](#task-083) | EPIC-13 | Task | Script to generate Android test resources from the bundle | Ali | Testing & Quality Assurance | Medium | Completed | 2026-12-13 | 2026-12-15 | 2026-12-14 | Early (1d) |
| [TASK-084](#task-084) | EPIC-14 | Task | Gradle multi-module Android project (core, ml, app) | Raza* | Frontend Development | High | Completed | 2026-12-07 | 2026-12-13 | 2026-12-14 | Delayed (1d) |
| [TASK-085](#task-085) | EPIC-14 | Story | Port features, ring buffers, rep counter and cues to Kotlin :core | Ali | Feature Development | Critical | Completed | 2026-12-08 | 2026-12-14 | 2026-12-14 | On Time |
| [TASK-086](#task-086) | EPIC-14 | Test | Golden parity test against the Python reference | Ali | Testing & Quality Assurance | High | Completed | 2026-12-11 | 2026-12-14 | 2026-12-14 | On Time |
| [TASK-087](#task-087) | EPIC-14 | Story | Camera analysis pipeline, tilt monitor and live screen | Raza* | Frontend Development | High | Completed | 2026-12-08 | 2026-12-15 | 2026-12-14 | Early (1d) |
| [TASK-088](#task-088) | EPIC-14 | Bug | Live camera pipeline does not compile; debug APK fails | Raza* | Bug Fixes | High | Completed | 2026-12-14 | 2026-12-14 | 2026-12-14 | On Time |
| [TASK-089](#task-089) | EPIC-14 | Task | Mobile plan, architecture and testing docs | Raza* | Documentation | Medium | Completed | 2026-12-09 | 2026-12-15 | 2026-12-14 | Early (1d) |
| [TASK-090](#task-090) | EPIC-15 | Test | Verify Raza's token push | Raza | DevOps & Infrastructure | High | Completed | 2026-12-15 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-091](#task-091) | EPIC-15 | Test | Verify Shahmeer's local authorship and push | Shahmeer | DevOps & Infrastructure | High | Completed | 2026-12-15 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-092](#task-092) | EPIC-15 | Bug | Raza's token gets 403 (no write access) on push | Raza | Bug Fixes | High | In Progress | 2026-12-16 | 2026-12-17 | — | Open |
| [TASK-093](#task-093) | EPIC-15 | Task | B1: ignore token scripts and .kotlin/; commit the redesign plans | Raza | DevOps & Infrastructure | Critical | Completed | 2026-12-15 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-094](#task-094) | EPIC-16 | Task | Audit the MVP app and plan the design system (plan 01) | Raza | UI/UX | High | Completed | 2026-12-07 | 2026-12-15 | 2026-12-16 | Delayed (1d) |
| [TASK-095](#task-095) | EPIC-16 | Task | Screens and navigation plan with a screen mock-up (plan 02) | Raza | UI/UX | High | Completed | 2026-12-07 | 2026-12-15 | 2026-12-16 | Delayed (1d) |
| [TASK-096](#task-096) | EPIC-16 | Task | Live session and local data plans (plans 03 and 04) | Raza | Documentation | High | Completed | 2026-12-09 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-097](#task-097) | EPIC-16 | Task | Execution, testing and commit plan with the first step files | Raza | Documentation | High | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-098](#task-098) | EPIC-17 | Story | Live session engine: states, tracker, guide, smoothing, voice gate | Shahmeer | Feature Development | Critical | Completed | 2026-12-09 | 2026-12-15 | 2026-12-16 | Delayed (1d) |
| [TASK-099](#task-099) | EPIC-17 | Task | Frame mapping from upright image to view | Shahmeer | Feature Development | High | Completed | 2026-12-09 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-100](#task-100) | EPIC-17 | Task | Synthetic replay clips for the 16 exercises and their generator | Shahmeer | Testing & Quality Assurance | High | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-101](#task-101) | EPIC-17 | Test | Engine tests over all 16 replay clips | Shahmeer | Testing & Quality Assurance | High | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-102](#task-102) | EPIC-17 | Story | Guided live session screen, view model and overlay | Raza | Frontend Development | High | Completed | 2026-12-09 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-103](#task-103) | EPIC-17 | Task | Camera pose source and live session activity | Raza | Frontend Development | High | Completed | 2026-12-10 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-104](#task-104) | EPIC-17 | Task | Debug replay launcher | Raza | Testing & Quality Assurance | Medium | Completed | 2026-12-14 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-105](#task-105) | EPIC-17 | Task | Bundle Inter fonts with their licence | Raza | UI/UX | Low | Completed | 2026-12-14 | 2026-12-15 | 2026-12-16 | Delayed (1d) |
| [TASK-106](#task-106) | EPIC-17 | Test | Roborazzi snapshot tests for the live screen | Raza | Testing & Quality Assurance | High | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-107](#task-107) | EPIC-17 | Test | On-device golden models instrumented test | Raza | Testing & Quality Assurance | High | Completed | 2026-12-11 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-108](#task-108) | EPIC-17 | Bug | MediaPipe merges the INTERNET permission into the app | Shahmeer | Bug Fixes | High | Completed | 2026-12-14 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-109](#task-109) | EPIC-18 | Story | Theme tokens for light and live with RehabTheme | Raza | UI/UX | High | Completed | 2026-12-10 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-110](#task-110) | EPIC-18 | Task | Typography with Inter and tabular figures | Raza | UI/UX | Medium | Completed | 2026-12-10 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-111](#task-111) | EPIC-18 | Story | Shared components and tab icons | Raza | UI/UX | High | Completed | 2026-12-11 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-112](#task-112) | EPIC-18 | Task | Move the live screen to the design system and AppDialog | Raza | Frontend Development | Medium | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-113](#task-113) | EPIC-18 | Test | Design system snapshot tests | Raza | Testing & Quality Assurance | Medium | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-114](#task-114) | EPIC-19 | Spike | Room and KSP compatibility with Kotlin 2.0.21 | Shahmeer | Research & Technical Improvements | High | Completed | 2026-12-10 | 2026-12-15 | 2026-12-16 | Delayed (1d) |
| [TASK-115](#task-115) | EPIC-19 | Story | Room entities, DAOs and RehabDatabase v1 with schema export | Shahmeer | Database | High | Completed | 2026-12-10 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-116](#task-116) | EPIC-19 | Story | Repository interfaces in core and Room implementations | Shahmeer | Database | High | Completed | 2026-12-11 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-117](#task-117) | EPIC-19 | Task | AppContainer opens the database lazily off the main thread | Shahmeer | Backend Development | Medium | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-118](#task-118) | EPIC-19 | Task | Old JSON session importer (not wired yet) and database tests | Shahmeer | Database | Medium | Completed | 2026-12-11 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-119](#task-119) | EPIC-20 | Task | Refresh bundle copies when the app version or SHA256SUMS changes | Raza | Frontend Development | High | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-120](#task-120) | EPIC-20 | Task | Starter plan asset and loader checked against the catalogue | Raza | Feature Development | High | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-121](#task-121) | EPIC-20 | Story | Today rules in core: due today, next day, completion, week status | Raza | Feature Development | High | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-122](#task-122) | EPIC-20 | Story | Four-tab navigation and a slimmer MainActivity | Raza | Frontend Development | High | Completed | 2026-12-14 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-123](#task-123) | EPIC-20 | Story | Today screen and view model with five states | Raza | Frontend Development | High | Completed | 2026-12-14 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-124](#task-124) | EPIC-20 | Task | Start sessions directly and ask for the camera at once | Raza | Frontend Development | Medium | Completed | 2026-12-15 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-125](#task-125) | EPIC-20 | Task | Move the old camera screen into a debug-only activity | Raza | Frontend Development | Low | Completed | 2026-12-15 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-126](#task-126) | EPIC-21 | Story | ExerciseInfo: 8 exercises × sides with typical values | Shahmeer | Feature Development | High | Completed | 2026-12-11 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-127](#task-127) | EPIC-21 | Story | Exercise list grouped by posture | Shahmeer | Frontend Development | Medium | Completed | 2026-12-11 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-128](#task-128) | EPIC-21 | Story | Exercise detail screen | Shahmeer | Frontend Development | Medium | Completed | 2026-12-14 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-129](#task-129) | EPIC-21 | Task | Move ScreenTitle, Section and the file-error message into design/ | Shahmeer | UI/UX | Low | Completed | 2026-12-15 | 2026-12-16 | 2026-12-16 | On Time |
| [TASK-130](#task-130) | EPIC-22 | Task | New live states GET_READY, DETECTING, COUNTING, GUIDED | Raza | Feature Development | High | Completed | 2026-12-15 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-131](#task-131) | EPIC-22 | Story | Ready check: working limb visible and still (5°, 1 s) | Raza | Feature Development | High | Completed | 2026-12-15 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-132](#task-132) | EPIC-22 | Story | Overlay gate until the first complete rep | Raza | Feature Development | High | Completed | 2026-12-15 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-133](#task-133) | EPIC-22 | Story | Incomplete reps and late start in ExerciseTracker | Raza | Feature Development | Medium | Completed | 2026-12-15 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-134](#task-134) | EPIC-22 | Story | Per-exercise targets from the saved plan | Raza | Feature Development | High | Completed | 2026-12-15 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-135](#task-135) | EPIC-22 | Story | Live screen prompts, ready sound, rest and results | Raza | Frontend Development | High | Completed | 2026-12-15 | 2026-12-21 | 2026-12-16 | Early (5d) |
| [TASK-136](#task-136) | EPIC-22 | Task | Synthetic walk-in-01 replay clip | Raza | Testing & Quality Assurance | Low | Completed | 2026-12-15 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-137](#task-137) | EPIC-23 | Story | One selected exercise per session; remove DETECTING and extras | Shahmeer | Feature Development | Critical | Completed | 2026-12-14 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-138](#task-138) | EPIC-23 | Task | Follow both limbs when no side is selected | Shahmeer | Feature Development | Medium | Completed | 2026-12-14 | 2026-12-18 | 2026-12-16 | Early (2d) |
| [TASK-139](#task-139) | EPIC-23 | Story | MovementCheck: hold counting on a clearly different movement | Shahmeer | Feature Development | High | Completed | 2026-12-15 | 2026-12-21 | 2026-12-16 | Early (5d) |
| [TASK-140](#task-140) | EPIC-23 | Story | SelectedRepCounter for a known exercise | Shahmeer | Feature Development | High | Completed | 2026-12-15 | 2026-12-21 | 2026-12-16 | Early (5d) |
| [TASK-141](#task-141) | EPIC-23 | Task | Ready check: only trunk and selected limb must be still | Shahmeer | Feature Development | Medium | Completed | 2026-12-16 | 2026-12-17 | 2026-12-16 | Early (1d) |
| [TASK-142](#task-142) | EPIC-23 | Story | Entry points: Start this exercise, Choose an exercise, Skip; debug numbers line | Shahmeer | Frontend Development | High | Completed | 2026-12-16 | 2026-12-22 | 2026-12-16 | Early (6d) |
| [TASK-143](#task-143) | EPIC-24 | Test | Phone check Step 3: camera permission flow and Today on the S23+ | Ali* | Testing & Quality Assurance | High | In Progress | 2026-12-16 | 2026-12-18 | — | Open |
| [TASK-144](#task-144) | EPIC-24 | Test | Phone check Step 5: ready check seated, lying and standing | Ali* | Testing & Quality Assurance | High | Pending | 2026-12-16 | 2026-12-18 | — | Open |
| [TASK-145](#task-145) | EPIC-24 | Test | Phone check Step 6: 4 slow reps of each of the 8 exercises | Ali* | Testing & Quality Assurance | High | Pending | 2026-12-16 | 2026-12-18 | — | Open |
| [TASK-146](#task-146) | EPIC-24 | Test | Recognition and counting protocol (§4B) with two people | Ali* | Testing & Quality Assurance | High | Pending | 2026-12-17 | 2026-12-23 | — | Open |
| [TASK-147](#task-147) | EPIC-24 | Test | Unsupported movements protocol (§4C) | Ali* | Testing & Quality Assurance | Medium | Pending | 2026-12-17 | 2026-12-23 | — | Open |
| [TASK-148](#task-148) | EPIC-25 | Task | Write and review the Step 7 file | Raza† | Documentation | High | Pending | 2026-12-16 | 2026-12-18 | — | Open |
| [TASK-149](#task-149) | EPIC-25 | Story | Camera preview above a fixed-height bottom panel | Raza† | Frontend Development | High | Pending | 2026-12-16 | 2026-12-22 | — | Open |
| [TASK-150](#task-150) | EPIC-25 | Task | 'Move to the middle of the picture' hint | Raza† | Frontend Development | Medium | Pending | 2026-12-16 | 2026-12-22 | — | Open |
| [TASK-151](#task-151) | EPIC-25 | Story | Live layout from the reference | Raza† | UI/UX | High | Pending | 2026-12-16 | 2026-12-23 | — | Open |
| [TASK-152](#task-152) | EPIC-25 | Task | Pre-unlock status text; move the 'Experimental' label off the live screen | Raza† | UI/UX | Medium | Pending | 2026-12-16 | 2026-12-23 | — | Open |
| [TASK-153](#task-153) | EPIC-25 | Task | Debug readout toggle (fps, pose time, probability, q05–q95) | Raza† | Testing & Quality Assurance | Low | Pending | 2026-12-16 | 2026-12-23 | — | Open |
| [TASK-154](#task-154) | EPIC-25 | Spike | Measure camera-to-skeleton lag on the phone | Raza† | Research & Technical Improvements | High | Pending | 2026-12-16 | 2026-12-23 | — | Open |
| [TASK-155](#task-155) | EPIC-26 | Story | Save sessions to Room; close unfinished sessions; enable the JSON importer | Shahmeer† | Database | High | Pending | 2026-12-16 | 2026-12-29 | — | Open |
| [TASK-156](#task-156) | EPIC-26 | Story | Summary screen: stats, per-exercise table, 'What we noticed' | Shahmeer† | Frontend Development | High | Pending | 2026-12-16 | 2026-12-30 | — | Open |
| [TASK-157](#task-157) | EPIC-26 | Task | 'How do you feel now?' rating saved with the session | Shahmeer† | Feature Development | Medium | Pending | 2026-12-16 | 2026-12-30 | — | Open |
| [TASK-158](#task-158) | EPIC-26 | Test | Summary snapshots and database parity test | Shahmeer† | Testing & Quality Assurance | Medium | Pending | 2026-12-16 | 2026-12-31 | — | Open |
| [TASK-159](#task-159) | EPIC-26 | Test | Data durability tests on the phone (§4E) | Shahmeer† | Testing & Quality Assurance | High | Pending | 2026-12-16 | 2026-12-31 | — | Open |
| [TASK-160](#task-160) | EPIC-27 | Story | Progress calculations in core | Raza† | Feature Development | High | Pending | 2026-12-16 | 2027-01-05 | — | Open |
| [TASK-161](#task-161) | EPIC-27 | Story | Progress screen with range chart and text description | Raza† | Frontend Development | High | Pending | 2026-12-16 | 2027-01-07 | — | Open |
| [TASK-162](#task-162) | EPIC-27 | Story | Session history and read-only session detail with delete | Raza† | Frontend Development | Medium | Pending | 2026-12-16 | 2027-01-08 | — | Open |
| [TASK-163](#task-163) | EPIC-28 | Story | Care team screen (local, optional fields) | Shahmeer† | Frontend Development | Medium | Pending | 2026-12-16 | 2027-01-12 | — | Open |
| [TASK-164](#task-164) | EPIC-28 | Story | Settings: spoken cues, front camera, delete all my data | Shahmeer† | Frontend Development | High | Pending | 2026-12-16 | 2027-01-12 | — | Open |
| [TASK-165](#task-165) | EPIC-28 | Task | About screen with the InfoDialog text | Shahmeer† | Documentation | Low | Pending | 2026-12-16 | 2027-01-13 | — | Open |
| [TASK-166](#task-166) | EPIC-28 | Task | Check old LiveScreen functions on the phone, then delete the old screen | Shahmeer† | Frontend Development | Medium | Pending | 2026-12-16 | 2027-01-14 | — | Open |
| [TASK-167](#task-167) | EPIC-29 | Test | Full device test, §4 A–F | Raza† | Testing & Quality Assurance | High | Pending | 2026-12-16 | 2027-01-18 | — | Open |
| [TASK-168](#task-168) | EPIC-29 | Task | Fix issues found in the full device test | Raza† | Bug Fixes | High | Pending | 2026-12-16 | 2027-01-20 | — | Open |
| [TASK-169](#task-169) | EPIC-29 | Task | Update mobile PLAN, ARCHITECTURE, TESTING and READMEs | Shahmeer† | Documentation | Medium | Pending | 2026-12-16 | 2027-01-21 | — | Open |
| [TASK-170](#task-170) | EPIC-29 | Task | Write mobile/DEVICE_REPORT.md | Shahmeer† | Documentation | Medium | Pending | 2026-12-16 | 2027-01-22 | — | Open |
| [TASK-171](#task-171) | EPIC-30 | Task | Freeze configs/mvp_gates_v1.yaml before calibration data is read | Shahmeer* | Testing & Quality Assurance | High | Pending | 2026-12-07 | 2026-12-18 | — | Open |
| [TASK-172](#task-172) | EPIC-30 | Test | Device parity of the bundle on the reference phone | Shahmeer* | Testing & Quality Assurance | High | Pending | 2026-12-07 | 2026-12-18 | — | Open |
| [TASK-173](#task-173) | EPIC-30 | Story | Calibration fit: recognizer threshold and interval correction | Shahmeer* | Research & Technical Improvements | High | Pending | 2026-12-07 | 2026-12-18 | — | Open |
| [TASK-174](#task-174) | EPIC-30 | Test | Single locked test and capability registry | Shahmeer* | Testing & Quality Assurance | Critical | Pending | 2026-12-07 | 2026-12-18 | — | Open |
| [TASK-175](#task-175) | EPIC-31 | Task | SRS: introduction, overall description and current state | Raza* | Documentation | High | In Progress | 2026-12-14 | 2026-12-16 | — | Open (overdue) |
| [TASK-176](#task-176) | EPIC-31 | Task | SRS: functional requirements (PAT … API) and planned extensions | Raza* | Documentation | High | In Progress | 2026-12-14 | 2026-12-18 | — | Open |
| [TASK-177](#task-177) | EPIC-31 | Task | SRS: non-functional requirements, verification, deviations, traceability | Raza* | Documentation | High | In Progress | 2026-12-14 | 2026-12-18 | — | Open |
| [TASK-178](#task-178) | EPIC-31 | Task | SDS: architecture, mobile app, live pipeline and assessment engine | Shahmeer* | Documentation | High | In Progress | 2026-12-14 | 2026-12-17 | — | Open |
| [TASK-179](#task-179) | EPIC-31 | Task | SDS: backend, data design, auth and dashboard | Shahmeer* | Documentation | High | In Progress | 2026-12-14 | 2026-12-18 | — | Open |
| [TASK-180](#task-180) | EPIC-31 | Task | SDS: future architecture, design decisions and traceability | Shahmeer* | Documentation | Medium | In Progress | 2026-12-14 | 2026-12-18 | — | Open |
| [TASK-181](#task-181) | EPIC-31 | Task | Review the SRS and SDS and commit v1.0 with .docx exports | Ali* | Documentation | High | Pending | 2026-12-16 | 2026-12-19 | — | Open |
| [TASK-182](#task-182) | EPIC-31 | Task | Presentation outline and slides | Ali* | Documentation | Medium | Pending | 2026-12-16 | 2027-01-08 | — | Open |
| [TASK-183](#task-183) | EPIC-32 | Story | Scaffold the FastAPI service and PostgreSQL schema | Raza* | Backend Development | Medium | Pending | 2026-12-16 | 2027-02-12 | — | Open |
| [TASK-184](#task-184) | EPIC-32 | Story | Accounts, patient–clinician links and access control | Raza* | Backend Development | Medium | Pending | 2026-12-16 | 2027-02-19 | — | Open |
| [TASK-185](#task-185) | EPIC-32 | Story | Session upload API from the app | Raza* | API & Integrations | Medium | Pending | 2026-12-16 | 2027-02-26 | — | Open |
| [TASK-186](#task-186) | EPIC-32 | Story | Clinician dashboard scaffold (Next.js) | Raza* | Frontend Development | Medium | Pending | 2026-12-16 | 2027-03-05 | — | Open |

---

## E. Detailed task breakdown

Tickets grouped by epic. Each card gives the ticket's fields, its scope, its acceptance criteria and the evidence for it.


### EPIC-01

**Project planning and governance**. Turn the defended proposal into stage plans and repository rules.  
Owner(s): Ali · 3 tickets · 9 points · Status: Done · 2026-11-09 → 2026-12-11


#### TASK-001

**Draft MASTER_PLAN.md from the defended proposal**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 3 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-09 | 2026-12-11 | 2026-12-11 | 2 days | On Time |

- **Category:** Documentation
- **Depends on:** None
- **Blocks:** [TASK-002](#task-002)
- **Commits:** `e22ca67` (2026-12-11)
- **Files:** `plans/MASTER_PLAN.md`

Write the master plan: objectives, dataset facts, architecture, Modal budget, data strategy and the stage map.

- [x] Stage map with dependencies
- [x] Confidentiality posture stated


#### TASK-002

**Write the Stage 01–09 implementation plans**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 5 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-11 | 2026-12-09 | 2026-12-11 | 3 days | Delayed (2d) |

- **Category:** Documentation
- **Depends on:** [TASK-001](#task-001)
- **Blocks:** [TASK-003](#task-003)
- **Commits:** `e22ca67` (2026-12-11)
- **Files:** `plans/STAGE_01 … STAGE_09`

One plan per stage with inputs, outputs, tests and exit criteria.

- [x] Nine stage plans committed
- [x] Each has exit criteria


#### TASK-003

**Add the sole-authorship commit rule to the plans**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-002](#task-002)
- **Blocks:** None
- **Commits:** `de03037` (2026-12-11)
- **Files:** `plans/MASTER_PLAN.md, plans/STAGE_*`

Require commits to be authored by team members, with no agent trailers.

- [x] Rule present in master and stage plans


### EPIC-02

**Environment and confidentiality (Stage 01)**. A repository and Modal setup that can never leak the confidential dataset or secrets.  
Owner(s): Ali · 7 tickets · 8 points · Status: Done · 2026-11-16 → 2026-12-11


#### TASK-004

**Create the repository and harden .gitignore for confidential data**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Critical | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-16 | 2026-12-09 | 2026-12-11 | ½ day | Delayed (2d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** None
- **Blocks:** [TASK-005](#task-005), [TASK-006](#task-006), [TASK-007](#task-007), [TASK-015](#task-015)
- **Commits:** `c864d59` (2026-12-08), `e0ea13b` (2026-12-11)
- **Files:** `.gitignore, README.md`

Initial commit, then ignore archives, videos, annotations, landmarks, weights, `.env*` and the legacy `dl/` folder.

- [x] `git check-ignore` covers media, archives and `.env`


#### TASK-005

**Add .env.example with key names only**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-004](#task-004)
- **Blocks:** None
- **Commits:** `8093bc2` (2026-12-11)
- **Files:** `.env.example`

Document required environment keys without any values.

- [x] No values in the example file


#### TASK-006

**Document pre-commit confidentiality checks**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-10 | 2026-12-11 | ½ day | Delayed (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-004](#task-004)
- **Blocks:** None
- **Commits:** `7b889d9` (2026-12-11)
- **Files:** `documentation/SECURITY.md`

Write the checks to run before every commit so that no URL, media or secret is staged.

- [x] SECURITY.md published


#### TASK-007

**Scaffold the ML package and dependencies**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-16 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-004](#task-004)
- **Blocks:** [TASK-008](#task-008), [TASK-043](#task-043)
- **Commits:** `5fe312a` (2026-12-11)
- **Files:** `ml/pyproject.toml, ml/requirements.txt, ml/rehablens_ml/__init__.py`

Create the `rehablens_ml` package and pin training dependencies.

- [x] Package installs in editable mode


#### TASK-008

**Environment-based configuration loader with log redaction**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-18 | 2026-12-12 | 2026-12-11 | 1 day | Early (1d) |

- **Category:** Backend Development
- **Depends on:** [TASK-007](#task-007)
- **Blocks:** [TASK-009](#task-009), [TASK-010](#task-010), [TASK-011](#task-011)
- **Commits:** `51cb8e0` (2026-12-11)
- **Files:** `ml/rehablens_ml/config.py, logging_utils.py`

Load settings from the environment or a Modal Secret, and redact secrets from logs.

- [x] Secrets never printed in logs


#### TASK-009

**Secret-aware Modal app stub**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-18 | 2026-12-10 | 2026-12-11 | ½ day | Delayed (1d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-008](#task-008)
- **Blocks:** [TASK-013](#task-013)
- **Commits:** `8b251a6` (2026-12-11)
- **Files:** `ml/modal/app_stub.py`

Modal app that reads credentials only from a Modal Secret.

- [x] Stub runs on Modal without local secrets


#### TASK-010

**Test that a missing secret fails closed; add a secrets scanner**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-008](#task-008)
- **Blocks:** None
- **Commits:** `787be21` (2026-12-11), `09d5601` (2026-12-11)
- **Files:** `tests/test_config.py, tests/test_logging_utils.py, ml/scripts/check_no_secrets.py`

Unit tests for the fail-closed behaviour and log redaction, a script that scans staged files for secrets, and the Stage 01 completion record.

- [x] Tests pass
- [x] Scanner flags a planted test secret


### EPIC-03

**Dataset acquisition and audit (Stage 02)**. Get the UCO PhysRehab package onto a Modal volume and inventory it.  
Owner(s): Ali · 12 tickets · 14 points · Status: Done · 2026-11-23 → 2026-12-13


#### TASK-011

**Parse .env and the Drive share URL safely**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-23 | 2026-12-10 | 2026-12-11 | ½ day | Delayed (1d) |

- **Category:** API & Integrations
- **Depends on:** [TASK-008](#task-008)
- **Blocks:** [TASK-012](#task-012), [TASK-013](#task-013), [TASK-014](#task-014)
- **Commits:** `b741772` (2026-12-11)
- **Files:** `ml/rehablens_ml/envfile.py`

Read the Drive URL from the local `.env` only and extract the file ID without logging it.

- [x] URL never appears in output


#### TASK-012

**Subject/session inventory and audit script**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-23 | 2026-12-11 | 2026-12-11 | 1 day | On Time |

- **Category:** Database
- **Depends on:** [TASK-011](#task-011)
- **Blocks:** [TASK-014](#task-014), [TASK-016](#task-016), [TASK-023](#task-023), [TASK-025](#task-025)
- **Commits:** `3771947` (2026-12-11)
- **Files:** `ml/scripts/audit_dataset.py`

Inventory subjects, exercises, cameras and annotation completeness from the package metadata.

- [x] Counts per subject and exercise produced


#### TASK-013

**Volume-backed dataset download job on Modal**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-25 | 2026-12-12 | 2026-12-11 | 1 day | Early (1d) |

- **Category:** API & Integrations
- **Depends on:** [TASK-009](#task-009), [TASK-011](#task-011)
- **Blocks:** [TASK-017](#task-017)
- **Commits:** `8aa7942` (2026-12-11)
- **Files:** `ml/modal/download_dataset.py, ml/scripts/download_uco_dataset.py`

Download the archive straight into Modal Volume `rehablens-uco`.

- [x] Archive lands on the volume, not locally


#### TASK-014

**Fixture tests for the Drive confirm flow and inventory**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-011](#task-011), [TASK-012](#task-012)
- **Blocks:** None
- **Commits:** `2d88f56` (2026-12-11)
- **Files:** `tests/test_envfile.py, test_gdrive_url_parse.py, test_inventory.py`

Offline tests with fixtures for URL parsing, the confirm page and the inventory.

- [x] Tests run without network


#### TASK-015

**.gitignore blocks the ml/rehablens_ml/dataset package**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** Bug Fixes
- **Depends on:** [TASK-004](#task-004)
- **Blocks:** None
- **Commits:** `0b09f10` (2026-12-11)
- **Files:** `.gitignore, ml/rehablens_ml/dataset/*`

A broad `dataset` ignore rule hid the source package. Narrow the rule and commit the package.

- [x] Package tracked; data still ignored


#### TASK-016

**Publish a redacted dataset inventory summary**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-08 | 2026-12-12 | 2026-12-11 | ½ day | Early (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-012](#task-012)
- **Blocks:** None
- **Commits:** `2589be3` (2026-12-11)
- **Files:** `documentation/dataset_inventory.md`

Aggregate facts only: subjects, exercises, views, OptiTrack coverage.

- [x] No participant-level data in the document


#### TASK-017

**Drive large-file confirm form breaks the download**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-12 | 2026-12-11 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-013](#task-013)
- **Blocks:** [TASK-018](#task-018)
- **Commits:** `113fdec` (2026-12-11)
- **Files:** `ml/rehablens_ml/dataset/gdrive.py`

Drive answers large files with a virus-scan confirm form. Handle the form and its token.

- [x] Confirm form handled in tests


#### TASK-018

**Investigate the Drive download quota block**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Spike | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-11 | 2026-12-11 | ½ day | On Time |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-017](#task-017)
- **Blocks:** [TASK-019](#task-019)
- **Commits:** `d374d54` (2026-12-11)
- **Files:** `documentation/dataset_inventory.md`

After `.env` was populated, Drive returned a quota block. Record the behaviour and the options.

- [x] Findings and next step recorded


#### TASK-019

**Download stalls on retries; use a single-shot steady path**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-12 | 2026-12-11 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-018](#task-018)
- **Blocks:** [TASK-020](#task-020)
- **Commits:** `e9e512f` (2026-12-11)
- **Files:** `gdrive.py, download_uco_dataset.py`

Repeated partial requests made the quota worse. Use one steady streaming request.

- [x] One request per download attempt


#### TASK-020

**Switch the download backend to gdown**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-14 | 2026-12-11 | ½ day | Early (3d) |

- **Category:** API & Integrations
- **Depends on:** [TASK-019](#task-019)
- **Blocks:** [TASK-021](#task-021)
- **Commits:** `9e91fac` (2026-12-11)
- **Files:** `gdrive.py, requirements.txt, tests/test_gdown_download.py`

Use `gdown` for Drive downloads behind the same interface.

- [x] gdown path covered by a test


#### TASK-021

**Run gdown downloads as detached Modal volume jobs**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-14 | 2026-12-11 | ½ day | Early (3d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-020](#task-020)
- **Blocks:** [TASK-022](#task-022), [TASK-065](#task-065)
- **Commits:** `9648310` (2026-12-11)
- **Files:** `ml/modal/download_dataset.py`

Run the download detached so it survives a local disconnect.

- [x] Full archive on the volume


#### TASK-022

**Remove the gdown throttle for full-speed downloads**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Low | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-12 | 2026-12-12 | 2026-12-13 | ½ day | Delayed (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-021](#task-021)
- **Blocks:** None
- **Commits:** `bca7019` (2026-12-13)
- **Files:** `ml/modal/download_dataset.py`

The throttle added during the quota problem was no longer needed.

- [x] Download completes at full speed


### EPIC-04

**Data preprocessing (Stage 03)**. Load annotations, compute angle targets and build subject-safe splits.  
Owner(s): Ali · 6 tickets · 9 points · Status: Done · 2026-11-25 → 2026-12-13


#### TASK-023

**Pose annotation loaders with a mini fixture**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-25 | 2026-12-11 | 2026-12-13 | 1 day | Delayed (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-012](#task-012)
- **Blocks:** [TASK-024](#task-024), [TASK-027](#task-027)
- **Commits:** `9fcf3d8` (2026-12-13)
- **Files:** `ml/rehablens_ml/dataset/annotations.py, tests/fixtures/mini_session/`

Load per-camera 2D and OptiTrack 3D annotations. Add a small synthetic fixture for tests.

- [x] Loader tests pass on the fixture


#### TASK-024

**Compute kinematic angle targets**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-25 | 2026-12-14 | 2026-12-13 | 1 day | Early (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-023](#task-023)
- **Blocks:** [TASK-026](#task-026)
- **Commits:** `a1d4abc` (2026-12-13)
- **Files:** `ml/rehablens_ml/dataset/targets.py, tests/test_targets.py`

Joint-angle targets per exercise from the 3D reference.

- [x] Known angles reproduced in tests


#### TASK-025

**Subject-aware train/calibration/test split v1**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Critical | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-30 | 2026-12-12 | 2026-12-13 | ½ day | Delayed (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-012](#task-012)
- **Blocks:** [TASK-026](#task-026)
- **Commits:** `fff1f5c` (2026-12-13)
- **Files:** `configs/splits/subjects_v1.json, ml/rehablens_ml/dataset/splits.py`

16/4/7 subjects; every view of a subject stays in one split.

- [x] No subject in two splits (test)
- [x] Split hash recorded


#### TASK-026

**Processed dataset builder CLI**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | Medium | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-15 | 2026-12-13 | 1 day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-024](#task-024), [TASK-025](#task-025)
- **Blocks:** [TASK-028](#task-028), [TASK-029](#task-029), [TASK-037](#task-037)
- **Commits:** `0fb391a` (2026-12-13)
- **Files:** `ml/rehablens_ml/preprocess/pipeline.py, ml/scripts/build_processed_dataset.py`

One command that builds the processed dataset from the raw package.

- [x] Pipeline test passes


#### TASK-027

**Loader fails on trailing corrupt annotation rows**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-023](#task-023)
- **Blocks:** None
- **Commits:** `dace330` (2026-12-13)
- **Files:** `annotations.py, tests/test_annotations.py`

Some annotation files end with a truncated row. Tolerate it and record it, without dropping the clip.

- [x] Truncated-row fixture loads


#### TASK-028

**Document preprocessing decisions and data analysis**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-026](#task-026)
- **Blocks:** None
- **Commits:** `2e0d262` (2026-12-13)
- **Files:** `documentation/preprocessing.md`

Record the decisions on alignment, masking and splits.

- [x] preprocessing.md published


### EPIC-05

**Baseline models (Stage 04)**. Simple, comparable baselines on MediaPipe features.  
Owner(s): Ali, Raza, Shahmeer · 8 tickets · 9 points · Status: Done · 2026-12-01 → 2026-12-13


#### TASK-029

**MediaPipe feature extraction utilities**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-15 | 2026-12-13 | 1 day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-026](#task-026)
- **Blocks:** [TASK-030](#task-030), [TASK-031](#task-031)
- **Commits:** `aa3c8d9` (2026-12-13)
- **Files:** `ml/rehablens_ml/features/mediapipe_feats.py, matrix.py, tests/test_features.py`

Turn landmarks into model features.

- [x] Feature tests pass


#### TASK-030

**Baseline MLP angle regressor**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-03 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-029](#task-029)
- **Blocks:** [TASK-032](#task-032)
- **Commits:** `ee03a3b` (2026-12-13)
- **Files:** `ml/rehablens_ml/models/baseline_mlp.py`

A small MLP baseline.

- [x] Trains on the processed table


#### TASK-031

**Gradient-boosting baseline and shared evaluation**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-03 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-029](#task-029)
- **Blocks:** [TASK-032](#task-032)
- **Commits:** `4b300c4` (2026-12-13)
- **Files:** `models/baseline_gbr.py, models/evaluate.py, tests/test_baseline_models.py`

A gradient-boosting baseline and a shared evaluation helper.

- [x] Both baselines scored the same way


#### TASK-032

**Baseline experiment config and feature table builder**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Feature Development
- **Depends on:** [TASK-030](#task-030), [TASK-031](#task-031)
- **Blocks:** [TASK-033](#task-033)
- **Commits:** `de6ef44` (2026-12-13)
- **Files:** `configs/baseline_v1.yaml, features/table_builder.py, ml/scripts/train_baseline.py`

Config-driven baseline training.

- [x] Run fully described by the YAML


#### TASK-033

**Modal entrypoints for MediaPipe extraction and baseline training**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-032](#task-032)
- **Blocks:** [TASK-034](#task-034), [TASK-035](#task-035), [TASK-065](#task-065)
- **Commits:** `fa8f20f` (2026-12-13)
- **Files:** `ml/modal/run_mediapipe.py, ml/modal/train_baseline.py`

Run extraction and baseline training on Modal.

- [x] Both jobs run on Modal


#### TASK-034

**Baseline workers crash importing Drive dependencies**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-033](#task-033)
- **Blocks:** [TASK-036](#task-036)
- **Commits:** `80a2e85` (2026-12-13)
- **Files:** `ml/modal/train_baseline.py, dataset/__init__.py`

Workers that never download imported the Drive client. Import it lazily.

- [x] Baseline worker starts without Drive packages


#### TASK-035

**MediaPipe worker image is missing scikit-learn**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-033](#task-033)
- **Blocks:** [TASK-036](#task-036)
- **Commits:** `f6ff4a7` (2026-12-13)
- **Files:** `ml/modal/run_mediapipe.py, dataset/splits.py`

The splits module needed scikit-learn inside the MediaPipe image.

- [x] MediaPipe worker imports splits


#### TASK-036

**Record baseline evaluation metrics**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-034](#task-034), [TASK-035](#task-035)
- **Blocks:** None
- **Commits:** `0e5025f` (2026-12-13)
- **Files:** `documentation/baseline_results.md`

Publish the baseline numbers.

- [x] Aggregate metrics only


### EPIC-06

**Temporal model and uncertainty (Stage 05)**. Temporal angle regressor with an uncertainty head and abstention.  
Owner(s): Ali, Raza, Shahmeer · 6 tickets · 12 points · Status: Done · 2026-11-16 → 2026-12-13


#### TASK-037

**Temporal window dataset without leakage**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-12 | 2026-12-13 | 1 day | Delayed (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-026](#task-026)
- **Blocks:** [TASK-038](#task-038)
- **Commits:** `d1d2cf2` (2026-12-13)
- **Files:** `ml/rehablens_ml/data/window_dataset.py, tests/test_window_dataset.py`

Windows never cross clips and never use future frames.

- [x] Leakage rules unit-tested


#### TASK-038

**Temporal angle regressor**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-02 | 2026-12-15 | 2026-12-13 | 1 day | Early (2d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-037](#task-037)
- **Blocks:** [TASK-039](#task-039), [TASK-041](#task-041), [TASK-042](#task-042), [TASK-049](#task-049)
- **Commits:** `415a866` (2026-12-13)
- **Files:** `ml/rehablens_ml/models/temporal.py`

Temporal model over landmark windows.

- [x] Forward pass on a window batch


#### TASK-039

**Uncertainty estimation head**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | Critical | Completed | 3 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-16 | 2026-12-11 | 2026-12-13 | 2 days | Delayed (2d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-038](#task-038)
- **Blocks:** [TASK-040](#task-040), [TASK-042](#task-042), [TASK-051](#task-051)
- **Commits:** `1284250` (2026-12-13)
- **Files:** `ml/rehablens_ml/models/uncertainty.py`

Quantile/uncertainty outputs alongside each angle, the basis of the reliability decision.

- [x] Head returns an interval per prediction

> Waited on the temporal regressor (TASK-038).


#### TASK-040

**Selective abstention scoring interface**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | Critical | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-18 | 2026-12-11 | 2026-12-13 | 1 day | Delayed (2d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-039](#task-039)
- **Blocks:** [TASK-050](#task-050)
- **Commits:** `d3f484f` (2026-12-13)
- **Files:** `ml/rehablens_ml/selective/scoring.py, tests/test_temporal_model.py`

Score each output so the system can abstain when evidence is weak.

- [x] Interface tested with the temporal model


#### TASK-041

**Temporal model config and Modal trainer**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-30 | 2026-12-09 | 2026-12-13 | 1 day | Delayed (4d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-038](#task-038)
- **Blocks:** [TASK-046](#task-046)
- **Commits:** `ccb2316` (2026-12-13)
- **Files:** `configs/model_v1.yaml, ml/modal/train_temporal.py, models/train_temporal.py`

Config-driven temporal training on Modal.

- [x] Training test passes

> Blocked until the regressor existed.


#### TASK-042

**Architecture decision record for the model**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-038](#task-038), [TASK-039](#task-039)
- **Blocks:** None
- **Commits:** `5ddbbff` (2026-12-13)
- **Files:** `documentation/model_architecture.md`

Record why this architecture was chosen.

- [x] ADR published


### EPIC-07

**Training pipeline (Stage 06)**. Reproducible, resumable training on Modal.  
Owner(s): Raza · 6 tickets · 9 points · Status: Done · 2026-11-16 → 2026-12-13


#### TASK-043

**Reproducible training configuration schema**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-16 | 2026-12-08 | 2026-12-13 | 1 day | Delayed (5d) |

- **Category:** Backend Development
- **Depends on:** [TASK-007](#task-007)
- **Blocks:** [TASK-044](#task-044)
- **Commits:** `7523e3c` (2026-12-13)
- **Files:** `ml/rehablens_ml/training/config.py, tests/test_config_schema.py`

Typed, validated config with seeds and hashes.

- [x] Invalid configs rejected (test)


#### TASK-044

**Checkpoint save and resume**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-18 | 2026-12-09 | 2026-12-13 | 1 day | Delayed (4d) |

- **Category:** Backend Development
- **Depends on:** [TASK-043](#task-043)
- **Blocks:** [TASK-045](#task-045), [TASK-047](#task-047)
- **Commits:** `a793046` (2026-12-13)
- **Files:** `training/checkpointing.py, tests/test_checkpointing.py`

Save model, optimiser and RNG state; resume from the latest checkpoint.

- [x] Resume test passes


#### TASK-045

**Unified trainer interface**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-23 | 2026-12-10 | 2026-12-13 | 1 day | Delayed (3d) |

- **Category:** Backend Development
- **Depends on:** [TASK-044](#task-044)
- **Blocks:** [TASK-046](#task-046)
- **Commits:** `2417373` (2026-12-13)
- **Files:** `training/trainer.py, training/artifacts.py, tests/test_trainer_resume.py`

One trainer for baseline and temporal models, with artifact handling.

- [x] Interrupted run resumes identically


#### TASK-046

**Modal entrypoint for experiment training**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-11 | 2026-12-13 | ½ day | Delayed (2d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-045](#task-045), [TASK-041](#task-041)
- **Blocks:** [TASK-048](#task-048), [TASK-052](#task-052), [TASK-054](#task-054)
- **Commits:** `e292be0` (2026-12-13)
- **Files:** `ml/modal/train_experiment.py, configs/experiments/temporal_v1.yaml, ml/scripts/train.py`

Launch any experiment config on Modal.

- [x] temporal_v1 runs on Modal


#### TASK-047

**Torch RNG byte tensors not restored after checkpoint load**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Bug Fixes
- **Depends on:** [TASK-044](#task-044)
- **Blocks:** [TASK-048](#task-048)
- **Commits:** `f9e5932` (2026-12-13)
- **Files:** `training/checkpointing.py, tests/test_checkpointing.py`

Resumed runs diverged because the RNG state came back with the wrong type.

- [x] Resumed run matches an uninterrupted run


#### TASK-048

**Training runbook and Stage 06 completion record**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-046](#task-046), [TASK-047](#task-047)
- **Blocks:** None
- **Commits:** `bcacc1d` (2026-12-13), `38ce8ab` (2026-12-13), `2073c76` (2026-12-13)
- **Files:** `documentation/training_runbook.md, plans/STAGE_06`

How to train, resume and find artifacts.

- [x] Runbook published


### EPIC-08

**Model evaluation (Stage 07)**. Metrics, calibration and selective risk–coverage evaluation.  
Owner(s): Shahmeer · 5 tickets · 7 points · Status: Done · 2026-11-23 → 2026-12-13


#### TASK-049

**Angle regression metrics**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-23 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-038](#task-038)
- **Blocks:** [TASK-050](#task-050), [TASK-052](#task-052)
- **Commits:** `52b6792` (2026-12-13)
- **Files:** `ml/rehablens_ml/eval/metrics.py, tests/test_metrics.py`

MAE, RMSE and per-exercise breakdowns.

- [x] Metrics unit-tested


#### TASK-050

**Selective risk–coverage curves**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | Critical | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-25 | 2026-12-11 | 2026-12-13 | 1 day | Delayed (2d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-040](#task-040), [TASK-049](#task-049)
- **Blocks:** [TASK-052](#task-052)
- **Commits:** `121e42c` (2026-12-13)
- **Files:** `eval/selective.py, tests/test_selective.py`

Error vs coverage as the abstention threshold moves.

- [x] Curve tested on synthetic scores


#### TASK-051

**Calibration evaluation helpers**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-11-25 | 2026-12-14 | 2026-12-13 | 1 day | Early (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-039](#task-039)
- **Blocks:** [TASK-052](#task-052)
- **Commits:** `a348866` (2026-12-13)
- **Files:** `eval/calibration.py`

Interval coverage and calibration checks.

- [x] Helpers tested


#### TASK-052

**Remote evaluation job on Modal**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-049](#task-049), [TASK-050](#task-050), [TASK-051](#task-051), [TASK-046](#task-046)
- **Blocks:** [TASK-053](#task-053), [TASK-067](#task-067)
- **Commits:** `85eaa94` (2026-12-13)
- **Files:** `ml/modal/evaluate.py, eval/runner.py, tests/test_eval_runner.py`

Evaluate on Modal; only aggregate metrics come back.

- [x] Runner tested; no per-subject output leaves Modal


#### TASK-053

**Publish the redacted evaluation report v1**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-052](#task-052)
- **Blocks:** None
- **Commits:** `d218cdb` (2026-12-13), `5036b31` (2026-12-13), `f76f9df` (2026-12-13)
- **Files:** `documentation/evaluation_report_v1.md, plans/STAGE_07`

First evaluation report and Stage 07 record.

- [x] Aggregates only


### EPIC-09

**Optimisation and experiments (Stage 08)**. Experiment grid, launcher, leaderboard and ablations.  
Owner(s): Shahmeer · 4 tickets · 4 points · Status: Done · 2026-12-02 → 2026-12-13


#### TASK-054

**Experiment grid configuration and metric aggregation**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-02 | 2026-12-12 | 2026-12-13 | ½ day | Delayed (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-046](#task-046)
- **Blocks:** [TASK-055](#task-055)
- **Commits:** `9663a63` (2026-12-13)
- **Files:** `configs/experiments/grid_v1.yaml, experiments/grid.py, metrics_agg.py`

Declare the grid and aggregate results across runs.

- [x] Grid expansion tested


#### TASK-055

**Experiment launcher and Modal grid runner**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-03 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-054](#task-054)
- **Blocks:** [TASK-056](#task-056), [TASK-057](#task-057)
- **Commits:** `c7cf325` (2026-12-13)
- **Files:** `ml/modal/run_grid.py, ml/scripts/launch_experiments.py`

Launch the whole grid on Modal.

- [x] Grid runs end to end


#### TASK-056

**Exercise IDs unquoted in the final config dump**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-055](#task-055)
- **Blocks:** [TASK-057](#task-057)
- **Commits:** `12409b7` (2026-12-13)
- **Files:** `ml/scripts/aggregate_metrics.py`

IDs like `01` lost their leading zero in YAML. Quote them.

- [x] Two-digit IDs preserved


#### TASK-057

**Leaderboard, ablation notes and Stage 08 record**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-055](#task-055), [TASK-056](#task-056)
- **Blocks:** [TASK-058](#task-058)
- **Commits:** `237bc17` (2026-12-13), `3bc9e3d` (2026-12-13), `48650e7` (2026-12-13)
- **Files:** `documentation/experiments_leaderboard.md, ablation_notes.md, configs/experiments/final_v1.yaml`

Publish the comparison and pick the final experiment.

- [x] Selection on calibration subjects only


### EPIC-10

**Final validation and ML documentation (Stage 09)**. Freeze the lab-track configuration and document it for review.  
Owner(s): Ali, Raza, Shahmeer · 6 tickets · 6 points · Status: Done · 2026-12-07 → 2026-12-13


#### TASK-058

**Freeze final_v1, add final validation and ONNX export**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-057](#task-057)
- **Blocks:** [TASK-059](#task-059), [TASK-060](#task-060)
- **Commits:** `a70865f` (2026-12-13)
- **Files:** `configs/final_v1.yaml, ml/modal/validate_final.py, ml/scripts/export_onnx.py`

Freeze the selected configuration and add the validation and export scripts.

- [x] Final config test passes


#### TASK-059

**Confidentiality audit clean-up**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | Critical | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-058](#task-058)
- **Blocks:** None
- **Commits:** `7c34a8f` (2026-12-13)
- **Files:** `ml/scripts/check_no_secrets.py, export_onnx.py`

Audit tracked files and tighten the secrets scanner.

- [x] No tracked media, URL or secret


#### TASK-060

**Final evaluation report**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-08 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-058](#task-058)
- **Blocks:** [TASK-061](#task-061), [TASK-063](#task-063)
- **Commits:** `3dc7934` (2026-12-13)
- **Files:** `documentation/evaluation_report_final.md`

Final lab-track results.

- [x] Report published


#### TASK-061

**Reproduction and limitations guides**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-15 | 2026-12-13 | ½ day | Early (2d) |

- **Category:** Documentation
- **Depends on:** [TASK-060](#task-060)
- **Blocks:** [TASK-062](#task-062)
- **Commits:** `ca5c05d` (2026-12-13)
- **Files:** `documentation/REPRODUCTION.md, LIMITATIONS.md, README.md, ml/README.md`

How to reproduce, and what the results do not show.

- [x] Both guides published


#### TASK-062

**Mark ML stages complete and record Stage 09**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Low | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-12 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-061](#task-061)
- **Blocks:** [TASK-064](#task-064)
- **Commits:** `c0f255d` (2026-12-13), `9d87d44` (2026-12-13)
- **Files:** `plans/`

Close Stages 01–09 in the plans.

- [x] Plans show stages complete


#### TASK-063

**Local model catalogue cards**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Low | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-13 | ½ day | Early (3d) |

- **Category:** Documentation
- **Depends on:** [TASK-060](#task-060)
- **Blocks:** None
- **Commits:** `2e3ae06` (2026-12-13)
- **Files:** `documentation/models/`

One card per trained model.

- [x] Cards for each model


### EPIC-11

**Legacy MediaPipe pass (Stage 10, legacy)**. Train the temporal models on MediaPipe landmarks and decide the phone contract.  
Owner(s): Ali, Raza, Shahmeer · 6 tickets · 8 points · Status: Done · 2026-12-09 → 2026-12-13


#### TASK-064

**Plan the MediaPipe training and mobile export stages**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-11 | 2026-12-13 | ½ day | Delayed (2d) |

- **Category:** Documentation
- **Depends on:** [TASK-062](#task-062)
- **Blocks:** None
- **Commits:** `732eaf4` (2026-12-13)
- **Files:** `plans/STAGE_10, STAGE_11`

Add the Stage 10 and 11 plans.

- [x] Plans committed


#### TASK-065

**Scale MediaPipe extraction beyond smoke coverage**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-12 | 2026-12-13 | 1 day | Delayed (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-033](#task-033), [TASK-021](#task-021)
- **Blocks:** [TASK-066](#task-066)
- **Commits:** `bcf0b76` (2026-12-13)
- **Files:** `ml/modal/run_mediapipe.py`

Extract landmarks for all clips, not the smoke subset.

- [x] Coverage ledger complete


#### TASK-066

**temporal_mp_v1 experiment config**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-12 | 2026-12-13 | ½ day | Delayed (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-065](#task-065)
- **Blocks:** [TASK-067](#task-067)
- **Commits:** `42f3500` (2026-12-13)
- **Files:** `configs/experiments/temporal_mp_v1.yaml`

Experiment config for MediaPipe inputs.

- [x] Config validates


#### TASK-067

**Train and evaluate temporal models on MediaPipe in Modal**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-13 | 2026-12-13 | 1 day | On Time |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-066](#task-066), [TASK-052](#task-052)
- **Blocks:** [TASK-068](#task-068), [TASK-069](#task-069)
- **Commits:** `828122f` (2026-12-13)
- **Files:** `ml/modal/train_experiment.py, ml/modal/evaluate.py`

Train and score on MediaPipe landmarks.

- [x] Metrics produced


#### TASK-068

**MediaPipe baseline image is missing torch**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-13 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-067](#task-067)
- **Blocks:** [TASK-069](#task-069)
- **Commits:** `9b7a574` (2026-12-13)
- **Files:** `ml/modal/train_baseline.py`

Add torch to the image.

- [x] Image builds and runs


#### TASK-069

**Publish the MediaPipe diagnostic and the revised phone contract**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-067](#task-067), [TASK-068](#task-068)
- **Blocks:** [TASK-070](#task-070), [TASK-078](#task-078)
- **Commits:** `093cded` (2026-12-13), `d58206c` (2026-12-13)
- **Files:** `documentation/mediapipe_results_v1.md, plans/STAGE_10`

Record the legacy pass and change the phone contract to MediaPipe Tasks.

- [x] Results and decision recorded


### EPIC-12

**MVP MediaPipe Tasks pipeline (Stages 10 and 12)**. Recognizer, angle head, rep counter and cue policy on the pinned PoseLandmarker.  
Owner(s): Ali, Shahmeer · 11 tickets · 16 points · Status: Done · 2026-12-01 → 2026-12-14


#### TASK-070

**Exercise catalogue from exercise_targets.json**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-15 | 2026-12-13 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-069](#task-069)
- **Blocks:** [TASK-071](#task-071), [TASK-075](#task-075)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `ml/rehablens_ml/mvp/catalog.py`

Hashed catalogue (ID, target kind, chain, side, posture, formula). Fail on duplicates or unknown kinds.

- [x] Two-digit IDs preserved


#### TASK-071

**Train-only Tasks landmark extraction on Modal**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | Critical | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-16 | 2026-12-13 | 1 day | Early (3d) |

- **Category:** Feature Development
- **Depends on:** [TASK-070](#task-070)
- **Blocks:** [TASK-072](#task-072), [TASK-079](#task-079)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/extract.py, ml/modal/mvp_tasks.py`

One PoseLandmarker pass per clip; refuse calibration and test subjects.

- [x] Fails if a held-out subject appears


#### TASK-072

**Recognizer and angle head training**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | Critical | Completed | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-17 | 2026-12-13 | 2 days | Early (4d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-071](#task-071)
- **Blocks:** [TASK-073](#task-073), [TASK-074](#task-074)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/dataset.py, mvp/train.py, configs/experiments/tasks_mvp_v1.json`

Exercise/side/posture recognizer and an angle head with q05/q50/q95.

- [x] Subject-grouped folds


#### TASK-073

**TFLite export and self-test**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-18 | 2026-12-13 | ½ day | Early (5d) |

- **Category:** Feature Development
- **Depends on:** [TASK-072](#task-072)
- **Blocks:** [TASK-079](#task-079), [TASK-081](#task-081)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/export_tflite.py, mvp/selftest.py`

Export both models and check them against PyTorch.

- [x] Self-test within tolerance


#### TASK-074

**MVP evaluation on train folds**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-16 | 2026-12-13 | ½ day | Early (3d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-072](#task-072)
- **Blocks:** [TASK-171](#task-171)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/evaluate.py`

Out-of-fold scores for recognition and angle.

- [x] Per-exercise results


#### TASK-075

**Rule-based rep counter**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-01 | 2026-12-14 | 2026-12-13 | 1 day | Early (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-070](#task-070)
- **Blocks:** [TASK-076](#task-076), [TASK-077](#task-077), [TASK-080](#task-080)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/policy.py`

Count reps from the angle trace with start, turn and end events per rep.

- [x] Counter checked on OptiTrack traces


#### TASK-076

**Measurement cue policy and cue text**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | High | Completed | 2 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-02 | 2026-12-12 | 2026-12-13 | 1 day | Delayed (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-075](#task-075)
- **Blocks:** [TASK-081](#task-081)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/policy.py`

Range, incomplete return, too fast, poor tracking, wrong side/exercise. Never 'correct form'.

- [x] Each cue has a silence condition


#### TASK-077

**OptiTrack reference implementation for counter and cue checks**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-03 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-075](#task-075)
- **Blocks:** [TASK-080](#task-080)
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `mvp/reference.py`

Same rules run on OptiTrack traces as the reference.

- [x] Reference agrees with itself on golden traces


#### TASK-078

**Rewrite plans 10–13 and write the MVP handoff**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-12 | 2026-12-13 | 2026-12-13 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-069](#task-069)
- **Blocks:** None
- **Commits:** `2985ede` (2026-12-13)
- **Files:** `plans/STAGE_10–13, plans/MASTER_PLAN.md, mvp/HANDOFF.md`

Re-plan for the MVP and record the Modal run order.

- [x] HANDOFF lists the steps


#### TASK-079

**Camera-to-pose lag diagnostic; document the bundle in mobile/README**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Spike | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-15 | 2026-12-14 | ½ day | Early (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-071](#task-071), [TASK-073](#task-073)
- **Blocks:** None
- **Commits:** `36cde58` (2026-12-14)
- **Files:** `ml/modal/mvp_tasks.py, mvp/extract.py, mobile/README.md`

Measure how far landmarks trail the frames, and document what the bundle contains for an app build.

- [x] Lag numbers recorded
- [x] mobile/README published


#### TASK-080

**Rep counter drifts on long clips**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Shahmeer (inferred from team track) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-14 | 2026-12-14 | ½ day | On Time |

- **Category:** Bug Fixes
- **Depends on:** [TASK-075](#task-075), [TASK-077](#task-077)
- **Blocks:** [TASK-081](#task-081)
- **Commits:** `36cde58` (2026-12-14)
- **Files:** `mvp/reference.py, mvp/dataset.py`

The start baseline drifted over long recordings and reps were missed. Refine the baseline update.

- [x] Long-clip reference counts match


### EPIC-13

**MVP model bundle**. A frozen, checksummed bundle the phone can load.  
Owner(s): Ali · 3 tickets · 3 points · Status: Done · 2026-12-12 → 2026-12-14


#### TASK-081

**Freeze the final_mp_v1 bundle with checksums and golden vectors**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Critical | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-12 | 2026-12-14 | 2026-12-14 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-073](#task-073), [TASK-076](#task-076), [TASK-080](#task-080)
- **Blocks:** [TASK-082](#task-082), [TASK-083](#task-083), [TASK-085](#task-085)
- **Commits:** `2499cd1` (2026-12-14)
- **Files:** `artifacts/final_mp_v1/ (SHA256SUMS, *.tflite, policy, catalog, golden/)`

Track the one allowed artifact: weights, TFLite, `.task`, policy and synthetic golden vectors.

- [x] No participant media or landmarks


#### TASK-082

**Upgrade MediaPipe to 0.10.32 and regenerate the bundle**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-16 | 2026-12-14 | ½ day | Early (2d) |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-081](#task-081)
- **Blocks:** [TASK-098](#task-098), [TASK-172](#task-172)
- **Commits:** `d4371ab` (2026-12-14)
- **Files:** `artifacts/final_mp_v1/, mvp/policy.py, ml/modal/mvp_tasks.py, mobile/android/*`

Upgrade, retrain where needed and refresh every artifact and checksum.

- [x] Self-test passes after upgrade


#### TASK-083

**Script to generate Android test resources from the bundle**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-13 | 2026-12-15 | 2026-12-14 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-081](#task-081)
- **Blocks:** None
- **Commits:** `d4371ab` (2026-12-14)
- **Files:** `ml/scripts/make_android_test_resources.py`

Copy golden vectors into the Android test resources.

- [x] Parity tests read the new resources


### EPIC-14

**Native Android MVP app**. First Android app running the bundle on the camera.  
Owner(s): Ali, Raza · 6 tickets · 9 points · Status: Done · 2026-12-07 → 2026-12-14


#### TASK-084

**Gradle multi-module Android project (core, ml, app)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | Completed | 1 | Sprint 5 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-13 | 2026-12-14 | ½ day | Delayed (1d) |

- **Category:** Frontend Development
- **Depends on:** None
- **Blocks:** [TASK-085](#task-085), [TASK-089](#task-089)
- **Commits:** `17940d4` (2026-12-14)
- **Files:** `mobile/android/build.gradle.kts, core/, ml/, app/`

Project skeleton with three modules.

- [x] Project syncs


#### TASK-085

**Port features, ring buffers, rep counter and cues to Kotlin :core**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Ali (verified, commit author) | Critical | Completed | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-08 | 2026-12-14 | 2026-12-14 | 2 days | On Time |

- **Category:** Feature Development
- **Depends on:** [TASK-084](#task-084), [TASK-081](#task-081)
- **Blocks:** [TASK-086](#task-086), [TASK-087](#task-087), [TASK-098](#task-098)
- **Commits:** `17940d4` (2026-12-14)
- **Files:** `core/features/, core/counter/RepCounter.kt, core/cues/Cues.kt, core/decision/StableDecider.kt`

Same logic as the Python reference, on the phone.

- [x] Builds as a pure Kotlin module


#### TASK-086

**Golden parity test against the Python reference**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-14 | 2026-12-14 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-085](#task-085)
- **Blocks:** None
- **Commits:** `17940d4` (2026-12-14)
- **Files:** `core/src/test/…/GoldenParityTest.kt`

Features, counts and cues equal the golden vectors.

- [x] Parity test passes


#### TASK-087

**Camera analysis pipeline, tilt monitor and live screen**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-08 | 2026-12-15 | 2026-12-14 | 1 day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-085](#task-085)
- **Blocks:** [TASK-088](#task-088), [TASK-094](#task-094)
- **Commits:** `17940d4` (2026-12-14)
- **Files:** `app/session/AnalysisPipeline.kt, app/sensors/TiltMonitor.kt, app/ui/LiveScreen.kt`

CameraX → PoseLandmarker → core, with the accelerometer tilt gate.

- [x] Live screen shows exercise, angle, reps


#### TASK-088

**Live camera pipeline does not compile; debug APK fails**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (inferred from team track) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-14 | 2026-12-14 | ½ day | On Time |

- **Category:** Bug Fixes
- **Depends on:** [TASK-087](#task-087)
- **Blocks:** None
- **Commits:** `0818a70` (2026-12-14)
- **Files:** `AnalysisPipeline.kt, LiveScreen.kt, ml/PoseEngine.kt`

Fix compile errors so `assembleDebug` succeeds.

- [x] Debug APK assembles


#### TASK-089

**Mobile plan, architecture and testing docs**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-15 | 2026-12-14 | ½ day | Early (1d) |

- **Category:** Documentation
- **Depends on:** [TASK-084](#task-084)
- **Blocks:** None
- **Commits:** `17940d4` (2026-12-14)
- **Files:** `mobile/PLAN.md, ARCHITECTURE.md, TESTING.md`

Document the app's scope, structure and test layers.

- [x] Docs published


### EPIC-15

**Team workflow and contributor access**. Each member commits and pushes as themselves.  
Owner(s): Raza, Shahmeer · 4 tickets · 4 points · Status: In Progress · 2026-12-15 → 2026-12-17


#### TASK-090

**Verify Raza's token push**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** None
- **Blocks:** [TASK-092](#task-092), [TASK-093](#task-093)
- **Commits:** `c3e602b` (2026-12-16)

Commit as Raza and try to push with Raza's token.

- [x] Result recorded (push refused: 403)


#### TASK-091

**Verify Shahmeer's local authorship and push**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** None
- **Blocks:** None
- **Commits:** `ef50ca9` (2026-12-16)

Commit as Shahmeer and push with Shahmeer's token.

- [x] Commit shows the right author
- [x] Push succeeds


#### TASK-092

**Raza's token gets 403 (no write access) on push**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Raza (verified, commit author) | High | In Progress | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-17 | — | ½ day | Open |

- **Category:** Bug Fixes
- **Depends on:** [TASK-090](#task-090)
- **Blocks:** None
- **Commits:** None yet

Get write access for Raza's account or token. Until then Shahmeer pushes Raza's commits.

- [ ] Raza pushes a commit with Raza's own token


#### TASK-093

**B1: ignore token scripts and .kotlin/; commit the redesign plans**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Critical | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** DevOps & Infrastructure
- **Depends on:** [TASK-090](#task-090)
- **Blocks:** None
- **Commits:** `2b00432` (2026-12-16)
- **Files:** `.gitignore`

Token scripts and `commit-rules.md` must never be committable.

- [x] `git check-ignore` lists all four files


### EPIC-16

**UI redesign planning**. Audit the MVP app and plan the redesign step by step.  
Owner(s): Raza · 4 tickets · 7 points · Status: Done · 2026-12-07 → 2026-12-16


#### TASK-094

**Audit the MVP app and plan the design system (plan 01)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-15 | 2026-12-16 | 1 day | Delayed (1d) |

- **Category:** UI/UX
- **Depends on:** [TASK-087](#task-087)
- **Blocks:** [TASK-095](#task-095), [TASK-096](#task-096), [TASK-109](#task-109)
- **Commits:** `2b00432` (2026-12-16)
- **Files:** `plans/New_UI/01_AUDIT_AND_DESIGN_SYSTEM.md`

List UX problems in the MVP app and define tokens and components.

- [x] Issues numbered and linked to steps


#### TASK-095

**Screens and navigation plan with a screen mock-up (plan 02)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-15 | 2026-12-16 | 1 day | Delayed (1d) |

- **Category:** UI/UX
- **Depends on:** [TASK-094](#task-094)
- **Blocks:** [TASK-097](#task-097)
- **Commits:** `2b00432` (2026-12-16)
- **Files:** `plans/New_UI/02_SCREENS_AND_NAVIGATION.md, Mobile App Screens.html`

Tabs, Today, Exercises, Summary, Progress, Care team.

- [x] Each screen has acceptance boxes


#### TASK-096

**Live session and local data plans (plans 03 and 04)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-16 | 2026-12-16 | 1 day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-094](#task-094)
- **Blocks:** [TASK-097](#task-097)
- **Commits:** `2b00432` (2026-12-16)
- **Files:** `plans/New_UI/03_LIVE_SESSION.md, 04_LOCAL_DATA.md`

Session states and counting rules; Room tables and saving.

- [x] States and tables specified


#### TASK-097

**Execution, testing and commit plan with the first step files**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Documentation
- **Depends on:** [TASK-095](#task-095), [TASK-096](#task-096)
- **Blocks:** None
- **Commits:** `2b00432` (2026-12-16)
- **Files:** `plans/New_UI/05_EXECUTION_TESTING_COMMITS.md, steps/STEP_B, 01–03`

Step order, authors, checks, phone protocol and commit rules.

- [x] Steps B–12 have an owner


### EPIC-17

**Live session baseline (B2–B4)**. A guided live session engine and screen for all 16 exercises.  
Owner(s): Raza, Shahmeer · 11 tickets · 14 points · Status: Done · 2026-12-09 → 2026-12-16


#### TASK-098

**Live session engine: states, tracker, guide, smoothing, voice gate**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | Critical | Completed | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-15 | 2026-12-16 | 2 days | Delayed (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-085](#task-085), [TASK-082](#task-082)
- **Blocks:** [TASK-099](#task-099), [TASK-100](#task-100), [TASK-102](#task-102)
- **Commits:** `2da04e3` (2026-12-16)
- **Files:** `core/live/LiveSessionEngine.kt, ExerciseTracker.kt, Guide.kt, Smoothing.kt, VoiceGate.kt, Model.kt`

Session engine for all 16 exercises: phases, counting, targets, pause, loss of body.

- [x] Engine unit tests pass

> Rebuilt against the upgraded bundle (TASK-082).


#### TASK-099

**Frame mapping from upright image to view**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Feature Development
- **Depends on:** [TASK-098](#task-098)
- **Blocks:** None
- **Commits:** `2da04e3` (2026-12-16)
- **Files:** `core/live/FrameMapping.kt, FrameMappingTest.kt`

Map landmarks to screen coordinates, including the crop.

- [x] Mapping tests pass


#### TASK-100

**Synthetic replay clips for the 16 exercises and their generator**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-098](#task-098)
- **Blocks:** [TASK-101](#task-101), [TASK-104](#task-104)
- **Commits:** `2da04e3` (2026-12-16)
- **Files:** `mobile/android/replay/exercise-01…16.json, ml/scripts/make_live_session_replays.py`

Scripted-model clips to test logic only.

- [x] 16 clips generated reproducibly


#### TASK-101

**Engine tests over all 16 replay clips**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-100](#task-100)
- **Blocks:** [TASK-130](#task-130)
- **Commits:** `2da04e3` (2026-12-16)
- **Files:** `core/live/LiveSessionEngineTest.kt`

Phases, counting, pause and loss of body on every clip.

- [x] All clips counted correctly


#### TASK-102

**Guided live session screen, view model and overlay**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-09 | 2026-12-17 | 2026-12-16 | 1 day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-098](#task-098)
- **Blocks:** [TASK-103](#task-103), [TASK-106](#task-106), [TASK-107](#task-107)
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `app/live/LiveSessionScreen.kt, LiveSessionViewModel.kt, SessionOverlay.kt`

Screen driven by the engine state.

- [x] All states render


#### TASK-103

**Camera pose source and live session activity**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Frontend Development
- **Depends on:** [TASK-102](#task-102)
- **Blocks:** [TASK-104](#task-104), [TASK-108](#task-108)
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `app/live/CameraPoseSource.kt, LiveSessionActivity.kt, SessionStorage.kt`

Feed camera frames into the engine.

- [x] Session starts from the activity


#### TASK-104

**Debug replay launcher**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-100](#task-100), [TASK-103](#task-103)
- **Blocks:** None
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `app/src/debug/…/ReplayLauncherActivity.kt`

Play any replay clip through the real screen in debug builds.

- [x] Each clip launchable


#### TASK-105

**Bundle Inter fonts with their licence**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Low | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-15 | 2026-12-16 | ½ day | Delayed (1d) |

- **Category:** UI/UX
- **Depends on:** None
- **Blocks:** [TASK-110](#task-110)
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `res/font/inter_*.ttf, assets/licenses/Inter-OFL.txt`

Add the typeface and its OFL licence.

- [x] Licence shipped in assets


#### TASK-106

**Roborazzi snapshot tests for the live screen**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-102](#task-102)
- **Blocks:** None
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `app/src/test/…/LiveSessionScreenTest.kt, snapshots/`

Snapshot every live state at 390×844 and 360×640.

- [x] Snapshots recorded and reviewed


#### TASK-107

**On-device golden models instrumented test**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-102](#task-102)
- **Blocks:** None
- **Commits:** `4fcc0e1` (2026-12-16)
- **Files:** `app/src/androidTest/…/GoldenModelsTest.kt`

TFLite on the device equals the bundle's golden outputs.

- [x] Test passes on a device


#### TASK-108

**MediaPipe merges the INTERNET permission into the app**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Bug | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Bug Fixes
- **Depends on:** [TASK-103](#task-103)
- **Blocks:** [TASK-109](#task-109), [TASK-114](#task-114)
- **Commits:** `ba1f44f` (2026-12-16)
- **Files:** `app/src/main/AndroidManifest.xml, app/src/test/…/OfflineTest.kt`

Remove the merged permission; the app must work offline.

- [x] OfflineTest passes on the merged manifest


### EPIC-18

**Design system (Step 1)**. Shared theme, type and components.  
Owner(s): Raza · 5 tickets · 6 points · Status: Done · 2026-12-10 → 2026-12-16


#### TASK-109

**Theme tokens for light and live with RehabTheme**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** UI/UX
- **Depends on:** [TASK-094](#task-094), [TASK-108](#task-108)
- **Blocks:** [TASK-111](#task-111)
- **Commits:** `d59ebe6` (2026-12-16)
- **Files:** `app/design/Theme.kt, res/values/colors.xml`

Colour tokens and Material scheme for both themes.

- [x] Dialogs and switches follow the theme


#### TASK-110

**Typography with Inter and tabular figures**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** UI/UX
- **Depends on:** [TASK-105](#task-105)
- **Blocks:** [TASK-111](#task-111)
- **Commits:** `d59ebe6` (2026-12-16)
- **Files:** `app/design/Type.kt, inter_regular.ttf`

Type scale from plan 01 §5; move the `overCamera()` shadow helper here.

- [x] Numbers use tabular figures


#### TASK-111

**Shared components and tab icons**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-18 | 2026-12-16 | 1 day | Early (2d) |

- **Category:** UI/UX
- **Depends on:** [TASK-109](#task-109), [TASK-110](#task-110)
- **Blocks:** [TASK-112](#task-112), [TASK-113](#task-113), [TASK-122](#task-122)
- **Commits:** `d59ebe6` (2026-12-16)
- **Files:** `app/design/Components.kt, Icons.kt`

Buttons, ListRow, Segmented, BottomTabs, Stat, WeekDots, AppDialog, four tab icons.

- [x] Compared with the reference CSS


#### TASK-112

**Move the live screen to the design system and AppDialog**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Frontend Development
- **Depends on:** [TASK-111](#task-111)
- **Blocks:** None
- **Commits:** `d59ebe6` (2026-12-16)
- **Files:** `app/live/*, themes.xml, AndroidManifest.xml`

Delete SessionTheme; dark window for the live activity, light for the app.

- [x] SessionTheme.kt removed


#### TASK-113

**Design system snapshot tests**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-111](#task-111)
- **Blocks:** None
- **Commits:** `d59ebe6` (2026-12-16)
- **Files:** `app/src/test/…/DesignSystemTest.kt`

Snapshot each component.

- [x] Snapshots reviewed


### EPIC-19

**Local data (Step 2)**. Room database for plans, sessions and reps.  
Owner(s): Shahmeer · 5 tickets · 6 points · Status: Done · 2026-12-10 → 2026-12-16


#### TASK-114

**Room and KSP compatibility with Kotlin 2.0.21**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Spike | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-15 | 2026-12-16 | ½ day | Delayed (1d) |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-108](#task-108)
- **Blocks:** [TASK-115](#task-115)
- **Commits:** `955c2b2` (2026-12-16)
- **Files:** `build.gradle.kts, app/build.gradle.kts`

Build an empty database first; stop and re-plan if no versions match.

- [x] Empty database builds


#### TASK-115

**Room entities, DAOs and RehabDatabase v1 with schema export**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-10 | 2026-12-17 | 2026-12-16 | 1 day | Early (1d) |

- **Category:** Database
- **Depends on:** [TASK-114](#task-114)
- **Blocks:** [TASK-116](#task-116)
- **Commits:** `955c2b2` (2026-12-16)
- **Files:** `app/data/db/Entities.kt, Daos.kt, RehabDatabase.kt, schemas/…/1.json`

Seven tables; deleting a session removes its sets, reps and tips.

- [x] Schema exported and committed


#### TASK-116

**Repository interfaces in core and Room implementations**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Database
- **Depends on:** [TASK-115](#task-115)
- **Blocks:** [TASK-117](#task-117), [TASK-118](#task-118), [TASK-120](#task-120), [TASK-134](#task-134)
- **Commits:** `955c2b2` (2026-12-16)
- **Files:** `core/program/Repositories.kt, Records.kt, app/data/RoomRepositories.kt`

Plain Kotlin interfaces so a synced version can replace them later.

- [x] Screens depend only on interfaces


#### TASK-117

**AppContainer opens the database lazily off the main thread**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Backend Development
- **Depends on:** [TASK-116](#task-116)
- **Blocks:** [TASK-119](#task-119)
- **Commits:** `955c2b2` (2026-12-16)
- **Files:** `app/data/AppContainer.kt, RehabLensApp.kt`

Single container for app-wide dependencies.

- [x] No disk access on the main thread


#### TASK-118

**Old JSON session importer (not wired yet) and database tests**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Database
- **Depends on:** [TASK-116](#task-116)
- **Blocks:** [TASK-155](#task-155)
- **Commits:** `955c2b2` (2026-12-16)
- **Files:** `app/data/OldSessionImporter.kt, app/src/test/…/DatabaseTest.kt`

Importer ready for Step 8; tests for storage and rollback.

- [x] Import and rollback tested


### EPIC-20

**Navigation and Today (Step 3)**. App opens on Today and starts sessions directly.  
Owner(s): Raza · 7 tickets · 8 points · Status: Done · 2026-12-11 → 2026-12-16


#### TASK-119

**Refresh bundle copies when the app version or SHA256SUMS changes**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-117](#task-117)
- **Blocks:** None
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `app/bundle/AssetBundle.kt, BundleCopiesTest.kt`

Load the bundle once, off the main thread.

- [x] Stale copies replaced (test)


#### TASK-120

**Starter plan asset and loader checked against the catalogue**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-116](#task-116)
- **Blocks:** [TASK-121](#task-121)
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `assets/starter_plan.json, core/program/StarterPlan.kt`

Low-dose starter plan from the dataset protocol, copied into `plan_item`.

- [x] Unknown exercise IDs rejected


#### TASK-121

**Today rules in core: due today, next day, completion, week status**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Feature Development
- **Depends on:** [TASK-120](#task-120)
- **Blocks:** [TASK-123](#task-123), [TASK-126](#task-126), [TASK-134](#task-134)
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `core/program/Today.kt, TodayTest.kt`

Pure functions that take the date as input.

- [x] Week and date edge cases tested


#### TASK-122

**Four-tab navigation and a slimmer MainActivity**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Frontend Development
- **Depends on:** [TASK-111](#task-111)
- **Blocks:** [TASK-123](#task-123), [TASK-125](#task-125)
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `app/MainActivity.kt, NavigationTest.kt`

navigation-compose graph; remove camera code from MainActivity.

- [x] Navigation test passes


#### TASK-123

**Today screen and view model with five states**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | 2026-12-16 | 1 day | Early (2d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-121](#task-121), [TASK-122](#task-122)
- **Blocks:** [TASK-124](#task-124), [TASK-129](#task-129)
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `app/today/TodayScreen.kt, TodayViewModel.kt, tests`

Refreshes on resume and at midnight; shows the 'Starter plan' line.

- [x] Snapshots of all five states


#### TASK-124

**Start sessions directly and ask for the camera at once**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-123](#task-123)
- **Blocks:** [TASK-143](#task-143)
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `app/live/LiveSessionActivity.kt`

Remove SetupPane; on refusal show the existing explanation.

- [x] Session opens from Today in one tap


#### TASK-125

**Move the old camera screen into a debug-only activity**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Low | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Frontend Development
- **Depends on:** [TASK-122](#task-122)
- **Blocks:** None
- **Commits:** `14c81ec` (2026-12-16)
- **Files:** `app/src/debug/…/old/OldCameraActivity.kt, LiveScreen.kt, AnalysisPipeline.kt`

Keep the old screen reachable from the replay launcher.

- [x] Old screen works in debug builds


### EPIC-21

**Exercises (Step 4)**. Exercise list and detail screens.  
Owner(s): Shahmeer · 4 tickets · 4 points · Status: Done · 2026-12-11 → 2026-12-16


#### TASK-126

**ExerciseInfo: 8 exercises × sides with typical values**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** Feature Development
- **Depends on:** [TASK-121](#task-121)
- **Blocks:** [TASK-127](#task-127)
- **Commits:** `face982` (2026-12-16)
- **Files:** `core/program/ExerciseInfo.kt, ExerciseInfoTest.kt`

From the bundle: typical range (P10–P90) only where the angle is shown; median rep time.

- [x] No degrees for diagnostic-only IDs


#### TASK-127

**Exercise list grouped by posture**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-11 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-126](#task-126)
- **Blocks:** [TASK-128](#task-128)
- **Commits:** `face982` (2026-12-16)
- **Files:** `app/exercises/ExercisesScreen.kt, ExercisesViewModel.kt`

Plain rows in the model's order with what is measured.

- [x] Snapshots verified


#### TASK-128

**Exercise detail screen**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-127](#task-127)
- **Blocks:** [TASK-142](#task-142)
- **Commits:** `face982` (2026-12-16)
- **Files:** `ExercisesScreen.kt, ExerciseText.kt`

Posture, what is measured, phone placement, typical values, current dose, last result.

- [x] Opens from the list and from Today


#### TASK-129

**Move ScreenTitle, Section and the file-error message into design/**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | Low | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-16 | 2026-12-16 | ½ day | On Time |

- **Category:** UI/UX
- **Depends on:** [TASK-123](#task-123)
- **Blocks:** None
- **Commits:** `face982` (2026-12-16)
- **Files:** `app/design/Components.kt, Icons.kt, today/TodayScreen.kt`

Shared by Today and Exercises.

- [x] Existing snapshots unchanged


### EPIC-22

**Live sequence and targets (Step 5)**. Ready check, overlay after the first rep, plan targets.  
Owner(s): Raza · 7 tickets · 7 points · Status: Done · 2026-12-15 → 2026-12-16


#### TASK-130

**New live states GET_READY, DETECTING, COUNTING, GUIDED**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-101](#task-101)
- **Blocks:** [TASK-131](#task-131), [TASK-132](#task-132), [TASK-133](#task-133)
- **Commits:** `d620892` (2026-12-16)
- **Files:** `core/live/Model.kt`

Replace COUNTDOWN and TRACKING.

- [x] Engine tests updated


#### TASK-131

**Ready check: working limb visible and still (5°, 1 s)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-130](#task-130)
- **Blocks:** [TASK-135](#task-135), [TASK-136](#task-136), [TASK-141](#task-141)
- **Commits:** `d620892` (2026-12-16)
- **Files:** `core/live/ReadyCheck.kt`

Continue anyway after 10 s; never count samples from before.

- [x] Ready check tested on replay clips


#### TASK-132

**Overlay gate until the first complete rep**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-130](#task-130)
- **Blocks:** [TASK-135](#task-135)
- **Commits:** `d620892` (2026-12-16)
- **Files:** `core/live/LiveSessionEngine.kt`

No overlay or angle until an exercise has one complete rep; remembered per session.

- [x] Overlay never before the first rep (test)


#### TASK-133

**Incomplete reps and late start in ExerciseTracker**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-130](#task-130)
- **Blocks:** None
- **Commits:** `d620892` (2026-12-16)
- **Files:** `core/live/ExerciseTracker.kt`

Incomplete reps raise a tip but not the count; 3 s of stillness sets a late start.

- [x] incompleteReps stored


#### TASK-134

**Per-exercise targets from the saved plan**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-121](#task-121), [TASK-116](#task-116)
- **Blocks:** [TASK-135](#task-135)
- **Commits:** `d620892` (2026-12-16)
- **Files:** `core/program/Today.kt (sessionPlan), TodayTest.kt`

SessionPlan = today's planned exercises with sets already done.

- [x] Targets come from the database


#### TASK-135

**Live screen prompts, ready sound, rest and results**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (verified, commit author) | High | Completed | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-21 | 2026-12-16 | ½ day | Early (5d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-131](#task-131), [TASK-132](#task-132), [TASK-134](#task-134)
- **Blocks:** [TASK-137](#task-137), [TASK-144](#task-144)
- **Commits:** `d620892` (2026-12-16)
- **Files:** `app/live/LiveSessionScreen.kt, LiveSessionViewModel.kt, strings.xml`

Say what the session waits for; results show target, extra and incomplete reps.

- [x] Snapshots per state


#### TASK-136

**Synthetic walk-in-01 replay clip**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (verified, commit author) | Low | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-131](#task-131)
- **Blocks:** None
- **Commits:** `d620892` (2026-12-16)
- **Files:** `mobile/android/replay/walk-in-01.json, make_live_session_replays.py`

Walk in, sit, rest, four reps.

- [x] Counted as 4


### EPIC-23

**Selected-exercise counting (Step 6)**. Count only the exercise the patient selected.  
Owner(s): Shahmeer · 6 tickets · 6 points · Status: Done · 2026-12-14 → 2026-12-16


#### TASK-137

**One selected exercise per session; remove DETECTING and extras**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | Critical | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-135](#task-135)
- **Blocks:** [TASK-138](#task-138), [TASK-139](#task-139), [TASK-140](#task-140), [TASK-141](#task-141), [TASK-142](#task-142)
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `core/live/LiveSessionEngine.kt, Model.kt`

From the plan in order or picked by the patient; counting starts when ready.

- [x] All 16 clips counted when selected


#### TASK-138

**Follow both limbs when no side is selected**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | 2026-12-16 | ½ day | Early (2d) |

- **Category:** Feature Development
- **Depends on:** [TASK-137](#task-137)
- **Blocks:** None
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `core/live/ExerciseTracker.kt`

Show the limb that completes a rep; simultaneous limbs count once.

- [x] Side tests pass


#### TASK-139

**MovementCheck: hold counting on a clearly different movement**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-21 | 2026-12-16 | ½ day | Early (5d) |

- **Category:** Feature Development
- **Depends on:** [TASK-137](#task-137)
- **Blocks:** None
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `core/live/MovementCheck.kt`

Other exercise ≥ 0.8 and selected < 0.2 for 3 s; resume after 1 s or 'Count anyway'.

- [x] Held rep added or dropped correctly


#### TASK-140

**SelectedRepCounter for a known exercise**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-15 | 2026-12-21 | 2026-12-16 | ½ day | Early (5d) |

- **Category:** Feature Development
- **Depends on:** [TASK-137](#task-137)
- **Blocks:** None
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `core/live/SelectedRepCounter.kt`

A more tolerant counter when the exercise is known.

- [x] Engine tests pass


#### TASK-141

**Ready check: only trunk and selected limb must be still**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (verified, commit author) | Medium | Completed | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-17 | 2026-12-16 | ½ day | Early (1d) |

- **Category:** Feature Development
- **Depends on:** [TASK-131](#task-131), [TASK-137](#task-137)
- **Blocks:** None
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `core/live/ReadyCheck.kt`

The other limb may move.

- [x] Ready check tests updated


#### TASK-142

**Entry points: Start this exercise, Choose an exercise, Skip; debug numbers line**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (verified, commit author) | High | Completed | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-22 | 2026-12-16 | ½ day | Early (6d) |

- **Category:** Frontend Development
- **Depends on:** [TASK-137](#task-137), [TASK-128](#task-128)
- **Blocks:** [TASK-145](#task-145)
- **Commits:** `4f8042f` (2026-12-16)
- **Files:** `ExercisesScreen.kt, TodayScreen.kt, LiveSessionScreen.kt, MainActivity.kt`

Choose an exercise on rest days or without a plan; skip from the pause panel.

- [x] Navigation and snapshots updated


### EPIC-24

**Real-phone acceptance testing**. Measured results on the reference phone for Steps 3, 5 and 6.  
Owner(s): Ali · 5 tickets · 9 points · Status: In Progress · 2026-12-16 → 2026-12-23


#### TASK-143

**Phone check Step 3: camera permission flow and Today on the S23+**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (inferred from team track) | High | In Progress | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-18 | — | ½ day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-124](#task-124)
- **Blocks:** [TASK-148](#task-148)
- **Commits:** None yet

Allow, deny, deny twice, revoke in background; Today states on a real device.

- [ ] Results row added to 05 §4


#### TASK-144

**Phone check Step 5: ready check seated, lying and standing**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (inferred from team track) | High | Pending | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-18 | — | ½ day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-135](#task-135)
- **Blocks:** [TASK-148](#task-148)
- **Commits:** None yet

Check the 1 s / 5° ready check with a real person in each posture.

- [ ] Measured times recorded


#### TASK-145

**Phone check Step 6: 4 slow reps of each of the 8 exercises**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (inferred from team track) | High | Pending | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-18 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-142](#task-142)
- **Blocks:** [TASK-146](#task-146), [TASK-147](#task-147), [TASK-148](#task-148)
- **Commits:** None yet

Each should count as 4; a wrong exercise on purpose is not counted.

- [ ] Counts recorded, including failures


#### TASK-146

**Recognition and counting protocol (§4B) with two people**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (inferred from team track) | High | Pending | 3 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-17 | 2026-12-23 | — | 2 days | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-145](#task-145)
- **Blocks:** None
- **Commits:** None yet

All 16 IDs × 10 reps against a human count; rear camera and second angle for four exercises.

- [ ] Targets reported, not adjusted afterwards


#### TASK-147

**Unsupported movements protocol (§4C)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Ali (inferred from team track) | Medium | Pending | 2 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-17 | 2026-12-23 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-145](#task-145)
- **Blocks:** None
- **Commits:** None yet

8 movements, 30 s each, by 2 people; trials with any counted rep ≤ 1 of 16.

- [ ] Results recorded


### EPIC-25

**Live screen and camera area (Step 7)**. Final live layout, camera area and lag measurement.  
Owner(s): Raza · 7 tickets · 11 points · Status: To Do · 2026-12-16 → 2026-12-23


#### TASK-148

**Write and review the Step 7 file**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-18 | — | ½ day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-143](#task-143), [TASK-144](#task-144), [TASK-145](#task-145)
- **Blocks:** [TASK-149](#task-149)
- **Commits:** None yet

Exact files, tasks and tests for Step 7, written after the phone results.

- [ ] Reviewed by Shahmeer


#### TASK-149

**Camera preview above a fixed-height bottom panel**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 2 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-22 | — | 1 day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-148](#task-148)
- **Blocks:** [TASK-150](#task-150), [TASK-151](#task-151), [TASK-154](#task-154)
- **Commits:** None yet

Preview stops at the panel; overlay uses the same bounds; add a FrameMapping case for the new size.

- [ ] ~86% of camera width visible on the S23+


#### TASK-150

**'Move to the middle of the picture' hint**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (planned owner, 05_EXECUTION §1) | Medium | Pending | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-22 | — | ½ day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-149](#task-149)
- **Blocks:** None
- **Commits:** None yet

When the working limb is in the frame but outside the visible crop.

- [ ] Replay test triggers the hint


#### TASK-151

**Live layout from the reference**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-23 | — | 2 days | Open |

- **Category:** UI/UX
- **Depends on:** [TASK-149](#task-149)
- **Blocks:** [TASK-152](#task-152), [TASK-153](#task-153), [TASK-155](#task-155)
- **Commits:** None yet

Top bar, 80 sp rep count, legend in GUIDED, two panel lines, angle bar, End session.

- [ ] Snapshots at three sizes


#### TASK-152

**Pre-unlock status text; move the 'Experimental' label off the live screen**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (planned owner, 05_EXECUTION §1) | Medium | Pending | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-23 | — | ½ day | Open |

- **Category:** UI/UX
- **Depends on:** [TASK-151](#task-151)
- **Blocks:** None
- **Commits:** None yet

'We can see you' / 'Step into the picture' until the overlay unlocks.

- [ ] Label shown in Summary and About instead


#### TASK-153

**Debug readout toggle (fps, pose time, probability, q05–q95)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (planned owner, 05_EXECUTION §1) | Low | Pending | 1 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-23 | — | ½ day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-151](#task-151)
- **Blocks:** None
- **Commits:** None yet

Tap on the title in debug builds.

- [ ] Not present in release builds


#### TASK-154

**Measure camera-to-skeleton lag on the phone**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Spike | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 2 | Sprint 7 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-23 | — | 1 day | Open |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-149](#task-149)
- **Blocks:** None
- **Commits:** None yet

Log frame timestamp to draw time; if too slow, try smaller analysis size, fewer bitmap copies, then GPU.

- [ ] Median ≤ 100 ms, p95 ≤ 150 ms, or measured result reported


### EPIC-26

**Saved sessions and Summary (Step 8)**. Sessions saved in Room and a Summary screen.  
Owner(s): Shahmeer · 5 tickets · 11 points · Status: To Do · 2026-12-16 → 2026-12-31


#### TASK-155

**Save sessions to Room; close unfinished sessions; enable the JSON importer**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 8 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-29 | — | 2 days | Open |

- **Category:** Database
- **Depends on:** [TASK-151](#task-151), [TASK-118](#task-118)
- **Blocks:** [TASK-156](#task-156), [TASK-159](#task-159), [TASK-160](#task-160), [TASK-185](#task-185)
- **Commits:** None yet

Replace JSON storage; run the importer after the phone owner agrees.

- [ ] Kill mid-session keeps data


#### TASK-156

**Summary screen: stats, per-exercise table, 'What we noticed'**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 8 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-30 | — | 2 days | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-155](#task-155)
- **Blocks:** [TASK-157](#task-157), [TASK-158](#task-158), [TASK-162](#task-162)
- **Commits:** None yet

Built only from saved data; no diagnosis, no 'correct form'.

- [ ] Numbers equal the database


#### TASK-157

**'How do you feel now?' rating saved with the session**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 1 | Sprint 8 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-30 | — | ½ day | Open |

- **Category:** Feature Development
- **Depends on:** [TASK-156](#task-156)
- **Blocks:** None
- **Commits:** None yet

Optional: None, Mild, Moderate, Severe.

- [ ] Stored and shown in history


#### TASK-158

**Summary snapshots and database parity test**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 8 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-31 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-156](#task-156)
- **Blocks:** None
- **Commits:** None yet

Empty, ended early, one and five exercises.

- [ ] Snapshots reviewed


#### TASK-159

**Data durability tests on the phone (§4E)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (planned owner, 05_EXECUTION §1) | High | Pending | 2 | Sprint 8 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-31 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-155](#task-155)
- **Blocks:** None
- **Commits:** None yet

Kill mid-session, restart, update over install, change time zone.

- [ ] No data lost


### EPIC-27

**Progress and history (Step 9)**. Progress charts and session history.  
Owner(s): Raza · 3 tickets · 8 points · Status: To Do · 2026-12-16 → 2027-01-08


#### TASK-160

**Progress calculations in core**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 9 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-05 | — | 2 days | Open |

- **Category:** Feature Development
- **Depends on:** [TASK-155](#task-155)
- **Blocks:** [TASK-161](#task-161)
- **Commits:** None yet

Weekly median range; '+N° since week 1' only above 7°; reps and sessions over time.

- [ ] Week and year boundaries tested


#### TASK-161

**Progress screen with range chart and text description**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 9 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-07 | — | 2 days | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-160](#task-160)
- **Blocks:** None
- **Commits:** None yet

No degrees for the six diagnostic-only exercises.

- [ ] Chart has a text description


#### TASK-162

**Session history and read-only session detail with delete**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 9 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-08 | — | 1 day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-156](#task-156)
- **Blocks:** [TASK-163](#task-163), [TASK-164](#task-164)
- **Commits:** None yet

Same content as Summary, read-only.

- [ ] Delete removes sets, reps and tips


### EPIC-28

**Care team, settings and about (Step 10)**. Remaining screens; retire the old live screen.  
Owner(s): Shahmeer · 4 tickets · 7 points · Status: To Do · 2026-12-16 → 2027-01-14


#### TASK-163

**Care team screen (local, optional fields)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 10 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-12 | — | 1 day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-162](#task-162)
- **Blocks:** [TASK-165](#task-165)
- **Commits:** None yet

Physio name, phone (dialer), note, condition, programme dates. No messaging or sharing.

- [ ] All fields optional


#### TASK-164

**Settings: spoken cues, front camera, delete all my data**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (planned owner, 05_EXECUTION §1) | High | Pending | 2 | Sprint 10 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-12 | — | 1 day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-162](#task-162)
- **Blocks:** [TASK-166](#task-166)
- **Commits:** None yet

Delete returns the app to first-install state.

- [ ] Test checks tables are empty


#### TASK-165

**About screen with the InfoDialog text**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (planned owner, 05_EXECUTION §1) | Low | Pending | 1 | Sprint 10 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-13 | — | ½ day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-163](#task-163)
- **Blocks:** [TASK-166](#task-166)
- **Commits:** None yet

What is measured, what 'Experimental' means, 'Not a medical device'.

- [ ] InfoDialog removed


#### TASK-166

**Check old LiveScreen functions on the phone, then delete the old screen**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 10 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-14 | — | 1 day | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-164](#task-164), [TASK-165](#task-165)
- **Blocks:** [TASK-167](#task-167)
- **Commits:** None yet

Remove `src/debug/…/old/`, SessionLogic and unused types.

- [ ] Golden parity still passes; no unused code


### EPIC-29

**Device test and mobile documentation (Steps 11–12)**. Full device test, fixes and updated docs.  
Owner(s): Raza, Shahmeer · 4 tickets · 12 points · Status: To Do · 2026-12-16 → 2027-01-22


#### TASK-167

**Full device test, §4 A–F**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 5 | Sprint 11 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-18 | — | 3 days | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-166](#task-166)
- **Blocks:** [TASK-168](#task-168), [TASK-170](#task-170)
- **Commits:** None yet

Camera, recognition, unsupported movements, performance, data, accessibility.

- [ ] All §4 tables filled in


#### TASK-168

**Fix issues found in the full device test**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (planned owner, 05_EXECUTION §1) | High | Pending | 3 | Sprint 11 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-20 | — | 2 days | Open |

- **Category:** Bug Fixes
- **Depends on:** [TASK-167](#task-167)
- **Blocks:** [TASK-169](#task-169)
- **Commits:** None yet

Fixes go to the owner of the affected step.

- [ ] Regression list passes


#### TASK-169

**Update mobile PLAN, ARCHITECTURE, TESTING and READMEs**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 11 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-21 | — | 1 day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-168](#task-168)
- **Blocks:** None
- **Commits:** None yet

History is now in scope and the Summary is kept.

- [ ] Docs match the code


#### TASK-170

**Write mobile/DEVICE_REPORT.md**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (planned owner, 05_EXECUTION §1) | Medium | Pending | 2 | Sprint 11 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-22 | — | 1 day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-167](#task-167)
- **Blocks:** None
- **Commits:** None yet

Measured results, including failures.

- [ ] Report published


### EPIC-30

**Calibration and locked test (Stage 11, deferred)**. Device parity, calibration and the single locked test.  
Owner(s): Shahmeer · 4 tickets · 8 points · Status: To Do · 2026-12-07 → 2026-12-18


#### TASK-171

**Freeze configs/mvp_gates_v1.yaml before calibration data is read**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | Pending | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-18 | — | ½ day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-074](#task-074)
- **Blocks:** [TASK-173](#task-173)
- **Commits:** None yet

Preregister the gates per capability.

- [ ] Gates committed before any calibration read

> Deferred 2026-12-13.


#### TASK-172

**Device parity of the bundle on the reference phone**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (inferred from team track) | High | Pending | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-18 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-082](#task-082)
- **Blocks:** [TASK-174](#task-174)
- **Commits:** None yet

Phone outputs equal the Python reference on train-subject replays.

- [ ] Parity within tolerance

> Deferred 2026-12-13.


#### TASK-173

**Calibration fit: recognizer threshold and interval correction**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Shahmeer (inferred from team track) | High | Pending | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-18 | — | 2 days | Open |

- **Category:** Research & Technical Improvements
- **Depends on:** [TASK-171](#task-171)
- **Blocks:** [TASK-174](#task-174)
- **Commits:** None yet

Fit on the 4 calibration subjects only.

- [ ] Calibration values frozen

> Deferred 2026-12-13.


#### TASK-174

**Single locked test and capability registry**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Test | Shahmeer (inferred from team track) | Critical | Pending | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-07 | 2026-12-18 | — | 1 day | Open |

- **Category:** Testing & Quality Assurance
- **Depends on:** [TASK-172](#task-172), [TASK-173](#task-173)
- **Blocks:** None
- **Commits:** None yet

Run once on the 7 test subjects; write `capability_registry_mvp_v1.yaml` mechanically.

- [ ] Refuses to run twice

> Deferred 2026-12-13.


### EPIC-31

**Requirements, design and presentation documents**. SRS v1.0, SDS v1.0 and the FYDP presentation.  
Owner(s): Ali, Raza, Shahmeer · 8 tickets · 20 points · Status: In Progress · 2026-12-14 → 2027-01-08


#### TASK-175

**SRS: introduction, overall description and current state**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | In Progress | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-16 | — | 1 day | Open (overdue) |

- **Category:** Documentation
- **Depends on:** None
- **Blocks:** [TASK-176](#task-176), [TASK-178](#task-178)
- **Commits:** None yet

Purpose, sources, user classes, use cases, scope, current state at `4f8042f`.

- [x] Sections 1–3 drafted
- [ ] Reviewed


#### TASK-176

**SRS: functional requirements (PAT … API) and planned extensions**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | In Progress | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | — | 2 days | Open |

- **Category:** Documentation
- **Depends on:** [TASK-175](#task-175)
- **Blocks:** [TASK-177](#task-177)
- **Commits:** None yet

Each requirement with scope (FYDP/MVP) and status.

- [ ] Every requirement has scope and status


#### TASK-177

**SRS: non-functional requirements, verification, deviations, traceability**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Raza (inferred from team track) | High | In Progress | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | — | 1 day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-176](#task-176)
- **Blocks:** [TASK-181](#task-181)
- **Commits:** None yet

Sections 6–12.

- [ ] Deviations from the proposal listed


#### TASK-178

**SDS: architecture, mobile app, live pipeline and assessment engine**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | In Progress | 3 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-17 | — | 2 days | Open |

- **Category:** Documentation
- **Depends on:** [TASK-175](#task-175)
- **Blocks:** [TASK-179](#task-179)
- **Commits:** None yet

Sections 1–6, linked to the code.

- [ ] Links resolve to real files


#### TASK-179

**SDS: backend, data design, auth and dashboard**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | High | In Progress | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | — | 1 day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-178](#task-178)
- **Blocks:** [TASK-180](#task-180)
- **Commits:** None yet

Sections 7–13.

- [ ] Data design matches Room schema v1


#### TASK-180

**SDS: future architecture, design decisions and traceability**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Shahmeer (inferred from team track) | Medium | In Progress | 2 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-14 | 2026-12-18 | — | 1 day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-179](#task-179)
- **Blocks:** [TASK-181](#task-181)
- **Commits:** None yet

Sections 14–19.

- [ ] Known issues listed


#### TASK-181

**Review the SRS and SDS and commit v1.0 with .docx exports**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (inferred from team track) | High | Pending | 1 | Sprint 6 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2026-12-19 | — | ½ day | Open |

- **Category:** Documentation
- **Depends on:** [TASK-177](#task-177), [TASK-180](#task-180)
- **Blocks:** [TASK-182](#task-182), [TASK-183](#task-183)
- **Commits:** None yet

Cross-review, then commit `documentation/SRS/` and `documentation/SDS/`.

- [ ] Both documents committed


#### TASK-182

**Presentation outline and slides**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Task | Ali (inferred from team track) | Medium | Pending | 5 | Sprint 9 |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-01-08 | — | 3 days | Open |

- **Category:** Documentation
- **Depends on:** [TASK-181](#task-181)
- **Blocks:** None
- **Commits:** None yet

From the evaluation report, SRS and SDS; `documentation/Presentation/` is empty.

- [ ] Reviewed by all three members


### EPIC-32

**Backend and clinician dashboard (backlog)**. FastAPI + PostgreSQL backend and Next.js dashboard from the proposal.  
Owner(s): Raza · 4 tickets · 32 points · Status: To Do · 2026-12-16 → 2027-03-05


#### TASK-183

**Scaffold the FastAPI service and PostgreSQL schema**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | Medium | Pending | 8 | Backlog |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-02-12 | — | 5 days | Open |

- **Category:** Backend Development
- **Depends on:** [TASK-181](#task-181)
- **Blocks:** [TASK-184](#task-184)
- **Commits:** None yet

Service skeleton and schema from SDS §7–8. `backend/` is empty today.

- [ ] Schema matches the SDS

> Backlog; dates are planning estimates.


#### TASK-184

**Accounts, patient–clinician links and access control**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | Medium | Pending | 8 | Backlog |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-02-19 | — | 5 days | Open |

- **Category:** Backend Development
- **Depends on:** [TASK-183](#task-183)
- **Blocks:** [TASK-185](#task-185)
- **Commits:** None yet

SDS §10.

- [ ] Patients see only their own data

> Backlog.


#### TASK-185

**Session upload API from the app**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | Medium | Pending | 8 | Backlog |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-02-26 | — | 5 days | Open |

- **Category:** API & Integrations
- **Depends on:** [TASK-184](#task-184), [TASK-155](#task-155)
- **Blocks:** [TASK-186](#task-186)
- **Commits:** None yet

SDS §9; the app stays offline-first.

- [ ] Upload is opt-in

> Backlog.


#### TASK-186

**Clinician dashboard scaffold (Next.js)**

| Type | Assignee | Priority | Status | Points | Sprint |
|---|---|---|---|---:|---|
| Story | Raza (inferred from team track) | Medium | Pending | 8 | Backlog |

| Assigned *(est.)* | Due *(est.)* | Completed | Estimated duration | Delivery |
|---|---|---|---|---|
| 2026-12-16 | 2027-03-05 | — | 5 days | Open |

- **Category:** Frontend Development
- **Depends on:** [TASK-185](#task-185)
- **Blocks:** None
- **Commits:** None yet

Session history, measurements and confidence (SDS §12).

- [ ] Reads from the API only

> Backlog.


---

## F. Development timeline

### Epic Gantt

Bars run from an epic's first assignment to its last completion, or to its last due date for open work. `crit` = the epic has delayed tickets or overdue open tickets; `active` = in progress.

```mermaid
gantt
    title RehabLens epics
    dateFormat YYYY-MM-DD
    axisFormat %d %b

    section ML track
    01 Project planning and governanc :done, crit, epic01, 2026-11-09, 2026-12-12
    02 Environment and confidentialit :done, crit, epic02, 2026-11-16, 2026-12-12
    03 Dataset acquisition and audit :done, crit, epic03, 2026-11-23, 2026-12-14
    04 Data preprocessing :done, crit, epic04, 2026-11-25, 2026-12-14
    05 Baseline models :done, epic05, 2026-12-01, 2026-12-14
    06 Temporal model and uncertainty :done, crit, epic06, 2026-11-16, 2026-12-14
    07 Training pipeline :done, crit, epic07, 2026-11-16, 2026-12-14
    08 Model evaluation :done, crit, epic08, 2026-11-23, 2026-12-14
    09 Optimisation and experiments :done, crit, epic09, 2026-12-02, 2026-12-14
    10 Final validation and ML docume :done, epic10, 2026-12-07, 2026-12-14
    11 Legacy MediaPipe pass :done, crit, epic11, 2026-12-09, 2026-12-14
    12 MVP MediaPipe Tasks pipeline :done, crit, epic12, 2026-12-01, 2026-12-15
    13 MVP model bundle :done, epic13, 2026-12-12, 2026-12-15
    section Android app
    14 Native Android MVP app :done, crit, epic14, 2026-12-07, 2026-12-15
    15 Team workflow and contributor  :active, epic15, 2026-12-15, 2026-12-18
    16 UI redesign planning :done, crit, epic16, 2026-12-07, 2026-12-17
    17 Live session baseline :done, crit, epic17, 2026-12-09, 2026-12-17
    18 Design system :done, epic18, 2026-12-10, 2026-12-17
    19 Local data :done, crit, epic19, 2026-12-10, 2026-12-17
    20 Navigation and Today :done, epic20, 2026-12-11, 2026-12-17
    21 Exercises :done, epic21, 2026-12-11, 2026-12-17
    22 Live sequence and targets :done, epic22, 2026-12-15, 2026-12-17
    23 Selected-exercise counting :done, epic23, 2026-12-14, 2026-12-17
    24 Real-phone acceptance testing :active, epic24, 2026-12-16, 2026-12-24
    25 Live screen and camera area :epic25, 2026-12-16, 2026-12-24
    26 Saved sessions and Summary :epic26, 2026-12-16, 2027-01-01
    27 Progress and history :epic27, 2026-12-16, 2027-01-09
    28 Care team settings and about :epic28, 2026-12-16, 2027-01-15
    29 Device test and mobile documen :epic29, 2026-12-16, 2027-01-23
    section Evaluation, docs, backlog
    30 Calibration and locked test :epic30, 2026-12-07, 2026-12-19
    31 Requirements design and presen :active, crit, epic31, 2026-12-14, 2027-01-09
    32 Backend and clinician dashboar :epic32, 2026-12-16, 2027-03-06
```

### Sprint by sprint


#### Sprint 1 (2026-11-09 – 2026-11-15)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 2 | 8 |
| Due (sprint commitment) | 0 | 0 |
| Completed | 0 | 0 |

- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 0 / 0

#### Sprint 2 (2026-11-16 – 2026-11-22)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 8 | 14 |
| Due (sprint commitment) | 0 | 0 |
| Completed | 0 | 0 |

- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 0 / 0

#### Sprint 3 (2026-11-23 – 2026-11-29)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 9 | 16 |
| Due (sprint commitment) | 0 | 0 |
| Completed | 0 | 0 |

- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 0 / 0

#### Sprint 4 (2026-11-30 – 2026-12-06)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 15 | 22 |
| Due (sprint commitment) | 0 | 0 |
| Completed | 0 | 0 |

- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 0 / 0

#### Sprint 5 (2026-12-07 – 2026-12-13)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 85 | 105 |
| Due (sprint commitment) | 52 | 74 |
| Completed | 78 | 109 |

- **Commitment met:** 29 of 52 tickets due this sprint.
- **Missed and finished later:** [TASK-002](#task-002) (+2d), [TASK-004](#task-004) (+2d), [TASK-006](#task-006) (+1d), [TASK-009](#task-009) (+1d), [TASK-011](#task-011) (+1d), [TASK-022](#task-022) (+1d), [TASK-023](#task-023) (+2d), [TASK-025](#task-025) (+1d), [TASK-037](#task-037) (+1d), [TASK-039](#task-039) (+2d), [TASK-040](#task-040) (+2d), [TASK-041](#task-041) (+4d), [TASK-043](#task-043) (+5d), [TASK-044](#task-044) (+4d), [TASK-045](#task-045) (+3d), [TASK-046](#task-046) (+2d), [TASK-050](#task-050) (+2d), [TASK-054](#task-054) (+1d), [TASK-064](#task-064) (+2d), [TASK-065](#task-065) (+1d), [TASK-066](#task-066) (+1d), [TASK-076](#task-076) (+1d), [TASK-084](#task-084) (+1d)
- **Pulled in from later sprints:** 27 tickets finished here ahead of their due sprint.
- **Committed per person (tickets / points):** Ali 32 / 45, Raza 8 / 12, Shahmeer 12 / 17

#### Sprint 6 (2026-12-14 – 2026-12-20)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 67 | 138 |
| Due (sprint commitment) | 101 | 135 |
| Completed | 63 | 75 |

- **Commitment met:** 80 of 101 tickets due this sprint.
- **Missed and finished later:** [TASK-094](#task-094) (+1d), [TASK-095](#task-095) (+1d), [TASK-098](#task-098) (+1d), [TASK-105](#task-105) (+1d), [TASK-114](#task-114) (+1d)
- **Open:** [TASK-092](#task-092), [TASK-143](#task-143), [TASK-144](#task-144), [TASK-145](#task-145), [TASK-148](#task-148), [TASK-171](#task-171), [TASK-172](#task-172), [TASK-173](#task-173), [TASK-174](#task-174), [TASK-175](#task-175), [TASK-176](#task-176), [TASK-177](#task-177), [TASK-178](#task-178), [TASK-179](#task-179), [TASK-180](#task-180), [TASK-181](#task-181)
- **Pulled in from later sprints:** 5 tickets finished here ahead of their due sprint.
- **Committed per person (tickets / points):** Ali 24 / 34, Raza 43 / 54, Shahmeer 34 / 47

#### Sprint 7 (2026-12-21 – 2026-12-27)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 12 | 19 |
| Completed | 0 | 0 |

- **Commitment met:** 4 of 12 tickets due this sprint.
- **Open:** [TASK-146](#task-146), [TASK-147](#task-147), [TASK-149](#task-149), [TASK-150](#task-150), [TASK-151](#task-151), [TASK-152](#task-152), [TASK-153](#task-153), [TASK-154](#task-154)
- **Committed per person (tickets / points):** Ali 2 / 5, Raza 7 / 11, Shahmeer 3 / 3

#### Sprint 8 (2026-12-28 – 2027-01-03)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 5 | 11 |
| Completed | 0 | 0 |

- **Commitment met:** 0 of 5 tickets due this sprint.
- **Open:** [TASK-155](#task-155), [TASK-156](#task-156), [TASK-157](#task-157), [TASK-158](#task-158), [TASK-159](#task-159)
- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 5 / 11

#### Sprint 9 (2027-01-04 – 2027-01-10)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 4 | 13 |
| Completed | 0 | 0 |

- **Commitment met:** 0 of 4 tickets due this sprint.
- **Open:** [TASK-160](#task-160), [TASK-161](#task-161), [TASK-162](#task-162), [TASK-182](#task-182)
- **Committed per person (tickets / points):** Ali 1 / 5, Raza 3 / 8, Shahmeer 0 / 0

#### Sprint 10 (2027-01-11 – 2027-01-17)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 4 | 7 |
| Completed | 0 | 0 |

- **Commitment met:** 0 of 4 tickets due this sprint.
- **Open:** [TASK-163](#task-163), [TASK-164](#task-164), [TASK-165](#task-165), [TASK-166](#task-166)
- **Committed per person (tickets / points):** Ali 0 / 0, Raza 0 / 0, Shahmeer 4 / 7

#### Sprint 11 (2027-01-18 – 2027-01-24)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 4 | 12 |
| Completed | 0 | 0 |

- **Commitment met:** 0 of 4 tickets due this sprint.
- **Open:** [TASK-167](#task-167), [TASK-168](#task-168), [TASK-169](#task-169), [TASK-170](#task-170)
- **Committed per person (tickets / points):** Ali 0 / 0, Raza 2 / 8, Shahmeer 2 / 4

#### Backlog (after 2027-01-24)

| | Tickets | Points |
|---|---:|---:|
| Assigned | 0 | 0 |
| Due (sprint commitment) | 4 | 32 |
| Completed | 0 | 0 |

- **Commitment met:** 0 of 4 tickets due this sprint.
- **Open:** [TASK-183](#task-183), [TASK-184](#task-184), [TASK-185](#task-185), [TASK-186](#task-186)
- **Committed per person (tickets / points):** Ali 0 / 0, Raza 4 / 32, Shahmeer 0 / 0

### Delays and their effect downstream

| Where | Delayed tickets | Cause | Effect |
|---|---|---|---|
| Stage plans (EPIC-01) | [TASK-002](#task-002) | Nine stage plans took longer to write than estimated | Plans were committed with the repository on 2026-12-11; no code ticket waited on them |
| Stage 01 set-up (EPIC-02) | [TASK-004](#task-004), [TASK-006](#task-006), [TASK-009](#task-009) | Repository created only on 2026-12-08; Modal secret set-up took longer | Dataset tickets ([TASK-011](#task-011)) started late |
| Dataset download (EPIC-03) | [TASK-011](#task-011), [TASK-022](#task-022) | Drive quota block and large-file confirm form (spike [TASK-018](#task-018), bugs [TASK-017](#task-017), [TASK-019](#task-019)) | Full-data extraction ([TASK-065](#task-065)) slipped a day; preprocessing used the fixture meanwhile |
| Preprocessing (EPIC-04) | [TASK-023](#task-023), [TASK-025](#task-025) | Real annotation files arrived late; corrupt trailing rows ([TASK-027](#task-027)) | Builder CLI ([TASK-026](#task-026)) still met its date |
| Temporal model (EPIC-06) | [TASK-037](#task-037), [TASK-039](#task-039), [TASK-040](#task-040), [TASK-041](#task-041) | Uncertainty head, abstention and trainer all waited for the regressor ([TASK-038](#task-038)) | Risk–coverage evaluation ([TASK-050](#task-050)) slipped 2 days |
| Training pipeline (EPIC-07) | [TASK-043](#task-043) – [TASK-046](#task-046) | Largest slip on the board: config, checkpointing and trainer were planned before the models existed | Experiment grid ([TASK-054](#task-054)) slipped a day; launcher ([TASK-055](#task-055)) met its date with no slack |
| Legacy MediaPipe (EPIC-11) | [TASK-064](#task-064) – [TASK-066](#task-066) | Waited for the full download | The MVP pipeline (EPIC-12) absorbed it and finished early |
| MVP pipeline (EPIC-12) | [TASK-076](#task-076) | Cue policy waited for the counter design | Bundle freeze ([TASK-081](#task-081)) still on time |
| Android app (EPIC-14) | [TASK-084](#task-084) | Project set-up waited for the bundle layout | Port and parity test still met 2026-12-14 |
| Redesign start (EPIC-16, 17, 19) | [TASK-094](#task-094), [TASK-095](#task-095), [TASK-098](#task-098), [TASK-105](#task-105), [TASK-114](#task-114) | Audit and engine needed the Android app and the upgraded bundle (2026-12-14) | All later redesign tickets were still completed on 2026-12-16 |
| Open, overdue | [TASK-175](#task-175) | SRS sections 1–3 drafted on 2026-12-16 but not yet reviewed | The other SRS sections ([TASK-176](#task-176), [TASK-177](#task-177)) and the review ([TASK-181](#task-181)) wait on it |
| Open | [TASK-092](#task-092) | Raza's token gets 403 | Shahmeer pushes Raza's commits; authorship unaffected |
| Open | [TASK-143](#task-143) – [TASK-145](#task-145) | Phone tests not yet run | Step 7 (EPIC-25) cannot start: one step at a time |
| Deferred | EPIC-30 | Priority change 2026-12-13 | Capability labels stay provisional; SRS and SDS say so |


---

## G. Team workload distribution

### Overview

| Member | Tickets | Points | Critical | High | Completed | In Progress | Pending | Epics involved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ali | 59 | 89 | 6 | 35 | 52 | 1 | 6 | 13 |
| Raza | 67 | 125 | 2 | 43 | 47 | 4 | 16 | 17 |
| Shahmeer | 60 | 89 | 6 | 31 | 42 | 3 | 15 | 17 |

### Estimated effort against available time (completed tickets)

Effort is the sum of the completed tickets' estimated durations. Available time counts working days from the member's first assignment to their last completion. A ratio above 1 means weekend work or a sprint that was over-committed.

| Member | Completed tickets | Estimated effort (days) | Active window | Working days | Ratio |
|---|---:|---:|---|---:|---:|
| Ali | 52 | 39 | 2026-11-09 → 2026-12-14 | 26 | 1.50 |
| Raza | 47 | 29 | 2026-11-16 → 2026-12-16 | 23 | 1.26 |
| Shahmeer | 42 | 27 | 2026-11-16 → 2026-12-16 | 23 | 1.17 |

### Points committed per sprint (by due date)

| Member | Sprint 1 | Sprint 2 | Sprint 3 | Sprint 4 | Sprint 5 | Sprint 6 | Sprint 7 | Sprint 8 | Sprint 9 | Sprint 10 | Sprint 11 | Backlog |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ali | – | – | – | – | 45 | 34 | 5 | – | 5 | – | – | – |
| Raza | – | – | – | – | 12 | 54 | 11 | – | 8 | – | 8 | 32 |
| Shahmeer | – | – | – | – | 17 | 47 | 3 | 11 | – | 7 | 4 | – |

Nothing was due before Sprint 5. Sprints 1–4 (November) were for planning and local development against the stage plans, and the first deliverables were scheduled for the week the repository was created (2026-12-08). This is a reconstructed assumption: no November records exist.


### Work in progress on the status date

- **Ali:** in progress: [TASK-143](#task-143) Phone check Step 3: camera permission flow and Today on the S23+. Next up: [TASK-144](#task-144), [TASK-145](#task-145), [TASK-181](#task-181).
- **Raza:** in progress: [TASK-092](#task-092) Raza's token gets 403 (no write access) on push, [TASK-175](#task-175) SRS: introduction, overall description and current state, [TASK-176](#task-176) SRS: functional requirements (PAT … API) and planned extensions, [TASK-177](#task-177) SRS: non-functional requirements, verification, deviations, traceability. Next up: [TASK-148](#task-148), [TASK-149](#task-149), [TASK-150](#task-150).
- **Shahmeer:** in progress: [TASK-178](#task-178) SDS: architecture, mobile app, live pipeline and assessment engine, [TASK-179](#task-179) SDS: backend, data design, auth and dashboard, [TASK-180](#task-180) SDS: future architecture, design decisions and traceability. Next up: [TASK-171](#task-171), [TASK-172](#task-172), [TASK-173](#task-173).

### Tickets per member by epic

| Epic | Ali | Raza | Shahmeer |
|---|---:|---:|---:|
| [EPIC-01](#epic-01) Project planning and governance | 3 | – | – |
| [EPIC-02](#epic-02) Environment and confidentiality (Stage 01) | 7 | – | – |
| [EPIC-03](#epic-03) Dataset acquisition and audit (Stage 02) | 12 | – | – |
| [EPIC-04](#epic-04) Data preprocessing (Stage 03) | 6 | – | – |
| [EPIC-05](#epic-05) Baseline models (Stage 04) | 5 | 2 | 1 |
| [EPIC-06](#epic-06) Temporal model and uncertainty (Stage 05) | 3 | 1 | 2 |
| [EPIC-07](#epic-07) Training pipeline (Stage 06) | – | 6 | – |
| [EPIC-08](#epic-08) Model evaluation (Stage 07) | – | – | 5 |
| [EPIC-09](#epic-09) Optimisation and experiments (Stage 08) | – | – | 4 |
| [EPIC-10](#epic-10) Final validation and ML documentation (Stage 09) | 1 | 2 | 3 |
| [EPIC-11](#epic-11) Legacy MediaPipe pass (Stage 10, legacy) | 4 | 1 | 1 |
| [EPIC-12](#epic-12) MVP MediaPipe Tasks pipeline (Stages 10 and 12) | 6 | – | 5 |
| [EPIC-13](#epic-13) MVP model bundle | 3 | – | – |
| [EPIC-14](#epic-14) Native Android MVP app | 2 | 4 | – |
| [EPIC-15](#epic-15) Team workflow and contributor access | – | 3 | 1 |
| [EPIC-16](#epic-16) UI redesign planning | – | 4 | – |
| [EPIC-17](#epic-17) Live session baseline (B2–B4) | – | 6 | 5 |
| [EPIC-18](#epic-18) Design system (Step 1) | – | 5 | – |
| [EPIC-19](#epic-19) Local data (Step 2) | – | – | 5 |
| [EPIC-20](#epic-20) Navigation and Today (Step 3) | – | 7 | – |
| [EPIC-21](#epic-21) Exercises (Step 4) | – | – | 4 |
| [EPIC-22](#epic-22) Live sequence and targets (Step 5) | – | 7 | – |
| [EPIC-23](#epic-23) Selected-exercise counting (Step 6) | – | – | 6 |
| [EPIC-24](#epic-24) Real-phone acceptance testing | 5 | – | – |
| [EPIC-25](#epic-25) Live screen and camera area (Step 7) | – | 7 | – |
| [EPIC-26](#epic-26) Saved sessions and Summary (Step 8) | – | – | 5 |
| [EPIC-27](#epic-27) Progress and history (Step 9) | – | 3 | – |
| [EPIC-28](#epic-28) Care team, settings and about (Step 10) | – | – | 4 |
| [EPIC-29](#epic-29) Device test and mobile documentation (Steps 11–12) | – | 2 | 2 |
| [EPIC-30](#epic-30) Calibration and locked test (Stage 11, deferred) | – | – | 4 |
| [EPIC-31](#epic-31) Requirements, design and presentation documents | 2 | 3 | 3 |
| [EPIC-32](#epic-32) Backend and clinician dashboard (backlog) | – | 4 | – |

### Observations

- **Ali** carried the ML track from Sprint 1 to Sprint 6: the data path, the models, the MVP extraction and recognizer, the bundle and the Kotlin port. The tickets are small and were worked in sequence through November, but Sprint 5 was over-committed. Download bugs, preprocessing and model tickets all came due in the same week, and most of the early-December slips come from that. With the ML track closed, Ali's work is now phone testing, the SRS/SDS review and the presentation.
- **Raza**'s ML-track and first-app tickets (training pipeline, Modal image bugs, Stage 09 release, Android shell and camera pipeline) are inferred from the platform track. Raza's verified work starts with the redesign. Raza now has the most open points: the SRS, push access, Step 7, Step 9, the full device test and the backend backlog.
- **Shahmeer**'s ML-track tickets (uncertainty, abstention, evaluation, experiments, counter and cue policy) are inferred from the assessment track. The Android tickets are verified. The pending queue (Steps 8, 10, 12) follows Raza's steps one by one, so a slip in Raza's Step 7 moves Shahmeer's dates too.
- Sprint 6 shows the largest pull-in: tickets planned for Sprints 6–7 were all committed on 2026-12-16. Their phone checks (EPIC-24) are still open, so the board marks them code-complete, not device-verified.


---

## H. Delivery performance

> All figures compare **verified completion dates** with **estimated due dates**. No original ticket records exist, so read them as indicative, not as a measured on-time rate.

### Headline

| Measure | Value |
|---|---|
| Completed tickets | 141 of 186 (184 of 303 points) |
| Completed before deadline (Early) | 68 (48%), on average 1.8 days early |
| Completed on deadline (On Time) | 45 (32%) |
| Completed after deadline (Delayed) | 28 (20%), on average 1.7 days late |
| On or before deadline | 113 (80%) |
| Open tickets past due date | 1 |
| Average estimated effort per ticket | 0.9 working days (all tickets) |
| Average lead time, assigned → completed | 6.6 calendar days |
| Average planned lead time, assigned → due | 7.1 calendar days (completed tickets) |

### By assignee (completed tickets)

| Member | Early | On Time | Delayed | On or before deadline |
|---|---:|---:|---:|---:|
| Ali | 22 | 18 | 12 | 77% |
| Raza | 25 | 13 | 9 | 81% |
| Shahmeer | 21 | 14 | 7 | 83% |

### By type (completed tickets)

| Type | Early | On Time | Delayed |
|---|---:|---:|---:|
| Story | 30 | 7 | 12 |
| Task | 26 | 27 | 15 |
| Bug | 8 | 4 | 0 |
| Spike | 1 | 1 | 1 |
| Test | 3 | 6 | 0 |

### Significant delays (3 days or more)

| Ticket | Assignee | Due | Completed | Slip |
|---|---|---|---|---:|
| [TASK-043](#task-043) Reproducible training configuration schema | Raza | 2026-12-08 | 2026-12-13 | +5 days |
| [TASK-041](#task-041) Temporal model config and Modal trainer | Raza | 2026-12-09 | 2026-12-13 | +4 days |
| [TASK-044](#task-044) Checkpoint save and resume | Raza | 2026-12-09 | 2026-12-13 | +4 days |
| [TASK-045](#task-045) Unified trainer interface | Raza | 2026-12-10 | 2026-12-13 | +3 days |

### Reading the numbers

- Delays cluster at **the start of each chain**: repository set-up, data access, the training pipeline and the first redesign tickets. Each waited on an input that arrived late. Tickets further down the chain had more slack and often came in early.
- Bugs and spikes were mostly raised and fixed within a day, as expected for issues found during the work.
- The early rate is inflated by 2026-12-16, when all of Steps 1–6 were committed. Those tickets are code-complete with automated checks; their phone acceptance is tracked separately in EPIC-24.
- EPIC-30 (Stage 11) was **deferred by decision**, not delayed. Its original due dates stay on record and will be re-baselined when the work resumes.

---

*Kept up to date from 2026-12-17: give every new ticket the next free ID and an epic, move status as work progresses, and never overwrite an original due date. Record a changed deadline in the ticket's notes.*
