"""Single-use, single-process retrospective experiment. No old job or weight inputs."""
from __future__ import annotations

import time
from hashlib import sha256
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from . import contract as c, engine, evaluate, fetch, inputs, runtime
from .meta import SOURCES, canonical, entry, need, protocol
from .runtime import Log, fingerprint, model_pin


def dates(p: dict, role: str) -> list[str]:
    return [r["origin"] for r in p["calendar"] if r["role"] == role]


def order(products: dict, role: str) -> list:
    origins = {s: dates(products[s], role) for s in SOURCES}
    need(all(len(v) == 2 for v in origins.values()), "Paired origins required")
    return [(s, origins[s][i]) for i in range(2) for s in SOURCES]


def signature(pred: dict) -> str:
    need(set(pred) == set(c.OUTPUTS), "Incomplete prediction set")
    return sha256(canonical({k: fingerprint(v) for k, v in pred.items()})).hexdigest()


def bind(ids, group, pred) -> dict:
    n = len(ids)
    need(group.shape == ids.shape == (n,) and ids.dtype == group.dtype == np.int64
         and np.all(ids[1:] > ids[:-1]), "Invalid cohort")
    for k, v in pred.items():
        need(v.dtype == np.float64 and v.shape == (1 if k in c.ONE else 3, n, 4)
             and np.isfinite(v).all(), "Incomplete prediction matrix")
    return dict(ids=fingerprint(ids), group=fingerprint(group), matrix_sha256=signature(pred),
                n=n, methods=len(pred), runs=sum(len(v) for v in pred.values()))


def authorize(result: dict, mode: str):
    """A failed scientific hypothesis is allowed. Incomplete or changed data are not."""
    need(result["mode"] == mode and all(result["products"][s]["eligible"] for s in SOURCES),
         "Insufficient coverage")
    if mode in runtime.STRICT:
        check = result["check"]
        need(check["matched"] and check["counts"]["directions"] == 472,
             "Registered comparison failed. Inspect the comparison report")


class Session:
    """Advance only after the matching read, fit, seal, score or audit succeeds."""
    def __init__(self, mode, log, paths, device):
        self.mode, self.log, self.paths, self.device = mode, log, paths, device
        self.p = {s: entry(s, mode == "synthetic") for s in SOURCES}
        self.models, self.pins, self.cohorts, self.held, self.receipts = {}, {}, {}, {}, {}
        self.tasks, self.results = [], {}
        self.position = 0
        for s in SOURCES:
            for t in dates(self.p[s], "train"):
                self.tasks.extend([("history", "train", s, t), ("label", "train", s, t)])
            self.tasks.append(("fit", s))
        self.original_code = runtime.software()
        self.roles = ["validation"] + (["test"] if mode in ("synthetic", "replay") else [])
        for role in self.roles:
            for s, t in order(self.p, role):
                self.tasks.extend([("history", role, s, t), ("seal", role, s, t)])
            self.tasks.append(("joint", role))
            for s, t in order(self.p, role):
                self.tasks.extend([("label", role, s, t), ("scored", role, s, t)])
            self.tasks.append(("audit", role))

    def expect(self, *task):
        need(self.position < len(self.tasks) and self.tasks[self.position] == task,
             "Out-of-order action or duplicate request")

    def check_models(self):
        need(tuple(self.models) == SOURCES and
             all(model_pin(self.models[s]) == self.pins[s] for s in SOURCES),
             "Fitted state changed")

    def check_held(self, s, t):
        values = self.held[s, t]
        need(bind(*values) == self.receipts[s, t], "Changed cohort or forecast")
        return values

    def read(self, kind, role, s, t, ids=None):
        self.expect(kind, role, s, t)
        if kind == "label":
            need(fingerprint(ids) == self.cohorts[s, t], "Cohort changed before observation")
            if role != "train":
                self.check_held(s, t)
                self.log.check()
        else:
            need(ids is None, "No future selection")
        p = self.p[s]
        req = inputs.support(p, role, t, kind)
        self.log.event("request", support=req)
        data = inputs.read(p, self.paths[s], role, t, kind, ids)
        need((data["source"], data["version"], data["origin"], data["component"])
             == (s, p["version"], t, p["area"]["component"]), "Wrong window")
        cohort = fingerprint(data["ids"])
        if kind == "history":
            self.cohorts[s, t] = cohort
        else:
            need(cohort == self.cohorts[s, t], "Observation alignment")
        traces = {}
        if self.mode == "synthetic":
            # Bind each logical field on artificial inputs without saving per-site values.
            traces["array_sha256"] = {k: fingerprint(a) for k, a in data.items()
                                       if isinstance(a, np.ndarray)}
        self.log.event("received", source=s, origin=t, role=role, kind=kind, ids=cohort, **traces,
                       n=len(data["ids"]), observed=None if kind == "history"
                       else int(data["supervision"].sum()))
        self.position += 1
        return data

    def fit(self, s):
        train = []
        for t in dates(self.p[s], "train"):
            h = self.read("history", "train", s, t)
            train.append((h, self.read("label", "train", s, t, h["ids"])))
        self.expect("fit", s)
        print(f"Fitting {s} on {len(train)} training windows", flush=True)
        start = time.perf_counter()
        state = engine.fit(self.p[s], train, self.device)
        losses = engine.summary(state)
        need(len(losses) == 36 and all(len(x) == 96 for x in losses.values()), "Training budget")
        self.models[s], self.pins[s] = state, model_pin(state)
        self.log.save(s+"-losses.json", losses)
        self.log.event("fitted", source=s, fit_seconds=time.perf_counter()-start,
                       state=self.pins[s], fits=len(losses), steps=96)
        self.position += 1

    def forecast(self, role, s, t):
        self.check_models()
        self.log.check()
        for key in self.held:
            self.check_held(*key)
        h = self.read("history", role, s, t)
        self.expect("seal", role, s, t)
        pred = engine.predict(self.p[s], self.models[s], h, role)
        self.check_models()
        ids, group = h["ids"], h["group"]
        seal = bind(ids, group, pred)
        need(seal["ids"] == self.cohorts[s, t] and seal["runs"] == 99, "Bad forecast seal")
        for a in (ids, group, *pred.values()):
            a.setflags(write=False)
        self.held[s, t] = ids, group, pred
        self.receipts[s, t] = seal
        self.log.event("sealed", source=s, origin=t, role=role, **seal)
        self.position += 1
        print(f"Sealed {role} {s} {t}", flush=True)

    def stage(self, role):
        need(runtime.software() == self.original_code, "Changed code before stage")
        schedule = order(self.p, role)
        for s, t in schedule:
            self.forecast(role, s, t)
        self.expect("joint", role)
        self.check_models()
        self.log.check()
        for s, t in schedule:
            self.check_held(s, t)
        self.log.event("joint", role=role, matrices=[self.receipts[key] for key in schedule])
        self.position += 1
        rows = []
        for s, t in schedule:
            ids, group, pred = self.held[s, t]
            lab = self.read("label", role, s, t, ids)
            self.expect("scored", role, s, t)
            self.check_held(s, t)
            stats = evaluate.score.window(pred, group, lab["y"], lab["supervision"])
            self.check_held(s, t)
            rows.append(dict(source=s, origin=t, stats=stats))
            self.log.event("scored", source=s, origin=t, role=role, n=stats["n"])
            self.position += 1
        self.expect("audit", role)
        self.check_models()
        result = evaluate.report(self.log, role, rows, self.mode)
        self.results[role] = result
        self.log.event("audit", role=role, conjunction=result["conjunction"],
                       matched=result.get("check", {}).get("matched"))
        self.log.check()
        need(runtime.software() == self.original_code, "Changed code during stage")
        authorize(result, self.mode)
        self.position += 1
        self.held.clear()
        print(f"Completed {role}. Scored {result['scored']} of {result['history']}", flush=True)

    def run(self):
        for s in SOURCES:
            self.fit(s)
        for role in self.roles:
            self.stage(role)
        need(self.position == len(self.tasks), "Unfinished action")
        return self.results


def execute(mode: str, out: Path | None, data: Path, download: bool):
    synthetic = mode in ("synthetic", "synthetic-gpu", "synthetic-cuda")
    need(not synthetic or not download, "Synthetic mode is offline")
    protocol()
    log = Log(runtime.fresh(out, data))
    print(f"New {mode} run in {log.path}", flush=True)
    start = time.perf_counter()
    try:
        code = runtime.software()
        with threadpool_limits(limits=2):
            env = runtime.environment(mode)
            log.save("environment.json", dict(mode=mode, started=runtime.utc(), code=code, **env))
            if synthetic:
                paths, sources = dict.fromkeys(SOURCES), {"synthetic": True}
            else:
                paths, sources = fetch.acquire(data, download)
            log.save("sources.json", sources)
            job = Session("synthetic" if synthetic else mode, log, paths, env["device"])
            results = job.run()
        need(code == runtime.software(), "Code changed during execution")
        log.check()
        log.save("complete.json", dict(mode=mode, results=results, files=dict(log.files),
                 seconds=time.perf_counter()-start, finished=runtime.utc(), new_blind_test=False))
        print("Complete. See complete.json for agreement and scientific outcomes.", flush=True)
    except BaseException as exc:
        log.save("failed.json", dict(mode=mode, stopped=runtime.utc(), error=type(exc).__name__,
                                    events=log.sequence, resumable=False))
        raise
