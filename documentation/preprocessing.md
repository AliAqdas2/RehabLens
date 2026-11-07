# Preprocessing decisions (Stage 03)

Redacted notes for the confidential UCO PhysRehab package. No share URLs or credentials.

## Goals

Produce subject-aware training artifacts: OptiTrack-derived angle targets, multi-camera frame tables, frozen train/calibration/test subject lists, and explicit exclusion codes for incomplete sessions.

## Package facts used

- Layout: `clips/subjectXX/EE/{cam*.mp4,cam*_p2d.txt,p3d.txt}`
- `p2d`: 6 floats/frame (3 joints × xy)
- `p3d`: 9 floats/frame (3 joints × xyz), shared across cameras
- Vertical: OptiTrack **Y** is gravity; world up = `(0, -1, 0)` (from package `exercise_targets.json` / VERTICAL_AXIS validation)

## Initial exercise subset

| ID | Target | Chain / side / posture |
| --- | --- | --- |
| `01` | `knee_angle` | lower / left / seated |
| `04` | `knee_angle` | lower / left / supine |
| `05` | `knee_angle` | lower / right / seated |
| `09` | `upper_arm_elevation_vs_vertical` | upper / left / seated |
| `13` | `upper_arm_elevation_vs_vertical` | upper / right / seated |

Elevation uses **proximal → middle** segment vs vertical up (not the elbow/knee interior angle).

## Exclusion codes

| Code | Meaning |
| --- | --- |
| `ok` | Usable for requested modalities |
| `unsupported_exercise` | Outside configured subset / missing target spec |
| `no_p3d` | Missing `p3d.txt` |
| `p3d_unusable` | Present but empty/fully malformed |
| `no_p2d` | No usable `cam*_p2d.txt` when required |
| `frame_mismatch` | Lengths differed; truncated to min (logged on rows) |
| `non_finite_targets` | Derived angles all non-finite |
| `no_aligned_frames` | Alignment yielded zero frames |

Incomplete sessions remain in usability tables; they are not silently dropped.

## Frame alignment

1. Load `p3d` (required for targets).
2. Per camera, load `p2d` when present.
3. Optionally probe video frame counts (`--probe-video`).
4. Truncate to the minimum positive length among present modalities; set `truncated=true` on emitted rows.

Trailing corrupt annotation lines (bad width) are skipped; valid preceding/subsequent full-width rows are kept and counted in the loader message (`skipped_bad_lines=…`).

## Subject splits (`configs/splits/subjects_v1.json`)

- Seed: `42`
- Ratios: train 0.60 / calibration 0.15 / test 0.25
- Counts on 27 subjects: **16 / 4 / 7**
- IDs only (no paths, no URLs)
- Disjointness enforced in code and tests

## Completeness vs usability (initial subset)

Source: package `completeness.csv` on Modal Volume `rehablens-uco` (extracted Stage 02 archive).

| Exercise | Sessions | fully_labeled | trainable | has_p3d |
| --- | ---: | ---: | ---: | ---: |
| 01 | 27 | 27 | 27 | 27 |
| 04 | 27 | 27 | 27 | 27 |
| 05 | 27 | 24 | 25 | 25 |
| 09 | 27 | 24 | 26 | 26 |
| 13 | 27 | 27 | 27 | 27 |

Partial / incomplete initial-exercise sessions (6):

- `subject00/05`, `subject00/09`, `subject02/09`, `subject06/09`, `subject12/05`, `subject15/05`

These remain listed for inventory; inclusion in processed tables requires a loadable `p3d` (and at least one `p2d` when `require_p2d=True`).

## Angle spot-checks (`subject00`, real `p3d`)

| Exercise | Kind | Frames used | min° | max° | mean° |
| --- | --- | ---: | ---: | ---: | ---: |
| 01 | knee | 625 | 104.5 | 174.5 | 149.7 |
| 04 | knee | 1141 | 85.6 | 170.0 | 120.2 |
| 05 | knee | 227 (after skipping corrupt rows) | 110.5 | 173.4 | 155.7 |
| 09 | elevation | 527 (after skipping corrupt rows) | 27.8 | 174.2 | 104.3 |
| 13 | elevation | 498 | 23.1 | 167.4 | 87.3 |

Values are plausible degree ranges for seated/supine ROM and arm elevation vs vertical.

## Processed outputs

CLI: `ml/scripts/build_processed_dataset.py`

Default output (gitignored under `/data/`):

- `frames_targets.csv` — per-frame targets + flattened p3d/(optional) p2d joints
- `sessions_usability.csv` — per-session exclusion codes
- `preprocessing_summary.md` — counts and angle ranges
- `usability.json` — machine-readable usability dump

MediaPipe landmark feature extraction is **deferred** to Stage 04+; the schema is reserved in the summary markdown.

## Local vs Modal

Authoritative extract lives on Modal Volume `rehablens-uco` at `uco_phyrehab_modal/`. Run the CLI against a local extract (`UCO_PHYREHAB_LOCAL_ROOT` / `--root`) or copy needed trees from the Volume. Full remote processed-table materialization can reuse the same library on Modal in later stages without changing schemas.
