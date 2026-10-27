# Stage 01 — Environment and Security

**Status:** Planned · not started  
**Authorization required:** Yes (do not execute until instructed)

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
2. Create `ml/` (or `src/ml/`) skeleton with `pyproject.toml` / `requirements.txt` mirroring known needs (`modal`, `requests`, `numpy`, `pandas`, `torch`, `scikit-learn`, `opencv-python-headless`, `mediapipe` as needed later).
3. Add Modal module that **names** a Secret (e.g. `uco-phyrehab`) but does not embed URL values.
4. Add redacting logger helper: never print query strings containing `id=`, `confirm=`, `token`, full URLs.
5. Verify `git check-ignore` for `.env`, archives, `uco_phyrehab*`, mp4, zips, checkpoints.
6. Note: legacy `dl/pipeline/*.py` contains hardcoded Dropbox hosts — leave untracked; when porting, strip URLs first.

## 4. Tasks

1. Confirm `.gitignore` ignores secrets, media, archives, Modal caches, editor dirs.
2. Add `.env.example` documenting required keys (empty values).
3. Create ML project skeleton and dependency pins.
4. Create Modal stub app + volume naming constants (no download yet).
5. Add secret-safe config loader (`os.environ` only).
6. Add a small unit test that config raises if required env missing (without needing real URL).
7. Document pre-commit verification steps in `documentation/SECURITY.md`.
8. Run ignore / status verification; commit; push if remote exists.

## 5. Files involved

| Path | Action |
| --- | --- |
| `.gitignore` | Already strengthened in planning; verify only |
| `.env.example` | Create |
| `ml/README.md` | Create |
| `ml/requirements.txt` or `pyproject.toml` | Create |
| `ml/rehablens_ml/config.py` | Create |
| `ml/rehablens_ml/logging_utils.py` | Create |
| `ml/modal/app_stub.py` | Create |
| `documentation/SECURITY.md` | Create |
| `tests/test_config.py` | Create |
| This stage doc | Update after execution |

## 6. Dependencies

- None (first executable stage).
- User should leave `.env` untracked (already ignored).

## 7. Validation

- `git check-ignore -v .env` succeeds.
- `git status` does not list dataset media when present.
- Config test fails closed without env var.
- Grep of staged files finds no `drive.google.com` / `dropbox` share URLs.
- `modal` import / stub dry syntax check (no remote job required).

## 8. Expected deliverables

- Tracked skeleton for ML + Modal without secrets.
- Security documentation.
- Passing config tests.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
chore(security): add env example and secret handling docs
chore(deps): scaffold ml training dependencies
feat(config): add environment-based ml configuration loader
feat(modal): add secret-aware modal app stub
test(config): verify missing secret fails closed
docs(security): document pre-commit confidentiality checks
```

(Combine only if a single logical change; prefer small commits.)

## 10. Acceptance criteria

- [ ] No secrets in tracked files.
- [ ] `.env.example` has keys only.
- [ ] Modal stub has zero hardcoded dataset URLs.
- [ ] Ignore rules verified for datasets, zips, mp4, checkpoints, `.cursor`.
- [ ] Stage doc updated with results after execution.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Accidental copy of URL into `.env.example` | Review diff; never paste values |
| Tracking legacy `dl/pipeline` with Dropbox URL | Keep out of git until sanitized |
| No GitHub remote | Commit locally; report push blocked |

## 12. Execution log

_Filled after authorization._

- Completed tasks:
- Implementation notes:
- Tests / results:
- Commits:
- Deviations:
- Remaining issues:
