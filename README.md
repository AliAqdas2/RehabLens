# RehabLens

**An Uncertainty-Aware Vision System for Physiotherapy Exercise Assessment**

Final Year Design Project · Bachelor of Software Engineering · SEECS, NUST · Session 2026–2027

RehabLens is a patient mobile application that uses a single RGB smartphone camera to assess clinician-assigned rehabilitation exercises. It estimates body pose, segments repetitions and movement phases, derives joint angles / range of motion / symmetry / timing, and localizes performance errors — but only reports findings when the view and joint visibility support them. Otherwise it withholds the judgement and, where possible, asks the user to reposition the phone.

> RehabLens is a monitoring and assessment aid. It does **not** diagnose injury, prescribe treatment, or replace a physiotherapist.

## Motivation

Home exercise programmes are central to musculoskeletal rehab, but a clinician cannot watch every repetition. Phone-camera coaching already exists; the open problem is **trust**. Monocular pose is sensitive to depth ambiguity, occlusion, lighting, and viewing angle. Feedback issued regardless of observation quality can be overconfident.

RehabLens’s contribution is an explicit **reliability decision** on live cues and stored assessments: report only what the view supports.

## System overview

| Component | Role |
|---|---|
| Patient app (React Native) | Assigned-exercise selection, live framing, gated cues, per-repetition summary |
| Assessment engine | Pose → kinematics → phase/rep segmentation → error localization |
| Uncertainty module | Calibration, selective abstention, camera-position guidance |
| Clinician dashboard (Next.js) | Session history, measurements, confidence, progress |
| Backend (FastAPI + PostgreSQL) | Auth, prescriptions, session records, structured results |

Pose estimation for interactive cues is intended to run on-device (MediaPipe / BlazePose) where practical; heavier assessment may run via the API.

## Repository layout

```
RehabLens/
├── plans/             # Incremental ML stage plans (MASTER_PLAN + STAGE_01–09)
├── configs/           # Splits + frozen final_v1 / experiment YAMLs
├── documentation/     # Security, reproduction, evaluation, limitations
├── datasets/          # Local data (gitignored) — confidential package stays out of git
├── ml/                # Training, evaluation, selective assessment (Modal + library)
├── backend/           # FastAPI service (planned)
├── mobile/            # React Native patient app (planned)
└── web/               # Clinician dashboard (planned)
```

Large datasets and experiment weights are excluded via `.gitignore`. The frozen MVP model bundle `artifacts/final_mp_v1/` is the one tracked exception; see [`mobile/README.md`](mobile/README.md).  
ML track docs: [`documentation/REPRODUCTION.md`](documentation/REPRODUCTION.md), [`documentation/LIMITATIONS.md`](documentation/LIMITATIONS.md), [`documentation/evaluation_report_final.md`](documentation/evaluation_report_final.md), [`plans/MASTER_PLAN.md`](plans/MASTER_PLAN.md).

## Tech stack

- **Mobile:** React Native (New Architecture), TypeScript, React Navigation
- **Vision / ML:** MediaPipe Pose, PyTorch / scikit-learn, calibration & selective prediction
- **API:** FastAPI, PostgreSQL
- **Web:** Next.js clinician dashboard

## Team

| Name | CMS | Track |
|---|---|---|
| Ali Aqdas | 453852 | Vision and biomechanical analysis |
| Ahmad Shahmeer | 475027 | Assessment, uncertainty, and evaluation |
| Muhammad Raza Khan | 456326 | Product platform and interfaces |

**Supervisor:** Dr Bilal Ali

## Status

Proposal defended October 2026. The **ML training track** on the confidential UCO PhysRehab package is complete through Stage 09 (`configs/final_v1.yaml` frozen; see `documentation/evaluation_report_final.md`). Product clients (mobile / backend / clinician web) remain separate workstreams.

## Disclaimer

This software is for research and educational use. Clinical decisions must remain with qualified physiotherapists. Do not distribute third-party rehabilitation datasets beyond their license terms; cite the original papers when publishing results.
