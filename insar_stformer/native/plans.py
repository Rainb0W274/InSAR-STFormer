"""Frozen calendar, local support and mask-independent geometry for both products."""
from __future__ import annotations

from datetime import date

import numpy as np

from .. import meta
from ..meta import need


def day(value: str) -> int:
    """Ordinal calendar day, ISO date required."""
    return date.fromisoformat(value).toordinal()


def iso(value: int) -> str:
    """ISO date for a calendar-day ordinal."""
    return date.fromordinal(int(value)).isoformat()


def supports(days: np.ndarray, ticks: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Left/right indexes. Exact matches never read the next date."""
    if (days.ndim != 1 or ticks.ndim != 1 or len(ticks) < 2 or len(days) < 2
            or not np.issubdtype(days.dtype, np.integer) or not np.issubdtype(ticks.dtype, np.integer)
            or (np.diff(days) <= 0).any() or (np.diff(ticks) <= 0).any()
            or ticks[0] < days[0] or ticks[-1] > days[-1]):
        raise ValueError("Out of bounds, unordered or non-integer dates")
    left = np.searchsorted(days, ticks, side="right") - 1
    right = np.searchsorted(days, ticks)
    if np.diff(days[left[0]:right[-1]+1]).max() > 90:
        raise ValueError("A native gap exceeds 90 days")
    return left, right


def window(days: np.ndarray, origin: int) -> dict:
    """Plan one fixed 720/360 window without reading any displacement or masks."""
    x = origin + np.arange(-720, 1, 90)
    y = origin + np.arange(0, 361, 90)
    xl, xr = supports(days, x)
    yl, yr = supports(days, y)
    if days[xr[-1]] != origin or xr[-1] != yl[0]:
        raise ValueError("Origin must be an observed day")
    return dict(origin=iso(origin), history_from=iso(days[xl[0]]),
                x_ticks=list(map(iso, x)), y_ticks=list(map(iso, y)),
                x_left=xl.tolist(), x_right=xr.tolist(), y_left=yl.tolist(), y_right=yr.tolist(),
                latest_label=iso(days[yr[-1]]), horizon_end=iso(origin+360))


def check_schedule(rows: list[dict], lag: int = 0) -> None:
    """Validate order and label maturity, using true right support rather than nominal horizon."""
    if lag < 0:
        raise ValueError("Negative publication delay")
    rank = {"train": 0, "validation": 1, "test": 2}
    for i, row in enumerate(rows):
        if (row["role"] not in rank or day(row["latest_label"]) < day(row["origin"])+360
                or (i and (rank[row["role"]] < rank[rows[i-1]["role"]]
                           or day(rows[i-1]["latest_label"])+lag > day(row["origin"])))):
            raise ValueError("Unmatured label or split order")


def split_values(days: np.ndarray, z: np.ndarray, gaps: np.ndarray, ticks: np.ndarray
                 ) -> tuple[np.ndarray, np.ndarray]:
    """Convert *one* isolated support interval [time, site] in mm to [site, step]."""
    l, r = supports(days, ticks)
    if (z.ndim != 2 or z.shape[0] != len(days) or gaps.shape != z[1:].shape
            or l[0] != 0 or r[-1] != len(days)-1):
        raise ValueError("Non-local support or mismatched dimensions")
    ok = np.isfinite(z).all(0) & (gaps == 0).all(0)
    w = ((ticks-days[l])/np.maximum(1, days[r]-days[l]))[:, None]
    x = z[l][:, ok]*(1-w) + z[r][:, ok]*w
    out = np.full((z.shape[1], len(ticks)-1), np.nan)
    out[ok] = np.diff(x, axis=0).T
    return ok, out


def locked(entry: dict) -> dict:
    """Return an independent locked entry or reject identity or footprint changes."""
    need(type(entry) is dict and type(entry.get("name")) is str
         and entry["name"] in ("ncp", "marand"), "Unregistered product")
    p = meta.entry(entry["name"], entry.get("synthetic") is True)
    need(meta.canonical(entry) == meta.canonical(p), "Product layout changed")
    grid = p["grid"]
    r, stop, c, end = p["core"]
    need(0 <= r < stop <= grid["height"] and 0 <= c < end <= grid["width"]
         and end <= p["reserve"][2] and grid["dx"] > 0 and grid["dy"] < 0,
         "Core outside grid or entering excluded columns")
    return p


def support(entry: dict, role: str, origin: str, kind: str) -> dict:
    """Return inclusive native time indices without opening a file or enumerating sites.

    Roles, dates and interpolation supports must match the pinned study. A gap at
    i covers the interval from i to i+1. Unknown requests raise ValueError.
    """
    p = locked(entry)
    need(type(role) is str and role in ("train", "validation", "test")
         and type(origin) is str and type(kind) is str and kind in ("history", "label"),
         "Invalid request fields")
    rows = p["calendar"]
    check_schedule(rows)
    matches = [i for i, r in enumerate(rows) if (r["role"], r["origin"]) == (role, origin)]
    need(len(matches) == 1, "Wrong origin or role")
    i = matches[0]
    dates = p["dates"]
    row = rows[i]
    expected = window(np.array(list(map(day, dates))), day(origin))
    need(all(row[k] == v for k, v in expected.items()), "Altered native time support")
    field = "x" if kind == "history" else "y"
    left, right = row[field + "_left"], row[field + "_right"]
    first, last = left[0], right[-1]
    if kind == "history":
        need(dates[last] == origin, "History must end at an exact observation")
    else:
        limit = rows[i + 1]["origin"] if i + 1 < len(rows) else dates[-1]
        need(dates[first] == origin and dates[last] == row["latest_label"] <= limit,
             "Label support extends beyond the next origin")
    daily = p["name"] == "marand"
    return dict(source=p["name"], version=p["version"], role=role, origin=origin, kind=kind,
                core=list(p["core"]), first=first, last=last,
                support_from=dates[first], support_to=dates[last],
                gap_first=first if daily else None, gap_last=last - 1 if daily else None,
                ticks=list(row[field + "_ticks"]), left=list(left), right=list(right))


def _geometry(p: dict) -> dict[str, np.ndarray]:
    """Core only. Global row-major IDs, native cell centers and anchored 25-pixel blocks."""
    r, stop, c, end = p["core"]
    grid = p["grid"]
    rr, cc = np.mgrid[r:stop, c:end]
    rr, cc = rr.ravel().astype(np.int64), cc.ravel().astype(np.int64)
    blocks = ((rr - r) // 25) * ((end - c + 24) // 25) + (cc - c) // 25
    return dict(ids=rr * grid["width"] + cc, rows=rr, cols=cc, group=blocks,
                lon=grid["west"] + cc * grid["dx"], lat=grid["north"] + rr * grid["dy"])
