"""PyTorch training of the MVP recognition and angle heads (MediaPipe itself is never trained)."""

from __future__ import annotations

import math
import time
from typing import Any

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from rehablens_ml.mvp import reference as R

SIDE_IDX = {s: i for i, s in enumerate(R.SIDES)}
POSTURE_IDX = {p: i for i, p in enumerate(R.POSTURES)}
QUANTILES = (0.05, 0.5, 0.95)


# ---------------------------------------------------------------- models
class TCNTrunk(nn.Module):
    def __init__(self, f_in: int, ch: int, dilations: list[int], k: int = 3):
        super().__init__()
        self.dilations, self.k = list(dilations), k
        self.inp = nn.Conv1d(f_in, ch, 1)
        self.blocks = nn.ModuleList([nn.Conv1d(ch, ch, k, dilation=d) for d in self.dilations])

    def forward(self, z: torch.Tensor) -> torch.Tensor:  # z: (B, T, F) -> (B, ch, T)
        h = F.relu(self.inp(z.transpose(1, 2)))
        for conv, d in zip(self.blocks, self.dilations):
            h = h + F.relu(conv(F.pad(h, (d * (self.k - 1), 0))))
        return h


class RecNet(nn.Module):
    def __init__(self, arch: dict[str, Any]):
        super().__init__()
        ch = arch["channels"]
        self.trunk = TCNTrunk(R.F_REC, ch, arch["dilations"])
        self.drop = nn.Dropout(arch.get("dropout", 0.1))
        self.head_cls = nn.Linear(2 * ch, len(R.EXERCISES))
        self.head_side = nn.Linear(2 * ch, len(R.SIDES))
        self.head_post = nn.Linear(2 * ch, len(R.POSTURES))

    def forward(self, z: torch.Tensor):
        h = self.trunk(z)
        pooled = self.drop(torch.cat([h.mean(-1), h[..., -1]], dim=1))
        return self.head_cls(pooled), self.head_side(pooled), self.head_post(pooled)


def _quantiles(o: torch.Tensor, base: torch.Tensor, scale: float) -> torch.Tensor:
    q50 = base + scale * o[:, 0]
    q05 = q50 - scale * F.softplus(o[:, 1])
    q95 = q50 + scale * F.softplus(o[:, 2])
    return torch.stack([q05, q50, q95], dim=1)


class AngleTCN(nn.Module):
    def __init__(self, arch: dict[str, Any]):
        super().__init__()
        self.arch = arch
        self.trunk = TCNTrunk(R.F_ANG, arch["channels"], arch["dilations"])
        self.head = nn.Linear(arch["channels"], 3)

    def forward(self, z: torch.Tensor, geom_last: torch.Tensor) -> torch.Tensor:
        o = self.head(self.trunk(z)[..., -1])
        return _quantiles(o, geom_last, self.arch["out_scale"])


class AngleMLP(nn.Module):
    def __init__(self, arch: dict[str, Any]):
        super().__init__()
        self.arch = arch
        dims = [R.F_ANG] + [arch["hidden"]] * arch["n_hidden"]
        self.mlp = nn.ModuleList([nn.Linear(a, b) for a, b in zip(dims[:-1], dims[1:])])
        self.head = nn.Linear(dims[-1], 3)

    def forward(self, z: torch.Tensor, geom_last: torch.Tensor) -> torch.Tensor:
        h = z[:, -1]
        for layer in self.mlp:
            h = F.relu(layer(h))
        o = self.head(h)
        base = geom_last if self.arch.get("residual", True) else torch.full_like(geom_last, self.arch["out_center"])
        return _quantiles(o, base, self.arch["out_scale"])


def build_model(arch: dict[str, Any]) -> nn.Module:
    return {"rec_tcn": RecNet, "angle_tcn": AngleTCN, "angle_mlp": AngleMLP}[arch["type"]](arch)


def n_params(model: nn.Module) -> int:
    return int(sum(p.numel() for p in model.parameters()))


def to_npz(model: nn.Module, mean: np.ndarray, std: np.ndarray) -> dict[str, np.ndarray]:
    """Export weights with the key names used by reference.py and the TF builder."""
    out = {"norm.mean": mean.astype(np.float32), "norm.std": std.astype(np.float32)}
    for name, tensor in model.state_dict().items():
        key = name.replace("trunk.", "").replace(".weight", ".w").replace(".bias", ".b")
        out[key] = tensor.detach().cpu().numpy().astype(np.float32)
    return out


# ---------------------------------------------------------------- helpers
def fit_norm(X: np.ndarray, valid_col: int, passthrough: list[int]) -> tuple[np.ndarray, np.ndarray]:
    rows = X[X[:, valid_col] > 0.5].astype(np.float64)
    mean = rows.mean(axis=0)
    std = np.maximum(rows.std(axis=0), 1e-3)
    for c in [valid_col, *passthrough]:
        mean[c], std[c] = 0.0, 1.0
    return mean, std


def normalize_masked(X: np.ndarray, mean: np.ndarray, std: np.ndarray, valid_col: int) -> np.ndarray:
    z = (X.astype(np.float64) - mean) / std
    return (z * X[:, valid_col : valid_col + 1]).astype(np.float32)


def pinball(y: torch.Tensor, q: torch.Tensor) -> torch.Tensor:
    loss = 0.0
    for i, tau in enumerate(QUANTILES):
        e = y - q[:, i]
        loss = loss + torch.maximum(tau * e, (tau - 1) * e).mean()
    return loss


def _seed_all(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def _cosine_lr(opt: torch.optim.Optimizer, base: float, step: int, total: int) -> None:
    lr = 0.5 * base * (1 + math.cos(math.pi * min(step, total) / max(total, 1)))
    for g in opt.param_groups:
        g["lr"] = lr


def subject_step_mask(ds: dict[str, np.ndarray], subjects: list[str]) -> np.ndarray:
    clip_ok = np.isin(ds["clip_subject"], np.asarray(subjects))
    return clip_ok[ds["step_clip"]]


def clip_labels(ds: dict[str, np.ndarray], catalog: dict[str, Any]) -> dict[str, np.ndarray]:
    ex = ds["clip_exercise"]
    return {
        "cls": np.asarray([R.EXERCISES.index(e) for e in ex], dtype=np.int64),
        "side": np.asarray([SIDE_IDX[catalog[e]["side"]] for e in ex], dtype=np.int64),
        "post": np.asarray([POSTURE_IDX[catalog[e]["posture"]] for e in ex], dtype=np.int64),
        "route": np.asarray([catalog[e]["route"] for e in ex], dtype=np.int64),
    }


# ---------------------------------------------------------------- recognition
def train_recognition(ds: dict[str, np.ndarray], catalog: dict[str, Any], train_subj: list[str],
                      eval_subj: list[str], cfg: dict[str, Any], seed: int,
                      device: str) -> dict[str, Any]:
    _seed_all(seed)
    t0 = time.time()
    arch = dict(cfg["arch"])
    W = int(arch["window"])
    lab = clip_labels(ds, catalog)
    tr_mask = subject_step_mask(ds, train_subj)
    mean, std = fit_norm(ds["rec"][tr_mask], R.REC_VALID_COL, [])
    X = torch.from_numpy(normalize_masked(ds["rec"], mean, std, R.REC_VALID_COL)).to(device)
    full_hist = ds["step_pos"] >= (W - 1)
    tr_ends = np.nonzero(tr_mask & full_hist)[0]
    step_cls = lab["cls"][ds["step_clip"]]
    step_side = lab["side"][ds["step_clip"]]
    step_post = lab["post"][ds["step_clip"]]
    counts = np.bincount(step_cls[tr_ends], minlength=len(R.EXERCISES)).astype(np.float64)
    if (counts == 0).any():
        raise RuntimeError(f"recognition: empty classes in training fold {np.nonzero(counts == 0)[0]}")
    cw = torch.tensor(counts.sum() / (len(counts) * counts), dtype=torch.float32, device=device)
    yc = torch.from_numpy(step_cls).to(device)
    ys = torch.from_numpy(step_side).to(device)
    yp = torch.from_numpy(step_post).to(device)
    offs = torch.arange(W - 1, -1, -1, device=device)

    model = build_model(arch).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    stride = int(cfg.get("train_stride", 1))
    ends_all = torch.from_numpy(tr_ends[::1]).to(device)
    bs, epochs = int(cfg["batch_size"]), int(cfg["epochs"])
    per_epoch = math.ceil(len(tr_ends[::stride]) / bs)
    total, step, losses = epochs * per_epoch, 0, []
    for _ in range(epochs):
        model.train()
        perm = ends_all[torch.randperm(len(ends_all), device=device)][: len(tr_ends[::stride])]
        ep_loss = 0.0
        for b in range(per_epoch):
            e = perm[b * bs : (b + 1) * bs]
            xb = X[e[:, None] - offs[None, :]]
            lc, ls, lp = model(xb)
            loss = F.cross_entropy(lc, yc[e], weight=cw) + 0.5 * F.cross_entropy(ls, ys[e]) \
                + 0.5 * F.cross_entropy(lp, yp[e])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            _cosine_lr(opt, cfg["lr"], step, total)
            opt.step()
            step += 1
            ep_loss += float(loss)
        losses.append(ep_loss / per_epoch)

    result: dict[str, Any] = {
        "weights": to_npz(model, mean, std),
        "arch": arch,
        "n_params": n_params(model),
        "train_loss": losses,
        "n_train_windows": int(len(tr_ends)),
        "seconds": 0.0,
    }
    if eval_subj:
        ev = np.nonzero(subject_step_mask(ds, eval_subj) & full_hist)[0]
        model.eval()
        probs = np.zeros((len(ev), len(R.EXERCISES) + len(R.SIDES) + len(R.POSTURES)), dtype=np.float32)
        with torch.no_grad():
            for b in range(0, len(ev), 8192):
                e = torch.from_numpy(ev[b : b + 8192]).to(device)
                lc, ls, lp = model(X[e[:, None] - offs[None, :]])
                p = torch.cat([F.softmax(lc, 1), F.softmax(ls, 1), F.softmax(lp, 1)], dim=1)
                probs[b : b + len(e)] = p.cpu().numpy()
        result["oof"] = {"steps": ev.astype(np.int64), "probs": probs}
    result["seconds"] = time.time() - t0
    return result


# ---------------------------------------------------------------- angle
def _angle_tables(ds: dict[str, np.ndarray], mean: np.ndarray, std: np.ndarray, device: str):
    S, n_routes = ds["ang"].shape[0], len(R.ROUTES)
    flat = ds["ang"].reshape(S * n_routes, R.F_ANG)
    Z = normalize_masked(flat, mean, std, R.ANG_VALID_COL)
    Z = np.concatenate([Z, np.zeros((1, R.F_ANG), dtype=np.float32)])  # sentinel pad row
    geom = flat[:, R.ANG_GEOM_COL].astype(np.float32)
    return torch.from_numpy(Z).to(device), torch.from_numpy(geom).to(device), S * n_routes


def _window_rows(ends: torch.Tensor, routes: torch.Tensor, pos: torch.Tensor, offs: torch.Tensor,
                 sentinel: int, n_routes: int) -> torch.Tensor:
    steps = ends[:, None] - offs[None, :]
    rows = steps * n_routes + routes[:, None]
    valid_hist = pos[ends][:, None] >= offs[None, :]
    return torch.where(valid_hist, rows, torch.full_like(rows, sentinel))


def train_angle(ds: dict[str, np.ndarray], catalog: dict[str, Any], train_subj: list[str],
                eval_subj: list[str], cfg: dict[str, Any], seed: int, device: str) -> dict[str, Any]:
    _seed_all(seed)
    t0 = time.time()
    arch = dict(cfg["arch"])
    W = int(arch["window"])
    n_routes = len(R.ROUTES)
    lab = clip_labels(ds, catalog)
    step_route = lab["route"][ds["step_clip"]]
    S = ds["ang"].shape[0]
    true_feat = ds["ang"][np.arange(S), step_route]
    labeled = np.isfinite(ds["target"]) & (true_feat[:, R.ANG_VALID_COL] > 0.5)
    tr = np.nonzero(subject_step_mask(ds, train_subj) & labeled)[0]
    mean, std = fit_norm(true_feat[tr], R.ANG_VALID_COL, list(R.ANG_ROUTE_COLS))
    Z, geom, sentinel = _angle_tables(ds, mean, std, device)
    pos = torch.from_numpy(ds["step_pos"].astype(np.int64)).to(device)
    y_all = torch.from_numpy(np.nan_to_num(ds["target"]).astype(np.float32)).to(device)
    r_all = torch.from_numpy(step_route).to(device)
    offs = torch.arange(W - 1, -1, -1, device=device)

    # balance subjects x exercises so long recordings do not dominate
    key = ds["step_clip"][tr]
    clip_w = 1.0 / np.bincount(key, minlength=len(ds["clip_subject"]))[key]
    sample_p = torch.tensor(clip_w / clip_w.sum(), dtype=torch.float64, device=device)
    tr_t = torch.from_numpy(tr).to(device)

    model = build_model(arch).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    bs, epochs = int(cfg["batch_size"]), int(cfg["epochs"])
    per_epoch = math.ceil(len(tr) / bs)
    total, step, losses = epochs * per_epoch, 0, []
    scale = float(arch["out_scale"])
    for _ in range(epochs):
        model.train()
        draw = tr_t[torch.multinomial(sample_p, len(tr), replacement=True)]
        ep = 0.0
        for b in range(per_epoch):
            e = draw[b * bs : (b + 1) * bs]
            r = r_all[e]
            rows = _window_rows(e, r, pos, offs, sentinel, n_routes)
            q = model(Z[rows], geom[e * n_routes + r])
            y = y_all[e]
            loss = F.huber_loss(q[:, 1] / scale, y / scale, delta=0.5) + pinball(y / scale, q / scale)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            _cosine_lr(opt, cfg["lr"], step, total)
            opt.step()
            step += 1
            ep += float(loss)
        losses.append(ep / per_epoch)

    result: dict[str, Any] = {
        "weights": to_npz(model, mean, std),
        "arch": arch,
        "n_params": n_params(model),
        "train_loss": losses,
        "n_train_samples": int(len(tr)),
    }
    if eval_subj:
        ev = np.nonzero(subject_step_mask(ds, eval_subj))[0]
        model.eval()
        out = np.full((len(ev), n_routes, 3), np.nan, dtype=np.float32)
        ev_t = torch.from_numpy(ev).to(device)
        with torch.no_grad():
            for r in range(n_routes):
                rr = torch.full((len(ev),), r, dtype=torch.long, device=device)
                valid = ds["ang"][ev, r, R.ANG_VALID_COL] > 0.5
                for b in range(0, len(ev), 16384):
                    e, rb = ev_t[b : b + 16384], rr[b : b + 16384]
                    rows = _window_rows(e, rb, pos, offs, sentinel, n_routes)
                    out[b : b + len(e), r] = model(Z[rows], geom[e * n_routes + rb]).cpu().numpy()
                out[~valid, r] = np.nan
        result["oof"] = {"steps": ev.astype(np.int64), "q": out}
    result["seconds"] = time.time() - t0
    return result


# ---------------------------------------------------------------- parity
def torch_numpy_parity(model_arch: dict[str, Any], weights: dict[str, np.ndarray],
                       n: int = 8, seed: int = 0) -> float:
    """Max abs diff between a freshly loaded torch model and the numpy reference."""
    rng = np.random.default_rng(seed)
    model = build_model(model_arch)
    state = {}
    for name in model.state_dict():
        key = name.replace("trunk.", "").replace(".weight", ".w").replace(".bias", ".b")
        state[name] = torch.from_numpy(weights[key])
    model.load_state_dict(state)
    model.eval()
    W = int(model_arch["window"])
    is_rec = model_arch["type"] == "rec_tcn"
    f, vcol = (R.F_REC, R.REC_VALID_COL) if is_rec else (R.F_ANG, R.ANG_VALID_COL)
    Wn = {k: v.astype(np.float64) for k, v in weights.items()}
    worst = 0.0
    for _ in range(n):
        x = rng.normal(size=(W, f)).astype(np.float32)
        x[:, vcol] = (rng.random(W) > 0.2).astype(np.float32)
        if not is_rec:
            x[:, list(R.ANG_ROUTE_COLS)] = 0.0
            x[:, R.ANG_ROUTE_COLS[int(rng.integers(0, len(R.ROUTES)))]] = 1.0
            x[:, R.ANG_GEOM_COL] = rng.uniform(20, 170, size=W)
            x[-1, vcol] = 1.0
        z = normalize_masked(x, weights["norm.mean"].astype(np.float64),
                             weights["norm.std"].astype(np.float64), vcol)
        with torch.no_grad():
            zt = torch.from_numpy(z)[None]
            if is_rec:
                lc, ls, lp = model(zt)
                tp = np.concatenate([F.softmax(lc, 1)[0].numpy(), F.softmax(ls, 1)[0].numpy(),
                                     F.softmax(lp, 1)[0].numpy()])
                o = R.rec_forward(Wn, model_arch, x)
                npv = np.concatenate([o["class_probs"], o["side_probs"], o["posture_probs"]])
            else:
                tp = model(zt, torch.tensor([float(x[-1, R.ANG_GEOM_COL])]))[0].numpy()
                npv = R.angle_forward(Wn, model_arch, x)
        worst = max(worst, float(np.abs(tp - npv).max()))
    return worst
