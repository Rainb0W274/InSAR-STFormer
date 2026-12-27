"""Registered per-source controls. All features are built from one complete history at a time."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy import sparse
from sklearn.ensemble import HistGradientBoostingRegressor

_GRAPH = {"near": 8, "shuffle139": 8, "shuffle274": 8, "far": 8, "wide": 32}
_AUGMENT = ("self", *_GRAPH, "smooth", "clean", "smooth139", "clean139", "smooth274", "clean274")
_RESIDUAL = ("self", "near", "shuffle139", "shuffle274")
_PAIR = tuple[dict, dict]


@dataclass(frozen=True)
class _Ridge:
    mean: np.ndarray
    scale: np.ndarray
    coef: np.ndarray

    def __call__(self, x: np.ndarray) -> np.ndarray:
        return self.coef[0] + ((x - self.mean) / self.scale) @ self.coef[1:]


def _ridge(x: np.ndarray, y: np.ndarray) -> _Ridge:
    """Standardize on all historical rows. Apply target eligibility only in the loss."""
    if not np.isfinite(x).all() or y.shape != (len(x), 4):
        raise ValueError("Invalid ridge data")
    ok = np.isfinite(y).all(axis=1)
    if not ok.any() or not np.isnan(y[~ok]).all():
        raise ValueError("Missing supervision or partial target")
    mean, scale = x.mean(axis=0), x.std(axis=0)
    scale[scale < 1e-10] = 1.0
    design = np.column_stack((np.ones(len(x)), (x - mean) / scale))[ok]
    penalty = 0.1 * len(design) * np.eye(design.shape[1])
    penalty[0, 0] = 0.0
    coef = np.linalg.solve(design.T @ design + penalty, design.T @ y[ok])
    return _Ridge(mean, scale, coef)


def _trees(x: np.ndarray, y: np.ndarray) -> tuple[HistGradientBoostingRegressor, ...]:
    """Fit four independent heads with full-history binning and zero weight for missing Y."""
    ok = np.isfinite(y).all(axis=1)
    # sklearn requires finite targets, even for zero-weight samples. Leave original Y untouched.
    finite = np.where(ok[:, None], y, y[ok].mean(axis=0))
    return tuple(
        HistGradientBoostingRegressor(
            loss="squared_error", max_iter=64, max_leaf_nodes=15, min_samples_leaf=50,
            learning_rate=0.08, l2_regularization=1.0, early_stopping=False, random_state=43
        ).fit(x, col, sample_weight=ok.astype(float))
        for col in finite.T
    )


def _identity(d: dict) -> tuple[str, ...]:
    return tuple(str(d[k]) for k in ("source", "version", "component"))


def _check_history(h: dict) -> None:
    ids = h["ids"]
    n = len(ids)
    if (ids.shape != (n,) or ids.dtype.kind != "i" or n < 33 or (np.diff(ids) <= 0).any()
            or h["group"].shape != (n,) or h["group"].dtype.kind not in "iu"
            or h["x"].shape != (n, 8) or not np.isfinite(h["x"]).all()):
        raise ValueError("Invalid site order, block labels or history")
    for name, k in _GRAPH.items():
        idx, dist = h["graphs"][name]
        if (idx.shape != (n, k) or idx.dtype.kind not in "iu" or idx.min() < 0 or idx.max() >= n
                or dist.shape != idx.shape or not np.isfinite(dist).all() or (dist < 0).any()
                or (idx == np.arange(n)[:, None]).any()
                or (np.diff(np.sort(idx, axis=1), axis=1) == 0).any()):
            raise ValueError("Invalid neighbors for " + name)


def _operator(idx: np.ndarray) -> sparse.csr_matrix:
    n, k = idx.shape
    return sparse.csr_matrix(
        (np.full(n * k, 1.0 / k), idx.ravel(), np.arange(n + 1) * k), shape=(n, n)
    )


def _messages(h: dict) -> dict[str, np.ndarray]:
    """Equal weights. The inner smoothing always uses the original near graph."""
    x = h["x"]
    ops = {k: _operator(h["graphs"][k][0]) for k in _GRAPH}
    msg = {"self": x, **{k: op @ x for k, op in ops.items()}}
    mix = (sparse.eye(len(x), format="csr") + ops["near"]) * 0.5
    for suffix, name in [("", "near"), ("139", "shuffle139"), ("274", "shuffle274")]:
        mat = ops[name] @ mix
        msg["smooth" + suffix] = mat @ x
        mat.setdiag(0.0)
        mat.eliminate_zeros()
        msg["clean" + suffix] = (mat @ x) / np.asarray(mat.sum(axis=1))
    return msg


def _means(x: np.ndarray, block: np.ndarray, n: int) -> np.ndarray:
    """Retain a row for every block, including blocks with no supervised targets."""
    count = np.bincount(block, minlength=n)[:, None]
    sums = np.column_stack([np.bincount(block, weights=c, minlength=n) for c in x.T])
    return np.divide(sums, count, out=np.full_like(sums, np.nan), where=count != 0)


def _blocks(h: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    keys, inv = np.unique(h["group"], return_inverse=True)
    common = _means(h["x"], inv, len(keys))
    return common, h["x"] - common[inv], inv


def _local(train: Sequence[_PAIR]) -> tuple[_Ridge, _Ridge]:
    rows = []
    for h, labels in train:
        gx, dx, inv = _blocks(h)
        y, ok = labels["y"], labels["supervision"]
        gy = _means(y[ok], inv[ok], len(gx))
        rows.append((gx, gy, dx, y - gy[inv]))
    a, b, c, d = (np.vstack(col) for col in zip(*rows, strict=True))
    return _ridge(a, b), _ridge(c, d)


def _forward(train: Sequence[_PAIR]) -> np.ndarray:
    """Error at each origin after the first, using strictly earlier, mature training years."""
    errors = []
    for i in range(1, len(train)):
        prefix_x = np.vstack([h["x"] for h, _ in train[:i]])
        prefix_y = np.vstack([lab["y"] for _, lab in train[:i]])
        h, lab = train[i]
        errors.append(lab["y"] - _ridge(prefix_x, prefix_y)(h["x"]))
    return np.vstack(errors)


@dataclass(frozen=True)
class Baselines:
    """One fitted archive version. No validation values or mutable graph cache."""
    identity: tuple[str, ...]
    direct: _Ridge
    common: _Ridge
    local: _Ridge
    trees: tuple[HistGradientBoostingRegressor, ...]
    augmented: dict[str, _Ridge]
    correction: dict[str, _Ridge]


def fit(train: Sequence[_PAIR]) -> Baselines:
    """Fit all controls on the registered training prefix. The caller checks alignment.

    Each pair supplies one complete [site, 8] history and [site, 4] targets in mm.
    Graphs and block transformations precede pooling across eligible training years.
    """
    identity = _identity(train[0][0])
    msgs = [_messages(h) for h, _ in train]
    x = np.vstack([h["x"] for h, _ in train])
    y = np.vstack([lab["y"] for _, lab in train])
    common, local = _local(train)
    errors = _forward(train)
    augmented = {
        k: _ridge(np.column_stack((x, np.vstack([m[k] for m in msgs]))), y)
        for k in _AUGMENT
    }
    correction = {
        k: _ridge(np.vstack([m[k] for m in msgs[1:]]), errors)
        for k in _RESIDUAL
    }
    return Baselines(identity, _ridge(x, y), common, local, _trees(x, y), augmented, correction)


def mean(z: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Expand each non-empty block mean back to all supplied rows."""
    counts = np.bincount(g)[g, None]
    return np.column_stack([np.bincount(g, weights=c)[g] for c in z.T])/counts


def local_fit(train: Sequence[_PAIR]) -> np.ndarray:
    """Equal-origin centered ridge. The scalar history scale sees all training sites."""
    folds = []
    for h, lab in train:
        _, dx, i = _blocks(h)
        mask = lab["supervision"]
        y = lab["y"][mask]
        dy = y - mean(y, i[mask])
        folds.append((dx, mask, dy))
    sd = float(np.vstack([x for x, _, _ in folds]).std()) or 1.
    gram = .1 * np.eye(8)
    xy = np.zeros((8, 4))
    for x, ok, y in folds:
        a = x[ok] / sd
        norm = len(y) * len(folds)
        gram += a.T @ a / norm
        xy += a.T @ y / norm
    return np.linalg.solve(gram, xy) / sd


def predict_linear(h: dict, group: np.ndarray, beta: np.ndarray) -> np.ndarray:
    """Return the unprojected local ridge [site,4] in mm and verify linearity."""
    x = h["x"]
    pred = (x - mean(x, group)) @ beta
    np.testing.assert_allclose(pred - mean(pred, group), (x - mean(x, group)) @ beta,
                               atol=1e-9, rtol=0)
    return pred


def design(h: dict) -> np.ndarray:
    """Concatenate each history and the leave-one-out block history, both in mm."""
    x = h["x"]
    means = np.empty_like(x, dtype=float)
    for key in np.unique(h["group"]):
        ix = np.flatnonzero(h["group"] == key)
        if len(ix) < 9:
            raise ValueError("Insufficient within-block history")
        means[ix] = (x[ix].sum(axis=0) - x[ix]) / (len(ix) - 1)
    return np.column_stack((x, means))
