"""Losses in mm on sealed forecasts. No model or data reader dependencies."""
from __future__ import annotations

import math

import numpy as np

from . import contract as c


STATUS = "replay_arithmetic"
SEEDS = (42, 123, 2026)
BLOCK_SEED = 4300
DRAWS = 2000
ABS_MM = (0.001, 0.01, 0.1)
REL_PCT = 0.1
SECOND = {f"{a} vs {b}": (a, b) for a, b in c.SECOND}


def _ids(name: str) -> tuple:
    if name in c.ONE:
        return (43,) if name == "hgb" else (None,)
    return SEEDS


def _coverage(history: int, n: int, blocks: int, blocks25: int, smallest: int) -> dict:
    c.need(all(type(v) is int for v in (history, n, blocks, blocks25, smallest))
           and 0 <= blocks25 <= blocks <= n <= history and 0 <= smallest <= history
           and blocks25 * 25 + (blocks - blocks25) <= n
           and (blocks == 0) == (n == 0) and (smallest == 0) == (history == 0),
           "Inconsistent support counts")
    reasons = []
    if n < 500:
        reasons.append("scored_sites")
    if blocks25 < 4:
        reasons.append("scored_blocks")
    if smallest < 9:
        reasons.append("add_block_history")
    return dict(n=n, history=history, blocks=blocks, blocks25=blocks25,
                smallest_history_block=smallest, passed=not reasons, reasons=reasons)


def _validate(pred: dict, group: np.ndarray, y: np.ndarray, mask: np.ndarray) -> None:
    c.need(type(group) is np.ndarray and group.ndim == 1 and group.dtype.kind in "iu"
           and np.all(group >= 0), "Invalid evaluation blocks")
    n = len(group)
    c.need(type(mask) is np.ndarray and mask.dtype == np.bool_ and mask.shape == (n,)
           and type(y) is np.ndarray and y.shape == (n, 4)
           and y.dtype in (np.float64, np.float32) and np.isfinite(y[mask]).all()
           and np.isnan(y[~mask]).all(), "Invalid or incomplete common labels")
    c.need(isinstance(pred, dict) and set(pred) == set(c.OUTPUTS), "Forecast names")
    for name, a in pred.items():
        c.need(type(a) is np.ndarray and a.dtype == np.float64 and
               a.shape == (len(_ids(name)), n, 4) and np.isfinite(a).all(),
               "Invalid full-support prediction: " + name)
    c.need(np.allclose(pred["D.L"], pred["P00"], atol=1e-9, rtol=0),
           "D.L and P00 disagree")


def _method(name: str, error: np.ndarray, index: np.ndarray,
            counts: np.ndarray) -> tuple[dict, np.ndarray]:
    """Orthogonal net squared errors use only the common scoreable support."""
    rows = []
    net = error.sum(axis=2)
    loss = np.stack([np.abs(net), np.abs(error).mean(axis=2)], axis=2)
    for seed, e, v, l in zip(_ids(name), error, net, loss, strict=True):
        means = np.bincount(index, weights=v) / counts
        bias = float(v.mean())
        region = bias * bias
        between = float(np.average((means - bias) ** 2, weights=counts))
        within = float(np.mean((v - means[index]) ** 2))
        mse = float(np.mean(v ** 2))
        c.need(math.isclose(region + between + within, mse, rel_tol=1e-11, abs_tol=1e-9),
               "Net MSE decomposition")
        rows.append(dict(seed=seed, net=float(l[:, 0].mean()), step=float(l[:, 1].mean()),
                         cumulative=np.abs(e.cumsum(axis=1)).mean(axis=0).tolist(),
                         by_step=np.abs(e).mean(axis=0).tolist(), bias=bias, mse=mse,
                         region=region, between=between, within=within))
    result = {k: np.mean([row[k] for row in rows], axis=0).tolist()
              for k in rows[0] if k != "seed"}
    for metric in c.M:
        result[metric + "_seeds"] = [r[metric] for r in rows]
    result["seeds"] = rows
    return result, loss.mean(axis=0)


def _contrast(a: dict, b: dict, metric: str) -> dict:
    """Compute unrounded reference minus candidate MAE after averaging seed losses."""
    gain = b[metric] - a[metric]
    seeds = np.subtract(b[metric + "_seeds"], a[metric + "_seeds"])
    signs = np.where(seeds > c.EPS, 1, np.where(seeds < -c.EPS, -1, 0))
    pct = 100 * gain / b[metric] if b[metric] > 0 else None
    c.need(pct is None or math.isfinite(pct), "Non-finite relative gain")
    above = [gain > v for v in ABS_MM] + [None if pct is None else pct > REL_PCT]
    return dict(gain=gain, win=gain > c.EPS, seeds=seeds.tolist(), signs=signs.tolist(),
                minimum=float(seeds.min()), maximum=float(seeds.max()),
                relative_pct=pct, above=above)


def _factorial(methods: dict, head: str) -> dict:
    """Positive differences favor moving from L towards G, in either order."""
    result = {}
    for k in c.M:
        a, b, d, e = (methods[head + "." + tag][k] for tag in ("L", "LM", "LC", "G"))
        between = [a - b, d - e]
        within = [a - d, b - e]
        shares = [sum(between) / 2, sum(within) / 2]
        interaction = between[1] - between[0]
        c.need(abs(sum(shares) - (a - e)) <= 1e-9 and
               abs(interaction - (within[1] - within[0])) <= 1e-9, "Path identities")
        result[k] = dict(total=a - e, between=between, within=within,
                         shares=shares, interaction=interaction)
    return result


@np.errstate(over="raise", invalid="raise", divide="raise")
def window(pred: dict, group: np.ndarray, y: np.ndarray, mask: np.ndarray) -> dict:
    """Score a sealed origin on one common complete-outcome mask.

    pred[name] is float64 [1 or 3 seeds, all sites, 4 increments] in mm.
    group holds one native block ID per historical site. y is [sites, 4]
    in mm with all-NaN rows outside the 1-D boolean supervision mask.
    Raise ValueError on malformed inputs. Retain coverage failures explicitly.
    Scores and gains are mm, squared error components are mm².
    """
    _validate(pred, group, y, mask)
    hist = np.unique(group, return_counts=True)[1]
    _, index, counts = np.unique(group[mask], return_inverse=True, return_counts=True)
    n, blocks = len(index), len(counts)
    cov = _coverage(len(group), n, blocks, int((counts >= 25).sum()),
                    int(hist.min()) if len(hist) else 0)
    result = dict(status=STATUS, history=len(group), n=n, blocks=blocks,
                  coverage=cov, methods={}, primary={}, secondary={}, factorial={})
    if not n:
        return result
    methods = result["methods"]
    losses = {}
    truth = y[mask].astype(np.float64, copy=False)
    for name in c.OUTPUTS:
        methods[name], losses[name] = _method(name, pred[name][:, mask] - truth, index, counts)

    # Pair every method on the very same draws. Resampling a large block
    # contributes all its sites, including when the block is drawn repeatedly.
    draws = np.random.default_rng(BLOCK_SEED).integers(0, blocks, (DRAWS, blocks))
    denom = counts[draws].sum(axis=1)

    def pair(a: str, b: str) -> dict:
        output = {}
        for j, metric in enumerate(c.M):
            detail = _contrast(methods[a], methods[b], metric)
            diff = losses[b][:, j] - losses[a][:, j]
            totals = np.bincount(index, weights=diff)
            c.need(abs(float(diff.mean()) - detail["gain"]) <= 1e-9, "Paired reduction")
            boot = totals[draws].sum(axis=1) / denom
            low, high = np.quantile(boot, [0.025, 0.975])
            detail.update(block_wins=int((totals / counts > c.EPS).sum()),
                          low=float(low), high=float(high))
            output[metric] = detail
        return output

    result["primary"] = {b: pair(c.CANDIDATE, b) for b in c.REFS}
    result["secondary"] = {key: pair(a, b) for key, (a, b) in SECOND.items()}
    result["factorial"] = {h: _factorial(methods, h) for h in ("F", "D")}
    return result


def _check_report(row: dict, position: int) -> bool:
    c.need(row["status"] == STATUS, "Unrecognized report")
    c.need("source" not in row and "origin" not in row and position in (0, 1),
           "Supply per-product statistics separately from window identity")
    cov = row["coverage"]
    c.need(cov == _coverage(row["history"], row["n"], row["blocks"], cov["blocks25"],
                            cov["smallest_history_block"]), "Coverage drift")
    methods = row["methods"]
    if not row["n"]:
        c.need(not any(row[k] for k in ("methods", "primary", "secondary", "factorial")),
               "Scores without observations")
        return False
    c.need(set(methods) == set(c.OUTPUTS) and set(row["primary"]) == set(c.REFS)
           and set(row["secondary"]) == set(SECOND), "Missing comparisons")
    for name, values in methods.items():
        c.need(tuple(s["seed"] for s in values["seeds"]) == _ids(name), "Seed identities")
        for metric in c.M:
            gains = [s[metric] for s in values["seeds"]]
            c.need(all(type(v) is float and math.isfinite(v) and v >= 0 for v in gains)
                   and values[metric + "_seeds"] == gains
                   and values[metric] == float(np.mean(gains)), "Invalid seed reduction")
    for pair, key, a, b in (
        *(("primary", ref, c.CANDIDATE, ref) for ref in c.REFS),
        *(("secondary", name, a, b) for name, (a, b) in SECOND.items()),
    ):
        for metric in c.M:
            expected = _contrast(methods[a], methods[b], metric)
            actual = row[pair][key][metric]
            c.need(all(actual[k] == v for k, v in expected.items())
                   and 0 <= actual["block_wins"] <= row["blocks"]
                   and math.isfinite(actual["low"]) and math.isfinite(actual["high"])
                   and actual["low"] <= actual["high"], "Contrast drift")
    c.need(row["factorial"] == {h: _factorial(methods, h) for h in ("F", "D")},
           "Mechanism decomposition drift")
    return cov["passed"]
