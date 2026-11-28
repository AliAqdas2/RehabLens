#!/usr/bin/env python3
"""
Optional ONNX export for the frozen temporal model (Stage 09).

Writes under artifacts/ (gitignored). Does not embed dataset paths or secrets.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

import torch

from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.temporal import build_temporal_model
from rehablens_ml.training.checkpointing import load_checkpoint
from rehablens_ml.training.config import load_experiment_config

logger = get_logger("export_onnx")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Export frozen temporal model to ONNX")
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "final_v1.yaml")
    parser.add_argument(
        "--checkpoint",
        type=Path,
        required=True,
        help="Local path to last.ckpt (never commit this file)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "artifacts" / "final_v1" / "temporal_final_v1.onnx",
    )
    parser.add_argument("--opset", type=int, default=18)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    cfg = load_experiment_config(args.config)
    loaded = load_checkpoint(args.checkpoint, map_location="cpu")
    model_cfg = dict(cfg.model)
    model_cfg.setdefault("n_features", int(loaded.config.get("model", {}).get("n_features", 13)))
    # Prefer n_features from state dict shape if present.
    weight = loaded.model_state.get("conv.0.weight")
    if weight is not None:
        model_cfg["n_features"] = int(weight.shape[1])

    model = build_temporal_model(model_cfg)
    model.load_state_dict(loaded.model_state)
    model.eval()

    window = int(cfg.window_size)
    n_features = int(model_cfg["n_features"])
    feats = torch.zeros(1, window, n_features, dtype=torch.float32)
    chain = torch.zeros(1, dtype=torch.long)
    side = torch.zeros(1, dtype=torch.long)
    posture = torch.zeros(1, dtype=torch.long)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        torch.onnx.export(
            model,
            (feats, chain, side, posture),
            str(args.output),
            input_names=["features", "chain_id", "side_id", "posture_id"],
            output_names=["mu", "lo", "hi"],
            dynamic_axes={
                "features": {0: "batch"},
                "chain_id": {0: "batch"},
                "side_id": {0: "batch"},
                "posture_id": {0: "batch"},
                "mu": {0: "batch"},
                "lo": {0: "batch"},
                "hi": {0: "batch"},
            },
            opset_version=int(args.opset),
        )
    except ModuleNotFoundError as exc:
        missing = getattr(exc, "name", None) or "onnx dependencies"
        logger.error(
            "ONNX export requires optional packages (pip install onnx onnxscript). Missing: %s",
            missing,
        )
        return 2
    logger.info("Wrote ONNX name=%s bytes=%s", args.output.name, args.output.stat().st_size)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
