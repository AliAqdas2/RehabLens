"""Catalog preflight, train-only guard and subject folds for the MVP Tasks pipeline."""

from __future__ import annotations

import csv
import hashlib
import json
import random
from pathlib import Path
from typing import Any

from rehablens_ml.mvp.reference import (
    EXERCISES,
    KIND_CHAIN,
    KINDS,
    POSTURES,
    ROUTES,
    SIDE_TWIN,
    SIDES,
)

N_FOLDS = 4
FOLD_SEED = 42
CAMERAS = (0, 1, 2, 3, 4)
MIN_SUBJECTS_PER_CELL = 3


class PreflightError(RuntimeError):
    """Raised when the catalog or data support is not good enough to train."""


def sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_train_subjects(split_path: Path) -> tuple[list[str], str]:
    """Return (train subjects, split hash). Asserts the frozen split is disjoint."""
    doc = json.loads(Path(split_path).read_text())
    train, cal, test = set(doc["train"]), set(doc["calibration"]), set(doc["test"])
    if train & cal or train & test or cal & test:
        raise PreflightError("split file is not disjoint")
    if len(train) != 16 or len(cal) != 4 or len(test) != 7:
        raise PreflightError(f"unexpected split sizes {len(train)}/{len(cal)}/{len(test)}")
    return sorted(train), sha256_json(doc)


def assert_train_only(subjects: list[str] | set[str], train: list[str]) -> None:
    bad = sorted(set(subjects) - set(train))
    if bad:
        raise PreflightError(f"non-train subjects requested ({len(bad)}); refusing")


def build_catalog(targets_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Validate exercise_targets.json strictly and attach the angle route."""
    raw = targets_doc.get("exercises", targets_doc)
    raw_ids = sorted(str(k).zfill(2) for k in raw.keys())
    if raw_ids != list(EXERCISES):
        raise PreflightError(f"catalog ids mismatch: {raw_ids}")
    catalog: dict[str, dict[str, Any]] = {}
    for ex in EXERCISES:
        entry = raw.get(ex, raw.get(str(int(ex))))
        if not isinstance(entry, dict):
            raise PreflightError(f"catalog entry {ex} missing")
        target = entry.get("target")
        if isinstance(target, list):
            raise PreflightError(f"exercise {ex} declares multiple targets; unsupported shape")
        side = str(entry.get("side", "")).lower()
        posture = str(entry.get("posture", "")).lower()
        chain = str(entry.get("chain", "")).lower()
        if target not in KINDS or side not in SIDES or posture not in POSTURES:
            raise PreflightError(f"exercise {ex}: unknown target/side/posture {target}/{side}/{posture}")
        if chain and chain != KIND_CHAIN[target]:
            raise PreflightError(f"exercise {ex}: chain {chain} inconsistent with {target}")
        catalog[ex] = {
            "target": target,
            "side": side,
            "posture": posture,
            "chain": KIND_CHAIN[target],
            "name": str(entry.get("name", "")),
            "route": ROUTES.index((target, side)),
        }
    for ex, twin in SIDE_TWIN.items():
        a, b = catalog[ex], catalog[twin]
        if a["target"] != b["target"] or a["posture"] != b["posture"] or a["side"] == b["side"]:
            raise PreflightError(f"side twin {ex}/{twin} inconsistent with catalog")
    return catalog


def vertical_up(targets_doc: dict[str, Any]) -> list[float]:
    v = targets_doc.get("vertical", {})
    up = v.get("up") if isinstance(v, dict) else None
    if not (isinstance(up, list) and len(up) == 3):
        raise PreflightError("package vertical.up missing")
    return [float(x) for x in up]


def make_folds(train: list[str], n_folds: int = N_FOLDS, seed: int = FOLD_SEED) -> list[list[str]]:
    subjects = sorted(train)
    random.Random(seed).shuffle(subjects)
    return [sorted(subjects[i::n_folds]) for i in range(n_folds)]


def read_completeness_train(path: Path, train: list[str]) -> list[dict[str, str]]:
    """Read completeness.csv keeping only train-subject rows."""
    keep = set(train)
    with open(path, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("subject") in keep]
    return rows


def list_train_jobs(package_root: Path, train: list[str]) -> list[dict[str, Any]]:
    """Every (train subject, exercise, camera) slot, with file presence. Never opens files."""
    jobs = []
    for subject in train:
        for ex in EXERCISES:
            session = package_root / "clips" / subject / ex
            has_p3d = (session / "p3d.txt").is_file() and (session / "p3d.txt").stat().st_size > 0
            for cam in CAMERAS:
                video = session / f"cam{cam}.mp4"
                jobs.append({
                    "subject": subject,
                    "exercise": ex,
                    "camera": cam,
                    "has_video": video.is_file() and video.stat().st_size > 0,
                    "has_p3d": has_p3d,
                })
    return jobs


def support_table(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    """Distinct train subjects per exercise x camera for recognition and angle."""
    rec: dict[str, dict[str, set[str]]] = {ex: {str(c): set() for c in CAMERAS} for ex in EXERCISES}
    ang: dict[str, dict[str, set[str]]] = {ex: {str(c): set() for c in CAMERAS} for ex in EXERCISES}
    for j in jobs:
        if j["has_video"]:
            rec[j["exercise"]][str(j["camera"])].add(j["subject"])
            if j["has_p3d"]:
                ang[j["exercise"]][str(j["camera"])].add(j["subject"])
    to_counts = lambda t: {ex: {c: len(s) for c, s in cams.items()} for ex, cams in t.items()}  # noqa: E731
    rec_c, ang_c = to_counts(rec), to_counts(ang)
    short = []
    for name, table in (("recognition", rec_c), ("angle", ang_c)):
        for ex, cams in table.items():
            for cam, n in cams.items():
                if n < MIN_SUBJECTS_PER_CELL:
                    short.append({"task": name, "exercise": ex, "camera": cam, "subjects": n})
    return {"recognition": rec_c, "angle": ang_c, "insufficient": short,
            "min_subjects_per_cell": MIN_SUBJECTS_PER_CELL}
