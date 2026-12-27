"""Immutable schedules, retrospective source metadata and the synthetic layout."""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

from .contract import closed, need

SOURCES = ("ncp", "marand")
ROOT = Path(__file__).resolve().parent
PLAN_PIN = "2043474c5c4f7240510b7e0258ed02f18195076d0de27f5d1475541f3c2b6906"
PRODUCT_PIN = "92260e84bd35e1b4155ae2141cc360d4d459d7eeb7b3ecff149556f890c09df5"
FILENAMES = {"ncp": "InSAR_Deformation.zip", "marand": "079D_05210_131313.cum.h5"}


def canonical(value: object) -> bytes:
    """Encode an unambiguous hash input, rejecting non-finite fields."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode("utf8")


def locked(name: str, pin: str) -> dict:
    """Only accept exact bytes for an embedded protocol or public reference."""
    path = ROOT / name
    need(path.is_file() and path.resolve() == path, "Expected regular release file")
    data = path.read_bytes()
    need(sha256(data).hexdigest() == pin, f"Changed release file {name}")
    return json.loads(data)


def protocol() -> dict:
    """The historical design is a comparison specification, never an access switch."""
    p = locked("protocol.json", PLAN_PIN)
    closed(p)
    return p


def metadata(source: str) -> dict:
    """Load one fixed product. Validate calendar, native right supports and disjoint cores."""
    need(type(source) is str and source in SOURCES, "Unsupported product")
    p = locked("products.json", PRODUCT_PIN)[source]
    approved = protocol()["datasets"][source]
    rows = p["calendar"]
    need(approved["version"] == p["version"] and p["name"] == source
         and p["area"]["component"] == approved["component"]
         and approved["core"] == p["core"] and approved["reserved"] == p["reserve"]
         and not p["real_time_allowed"], "Archive identity")
    r, h, c, w = p["core"]
    y, u, x, v = p["reserve"]
    need(0 <= r < h <= p["grid"]["height"] and 0 <= c < w <= p["grid"]["width"]
         and (h <= y or r >= u or w <= x or c >= v), "Invalid exclusion")
    need([[row[k] for k in ("role", "origin", "horizon_end", "latest_label")]
          for row in rows] == approved["calendar"], "Calendar mismatch")
    for i, row in enumerate(rows):
        need(row["origin"] == p["dates"][max(row["x_right"])]
             and row["latest_label"] == p["dates"][max(row["y_right"])]
             and (i == 0 or rows[i-1]["latest_label"] <= row["origin"]),
             "Immature support")
    return p


def entry(source: str, synthetic: bool) -> dict:
    """Return a fresh copy. Synthetic identities cannot stand in for measured data."""
    need(type(synthetic) is bool, "Mode must be explicit")
    if not synthetic:
        return metadata(source)
    original = metadata(source)
    grid = dict(width=48, height=44, west=-28., north=-15. if source == "ncp" else -14.,
                dx=1/64, dy=-1/64)
    core, reserve = [3, 38, 4, 39], [3, 38, 43, 48]

    def box(rect):
        r, s, c, e = rect
        return [grid["west"]+c*grid["dx"], grid["north"]+s*grid["dy"],
                grid["west"]+e*grid["dx"], grid["north"]+r*grid["dy"]]

    area = dict(core=box(core), reserve=box(reserve), component=original["area"]["component"],
                date_mode=original["area"]["date_mode"], provider="synthetic415",
                reference="artificial origin", vintage_verified=False)
    return dict(name=source, synthetic=True, version="synthetic415-"+source+"-v1", grid=grid,
                core=core, reserve=reserve, area=area, real_time_allowed=False,
                **{k:original[k] for k in ("dates", "calendar", "start", "end", "count",
                                          "largest_interval")})
