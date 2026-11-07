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

## Initial exercise subset (Stage 03)

See `documentation/preprocessing.md` for usability and angle spot-checks.

## Subject-aware split reminder

Preserve subject identities for train/calibration/test. Frozen lists: `configs/splits/subjects_v1.json`. Do not randomly split frames across subjects.
