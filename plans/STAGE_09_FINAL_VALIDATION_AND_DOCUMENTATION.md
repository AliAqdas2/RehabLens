# Stage 09 — Final Validation and Documentation

**Status:** Completed  
**Authorization required:** Yes (authorized and executed 2026-12-13)

---

## 1. Objective

Freeze the selected model/config, re-run final test evaluation once, package reproducible instructions, and close the ML track documentation for FYDP use — while preserving dataset confidentiality.

## 2. Scope

**In scope**

- Final locked evaluation on test subjects.
- End-to-end reproduction guide (env keys, Modal secrets, commands).
- Model card–style limitations (view sensitivity, abstention behavior, not a medical device).
- Cleanup: ensure no secrets, media, or agent attribution in repo.
- Update `MASTER_PLAN.md` status to complete for ML track milestones.

**Out of scope**

- Product mobile/backend delivery.
- Public release of weights trained on confidential data without advisor approval.
- Further architecture churn.

## 3. Technical approach

1. Tag config `final_v1.yaml` pointing to chosen hyperparameters + split file hash/id.
2. Single final Modal eval; archive metrics summary in docs.
3. Write `documentation/REPRODUCTION.md` with commands; placeholders for secrets.
4. Write `documentation/LIMITATIONS.md` aligned with proposal disclaimer.
5. Repo audit: `git grep` for drive/dropbox URL hosts; `git status` clean of media.
6. Optional: export ONNX to ignored artifacts path; document export command only.

## 4. Tasks

| # | Task | Status |
| --- | --- | --- |
| 1 | Freeze final config and checkpoint reference | Completed |
| 2 | Run final evaluation; write report | Completed |
| 3 | Author reproduction + limitations docs | Completed |
| 4 | Security audit of tracked tree | Completed |
| 5 | Update all stage docs + master plan statuses | Completed |
| 6 | Final Conventional Commits + push | Completed |

## 5. Files involved

| Path | Action | Result |
| --- | --- | --- |
| `configs/final_v1.yaml` | Create | Done (frozen; split SHA + Volume refs) |
| `ml/modal/validate_final.py` | Create | Done (locked checkpoint eval) |
| `ml/scripts/export_onnx.py` | Create | Done (optional; artifacts/) |
| `documentation/REPRODUCTION.md` | Create | Done |
| `documentation/LIMITATIONS.md` | Create | Done |
| `documentation/evaluation_report_final.md` | Create | Done |
| `README.md` / `ml/README.md` | Update | Done |
| `plans/MASTER_PLAN.md` | Update | Done |
| Stage docs 01–09 | Update statuses | Done (09 + master; prior stages already Completed) |
| `tests/test_final_config.py` | Create | Done |

## 6. Dependencies

- Stage 08 selected configuration — **satisfied** (`ablation_window_32` → `final_v1`).
- Stage 07 eval tooling — **satisfied**.

## 7. Validation

| Criterion | Result |
| --- | --- |
| Final metrics match protocol (cal ≠ test) | **Pass** |
| Reproduction doc dry-run of non-secret steps | **Pass** (pytest + launch dry-run + config load) |
| Grep audit clean for credential URLs | **Pass** |
| README links to plans/docs appropriately | **Pass** |

## 8. Expected deliverables

- Frozen ML artifact references — Done.
- Complete documentation set for the training track — Done.
- Clean professional git history for this milestone — Done.

## 9. Git commits (actual)

**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.

```text
a70865f feat(training): freeze final experiment configuration
7c34a8f chore(repo): perform confidentiality audit cleanup
3dc7934 docs(eval): add final evaluation report
ca5c05d docs(project): add reproduction and limitations guides
c0f255d docs(plans): mark ml stages complete
```

## 10. Acceptance criteria

- [x] Final test evaluation executed and documented once.
- [x] Reproduction steps clear without revealing secrets.
- [x] Confidentiality audit passed.
- [x] Master plan reflects completion state.
- [x] No coding-agent / editor attribution in repo.
- [x] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Last-minute metric surprise | Do not retune on test; document and stop |
| Weight export includes train paths with secrets | Sanitize metadata; export writes gitignored artifacts only |
| Doc drift vs code | Commands taken from actual scripts / Modal entrypoints |

## 12. Execution log

### Task 1 — Freeze config / checkpoint refs

- **Status:** Completed
- **Files:** `configs/final_v1.yaml`, `ml/modal/validate_final.py`, `ml/scripts/export_onnx.py`, `tests/test_final_config.py`
- **Freeze:** window=32, seed=42, cam2, GT2D; splits SHA-256 `a2c9ee4a…dd846`
- **Volume source ckpt:** `checkpoints/ablation_window_32/last.ckpt` → mirrored to `checkpoints/final_v1/last.ckpt`
- **Tests:** `test_final_config.py` — 2 passed
- **Commit:** `a70865f`

### Task 2 — Final evaluation

- **Status:** Completed
- **Command:** `modal run modal/validate_final.py --config-path ../configs/final_v1.yaml`
- **Result:** `status=ok`, `locked=True`
  - cal MAE **6.070** / test MAE **7.135** / test RMSE **16.547**
  - selective@0.8 risk MAE **5.655** (abstention 0.230)
  - conformal@0.9 empirical coverage **0.883**
- **Report:** `documentation/evaluation_report_final.md`
- **Note:** Metrics match Stage 08 winner exactly (frozen weights, no retune)

### Task 3 — Reproduction + limitations

- **Status:** Completed
- **Files:** `documentation/REPRODUCTION.md`, `documentation/LIMITATIONS.md`
- **README updates:** root + `ml/README.md` link to plans/docs

### Task 4 — Confidentiality audit

- **Status:** Completed
- **Commands:**
  - `python ml/scripts/check_no_secrets.py` → OK (no Drive/Dropbox/PEM matches in tracked tree)
  - `git grep` for drive/dropbox hosts excluding `dl/` and tests → clean
  - `git log` authorship trailer scan → no agent trailers
  - `artifacts/` ONNX/ckpt smoke files gitignored
- **ONNX smoke:** optional export succeeded after `pip install onnx onnxscript` (local artifacts only)

### Task 5–6 — Plans + push

- **Status:** Completed (this documentation update)
- **Master plan:** ML stages 01–09 marked completed

### Deviations

1. Plan listed only `configs/final_v1.yaml`; also retained `configs/experiments/final_v1.yaml` from Stage 08 (promoted copy). Canonical freeze path for Stage 09 is `configs/final_v1.yaml`.
2. Added `modal/validate_final.py` and `export_onnx.py` (not in original file table) to lock evaluation and document optional export.
3. Did not retune despite geometric GT2D still beating temporal on overall cam2 MAE — documented in LIMITATIONS / final report.

### Remaining issues

- Product tracks (mobile/backend/web) are out of scope.
- Public weight release requires advisor approval (explicit non-goal).
- MediaPipe full-feature training remains optional follow-up, not part of frozen `final_v1`.
