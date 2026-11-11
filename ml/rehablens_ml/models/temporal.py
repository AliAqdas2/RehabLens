"""Chain-conditioned temporal angle regressor with uncertainty outputs."""

from __future__ import annotations

from typing import Any

import torch
import torch.nn as nn


class TemporalAngleRegressor(nn.Module):
    """
    Causal-ish 1D CNN over pose windows + chain/side/posture embeddings.

    Outputs:
      - mu: point estimate (degrees)
      - log_lo / log_hi: softplus-parameterized half-widths for asymmetric interval
    """

    def __init__(
        self,
        n_features: int = 13,
        hidden: int = 64,
        emb_dim: int = 8,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.n_features = n_features
        self.chain_emb = nn.Embedding(2, emb_dim)
        self.side_emb = nn.Embedding(2, emb_dim)
        self.posture_emb = nn.Embedding(3, emb_dim)
        self.conv = nn.Sequential(
            nn.Conv1d(n_features, hidden, kernel_size=3, padding=0),
            nn.ReLU(),
            nn.Conv1d(hidden, hidden, kernel_size=3, padding=0),
            nn.ReLU(),
        )
        self.head = nn.Sequential(
            nn.Linear(hidden + 3 * emb_dim, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 3),
        )

    def forward(
        self,
        features: torch.Tensor,
        chain_id: torch.Tensor,
        side_id: torch.Tensor,
        posture_id: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        """
        Parameters
        ----------
        features:
            (B, T, F) pose window.
        """
        # Left-pad for approximate causal conv (no future frames).
        x = features.transpose(1, 2)  # (B, F, T)
        x = torch.nn.functional.pad(x, (2, 0))
        x = self.conv[0](x)
        x = self.conv[1](x)
        x = torch.nn.functional.pad(x, (2, 0))
        x = self.conv[2](x)
        x = self.conv[3](x)
        h = x[:, :, -1]
        context = torch.cat(
            [
                self.chain_emb(chain_id.clamp(0, 1)),
                self.side_emb(side_id.clamp(0, 1)),
                self.posture_emb(posture_id.clamp(0, 2)),
            ],
            dim=-1,
        )
        out = self.head(torch.cat([h, context], dim=-1))
        mu = out[:, 0]
        lo = torch.nn.functional.softplus(out[:, 1]) + 0.5
        hi = torch.nn.functional.softplus(out[:, 2]) + 0.5
        return mu, lo, hi

    def count_parameters(self) -> int:
        return int(sum(p.numel() for p in self.parameters() if p.requires_grad))


def build_temporal_model(config: dict[str, Any] | None = None) -> TemporalAngleRegressor:
    config = config or {}
    return TemporalAngleRegressor(
        n_features=int(config.get("n_features", 13)),
        hidden=int(config.get("hidden", 64)),
        emb_dim=int(config.get("emb_dim", 8)),
        dropout=float(config.get("dropout", 0.1)),
    )
