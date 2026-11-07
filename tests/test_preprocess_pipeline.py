"""Preprocessing pipeline tests on the synthetic mini_session fixture."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from rehablens_ml.preprocess.pipeline import (
    analyze_initial_exercise_usability,
    build_processed_dataset,
)

FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures" / "mini_session"


def test_usability_marks_incomplete_fixture_session() -> None:
    rows = analyze_initial_exercise_usability(FIXTURE_ROOT, exercises=["01"])
    by_subject = {row.subject: row for row in rows}
    assert by_subject["subject00"].usable is True
    assert by_subject["subject00"].exclusion_code == "ok"
    assert by_subject["subject01"].usable is False
    assert by_subject["subject01"].exclusion_code in {"no_p3d", "p3d_unusable"}


def test_build_processed_dataset_emits_tables(tmp_path: Path) -> None:
    out = tmp_path / "processed"
    result = build_processed_dataset(
        FIXTURE_ROOT,
        out,
        exercises=["01"],
        include_video_probe=False,
    )
    assert result.n_sessions_emitted == 1
    assert result.n_sessions_excluded == 1
    assert result.n_frame_rows > 0
    assert result.output_frames_csv.is_file()
    assert result.output_sessions_csv.is_file()
    assert result.output_summary_md.is_file()

    frames = pd.read_csv(result.output_frames_csv)
    assert "target_deg" in frames.columns
    assert "subject" in frames.columns
    assert set(frames["subject"].unique()) == {"subject00"}
    # cam0 aligned (3 frames) + cam1 truncated to 1 frame
    assert len(frames) == 4
    assert frames["target_deg"].notna().any()
    summary = result.output_summary_md.read_text(encoding="utf-8")
    assert "Exclusion counts" in summary
    assert "01" in summary
