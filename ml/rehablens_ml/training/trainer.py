"""Unified Trainer interface for config-driven, resumable experiments."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader

from rehablens_ml.data.window_dataset import WindowBatch, WindowDataset
from rehablens_ml.logging_utils import get_logger
from rehablens_ml.models.temporal import TemporalAngleRegressor, build_temporal_model
from rehablens_ml.models.train_temporal import evaluate_temporal_model
from rehablens_ml.models.uncertainty import asymmetric_interval_loss
from rehablens_ml.training.artifacts import ensure_experiment_dirs
from rehablens_ml.training.checkpointing import (
    CheckpointState,
    capture_rng_state,
    load_checkpoint,
    restore_rng_state,
    save_checkpoint,
)
from rehablens_ml.training.config import ExperimentConfig

logger = get_logger(__name__)


@dataclass
class TrainerResult:
    experiment_id: str
    model_name: str
    epochs_trained: int
    final_epoch: int
    history: list[dict[str, float]] = field(default_factory=list)
    eval_report: dict[str, Any] = field(default_factory=dict)
    checkpoint_path: str | None = None
    metrics_path: str | None = None
    resumed_from_epoch: int | None = None


class Trainer:
    """
    Common training loop with checkpointing.

    Currently implements the Stage 05 temporal model path. Baseline sklearn
    models are routed through ``run_baseline_suite`` without torch checkpoints.
    """

    def __init__(self, config: ExperimentConfig, *, artifact_root: Path) -> None:
        self.config = config
        self.artifact_root = Path(artifact_root)
        self.dirs = ensure_experiment_dirs(self.artifact_root, config)

    def run(
        self,
        *,
        train_batch: WindowBatch | None = None,
        batches: dict[str, WindowBatch] | None = None,
        frame_table=None,
    ) -> TrainerResult:
        if self.config.model_name == "temporal":
            if train_batch is None or batches is None:
                raise ValueError("temporal trainer requires train_batch and batches")
            return self._run_temporal(train_batch=train_batch, batches=batches)
        if self.config.model_name.startswith("baseline"):
            if frame_table is None:
                raise ValueError("baseline trainer requires frame_table")
            return self._run_baseline(frame_table=frame_table)
        raise ValueError(f"unsupported model_name: {self.config.model_name}")

    def _resolve_device(self) -> torch.device:
        if self.config.device:
            return torch.device(self.config.device)
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def _run_temporal(
        self,
        *,
        train_batch: WindowBatch,
        batches: dict[str, WindowBatch],
    ) -> TrainerResult:
        cfg = self.config
        if train_batch.n_windows == 0:
            raise ValueError("train_batch is empty")

        torch.manual_seed(cfg.seed)
        np.random.seed(cfg.seed)
        device = self._resolve_device()
        model_cfg = dict(cfg.model)
        model_cfg.setdefault("n_features", train_batch.n_features)
        model = build_temporal_model(model_cfg).to(device)
        optimizer = torch.optim.AdamW(
            model.parameters(),
            lr=cfg.lr,
            weight_decay=cfg.weight_decay,
        )

        start_epoch = 0
        global_step = 0
        history: list[dict[str, float]] = []
        resumed_from: int | None = None
        ckpt_path = cfg.last_checkpoint_path(self.artifact_root)

        if cfg.resume and ckpt_path.is_file():
            loaded = load_checkpoint(ckpt_path, map_location=device)
            if loaded.model_name != "temporal":
                raise ValueError(
                    f"checkpoint model_name={loaded.model_name} incompatible with temporal trainer"
                )
            model.load_state_dict(loaded.model_state)
            if loaded.optimizer_state is not None:
                optimizer.load_state_dict(loaded.optimizer_state)
            restore_rng_state(loaded.rng_state)
            start_epoch = int(loaded.epoch)
            global_step = int(loaded.global_step)
            resumed_from = start_epoch
            history = list(loaded.metrics.get("history") or [])
            logger.info(
                "Resumed experiment_id=%s from epoch=%s step=%s",
                cfg.experiment_id,
                start_epoch,
                global_step,
            )

        use_amp = bool(cfg.mixed_precision) and device.type == "cuda"
        scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
        loader = DataLoader(
            WindowDataset(train_batch),
            batch_size=cfg.batch_size,
            shuffle=True,
        )

        model.train()
        for epoch in range(start_epoch, cfg.epochs):
            losses: list[float] = []
            for item in loader:
                feats = item["features"].to(device)
                y = item["target"].to(device)
                chain = item["chain_id"].to(device)
                side = item["side_id"].to(device)
                posture = item["posture_id"].to(device)
                optimizer.zero_grad(set_to_none=True)
                with torch.amp.autocast("cuda", enabled=use_amp):
                    mu, lo, hi = model(feats, chain, side, posture)
                    loss = asymmetric_interval_loss(y, mu, lo, hi)
                if use_amp:
                    scaler.scale(loss).backward()
                    scaler.step(optimizer)
                    scaler.update()
                else:
                    loss.backward()
                    optimizer.step()
                global_step += 1
                losses.append(float(loss.detach().cpu()))

            mean_loss = float(np.mean(losses)) if losses else float("nan")
            history.append({"epoch": float(epoch + 1), "train_loss": mean_loss})
            state = CheckpointState(
                experiment_id=cfg.experiment_id,
                epoch=epoch + 1,
                global_step=global_step,
                seed=cfg.seed,
                model_name="temporal",
                model_state=model.state_dict(),
                optimizer_state=optimizer.state_dict(),
                metrics={"history": history, "train_loss": mean_loss},
                rng_state=capture_rng_state(),
                config=cfg.to_dict(),
            )
            save_checkpoint(state, ckpt_path)
            logger.info(
                "epoch=%s/%s train_loss=%.6f experiment_id=%s",
                epoch + 1,
                cfg.epochs,
                mean_loss,
                cfg.experiment_id,
            )

        eval_report = evaluate_temporal_model(
            model,
            batches,
            device=str(device),
            abstain_coverage=cfg.abstain_coverage,
        )
        result = TrainerResult(
            experiment_id=cfg.experiment_id,
            model_name="temporal",
            epochs_trained=max(0, cfg.epochs - start_epoch),
            final_epoch=cfg.epochs,
            history=history,
            eval_report=eval_report,
            checkpoint_path=str(ckpt_path),
            resumed_from_epoch=resumed_from,
        )
        metrics_path = self._write_metrics(result)
        result.metrics_path = str(metrics_path)
        self._write_history_csv(history)
        return result

    def _run_baseline(self, *, frame_table) -> TrainerResult:
        from rehablens_ml.models.evaluate import train_eval_baseline_suite

        cfg = self.config
        models = ["geometric", "mlp", "gbr"]
        if cfg.model_name == "baseline_mlp":
            models = ["geometric", "mlp"]
        elif cfg.model_name == "baseline_gbr":
            models = ["geometric", "gbr"]

        report = train_eval_baseline_suite(
            frame_table,
            seed=cfg.seed,
            models=models,
            mlp_kwargs={
                "hidden_layer_sizes": tuple(cfg.model.get("hidden_layer_sizes", [128, 64])),
                "max_iter": int(cfg.model.get("max_iter", 400)),
                "alpha": float(cfg.model.get("alpha", 1e-4)),
            },
            gbr_kwargs={
                "n_estimators": int(cfg.model.get("n_estimators", 200)),
                "max_depth": int(cfg.model.get("max_depth", 3)),
                "learning_rate": float(cfg.model.get("learning_rate", 0.05)),
            },
        )
        result = TrainerResult(
            experiment_id=cfg.experiment_id,
            model_name=cfg.model_name,
            epochs_trained=0,
            final_epoch=0,
            history=[],
            eval_report=report,
        )
        metrics_path = self._write_metrics(result)
        result.metrics_path = str(metrics_path)
        return result

    def _write_metrics(self, result: TrainerResult) -> Path:
        path = self.dirs["metrics"] / "metrics.json"
        payload = {
            "experiment_id": result.experiment_id,
            "model_name": result.model_name,
            "epochs_trained": result.epochs_trained,
            "final_epoch": result.final_epoch,
            "resumed_from_epoch": result.resumed_from_epoch,
            "history": result.history,
            "eval": result.eval_report,
            "seed": self.config.seed,
        }
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def _write_history_csv(self, history: list[dict[str, float]]) -> Path | None:
        if not history:
            return None
        path = self.dirs["metrics"] / "loss_history.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["epoch", "train_loss"])
            writer.writeheader()
            for row in history:
                writer.writerow({"epoch": int(row["epoch"]), "train_loss": row["train_loss"]})
        return path
