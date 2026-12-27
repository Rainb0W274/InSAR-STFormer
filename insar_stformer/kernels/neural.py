"""Paired one-hop InSAR-STFormer arms on complete, single-origin graphs in millimetres."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import torch
from torch import Tensor, nn
from torch.nn import functional as F

from . import linear
from .model import InSARSTFormer


VARIANTS = ("off", "self", "near", "shuffle139", "shuffle274", "far",
            "coords_off", "coords_near")
SEEDS = (42, 123, 2026)
ARMS = (*VARIANTS, "selfkm.g25.1111", "selfkm.all.1111", "real.g25.1111", "Z")
_K = 8
STEPS = 96


class _Batch(NamedTuple):
    x: Tensor
    coords: Tensor
    lag: Tensor
    distance: Tensor
    indices: Tensor
    active: Tensor


def _model(variant: str, seed: int, device: str) -> InSARSTFormer:
    if variant not in VARIANTS or type(seed) is not int or seed not in SEEDS:
        raise ValueError("Unregistered InSAR-STFormer variant or seed")
    torch.use_deterministic_algorithms(True)
    torch.set_float32_matmul_precision("highest")
    torch.manual_seed(seed)
    return InSARSTFormer().to(device)


def _identity(h: dict) -> tuple[str, str, str]:
    return tuple(str(h[k]) for k in ("source", "version", "component"))


def _check(h: dict, identity: tuple[str, str, str]) -> None:
    ids = h["ids"]
    n = len(ids)
    if ("y" in h or "supervision" in h or _identity(h) != identity
            or ids.shape != (n,) or n <= _K
            or not np.issubdtype(ids.dtype, np.integer) or np.any(ids[1:] <= ids[:-1])
            or h["x"].shape != (n, 8) or h["lat"].shape != (n,) or h["lon"].shape != (n,)
            or not all(np.isfinite(h[k]).all() for k in ("x", "lon", "lat"))):
        raise ValueError("Invalid history identity, row order, shape or values")


def _scale(histories: list[dict]) -> dict:
    # No target, supervision mask or validation window is supplied here.
    stats = {}
    for key in ("x", "lon", "lat"):
        a = np.concatenate([h[key] for h in histories]).astype(np.float64, copy=False)
        mu, sd = float(a.mean()), float(a.std())
        if not np.isfinite([mu, sd]).all():
            raise ValueError("Nonfinite input transform")
        stats[key] = (mu, sd if sd > 0 else 1.0)
    return stats


def _batch(h: dict, stats: dict, variant: str, device: str) -> _Batch:
    n = len(h["ids"])
    rows = np.arange(n)[:, None]
    kind = variant.removeprefix("coords_")
    if kind in ("self", "off"):
        # Match the shape and dropout stream of the real graph, including off.
        ix = np.broadcast_to(rows, (n, _K)).copy()
        km = np.zeros_like(ix, dtype=np.float64)
    else:
        ix, km = h["graphs"][kind]
        if (ix.shape != (n, _K) or ix.dtype != np.int64 or km.shape != ix.shape
                or (ix < 0).any() or (ix >= n).any() or (ix == rows).any()
                or (np.diff(np.sort(ix, axis=1), axis=1) == 0).any()
                or not np.isfinite(km).all() or (km <= 0).any()):
            raise ValueError("Invalid single-window neighbour graph")

    def scaled(key: str) -> np.ndarray:
        mu, sd = stats[key]
        return (h[key].astype(np.float64, copy=False) - mu) / sd

    xy = np.zeros((n, 2))
    if variant.startswith("coords_"):
        xy = np.column_stack((scaled("lon"), scaled("lat")))
    s = torch.arange(8, device=device)
    return _Batch(
        torch.tensor(scaled("x")[:, :, None], dtype=torch.float32, device=device),
        torch.tensor(xy, dtype=torch.float32, device=device),
        (s[:, None] - s).abs() / 7,
        torch.tensor(km, dtype=torch.float32, device=device),
        torch.tensor(ix, dtype=torch.long, device=device),
        torch.full(ix.shape, kind != "off", dtype=torch.bool, device=device),
    )


def _target(h: dict, labels: dict, device: str) -> tuple[Tensor, Tensor]:
    y, ok = labels["y"], labels["supervision"]
    n = len(h["ids"])
    if (_identity(h) != _identity(labels) or str(h["origin"]) != str(labels["origin"])
            or not np.array_equal(h["ids"], labels["ids"])
            or y.shape != (n, 4) or ok.shape != (n,) or ok.dtype != np.bool_
            or not ok.any() or not np.isfinite(y[ok]).all() or not np.isnan(y[~ok]).all()):
        raise ValueError("Misaligned or invalid training labels")
    return (torch.tensor(np.flatnonzero(ok), dtype=torch.long, device=device),
            torch.tensor(y[ok], dtype=torch.float32, device=device))


def _forecast(model: InSARSTFormer, batch: _Batch, stats: dict) -> Tensor:
    mu, sd = stats["x"]
    return model(*batch) * sd + mu


def _membership(h: dict, device: str) -> Tensor:
    """Small dense matrix avoids repeated-index scatter during backpropagation."""
    keys, inv = np.unique(h["group"], return_inverse=True)
    matrix = np.zeros((len(inv), len(keys)), dtype=np.float32)
    matrix[np.arange(len(inv)), inv] = 1
    return torch.as_tensor(matrix, device=device)


def _center(p: Tensor, members: Tensor) -> Tensor:
    # Include all historical rows, even in blocks without supervised targets.
    return p - members @ ((members.T @ p) / members.sum(0)[:, None])


def _local_target(h: dict, labels: dict, device: str) -> tuple[Tensor, Tensor]:
    """Supervised block means apply only to the training loss."""
    rows, _ = _target(h, labels, device)
    keys, inv = np.unique(h["group"], return_inverse=True)
    ok = labels["supervision"]
    y, block = labels["y"][ok], inv[ok]
    delta = y - linear._means(y, block, len(keys))[block]
    return rows, torch.as_tensor(delta, dtype=torch.float32, device=device)


def _variant(arm: str) -> str:
    """The real ring reuses attention with graph slots supplied by _item."""
    if arm not in ARMS:
        raise ValueError("Unregistered arm")
    if arm in VARIANTS:
        return arm
    return "near" if arm == "real.g25.1111" else "self"


def _item(h: dict, arm: str) -> dict:
    if arm in VARIANTS:
        return h
    # All four residual branches center inputs and losses. Only the global
    # branch uses a single group. Z uses no neighbor information whatsoever.
    group = (np.zeros(len(h["ids"]), dtype=np.int64) if arm == "selfkm.all.1111"
             else np.unique(h["group"], return_inverse=True)[1])
    dx = linear._blocks(dict(h, group=group))[1]
    graphs = {} if arm == "Z" else {"near": h["graphs"]["km4_139"]}
    return dict(h, group=group, x=dx, graphs=graphs)


def _inputs(item: dict, stats: dict, arm: str, device: str) -> _Batch:
    batch = _batch(item, stats, _variant(arm), device)
    if arm.startswith("selfkm."):
        # Keep the real distances but substitute eight copies of the receiver.
        km = item["graphs"]["near"][1]
        batch = batch._replace(distance=torch.tensor(km, dtype=torch.float32, device=device))
    return batch


def fit(train: list, arm: str, seed: int, device: str) -> dict:
    """Fit one fresh arm on a prefix checked by engine.fit, with no early stopping.

    One [site,8] graph per update. Supervision selects only [site,4] loss
    targets in mm. Return parameters and a trace without serializing either.
    """
    variant = _variant(arm)
    items = [_item(h, arm) for h, _ in train]
    stats = _scale(items)
    local = arm not in VARIANTS
    if local:
        stats = {"x": stats["x"]}
    model = _model(variant, seed, device)
    batches = [_inputs(item, stats, arm, device) for item in items]
    members = [_membership(item, device) for item in items] if local else []
    target = _local_target if local else _target
    targets = [target(item, lab, device) for item, (_, lab) in zip(items, train, strict=True)]
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001, weight_decay=0.01)
    losses = []
    model.train()
    # Both frozen annual prefixes divide 96 exactly.
    for step in range(STEPS):
        j = step % len(batches)
        rows, truth = targets[j]
        optimizer.zero_grad(set_to_none=True)
        pred = _forecast(model, batches[j], stats)
        if local:
            pred = _center(pred, members[j])
        pred = pred.index_select(0, rows)
        loss = F.smooth_l1_loss(pred, truth) + F.smooth_l1_loss(pred.sum(1), truth.sum(1))
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1., error_if_nonfinite=True)
        optimizer.step()
        losses.append(loss.item())
    if not np.isfinite(losses).all():
        raise ValueError("Nonfinite training loss")
    weights = {k: v.detach().to("cpu", copy=True) for k, v in model.state_dict().items()}
    return dict(arm=arm, seed=seed, stats=stats, losses=tuple(losses), weights=weights)


@torch.inference_mode()
def predict(state: dict, h: dict, device: str) -> np.ndarray:
    """Unprojected [site,4] mm on a single checked history for one seed."""
    arm = state["arm"]
    model = _model(_variant(arm), state["seed"], device)
    model.load_state_dict(state["weights"], strict=True)
    model.eval()
    batch = _inputs(_item(h, arm), state["stats"], arm, device)
    return _forecast(model, batch, state["stats"]).cpu().numpy().astype(np.float64)
