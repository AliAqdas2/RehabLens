# Stage 02 — Dataset Acquisition and Audit

**Status:** PARTIALLY COMPLETED · **BLOCKED on Google Drive quota** (`.env` populated)  
**Authorization:** Executed 2026-12-11 · follow-up download attempted same day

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

Implemented as planned: env-sourced download with confirm-token flow, zip extract + layout validation, manifest/completeness/exercise_targets parsers, filesystem inventory, Modal Volume job, fixture tests. Live download not executed because `.env` remains empty.

## 4. Tasks

1. Confirm `.env` populated — **Completed** (`UCO_PHYREHAB_GDRIVE_URL` present; value not logged)
2. Implement secure Drive download utility — **Completed**
3. Implement extract + path validation — **Completed**
4. Implement manifest / completeness parsers — **Completed**
5. Implement filesystem inventory reconciler — **Completed**
6. Write redacted inventory report — **Completed** (status stub; real counts pending download)
7. Modal download function using Secret — **Completed** (not remotely executed)
8. Tests with fake HTML confirm pages / fake trees — **Completed**
9. Commit utilities + docs; push if remote available — **Completed** (push blocked: no remote)

## 5. Files involved

| Path | Action |
| --- | --- |
| `.gitignore` | Fixed: allow `ml/rehablens_ml/dataset/` |
| `ml/rehablens_ml/envfile.py` | Created |
| `ml/rehablens_ml/dataset/*.py` | Created |
| `ml/scripts/download_uco_dataset.py` | Created |
| `ml/scripts/audit_dataset.py` | Created |
| `ml/modal/download_dataset.py` | Created |
| `tests/test_gdrive_url_parse.py` | Created |
| `tests/test_inventory.py` | Created |
| `tests/test_envfile.py` | Created |
| `documentation/dataset_inventory.md` | Created (blocked status) |

## 6. Dependencies

- Stage 01 complete — satisfied.
- Non-empty `.env` — **not satisfied**.

## 7. Validation

- Download CLI fails closed without URL; **0 URL leaks** in output.
- Unit tests cover parse/confirm/extract/inventory.
- Real extract/inventory against confidential package — **not run** (blocked).

## 8. Expected deliverables

- Secure download/extract tooling — **Done**
- Dataset present privately on disk and/or Modal Volume — **Blocked**
- Audited inventory documentation (redacted) — **Stub only** until download succeeds

## 9. Git commits

**Authorship (mandatory):** sole-authored; no coding-agent `Co-authored-by` trailers.

```text
b741772 feat(dataset): implement secure google drive download utility
3771947 feat(dataset): implement subject session inventory
8aa7942 feat(modal): add volume-backed dataset download job
2d88f56 test(dataset): cover drive confirm flow with fixtures
0b09f10 fix(gitignore): allow ml dataset package path
```

(Plus docs commit for this stage log.)

## 10. Acceptance criteria

- [x] URL never committed or logged.
- [ ] Dataset extracted under ignored path. **Blocked**
- [ ] Metadata files read and summarized (real package). **Blocked**
- [x] Inventory tooling is subject-aware and notes incompleteness (verified via fixtures).
- [x] Tests pass without real credentials.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Empty `.env` | Stage marked partial/blocked; user must populate |
| `dataset/` gitignore hid Python package | Fixed with anchored rules + un-ignore |
| Drive access denied / quota | Ready to surface as `GDriveDownloadError` once URL set |

## 12. Execution log

- **Completed tasks:** 2–9 (tooling/tests/docs); task 1 and live acquisition blocked.
- **Implementation notes:**
  - API endpoint `https://drive.google.com/uc` used for downloads (not a share URL).
  - Logs report byte counts and basenames only.
  - Full inventory JSON defaults to gitignored `datasets/inventory_full.json`.
- **Tests / results:**
  - `PYTHONPATH=ml ml/.venv/bin/python -m pytest tests/ -v` → **19 passed**
  - `python ml/scripts/check_no_secrets.py` → **OK**
  - `python ml/scripts/download_uco_dataset.py` → exit `2`, no URL leaks
- **Commits:** see section 9.
- **Deviations:**
  - Live dataset acquisition not completed.
  - Inventory markdown is a blocked-status stub rather than real counts.
  - Mid-stage discovery: `dataset/` ignore rule required a gitignore fix commit.
- **Remaining issues:**
  - Google Drive **Quota exceeded** for this share (local + Modal). Wait/retry, manual browser download into `datasets/uco_phyrehab_modal.zip` + `--skip-download`, or Volume upload.
  - Re-run inventory after extract succeeds.
  - Configure git remote for push.
  - Modal Secret `uco-phyrehab` already created.
