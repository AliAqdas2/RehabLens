"""Causal temporal windows over pose-feature frame tables."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np
import pandas as pd

from rehablens_ml.features.matrix import FEATURE_COLUMNS

DEFAULT_WINDOW = 16


@dataclass(frozen=True)
class WindowBatch:
    """Numpy tensors for one split of temporal windows."""

    features: np.ndarray  # (N, T, F)
    targets: np.ndarray  # (N,)
    chain_id: np.ndarray  # (N,)
    side_id: np.ndarray  # (N,)
    posture_id: np.ndarray  # (N,)
    camera_id: np.ndarray  # (N,)
    meta: pd.DataFrame

    @property
    def n_windows(self) -> int:
        return int(self.features.shape[0])

    @property
    def window_size(self) -> int:
        return int(self.features.shape[1]) if self.features.ndim == 3 else 0

    @property
    def n_features(self) -> int:
        return int(self.features.shape[2]) if self.features.ndim == 3 else 0


def assert_windows_subject_pure(meta: pd.DataFrame) -> None:
    """Each window must belong to exactly one subject (no cross-subject stacks)."""
    if meta.empty:
        return
    if "subject" not in meta.columns:
        raise AssertionError("window meta missing subject column")
    # Construction guarantees one subject per row; guard against accidental merges.
    if meta["subject"].isna().any():
        raise AssertionError("window meta contains null subjects")


def build_windows_from_frame_table(
    frame_table: pd.DataFrame,
    *,
    window_size: int = DEFAULT_WINDOW,
    feature_columns: Sequence[str] = FEATURE_COLUMNS,
    target_col: str = "target_deg",
    require_finite: bool = True,
) -> dict[str, WindowBatch]:
    """
    Build causal windows that predict the **last** frame of each window.

    Windows never cross ``(subject, exercise, camera)`` clip boundaries, so they
    cannot leak across subjects.
    """
    if window_size < 2:
        raise ValueError("window_size must be >= 2")
    if frame_table.empty:
        empty = WindowBatch(
            features=np.zeros((0, window_size, len(feature_columns)), dtype=np.float32),
            targets=np.zeros((0,), dtype=np.float32),
            chain_id=np.zeros((0,), dtype=np.int64),
            side_id=np.zeros((0,), dtype=np.int64),
            posture_id=np.zeros((0,), dtype=np.int64),
            camera_id=np.zeros((0,), dtype=np.int64),
            meta=pd.DataFrame(),
        )
        return {"train": empty, "calibration": empty, "test": empty}

    needed = list(feature_columns) + [
        target_col,
        "subject",
        "exercise",
        "camera",
        "frame_index",
        "split",
        "chain_id",
        "side_id",
        "posture_id",
        "camera_id",
    ]
    missing = [c for c in needed if c not in frame_table.columns]
    if missing:
        raise KeyError(f"frame_table missing columns: {missing}")

    out: dict[str, list[dict[str, Any]]] = {"train": [], "calibration": [], "test": []}

    group_cols = ["subject", "exercise", "camera"]
    for (subject, exercise, camera), group in frame_table.groupby(group_cols, sort=False):
        split = str(group["split"].iloc[0])
        if split not in out:
            continue
        # All frames in a clip must share the same split label.
        if group["split"].nunique() != 1:
            raise AssertionError(
                f"mixed splits inside clip subject={subject} exercise={exercise} camera={camera}"
            )
        g = group.sort_values("frame_index")
        feats = g.loc[:, list(feature_columns)].to_numpy(dtype=np.float64)
        targets = g[target_col].to_numpy(dtype=np.float64)
        chain = g["chain_id"].to_numpy(dtype=np.int64)
        side = g["side_id"].to_numpy(dtype=np.int64)
        posture = g["posture_id"].to_numpy(dtype=np.int64)
        cam = g["camera_id"].to_numpy(dtype=np.int64)
        frames = g["frame_index"].to_numpy(dtype=np.int64)
        target_kind = g["target_kind"].iloc[0] if "target_kind" in g.columns else ""

        if len(g) < window_size:
            continue

        for end in range(window_size - 1, len(g)):
            start = end - window_size + 1
            window = feats[start : end + 1]
            y = targets[end]
            if require_finite:
                if not np.isfinite(window).all() or not np.isfinite(y):
                    continue
            out[split].append(
                {
                    "features": window.astype(np.float32),
                    "target": float(y),
                    "chain_id": int(chain[end]),
                    "side_id": int(side[end]),
                    "posture_id": int(posture[end]),
                    "camera_id": int(cam[end]),
                    "subject": str(subject),
                    "exercise": str(exercise).zfill(2),
                    "camera": int(camera),
                    "frame_index": int(frames[end]),
                    "split": split,
                    "target_kind": str(target_kind),
                    "window_start": int(frames[start]),
                    "window_end": int(frames[end]),
                }
            )

    batches: dict[str, WindowBatch] = {}
    for split_name, rows in out.items():
        batches[split_name] = _rows_to_batch(rows, window_size, len(feature_columns))
        assert_windows_subject_pure(batches[split_name].meta)
    return batches


def _rows_to_batch(rows: list[dict[str, Any]], window_size: int, n_features: int) -> WindowBatch:
    if not rows:
        return WindowBatch(
            features=np.zeros((0, window_size, n_features), dtype=np.float32),
            targets=np.zeros((0,), dtype=np.float32),
            chain_id=np.zeros((0,), dtype=np.int64),
            side_id=np.zeros((0,), dtype=np.int64),
            posture_id=np.zeros((0,), dtype=np.int64),
            camera_id=np.zeros((0,), dtype=np.int64),
            meta=pd.DataFrame(),
        )
    features = np.stack([r["features"] for r in rows], axis=0)
    targets = np.asarray([r["target"] for r in rows], dtype=np.float32)
    chain_id = np.asarray([r["chain_id"] for r in rows], dtype=np.int64)
    side_id = np.asarray([r["side_id"] for r in rows], dtype=np.int64)
    posture_id = np.asarray([r["posture_id"] for r in rows], dtype=np.int64)
    camera_id = np.asarray([r["camera_id"] for r in rows], dtype=np.int64)
    meta = pd.DataFrame(
        [
            {
                "subject": r["subject"],
                "exercise": r["exercise"],
                "camera": r["camera"],
                "frame_index": r["frame_index"],
                "split": r["split"],
                "target_kind": r["target_kind"],
                "window_start": r["window_start"],
                "window_end": r["window_end"],
            }
            for r in rows
        ]
    )
    return WindowBatch(
        features=features,
        targets=targets,
        chain_id=chain_id,
        side_id=side_id,
        posture_id=posture_id,
        camera_id=camera_id,
        meta=meta,
    )


class WindowDataset:
    """Optional torch Dataset wrapper (imported lazily)."""

    def __init__(self, batch: WindowBatch) -> None:
        self.batch = batch

    def __len__(self) -> int:
        return self.batch.n_windows

    def __getitem__(self, index: int) -> dict[str, Any]:
        import torch

        return {
            "features": torch.from_numpy(self.batch.features[index]),
            "target": torch.tensor(self.batch.targets[index], dtype=torch.float32),
            "chain_id": torch.tensor(self.batch.chain_id[index], dtype=torch.long),
            "side_id": torch.tensor(self.batch.side_id[index], dtype=torch.long),
            "posture_id": torch.tensor(self.batch.posture_id[index], dtype=torch.long),
            "camera_id": torch.tensor(self.batch.camera_id[index], dtype=torch.long),
        }
