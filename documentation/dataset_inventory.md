# UCO PhysRehab dataset inventory

Redacted summary for the local confidential package. No share URLs or credentials.

## Acquisition status (Stage 02 follow-up)

**Blocked by Google Drive quota:** `.env` now contains `UCO_PHYREHAB_GDRIVE_URL`, and download tooling (local + Modal Secret `uco-phyrehab`) is wired, but Google returned a **Quota exceeded** HTML page for this share (observed both locally and on Modal egress).

Archive size indicated by headers during a brief successful probe: about **12 GB**.

### What works

- Env key loading (no URL logging)
- File-id parse + large-file warning form handling (`confirm` + `uuid`)
- Extract/inventory tooling verified on fixtures
- Modal Secret created for remote jobs

### How to unblock

1. Wait for Google Drive quota to reset, then rerun:
   `PYTHONPATH=ml ml/.venv/bin/python ml/scripts/download_uco_dataset.py`
2. Or download the zip manually in a browser and place it at `datasets/uco_phyrehab_modal.zip`, then:
   `PYTHONPATH=ml ml/.venv/bin/python ml/scripts/download_uco_dataset.py --skip-download`
3. Or upload the zip to the Modal Volume and extract there.

After a successful extract, this file will be overwritten with real subject/session counts.

## Subject-aware split reminder

Preserve subject identities for train/calibration/test. Do not randomly split frames across subjects.
