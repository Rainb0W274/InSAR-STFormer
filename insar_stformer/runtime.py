"""Bounded numerics, portable evidence files and read-only fitted state checks."""
from __future__ import annotations

import os
import platform
import pickle
import sys
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from threadpoolctl import threadpool_info

from .meta import ROOT, canonical, need

STRICT = ("development", "replay")
VERSIONS = {"numpy": "2.4.4", "scipy": "1.17.1", "scikit-learn": "1.7.1",
            "h5py": "3.14.0", "rasterio": "1.4.3", "threadpoolctl": "3.6.0",
            "joblib": "1.5.3", "packaging": "26.2"}


def utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def fingerprint(a: np.ndarray) -> str:
    """Same type, shape and C-order encoding as the original forecast receipts."""
    return sha256(canonical([a.dtype.str, a.shape]) + a.tobytes()).hexdigest()


def model_pin(state) -> str:
    """Digest these in-memory controls only. No serialization to disk or unpickling."""
    h = sha256(pickle.dumps(state.controls, protocol=5))
    for key, rec in state.states.items():
        h.update(canonical(key))
        h.update(pickle.dumps({k: v for k, v in rec.items() if k != "weights"}, protocol=5))
        for name, weight in sorted(rec["weights"].items()):
            h.update(canonical([name, fingerprint(weight.numpy())]))
    return h.hexdigest()


def software() -> dict:
    """Bind executable files and the environment lock. No reference outcomes here."""
    base = ROOT.parent
    paths = [*ROOT.rglob("*.py"), base/"run.py", base/"uv.lock", base/".python-version",
             base/"pyproject.toml", ROOT/"protocol.json", ROOT/"products.json"]
    return {p.relative_to(base).as_posix(): sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def environment(mode: str) -> dict:
    need(mode in (*STRICT, "synthetic", "synthetic-gpu", "portable", "synthetic-cuda",
                  "portable-cuda"), "Unknown mode")
    need(sys.flags.isolated and os.environ.get("CUBLAS_WORKSPACE_CONFIG") == ":4096:8"
         and all(os.environ.get(v) == "2" for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS",
             "OPENBLAS_NUM_THREADS", "LOKY_MAX_CPU_COUNT")), "Start with python -I -B run.py")
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    strict = mode in STRICT or mode == "synthetic-gpu"
    use_cuda = strict or mode in ("synthetic-cuda", "portable-cuda")
    machine, system = platform.machine(), platform.system()
    env = {k: version(k) for k in (*VERSIONS, "torch")}
    need(all(env[k] == v for k, v in VERSIONS.items()) and platform.python_version() == "3.11.15",
         "Use the frozen Python and dependency lock")
    gpu = cuda = cudnn = driver = None
    if use_cuda:
        need(system == "Windows" and machine == "AMD64" and env["torch"] == "2.5.1+cu121"
             and torch.cuda.is_available(), "CUDA profile requires Windows cu121")
        gpu = torch.cuda.get_device_name()
        cuda, cudnn = torch.version.cuda, torch.backends.cudnn.version()
        need((not strict or gpu == "NVIDIA GeForce RTX 4080") and cuda == "12.1" and cudnn == 90100,
             "Unregistered device, use portable for a CPU development comparison")
        torch.cuda.set_per_process_memory_fraction(.12 if strict else .5)
        from ctypes import c_int, byref, windll
        v = c_int()
        if windll.nvcuda.cuDriverGetVersion(byref(v)) == 0:
            driver = v.value
    else:
        need(env["torch"] == ("2.5.1" if system == "Darwin" else "2.5.1+cpu"),
             "Use the frozen CPU extra")
    pools = [{k: p.get(k) for k in ("internal_api", "version", "num_threads")}
             for p in threadpool_info()]
    need(all(0 < p["num_threads"] <= 2 for p in pools) and torch.get_num_threads() == 2
         and torch.are_deterministic_algorithms_enabled() and torch.get_default_dtype() == torch.float32
         and torch.get_float32_matmul_precision() == "highest", "Numerical settings differ")
    return dict(python=platform.python_version(), system=system, architecture=machine,
                device="cuda" if use_cuda else "cpu",
                profile="reference" if strict else "portable",
                allocator_fraction=(.12 if strict else .5) if use_cuda else None, gpu=gpu, cuda=cuda, cudnn=cudnn,
                driver_api=driver, versions=env, pools=pools, threads=2, deterministic=True,
                matmul="highest", cublas=os.environ["CUBLAS_WORKSPACE_CONFIG"])


def fresh(path: Path | None, data: Path) -> Path:
    """Keep the distribution, originals and old evidence separate from run outputs."""
    base = ROOT.parent
    if path is None:
        path = Path("runs")/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    path = path.absolute()
    original = data.absolute()
    need(path.resolve() == path and original.resolve() == original, "Noncanonical path")
    need(not any(path.is_relative_to(p) for p in (ROOT, base/"tests", original))
         and not original.is_relative_to(path)
         and not any(p.lower() in ("final416", "rehearsal414", "publication417", ".git")
                     for p in path.parts), "Refuse overlap with code, inputs or historical records")
    path.mkdir(parents=True, exist_ok=False)
    return path


class Log:
    """Exclusive files with a checked journal. An interrupted run cannot be continued."""
    def __init__(self, path: Path):
        self.path = path
        self.files = {}
        self.sequence = 0

    def save(self, name: str, obj):
        raw = obj if isinstance(obj, bytes) else canonical(obj) + b"\n"
        with (self.path/name).open("xb") as f:
            f.write(raw)
        self.files[name] = sha256(raw).hexdigest()

    def event(self, kind: str, /, **details):
        self.sequence += 1
        self.save(f"{self.sequence:03d}-{kind}.json", dict(time=utc(), action=kind, **details))

    def check(self):
        for name, pin in self.files.items():
            p = self.path/name
            need(p.resolve() == p and sha256(p.read_bytes()).hexdigest() == pin,
                 "Edited run artifact")
