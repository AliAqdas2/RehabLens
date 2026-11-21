"""Checkpoint save/load/resume behavior tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from rehablens_ml.models.temporal import TemporalAngleRegressor
from rehablens_ml.training.checkpointing import (
    CheckpointState,
    load_checkpoint,
    restore_rng_state,
    save_checkpoint,
    capture_rng_state,
)


def test_checkpoint_roundtrip(tmp_path: Path) -> None:
    model = TemporalAngleRegressor(n_features=13, hidden=16, emb_dim=4)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
    state = CheckpointState(
        experiment_id="exp_a",
        epoch=3,
        global_step=30,
        seed=7,
        model_name="temporal",
        model_state=model.state_dict(),
        optimizer_state=opt.state_dict(),
        metrics={"train_loss": 1.23},
        rng_state=capture_rng_state(),
        config={"epochs": 5},
    )
    path = tmp_path / "last.ckpt"
    save_checkpoint(state, path)
    loaded = load_checkpoint(path)
    assert loaded.epoch == 3
    assert loaded.global_step == 30
    assert loaded.metrics["train_loss"] == 1.23

    model2 = TemporalAngleRegressor(n_features=13, hidden=16, emb_dim=4)
    model2.load_state_dict(loaded.model_state)
    for p1, p2 in zip(model.parameters(), model2.parameters()):
        assert torch.allclose(p1, p2)


def test_resume_continues_from_saved_epoch(tmp_path: Path) -> None:
    """Train a few steps, checkpoint, resume, and confirm epoch counter advances."""
    torch.manual_seed(0)
    np.random.seed(0)
    model = TemporalAngleRegressor(n_features=8, hidden=8, emb_dim=2)
    opt = torch.optim.SGD(model.parameters(), lr=0.05)
    x = torch.randn(4, 8, 8)
    chain = torch.zeros(4, dtype=torch.long)
    side = torch.zeros(4, dtype=torch.long)
    posture = torch.zeros(4, dtype=torch.long)
    y = torch.randn(4)

    def one_epoch(start_epoch: int) -> float:
        model.train()
        mu, lo, hi = model(x, chain, side, posture)
        loss = torch.mean((mu - y) ** 2) + 0.01 * torch.mean(lo + hi)
        opt.zero_grad()
        loss.backward()
        opt.step()
        return float(loss.detach())

    loss1 = one_epoch(0)
    ckpt_path = tmp_path / "last.ckpt"
    save_checkpoint(
        CheckpointState(
            experiment_id="resume_smoke",
            epoch=1,
            global_step=1,
            seed=0,
            model_name="temporal",
            model_state=model.state_dict(),
            optimizer_state=opt.state_dict(),
            metrics={"loss": loss1},
            rng_state=capture_rng_state(),
        ),
        ckpt_path,
    )

    # New objects; restore and continue.
    model_b = TemporalAngleRegressor(n_features=8, hidden=8, emb_dim=2)
    opt_b = torch.optim.SGD(model_b.parameters(), lr=0.05)
    loaded = load_checkpoint(ckpt_path)
    model_b.load_state_dict(loaded.model_state)
    opt_b.load_state_dict(loaded.optimizer_state)
    restore_rng_state(loaded.rng_state)
    assert loaded.epoch == 1
    model = model_b
    opt = opt_b
    loss2 = one_epoch(loaded.epoch)
    save_checkpoint(
        CheckpointState(
            experiment_id="resume_smoke",
            epoch=loaded.epoch + 1,
            global_step=loaded.global_step + 1,
            seed=0,
            model_name="temporal",
            model_state=model.state_dict(),
            optimizer_state=opt.state_dict(),
            metrics={"loss": loss2},
        ),
        ckpt_path,
    )
    resumed = load_checkpoint(ckpt_path)
    assert resumed.epoch == 2
    assert resumed.global_step == 2


def test_rng_state_survives_checkpoint_roundtrip(tmp_path: Path) -> None:
    torch.manual_seed(11)
    state = capture_rng_state()
    path = tmp_path / "rng.ckpt"
    save_checkpoint(
        CheckpointState(
            experiment_id="rng",
            epoch=1,
            global_step=1,
            seed=11,
            model_name="temporal",
            model_state={},
            rng_state=state,
        ),
        path,
    )
    loaded = load_checkpoint(path)
    restore_rng_state(loaded.rng_state)
    a = torch.rand(3)
    restore_rng_state(loaded.rng_state)
    b = torch.rand(3)
    assert torch.allclose(a, b)


def test_seed_reproducibility_cpu_forward() -> None:
    def run(seed: int) -> torch.Tensor:
        torch.manual_seed(seed)
        np.random.seed(seed)
        model = TemporalAngleRegressor(n_features=8, hidden=8, emb_dim=2)
        x = torch.randn(2, 8, 8)
        chain = torch.zeros(2, dtype=torch.long)
        side = torch.zeros(2, dtype=torch.long)
        posture = torch.zeros(2, dtype=torch.long)
        mu, _, _ = model(x, chain, side, posture)
        return mu.detach()

    a = run(123)
    b = run(123)
    c = run(999)
    assert torch.allclose(a, b)
    assert not torch.allclose(a, c)
