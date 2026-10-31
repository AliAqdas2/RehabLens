"""Inventory and metadata parser tests using a synthetic package tree."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from rehablens_ml.dataset.extract import extract_archive, validate_dataset_root
from rehablens_ml.dataset.inventory import build_inventory, inventory_to_markdown
from rehablens_ml.dataset.manifest import load_completeness, load_exercise_targets, load_manifest


def _write_package(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.txt").write_text("synthetic readme\n", encoding="utf-8")
    (root / "PROJECT_CONTEXT.md").write_text("# context\n", encoding="utf-8")
    (root / "MANIFEST.json").write_text(
        json.dumps({"package": "uco_phyrehab_modal", "version": 1, "n_subjects": 2}),
        encoding="utf-8",
    )
    (root / "exercise_targets.json").write_text(
        json.dumps({"01": {"target": "knee"}, "09": {"target": "elevation"}}),
        encoding="utf-8",
    )
    (root / "completeness.csv").write_text(
        "subject,exercise,cam0,cam1,p3d\n"
        "subject00,01,1,1,1\n"
        "subject01,01,1,0,0\n",
        encoding="utf-8",
    )
    clips = root / "clips"
    # Complete session
    s0 = clips / "subject00" / "01"
    s0.mkdir(parents=True)
    for cam in range(5):
        (s0 / f"cam{cam}.mp4").write_bytes(b"\x00\x00")
        (s0 / f"cam{cam}_p2d.txt").write_text("1 2 3 4 5 6\n", encoding="utf-8")
    (s0 / "p3d.txt").write_text("1 2 3 4 5 6 7 8 9\n", encoding="utf-8")
    # Incomplete session: video only cam0, no p3d
    s1 = clips / "subject01" / "01"
    s1.mkdir(parents=True)
    (s1 / "cam0.mp4").write_bytes(b"\x00\x00")
    (s1 / "cam0_p2d.txt").write_text("1 2 3 4 5 6\n", encoding="utf-8")
    return root


def test_manifest_and_completeness_parsers(tmp_path: Path) -> None:
    root = _write_package(tmp_path / "uco_phyrehab_modal")
    manifest = load_manifest(root)
    assert "package" in manifest.keys
    table = load_completeness(root)
    assert table.n_rows == 2
    assert "subject" in [f.lower() for f in table.fieldnames]
    targets = load_exercise_targets(root)
    assert "01" in targets


def test_inventory_marks_incomplete_sessions(tmp_path: Path) -> None:
    root = _write_package(tmp_path / "uco_phyrehab_modal")
    inventory = build_inventory(root)
    assert inventory.n_subjects == 2
    assert inventory.n_sessions == 2
    assert inventory.n_videos == 6
    assert inventory.n_p3d == 1
    assert inventory.incomplete_sessions == 1
    assert any("subject_count_expected_27" in n for n in inventory.notes)
    md = inventory_to_markdown(inventory)
    assert "Subjects discovered" in md
    assert "no_p3d" in md


def test_extract_and_validate_roundtrip(tmp_path: Path) -> None:
    root = _write_package(tmp_path / "pkg")
    archive = tmp_path / "pkg.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for path in root.rglob("*"):
            if path.is_file():
                zf.write(path, path.relative_to(tmp_path).as_posix())
    out = tmp_path / "extracted"
    package_root = extract_archive(archive, out)
    presence = validate_dataset_root(package_root)
    assert presence["MANIFEST.json"] is True
    assert presence["clips"] is True
