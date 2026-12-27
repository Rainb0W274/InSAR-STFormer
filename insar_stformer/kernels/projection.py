"""Forecast-time component projections on all observed histories in mm."""
from __future__ import annotations

import numpy as np

from .linear import mean


def block(z: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Repeat the block means in site order, with axes [run,site,step]."""
    return np.stack([mean(v, g) for v in z])


def mix(h: np.ndarray, v: np.ndarray, g: np.ndarray) -> np.ndarray:
    """Add half the within-block difference, retaining the anchor block means."""
    delta = v - h
    return h + .5 * (delta - block(delta, g))


def check(condition, error: str) -> None:
    if not condition:
        raise ValueError(error)


def close(a, b) -> None:
    np.testing.assert_allclose(a, b, rtol=0, atol=1e-9)


def split(x: np.ndarray, g: np.ndarray) -> tuple:
    """J, M, C of finite [seed, site, period] on exactly the supplied support."""
    check(x.ndim == 3 and g.ndim == 1 and len(g) == x.shape[1] and g.dtype.kind in "iu"
          and len(g) and g.min() >= 0 and np.isfinite(x).all(), "Projection support")
    _, idx, n = np.unique(g, return_inverse=True, return_counts=True)
    j = np.broadcast_to(x.mean(1, keepdims=True), x.shape)
    b = np.empty_like(x, dtype=float)
    for i, v in enumerate(x):
        b[i] = np.column_stack([np.bincount(idx, weights=u) / n for u in v.T])[idx]
    return j, b-j, x-b


def components(h: np.ndarray, q: np.ndarray, z: np.ndarray, g: np.ndarray) -> tuple:
    """Anchor H and forecast-time J(Q−H), M(z−H), C(z−H). Never select sites by y."""
    check(q.shape == h.shape == (len(g), 4) and z.shape == (3, len(g), 4)
          and all(np.isfinite(v).all() for v in (h, q, z)), "Component shape")
    x = np.broadcast_to(h, z.shape)
    _, between, within = split(z-x, g)
    a = np.broadcast_to((q-h).mean(0), z.shape)
    return x, a, between, within


def corners(parts: tuple, g: np.ndarray, l: np.ndarray, r: np.ndarray) -> dict:
    """Two paths from L to G, with an additional ridge control. l and r are raw."""
    h, a, b, c = parts
    check(l.shape == h.shape and r.shape == h.shape[1:], "Local branch shape")
    local = h + .5*split(l-h, g)[2]
    ridge = h + .5*split(r-h, g)[2]
    full = h + 0.*a + .5*b + .5*c
    delta = full-local
    j, m, v = split(delta, g)
    close(j, 0.)
    close(m, .5*b)
    close(v, .5*split(h+c-l, g)[2])
    return dict(H=h, L=local, LM=local+.5*b, LC=h+.5*c, G=full, R=ridge, RM=ridge+.5*b)
