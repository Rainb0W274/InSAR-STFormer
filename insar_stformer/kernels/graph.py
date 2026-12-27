"""Deterministic, single-origin graphs on historical pixel centres only."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def neighbors(h: dict, latitude: float) -> dict:
    """Get disjoint sorted neighbor bands and within-block relabelings for one core.

    Each entry contains indices and lengths in km [history node, neighbour].
    Ties within micrometre rounding are resolved by native ID.
    """
    ids, groups = h["ids"], h["group"]
    n = len(ids)
    xy = np.column_stack((h["lon"] * np.cos(np.deg2rad(latitude)), h["lat"]))
    if (n < 57 or np.any(np.diff(ids) <= 0) or xy.shape != (n, 2)
            or groups.shape != (n,) or not np.isfinite(xy).all()):
        raise ValueError("Insufficient or unordered historical sites")
    xy = (xy - xy[0]) * (6371.0088 * np.pi/180)
    tree = cKDTree(xy)
    d, ix = tree.query(xy, k=min(n, 81), workers=1)
    d = np.round(d, 9)
    if np.any(d[:, 1] == 0):
        raise ValueError("Duplicate geographic center")
    order = np.lexsort((ids[ix], d), axis=1)[:, 1:57]
    idx = np.take_along_axis(ix, order, axis=1).astype(np.int64)
    dist = np.take_along_axis(d, order, axis=1)
    if n > 81:
        for j in np.flatnonzero(dist[:, -1] == d[:, -1]):
            all_d = np.round(np.linalg.norm(xy - xy[j], axis=1), 9)
            idx[j] = np.lexsort((ids, all_d))[1:57]
            dist[j] = all_d[idx[j]]
    near = idx[:, :8], dist[:, :8]
    graphs = dict(near=near, wide=(idx[:, :32], dist[:, :32]), far=(idx[:, 48:], dist[:, 48:]))
    for seed in (139, 274):
        rng = np.random.default_rng(seed)
        perm = np.arange(n)
        for b in np.unique(groups):
            nodes = np.flatnonzero(groups == b)
            perm[nodes] = rng.permutation(nodes)
        graphs["shuffle"+str(seed)] = (np.argsort(perm)[near[0][perm]], near[1][perm])
    for i, d in graphs.values():
        if i.shape != d.shape or np.any(i == np.arange(n)[:, None]) or np.any(d <= 0):
            raise ValueError("Invalid graph")
        i.setflags(write=False)
        d.setflags(write=False)
    return graphs


_K = 8
_KM_PER_DEG = 6371.0088 * np.pi / 180


def _spacing(axis: np.ndarray, coord: np.ndarray) -> float:
    """Infer the signed angular increment even if entire grid lines are absent."""
    i, j = axis.argmin(), axis.argmax()
    step = 0.0
    if axis[j] != axis[i]:
        step = (coord[j] - coord[i]) / (axis[j] - axis[i])
        if step == 0.0:
            raise ValueError("Duplicate pixel centers")
    if not np.allclose(coord, coord[i] + step * (axis - axis[i]), atol=1e-11, rtol=0):
        raise ValueError("Coordinates must form a regular geographic grid")
    return float(step)


def _geometry(h: dict, latitude: float) -> tuple[np.ndarray, ...]:
    """Build a padded lookup so off-grid offsets hit the same sentinel as holes."""
    ids, rows, cols = (np.asarray(h[key]) for key in ("ids", "rows", "cols"))
    lat, lon = (np.asarray(h[key], dtype=np.float64) for key in ("lat", "lon"))
    n = ids.size
    if (n <= _K or not -90 < latitude < 90
            or any(a.shape != (n,) for a in (ids, rows, cols, lat, lon))
            or any(a.dtype.kind not in "iu" for a in (ids, rows, cols))
            or np.any(ids[1:] <= ids[:-1]) or not np.isfinite(lat).all()
            or not np.isfinite(lon).all()):
        raise ValueError("Invalid history geometry, order or size")
    row = (rows - rows.min()).astype(np.int64)
    col = (cols - cols.min()).astype(np.int64)
    height, width = int(row.max()) + 1, int(col.max()) + 1
    dy = _spacing(row, lat) * _KM_PER_DEG
    dx = _spacing(col, lon) * _KM_PER_DEG * np.cos(np.deg2rad(latitude))
    stride = 3 * width - 2
    lookup = np.full((3 * height - 2) * stride, -1, dtype=np.int64)
    centers = (row + height - 1) * stride + col + width - 1
    if np.any(centers[1:] <= centers[:-1]):
        raise ValueError("Duplicate or unordered pixel centers")
    lookup[centers] = np.arange(n)

    # Canonical half-plane. Each offset represents both signs, with no self slot.
    dr, dc = np.mgrid[0:height, 1-width:width]
    keep = (dr > 0) | (dc > 0)
    dr, dc = dr[keep], dc[keep]
    km = np.round(np.hypot(dr * dy, dc * dx), 9)
    if np.any(km <= 0):
        raise ValueError("Degenerate grid spacing")
    return lookup, centers, dr * stride + dc, km


def _slots(lookup: np.ndarray, centers: np.ndarray, offsets: np.ndarray, km: np.ndarray,
           radius: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Select in increasing radial error, then increasing (dr, dc) order."""
    n = len(centers)
    count = np.zeros(n, dtype=np.int64)
    active = np.arange(n)
    plus = np.empty((n, _K), dtype=np.int64)
    minus = np.empty_like(plus)
    lengths = np.empty((n, _K), dtype=np.float64)
    # Stable order preserves the row-major canonical offset order at ties.
    for j in np.argsort(np.round(np.abs(km - radius), 9), kind="stable"):
        pos = centers[active]
        a = lookup[pos + offsets[j]]
        b = lookup[pos - offsets[j]]
        valid = (a >= 0) | (b >= 0)
        i = active[valid]
        slot = count[i]
        # A singleton is used for either sign, independently of history values.
        plus[i, slot] = np.where(a >= 0, a, b)[valid]
        minus[i, slot] = np.where(b >= 0, b, a)[valid]
        lengths[i, slot] = km[j]
        count[i] += 1
        active = active[count[active] < _K]
        if not active.size:
            return plus, minus, lengths
    raise ValueError("Fewer than eight distinct nonself direction pairs")


def ring(h: dict, latitude: float) -> tuple[np.ndarray, np.ndarray]:
    """Return 4 km indices and distances [site,8] in km, with the original draw order."""
    geometry = _geometry(h, latitude)
    rng = np.random.default_rng(139)
    # The frozen generator sampled the 2 km radius before the 4 km radius.
    # Later radii and other random streams did not enter the selected graph.
    for radius in (2, 4):
        plus, minus, km = _slots(*geometry, radius)
        idx = np.where(rng.integers(2, size=km.shape), plus, minus)
    idx.setflags(write=False)
    km.setflags(write=False)
    return idx, km
