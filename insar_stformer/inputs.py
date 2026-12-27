"""One registered interval at a time. Execution order belongs to the experiment driver."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .meta import need
from .native import plans, storage
from .native.plans import support

__all__ = ["read", "support"]


def read(entry: dict, path: Path | None, role: str, origin: str, kind: str,
         held_ids: np.ndarray | None = None) -> dict:
    """Read a core history or its corresponding target on the locked calendar.

    Supply the exact product and its verified absolute file path, or a synthetic
    entry and None. Histories include all sites with complete historical support
    and x [site,8] in mm. Only label reads accept the sealed historical IDs.
    They keep every row and return y [site,4] in mm plus a supervision mask.
    Invalid metadata, axes or IDs raise ValueError. The caller enforces stage
    order and must bind label IDs to the actual history or prediction seal.
    """
    p = plans.locked(entry)
    req = support(p, role, origin, kind)
    geo = plans._geometry(p)
    ids = geo["ids"]
    if kind == "history":
        need(held_ids is None, "History eligibility cannot use supplied site IDs")
    else:
        need(type(held_ids) is np.ndarray and held_ids.ndim == 1
             and held_ids.dtype == np.int64 and len(held_ids) > 0
             and np.all(held_ids[1:] > held_ids[:-1]), "Invalid sealed history IDs")
        selected = held_ids.copy()
        take = np.searchsorted(ids, selected)
        need(np.all(take < len(ids)) and np.array_equal(ids[take], selected),
             "ID not in the locked core")

    z, gaps = storage._load(p, path, req)
    dates = p["dates"][req["first"]:req["last"] + 1]
    n = len(dates)
    r, stop, c, end = p["core"]
    need(z.shape == (n, stop - r, end - c) and gaps.shape == z[1:].shape,
         "Shifted native axes")
    values = z.reshape(n, -1).astype(np.float64)
    flags = gaps.reshape(n - 1, -1)
    if kind == "label":
        values, flags = values[:, take], flags[:, take]
    ok, delta = plans.split_values(np.array(list(map(plans.day, dates))), values, flags,
                                   np.array(list(map(plans.day, req["ticks"]))))
    result = dict(source=p["name"], origin=origin, version=p["version"],
                  component=p["area"]["component"])
    if kind == "history":
        result.update({k: v[ok] for k, v in geo.items()}, x=delta[ok])
    else:
        result.update(ids=selected, supervision=ok, y=delta)
    for value in result.values():
        if isinstance(value, np.ndarray):
            value.setflags(write=False)
    return result
