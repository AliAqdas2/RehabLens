# Stage 09 — Final Validation and Documentation

**Status:** Planned · not started  
**Authorization required:** Yes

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

1. Freeze final config and checkpoint reference (Volume path, not binary in git).
2. Run final evaluation; write report.
3. Author reproduction + limitations docs.
4. Security audit of tracked tree.
5. Update all stage docs + master plan statuses.
6. Final Conventional Commits + push.

## 5. Files involved

| Path | Action |
| --- | --- |
| `configs/final_v1.yaml` | Create |
| `documentation/REPRODUCTION.md` | Create |
| `documentation/LIMITATIONS.md` | Create |
| `documentation/evaluation_report_final.md` | Create |
| `plans/MASTER_PLAN.md` | Update |
| Stage docs 01–09 | Update statuses |

## 6. Dependencies

- Stage 08 selected configuration.
- Stage 07 eval tooling.

## 7. Validation

- Final metrics match protocol (cal ≠ test).
- Reproduction doc dry-run of non-secret steps.
- Grep audit clean for credential URLs.
- README links to plans/docs appropriately (minimal).

## 8. Expected deliverables

- Frozen ML artifact references.
- Complete documentation set for the training track.
- Clean professional git history for this milestone.

## 9. Git commits (expected)


**Authorship (mandatory):** every commit must be sole-authored by the repository owner. Do not include `Co-authored-by: Cursor`, `Co-authored-by: cursoragent@cursor.com`, or any coding-agent co-author trailer in commit messages.


```text
feat(training): freeze final experiment configuration
docs(eval): add final evaluation report
docs(project): add reproduction and limitations guides
docs(plans): mark ml stages complete
chore(repo): perform confidentiality audit cleanup
```

## 10. Acceptance criteria

- [ ] Final test evaluation executed and documented once.
- [ ] Reproduction steps clear without revealing secrets.
- [ ] Confidentiality audit passed.
- [ ] Master plan reflects completion state.
- [ ] No coding-agent / editor attribution in repo.

- [ ] Every commit is sole-authored; no Cursor/agent `Co-authored-by` trailers

## 11. Potential risks

| Risk | Handling |
| --- | --- |
| Last-minute metric surprise | Do not retune on test; document and stop |
| Weight export includes train paths with secrets | Sanitize metadata |
| Doc drift vs code | Generate command list from actual scripts |

## 12. Execution log

_Filled after authorization._
