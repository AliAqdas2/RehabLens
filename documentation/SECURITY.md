# Security and confidentiality checklist

RehabLens training uses a confidential UCO PhysRehab dataset. Treat dataset locations and access credentials as secrets.

## Rules

1. Keep the Google Drive share URL only in local `.env` (never in tracked files).
2. Do not hardcode Drive/Dropbox URLs, file IDs, tokens, or cookies in source.
3. Do not print full URLs, query strings (`id=`, `confirm=`, `token=`), or credentials in logs.
4. Do not commit archives, videos, raw annotations, checkpoints, or extracted dataset trees.
5. For Modal remote download/training, pass credentials through a Modal Secret, not source code.
6. Commits must be sole-authored by the repository owner. Do not include coding-agent `Co-authored-by` trailers.

## Required local env keys

See `.env.example` for key names (values stay empty in that file).

| Key | Purpose |
| --- | --- |
| `UCO_PHYREHAB_GDRIVE_URL` | Confidential dataset share URL |
| `MODAL_UCO_SECRET_NAME` | Name of Modal Secret used remotely (default `uco-phyrehab`) |

## Pre-commit verification

Before every commit:

```bash
git status
git diff
git diff --cached
```

Confirm staged paths do **not** include:

- `.env` / `.env.*` (except `.env.example`)
- `datasets/`, `uco_phyrehab*`, `*.mp4`, `*.zip`, annotation dumps
- `checkpoints/`, `*.pt`, `*.onnx`, Modal cache dirs
- Any file containing a live Drive/Dropbox share URL

Optional scan of staged text files:

```bash
python ml/scripts/check_no_secrets.py --staged
```

Verify authorship trailers are clean:

```bash
git log -1 --format='%B'
```

There must be no `Co-authored-by: Cursor` (or other agent) trailer.

## Ignore smoke check

```bash
git check-ignore -v .env datasets/uco_phyrehab_modal.zip foo.mp4 bar.zip .cursor/
```

## Incident response

If a secret or dataset URL is committed or pushed: stop immediately, report the incident, and do not assume a later delete commit removes exposure from history.
