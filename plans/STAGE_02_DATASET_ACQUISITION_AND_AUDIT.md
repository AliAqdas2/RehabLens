# Stage 02 — Dataset Acquisition and Audit

**Status:** Planned · **blocked until `.env` contains the Drive share URL**  
**Authorization required:** Yes

---

## 1. Objective

Securely obtain the confidential `uco_phyrehab_modal` package, extract it to a private location, and produce a complete subject-aware inventory from `MANIFEST.json`, `completeness.csv`, and on-disk inspection — without exposing the share URL.

## 2. Scope

**In scope**

- Read Drive share URL from `.env` only.
- Convert share URL → downloadable form programmatically.
- Handle Google Drive virus-scan / confirm pages for large files.
- Local and/or Modal Volume download + extract with caching.
- Parse metadata files; build inventory tables (redacted summaries may be committed).
- Document missing cams/annotations without discarding blindly.

**Out of scope**

- Feature extraction / MediaPipe.
- Model training.
- Publishing raw completeness dumps that include sensitive paths with tokens.

## 3. Technical approach

### Download

1. Load `UCO_PHYREHAB_GDRIVE_URL` from environment (fail if missing).
2. Parse file ID from share URL formats (`/file/d/<id>/`, `open?id=`, etc.).
3. Use Drive UC download endpoint with session + `confirm` token flow for large files.
4. Stream to a gitignored path (e.g. `datasets/uco_phyrehab_modal.zip`).
5. Verify size / optional checksum if provided in `MANIFEST.json`.
6. Extract to `datasets/uco_phyrehab_modal/` (gitignored).
7. For Modal: create Secret from env locally (`modal secret create`) without printing value; remote download writes to Volume once; subsequent runs detect existing extract.

### Audit

1. Read `README.txt`, `PROJECT_CONTEXT.md`, `exercise_targets.json`, `MANIFEST.json`, `completeness.csv`.
2. Walk `clips/subject*/**` and reconcile with completeness.
3. Emit inventory JSON/Markdown under `documentation/dataset_inventory.md` with **counts only** (no URL, no personal secrets).
4. Flag sessions missing video, `p2d`, or `p3d`.

### Logging

- Log “download started/finished”, byte counts, extract path basename.
- Never log full URL, file id alone is still sensitive — prefer “credential source=env” only.

## 4. Tasks

1. Confirm `.env` populated (manual user step); do not print value.
2. Implement `gdrive_download.py` (env-sourced, confirm-token aware).
3. Implement extract + path validation for expected top-level files.
4. Implement manifest / completeness parsers.
5. Implement filesystem inventory reconciler.
6. Write redacted inventory report.
7. Optional: Modal download function using Secret.
8. Tests with fake HTML confirm pages / fake trees (no real URL in tests).
9. Commit utilities + docs; push if remote available.

## 5. Files involved

| Path | Action |
| --- | --- |
| `ml/rehablens_ml/dataset/gdrive.py` | Create |
| `ml/rehablens_ml/dataset/extract.py` | Create |
| `ml/rehablens_ml/dataset/manifest.py` | Create |
| `ml/rehablens_ml/dataset/inventory.py` | Create |
| `ml/scripts/download_uco_dataset.py` | Create |
| `ml/modal/download_dataset.py` | Create |
| `tests/test_gdrive_url_parse.py` | Create (synthetic URLs only) |
| `tests/test_inventory.py` | Create (fixture tree) |
| `documentation/dataset_inventory.md` | Create (counts) |
| `datasets/` | Local only (ignored) |

## 6. Dependencies

- Stage 01 complete.
- Non-empty local `.env` with Drive share URL.
- Network access; Modal CLI if remote path used.

## 7. Validation

- Download succeeds without URL appearing in terminal transcripts reviewed for secrets.
- Extracted tree contains expected metadata files.
- Inventory subject count matches expected 27 (or documents deviation).
- Completeness reconciliation report generated.
- `git status` clean of archives/media.

## 8. Expected deliverables

- Secure download/extract tooling.
- Dataset present privately on disk and/or Modal Volume.
- Audited inventory documentation (redacted).

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(dataset): implement secure google drive download utility
feat(dataset): add archive extraction helpers
feat(dataset): add manifest and completeness parsers
feat(dataset): implement subject session inventory
feat(modal): add volume-backed dataset download job
test(dataset): cover drive confirm flow with fixtures
docs(dataset): add redacted inventory summary
```

## 10. Acceptance criteria

- [ ] URL never committed or logged.
- [ ] Dataset extracted under ignored path.
- [ ] Metadata files read and summarized.
- [ ] Inventory is subject-aware and notes incompleteness.
- [ ] Tests pass without real credentials.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Empty `.env` (current state) | Stop; ask user to populate |
| Drive access denied / quota | Report; fallback to manual Volume put of local zip |
| Partial extract | Detect; resume or clean re-extract |
| Confirm page HTML changes | Update parser; keep tests |

## 12. Execution log

_Filled after authorization._

- Completed tasks:
- Implementation notes:
- Tests / results:
- Commits:
- Deviations:
- Remaining issues:
