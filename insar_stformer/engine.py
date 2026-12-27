"""Fit the frozen 51-method roster and predict without any target input.

The driver supplies whole histories from the locked reader. All model parameters
live in memory. No persisted weight, user graph or new training date is accepted.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import contract, meta
from .kernels import graph, linear as bl, neural, projection as core
from .meta import need

__all__ = ["fit", "predict", "summary"]

_FIELDS = {"source", "version", "component", "origin", "ids", "rows", "cols",
           "lon", "lat", "group", "x"}
_LABEL = {"source", "version", "component", "origin", "ids", "supervision", "y"}
_JOBS = tuple((arm, seed) for arm in neural.ARMS for seed in neural.SEEDS)
_SEAL = object()


@dataclass(frozen=True, repr=False, slots=True)
class _Fitted:
    identity: tuple[str, str, str]
    device: str
    controls: tuple
    states: dict
    seal: object

    def __reduce__(self):
        raise TypeError("The fitted state is for this process only")


def _identity(entry: dict) -> tuple[str, str, str]:
    need(type(entry) is dict, "Expected locked metadata")
    expected = meta.entry(entry.get("name"), entry.get("synthetic", False))
    need(meta.canonical(entry) == meta.canonical(expected), "Changed metadata")
    return expected["name"], expected["version"], expected["area"]["component"]


def _namespace(item: dict, identity: tuple, origin: str) -> None:
    for k, value in zip(("source", "version", "component", "origin"), (*identity, origin),
                        strict=True):
        a = np.asarray(item[k])
        need(a.shape == () and a.dtype.kind == "U" and str(a) == value, "Window identity")


def _history(entry: dict, role: str, h: dict) -> dict:
    """Bind the actual role and origin before computing both historical graphs."""
    identity = _identity(entry)
    need(type(h) is dict and set(h) == _FIELDS and role in ("train", "validation", "test"),
         "Unexpected history role or fields")
    t = str(h["origin"])
    _namespace(h, identity, t)
    calendar = entry["calendar"]
    rows = [r for r in calendar if r["role"] == role and r["origin"] == t]
    need(len(rows) == 1 and entry["dates"][max(rows[0]["x_right"])] == t
         and all(r["latest_label"] <= t for r in calendar if r["origin"] < t),
         "Wrong role, history end or label maturity")
    # Native geometry, IDs and blocks are reconstructed independently of labels.
    n = np.size(h["ids"])
    need(all(type(h[k]) is np.ndarray and h[k].shape == (n,) and h[k].dtype == np.int64
             for k in ("ids", "rows", "cols", "group"))
         and np.all(h["ids"][1:] > h["ids"][:-1])
         and all(type(h[k]) is np.ndarray and h[k].dtype == np.float64
                 for k in ("lon", "lat", "x"))
         and h["x"].shape == (n, 8) and np.isfinite(h["x"]).all(), "Invalid history")
    r, stop, c, end = entry["core"]
    row, col, grid = h["rows"], h["cols"], entry["grid"]
    need(np.all((r <= row) & (row < stop) & (c <= col) & (col < end))
         and np.array_equal(h["ids"], row * grid["width"] + col)
         and np.array_equal(h["lon"], grid["west"] + col * grid["dx"])
         and np.array_equal(h["lat"], grid["north"] + row * grid["dy"])
         and np.array_equal(h["group"], ((row-r)//25)*((end-c+24)//25)+(col-c)//25),
         "Foreign geometry or projection")
    need(n >= 57 and np.unique(h["group"], return_counts=True)[1].min() >= 9,
         "History cannot support the registered controls")
    neural._check(h, identity)
    _, south, _, north = entry["area"]["core"]
    latitude = (south + north) / 2
    graphs = graph.neighbors(h, latitude)
    graphs["km4_139"] = graph.ring(h, latitude)
    out = dict(h, graphs=graphs)
    bl._check_history(out)
    return out


def _prefix(entry: dict, train: list) -> list:
    identity = _identity(entry)
    dates = tuple(r["origin"] for r in entry["calendar"] if r["role"] == "train")
    need(type(train) in (list, tuple) and len(train) == len(dates)
         and len(dates) >= 2 and neural.STEPS % len(dates) == 0,
         "Incomplete annual prefix")
    pairs = []
    for pair, t in zip(train, dates, strict=True):
        need(type(pair) in (tuple, list) and len(pair) == 2
             and all(type(obj) is dict for obj in pair), "Expected a training pair")
        raw, lab = pair
        need(str(raw.get("origin")) == t, "Wrong training prefix")
        h = _history(entry, "train", raw)
        need(set(lab) == _LABEL, "Unexpected supervision fields")
        _namespace(lab, identity, t)
        need(all(type(lab[k]) is np.ndarray for k in ("ids", "supervision", "y"))
             and lab["ids"].dtype == h["ids"].dtype and lab["y"].dtype == np.float64,
             "Training label types")
        neural._target(h, lab, "cpu")
        pairs.append((h, lab))
    return pairs


def fit(entry: dict, train: list, device: str) -> _Fitted:
    """Train all controls and 36 fresh neural models on one source.

    Supply chronological (history, label) pairs with complete [site,8] history
    and [site,4] targets in mm. Use cpu or cuda. Reject changed calendars, mixed
    products, malformed geometry or invalid supervision with ValueError.
    """
    need(type(device) is str and device in ("cpu", "cuda"), "Unsupported device")
    identity = _identity(entry)
    pairs = _prefix(entry, train)
    x = np.vstack([bl.design(h) for h, _ in pairs])
    y = np.vstack([lab["y"] for _, lab in pairs])
    controls = (bl.fit(pairs), bl._ridge(x, y), bl.local_fit(pairs))
    states = {(arm, seed): neural.fit(pairs, arm, seed, device) for arm, seed in _JOBS}
    return _Fitted(identity, device, controls, states, _SEAL)


def _check_state(state: _Fitted) -> None:
    need(type(state) is _Fitted and state.seal is _SEAL
         and state.controls[0].identity == state.identity and tuple(state.states) == _JOBS,
         "Expected a complete in-process fit")
    for (arm, seed), record in state.states.items():
        need(record["arm"] == arm and record["seed"] == seed
             and len(record["losses"]) == neural.STEPS and np.isfinite(record["losses"]).all(),
             "Incomplete training trace")


def summary(state: _Fitted) -> dict[str, list[float]]:
    """Copy all 36 per-update loss traces keyed by arm.seed, without exposing weights."""
    _check_state(state)
    return {f"{arm}.{seed}": list(record["losses"])
            for (arm, seed), record in state.states.items()}


def _baseline(controls: tuple, h: dict) -> tuple:
    """Control arithmetic after the role gate. D, Q, R retain native rank."""
    model, add, beta = controls
    x, msg = h["x"], bl._messages(h)
    gx, dx, inv = bl._blocks(h)
    local = model.local(dx)
    d, q = model.direct(x), model.common(gx)[inv]
    out = {
        "zero": np.zeros((len(x), 4)),
        "last": np.repeat(x[:, -1:], 4, axis=1),
        "season": x[:, -4:].copy(),
        "season2": (x[:, :4] + x[:, -4:]) / 2,
        "median": np.repeat(np.median(x, axis=1, keepdims=True), 4, axis=1),
        "ridge": d,
        "hgb": np.column_stack([tree.predict(x) for tree in model.trees]),
        "local": q + local - bl._means(local, inv, len(gx))[inv],
        **{"r_" + k: model.augmented[k](np.column_stack((x, msg[k]))) for k in bl._AUGMENT},
        **{"res_" + k: d + model.correction[k](msg[k]) for k in bl._RESIDUAL},
        "add_block": add(bl.design(h)),
    }
    raw = dict(D=d, Q=q, R=bl.predict_linear(h, inv, beta))
    return {k: np.asarray(v, dtype=np.float64)[None] for k, v in out.items()}, raw


def _compose(base: dict, raw: dict, g: np.ndarray) -> dict:
    """H4 component identities on every historical point, never on supervised subsets."""
    out = dict(base)
    z = raw["selfkm.g25.1111"]
    f = out["res_self"]
    for name, anchor in (("F", f[0]), ("D", raw["D"])):
        parts = core.components(anchor, raw["Q"], raw["selfkm.all.1111"], g)
        v = core.corners(parts, g, z, raw["R"])
        for k in ("L", "LM", "LC", "G"):
            out[name + "." + k] = v[k]
        core.close((v["LM"]-anchor).mean(1), 0.)
        if name == "F":
            out["F.R"], out["F.RM"] = v["R"][:1], v["RM"]
            out["F.S"] = v["L"] - .5*core.split(f, g)[1]
    out["F.Z"] = core.mix(f, raw["Z"], g)
    out["real.g25.L"] = core.mix(f, raw["real.g25.1111"], g)
    out["shrink46"] = core.mix(f, np.zeros_like(f), g)

    # P00 remains a distinct registered name despite its equality to D.L.
    d, q = raw["D"][None], raw["Q"][None]
    bd = core.block(d, g)
    inner = (d+z)/2.
    loc = inner-core.block(inner, g)
    a = (q-bd).mean(1, keepdims=True)
    core.close(a, (q-d).mean(1, keepdims=True))
    out.update(P00=bd+loc, P11=q+loc, P10=bd+a+loc, P01=q-a+loc)
    core.close(out["P00"], out["D.L"])
    return out


def predict(entry: dict, state: _Fitted, history: dict, role: str) -> dict[str, np.ndarray]:
    """Predict float64 [run,site,4] increments in mm, in contract order.

    Only complete historical inputs for registered validation or test origins
    are accepted. Foreign state, labels, masks, extra fields or bad support
    raise ValueError. The driver enforces ordering across separate origins.
    """
    _check_state(state)
    need(type(role) is str and role in ("validation", "test"), "Wrong forecast role")
    need(_identity(entry) == state.identity, "Foreign training state")
    h = _history(entry, role, history)
    base, raw = _baseline(state.controls, h)
    for arm in neural.ARMS:
        z = np.stack([neural.predict(state.states[arm, seed], h, state.device)
                      for seed in neural.SEEDS])
        if arm in neural.VARIANTS:
            base["gt_" + arm] = z
        else:
            raw[arm] = z
    n = len(h["ids"])
    for k, v in raw.items():
        shape = (n, 4) if k in ("D", "Q", "R") else (3, n, 4)
        if v.shape != shape or v.dtype != np.float64 or not np.isfinite(v).all():
            raise ValueError("Invalid raw branch " + k)
    out = _compose(base, raw, h["group"])
    if set(out) != set(contract.OUTPUTS):
        raise ValueError("Wrong H4 inventory")
    for k, v in out.items():
        if (v.shape != (1 if k in contract.ONE else 3, n, 4)
                or v.dtype != np.float64 or not np.isfinite(v).all()):
            raise ValueError("Invalid H4 prediction " + k)
    return {k: out[k] for k in contract.OUTPUTS}
