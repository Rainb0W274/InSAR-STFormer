"""Frozen InSAR-STFormer: one temporal layer, one-hop spatial attention and a trend head."""
from __future__ import annotations

import math

import torch
from torch import Tensor, nn
from torch.nn import functional as F


def _lin3d(fn: nn.Module, x: Tensor) -> Tensor:
    """Use the original flattened linear map for every token."""
    *lead, din = x.shape
    return fn(x.reshape(-1, din)).reshape(*lead, -1)


class DualPositionalEncoding(nn.Module):
    """Learned position and a projection of scaled coordinates or two zeros."""

    def __init__(self, d_model: int) -> None:
        super().__init__()
        self.time_embed = nn.Parameter(torch.randn(200, d_model) * 0.02)
        self.spatial_proj = nn.Linear(2, d_model)

    def forward(self, x: Tensor, coords: Tensor) -> Tensor:
        time_enc = self.time_embed[:x.shape[1]].unsqueeze(0)
        space_enc = self.spatial_proj(coords).unsqueeze(1)
        return x + time_enc + space_enc


class SpatioTemporalAttention(nn.Module):
    """Separate two-head attention across eight times and eight graph slots."""

    def __init__(self, d_model: int) -> None:
        super().__init__()
        self.nhead = 2
        self.d_k = d_model // self.nhead
        self.K = 8
        self.temporal_qkv = nn.Linear(d_model, 3 * d_model)
        self.temporal_out = nn.Linear(d_model, d_model)
        self.temporal_norm = nn.LayerNorm(d_model)
        self.temporal_drop = nn.Dropout(0.1)

        self.spatial_qkv = nn.Linear(d_model, 3 * d_model)
        self.spatial_out = nn.Linear(d_model, d_model)
        self.spatial_norm = nn.LayerNorm(d_model)
        self.spatial_drop = nn.Dropout(0.1)

        self.lambda_st = nn.Parameter(torch.tensor(1.0))
        self.alpha = nn.Parameter(torch.tensor(0.2))
        self.beta = nn.Parameter(torch.tensor(0.05))

        # The original code initialized then bypassed cross-cluster attention.
        # Preserve those three initializations for exact paired random streams.
        nn.Linear(d_model, 3 * d_model)
        nn.Linear(d_model, d_model)
        nn.Linear(2 * d_model, d_model)

        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 4),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(d_model * 4, d_model),
        )
        self.norm_ffn = nn.LayerNorm(d_model)

    def forward(self, x: Tensor, temporal_dist: Tensor, spatial_dist_knn: Tensor,
                spatial_idx: Tensor, neighbor_mask: Tensor) -> Tensor:
        N, T, D = x.shape
        qkv = _lin3d(self.temporal_qkv, x).reshape(N, T, 3, self.nhead, self.d_k)
        q, k, v = qkv.unbind(2)
        q = q.transpose(1, 2)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)

        scores_t = torch.matmul(q, k.transpose(-2, -1)) / math.sqrt(self.d_k)
        time_bias = self.lambda_st * self.beta * temporal_dist.unsqueeze(0).unsqueeze(0)
        scores_t = scores_t - time_bias

        attn_t = F.softmax(scores_t, dim=-1)
        attn_t = self.temporal_drop(attn_t)
        out_t = torch.matmul(attn_t, v)
        out_t = out_t.transpose(1, 2).reshape(N, T, D)
        out_t = _lin3d(self.temporal_out, out_t)
        x = self.temporal_norm(x + out_t)

        outputs = []
        for t in range(T):
            x_t = x[:, t]
            safe_idx = spatial_idx.clamp(min=0)
            neighbors = x_t[safe_idx]

            qkv_c = self.spatial_qkv(x_t)
            q_c, _, _ = qkv_c.chunk(3, dim=-1)
            q_c = q_c.reshape(N, self.nhead, self.d_k)

            qkv_n = _lin3d(self.spatial_qkv, neighbors)
            _, k_n, v_n = qkv_n.chunk(3, dim=-1)
            k_n = k_n.reshape(N, self.K, self.nhead, self.d_k).transpose(1, 2)
            v_n = v_n.reshape(N, self.K, self.nhead, self.d_k).transpose(1, 2)

            scores = torch.matmul(
                q_c.unsqueeze(2), k_n.transpose(-2, -1)
            ).squeeze(2) / math.sqrt(self.d_k)

            space_bias = self.lambda_st * self.alpha * spatial_dist_knn.unsqueeze(1)
            scores = scores - space_bias

            nm = neighbor_mask.unsqueeze(1)
            scores = scores.masked_fill(~nm, -1e9)

            attn = F.softmax(scores, dim=-1)

            attn = attn.masked_fill(~nm, 0.0)

            attn = self.spatial_drop(attn)
            out = torch.matmul(attn.unsqueeze(2), v_n).squeeze(2)
            out = out.transpose(1, 2).reshape(N, D)
            out = self.spatial_norm(x_t + self.spatial_out(out))
            outputs.append(out)

        x = torch.stack(outputs, dim=1)


        x = self.norm_ffn(x + _lin3d(self.ffn, x))
        return x


class InSARSTFormer(nn.Module):
    """Map standardized [site,8,1] histories to four standardized increments."""

    def __init__(self) -> None:
        super().__init__()
        d_model = 16
        self.input_embed = nn.Linear(1, d_model)
        self.pos_encoder = DualPositionalEncoding(d_model)
        self.layers = nn.ModuleList([SpatioTemporalAttention(d_model)])
        self.norm = nn.LayerNorm(d_model)
        self.output_head = nn.Sequential(
            nn.Linear(d_model * 8, d_model),
            nn.GELU(),
            nn.Linear(d_model, 4),
        )
        # Initialized before trend_proj in the original, inactive for all arms.
        self.out_ctx_proj = nn.Linear(d_model, d_model)
        self.trend_proj = nn.Linear(8, 4)

    def forward(self, x: Tensor, coords: Tensor, temporal_dist: Tensor,
                spatial_dist_knn: Tensor, spatial_idx: Tensor, neighbor_mask: Tensor) -> Tensor:
        trend = self.trend_proj(x[:, :, 0])
        x = self.pos_encoder(_lin3d(self.input_embed, x), coords)
        x = self.layers[0](x, temporal_dist, spatial_dist_knn, spatial_idx, neighbor_mask)
        x = self.norm(x)
        residual = self.output_head(x.reshape(len(x), -1))
        return residual + trend
