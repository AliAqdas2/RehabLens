# UCO PhysRehab dataset inventory

Redacted summary for the local confidential package. No share URLs or credentials.

## Acquisition status (Stage 02)

**Blocked:** local `.env` does not define `UCO_PHYREHAB_GDRIVE_URL`, so the confidential archive has not been downloaded or extracted yet.

Tooling and parsers were verified against **synthetic fixtures** in unit tests (`tests/test_inventory.py`). Re-run the real inventory after populating `.env`:

```bash
# after setting UCO_PHYREHAB_GDRIVE_URL in .env (never commit .env)
PYTHONPATH=ml ml/.venv/bin/python ml/scripts/download_uco_dataset.py
# or, if already extracted:
PYTHONPATH=ml ml/.venv/bin/python ml/scripts/audit_dataset.py --root datasets/uco_phyrehab_modal
```

This markdown file will then be overwritten with subject/session counts from the real package.

## Expected layout (from project plan)

```text
uco_phyrehab_modal/
├── README.txt
├── MANIFEST.json
├── completeness.csv
├── exercise_targets.json
├── PROJECT_CONTEXT.md
└── clips/subjectXX/YY/{cam*.mp4,cam*_p2d.txt,p3d.txt}
```

## Fixture verification (not production counts)

From synthetic package tests:

- Inventory discovers `subject*` / `YY` sessions.
- Incomplete sessions are flagged (`no_p3d`, missing cameras, etc.).
- Subject-count warning fires when ≠ 27.
- Extract + `MANIFEST.json` validation succeeds for zip round-trips.

## Subject-aware split reminder

Preserve subject identities for train/calibration/test. Do not randomly split frames across subjects.
