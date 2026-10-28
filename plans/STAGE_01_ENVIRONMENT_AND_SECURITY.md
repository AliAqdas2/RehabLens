# Stage 01 — Environment and Security

**Status:** Completed  
**Authorization:** Executed 2026-12-11

---

## 1. Objective

Establish a secure, reproducible development baseline: dependency layout, Modal project scaffolding without embedded secrets, env-var conventions, logging redaction rules, and verification that confidential paths cannot enter git.

## 2. Scope

**In scope**

- Python package / `requirements` layout for the ML track.
- `.env.example` with **keys only** (no values).
- Modal app stub that reads secrets from Modal Secret / env.
- Documented secret handling and pre-commit checklist.
- Confirm strengthened `.gitignore` behavior with dry-run checks.
- Optional: lightweight `scripts/check_no_secrets.py` for CI-local use.

**Out of scope**

- Downloading the dataset.
- Training or MediaPipe runs.
- Committing any content from `dl/` media trees.
- Changing git author config.

## 3. Technical approach

1. Treat secrets as env-only: e.g. `UCO_PHYREHAB_GDRIVE_URL`, optional `MODAL_TOKEN` already via CLI.
2. Create `ml/` skeleton with `pyproject.toml` / `requirements.txt`.
3. Add Modal module that **names** a Secret (`uco-phyrehab`) but does not embed URL values.
4. Add redacting logger helper: never print query strings containing `id=`, `confirm=`, `token`, full URL paths.
5. Verify `git check-ignore` for `.env`, archives, `uco_phyrehab*`, mp4, zips, checkpoints.
6. Legacy `dl/pipeline/*.py` left untracked (contains hardcoded Dropbox hosts).

## 4. Tasks

1. Confirm `.gitignore` ignores secrets, media, archives, Modal caches, editor dirs. — **Completed**
2. Add `.env.example` documenting required keys (empty values). — **Completed**
3. Create ML project skeleton and dependency pins. — **Completed**
4. Create Modal stub app + volume naming constants (no download yet). — **Completed**
5. Add secret-safe config loader (`os.environ` only). — **Completed**
6. Add unit tests that config raises if required env missing (without needing real URL). — **Completed**
7. Document pre-commit verification steps in `documentation/SECURITY.md`. — **Completed**
8. Run ignore / status verification; commit; push if remote exists. — **Completed** (push blocked: no remote)

## 5. Files involved

| Path | Action |
| --- | --- |
| `.gitignore` | Verified (already strengthened) |
| `.env.example` | Created |
| `ml/README.md` | Created |
| `ml/requirements.txt` | Created |
| `ml/pyproject.toml` | Created |
| `ml/rehablens_ml/__init__.py` | Created |
| `ml/rehablens_ml/config.py` | Created |
| `ml/rehablens_ml/logging_utils.py` | Created |
| `ml/modal/__init__.py` | Created |
| `ml/modal/app_stub.py` | Created |
| `ml/scripts/check_no_secrets.py` | Created |
| `documentation/SECURITY.md` | Created |
| `tests/test_config.py` | Created |
| `tests/test_logging_utils.py` | Created |
| This stage doc | Updated |

## 6. Dependencies

- None (first executable stage).

## 7. Validation

- `git check-ignore -v .env` succeeds.
- Media/archives/checkpoints/`.cursor/` ignored; plans and `.env.example` trackable.
- Config fails closed without `UCO_PHYREHAB_GDRIVE_URL`.
- Staged/tree secret scan: OK (35 files).
- Modal stub AST parse + `modal` import OK (remote `healthcheck` not deployed in this stage).

## 8. Expected deliverables

- Tracked skeleton for ML + Modal without secrets. — **Done**
- Security documentation. — **Done**
- Passing config tests. — **Done**

## 9. Git commits (expected)

**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.

Actual commits (this stage):

```text
8093bc2 chore(security): add env example with keys only
7b889d9 docs(security): document pre-commit confidentiality checks
5fe312a chore(deps): scaffold ml training dependencies
51cb8e0 feat(config): add environment-based ml configuration loader
8b251a6 feat(modal): add secret-aware modal app stub
787be21 test(config): verify missing secret fails closed
```

## 10. Acceptance criteria

- [x] No secrets in tracked files.
- [x] `.env.example` has keys only.
- [x] Modal stub has zero hardcoded dataset URLs.
- [x] Ignore rules verified for datasets, zips, mp4, checkpoints, `.cursor`.
- [x] Stage doc updated with results after execution.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Accidental copy of URL into `.env.example` | Reviewed; keys only |
| Tracking legacy `dl/pipeline` with Dropbox URL | Left untracked |
| No GitHub remote | Commits local only; push blocked |

## 12. Execution log

- **Completed tasks:** All Stage 01 tasks 1–8.
- **Implementation notes:**
  - Modal app/volume naming: `rehablens-uco`; secret name default `uco-phyrehab`.
  - Local dataset root default: `datasets/uco_phyrehab_modal` (gitignored).
  - Tests run via `ml/.venv` + `PYTHONPATH=ml` (venv gitignored).
  - Full `pip install -e .` with torch/mediapipe not required for Stage 01 unit tests.
- **Tests / results:**
  - `PYTHONPATH=ml ml/.venv/bin/python -m pytest tests/ -v` → **8 passed**.
  - `python ml/scripts/check_no_secrets.py` → **OK: scanned 35 file(s); no matches.**
  - Ignore smoke checks for `.env`, zips, mp4, `uco_phyrehab*`, `.cursor/` → ignored as expected.
- **Commits:** listed in section 9.
- **Deviations:**
  - Combined secret-scan script into the test commit rather than a separate chore commit.
  - Did not run `modal run` remote healthcheck (would require Modal Secret with real URL; deferred to Stage 02).
- **Remaining issues:**
  - `.env` still empty → Stage 02 download blocked until user sets `UCO_PHYREHAB_GDRIVE_URL`.
  - No `git remote` → cannot push to GitHub yet.
