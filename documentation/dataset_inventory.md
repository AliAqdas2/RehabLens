# UCO PhysRehab dataset inventory

Redacted summary for the confidential package. No share URLs or credentials.

## Acquisition status

**Available on Modal Volume `rehablens-uco`:** extracted tree `uco_phyrehab_modal/` plus `uco_phyrehab_modal.zip` (~12 GB archive). Stage 02 download/extract completed on detached Modal workers.

Local laptop copy is optional; tooling reads `UCO_PHYREHAB_LOCAL_ROOT` or `--root`.

## Package metadata (from Volume)

| Field | Value |
| --- | --- |
| Package name | `uco_phyrehab_modal` |
| Subjects | **27** (`subject00`–`subject26`) |
| Sequences (manifest) | **432** |
| Fully labeled (manifest) | **391** |
| Trainable partial OK (manifest) | **395** |
| Cameras | cam0–cam4 |
| Vertical up | `(0, -1, 0)` (OptiTrack Y gravity) |

`completeness.csv` rows: **432** with fields including subject, exercise, fully_labeled, trainable, n_videos, n_p2d, has_p3d, chain, side, posture, target.

## Stage 10 label audit — 2026-12-13

Read-only check of the private package root, manifest, README, project context, catalog, inventory and recursive clip file listing. No video decoding, pose inference, annotation-content inspection, model fitting or scoring. These are **metadata counts**, not verified performances or usable frame counts.

- **Recognition:** expanded each inventory row's camera list and joined by exercise ID to `exercise_targets.json`. Checked side, posture, chain and target against the catalog and matched the expected `(subject, exercise, camera)` keys to nonempty MP4s. **2,160/2,160** matches, zero missing, extra or duplicate keys. Each of 16 classes has 27 sessions × 5 views = 135 clips. Five views of one performance are not five independent performances. The label describes the recorded task, not necessarily every frame or what was prescribed.
- **Angles:** all 16 catalog IDs have one target each, matching [Stage 10 §3](../plans/STAGE_10_MEDIAPIPE_TRAINING.md). Nonempty `p3d.txt` exists for 395 sessions, shared across 1,975 views. The other 37 sessions (185 views) remain recognition candidates. Counts below 27: `05` and `06` each 25; `09` 26; `10` 16; `11` 22; `14` 15; `15` 23. Validate synchronization and finite labels separately.
- **Form:** no correct/incorrect ratings, fault tags, individualized ROM prescriptions, or prescribed-versus-performed pairs found. `fully_labeled` describes files, not good form. Project context describes rule-based feedback, not ground truth.
- **Reps:** no verified counts, phase timestamps, start/end events, partial-rep or interruption labels found. The documented four-repetition protocol is not a per-clip count. No explicit rest/other class was found.

All 4,523 files under `clips/` were accounted for: 2,160 MP4s, 1,968 projected `p2d` files and 395 `p3d` files. No additional annotation files appeared in this package. This does not rule out a separate annotation source. Recheck after any package change. The MVP uses only the labels above ([Stage 10 §3.1](../plans/STAGE_10_MEDIAPIPE_TRAINING.md)); independent annotations are future work ([master plan Appendix A](../plans/MASTER_PLAN.md#appendix-a--future-work-out-of-mvp-scope)).

## Initial exercise subset (Stage 03)

See `documentation/preprocessing.md` for usability and angle spot-checks.

## Subject-aware split reminder

Preserve subject identities for train/calibration/test. Frozen lists: `configs/splits/subjects_v1.json`. Do not randomly split frames across subjects.
