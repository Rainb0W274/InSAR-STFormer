"""Acquire the two fixed original artifacts. Never expand or parse observations here."""
from __future__ import annotations

import hashlib
import http.client
import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .meta import FILENAMES, SOURCES, metadata, need


def spec(source: str) -> dict:
    """Return only the pinned original file record, never a temporary redirect."""
    record = metadata(source)["inputs"][FILENAMES[source]]
    return {k: record[k] for k in ("url", "bytes", "sha256", "md5")}


def verify(path: Path, record: dict) -> None:
    """Check bytes, provider checksum and locally pinned SHA-256 before decoding."""
    need(path.is_absolute() and path.is_file() and path.resolve() == path
         and path.stat().st_size == record["bytes"], "Original artifact missing or wrong size")
    sums = (hashlib.sha256(), hashlib.md5(usedforsecurity=False))
    with path.open("rb") as handle:
        while block := handle.read(1024 * 1024):
            for h in sums:
                h.update(block)
    need(all(h.hexdigest() == record[h.name] for h in sums), "Wrong artifact digest")


class _HTTPS(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        need(urlparse(newurl).scheme == "https", "Refuse a downgrade")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _transfer(out, record: dict, opener) -> None:
    """Retry a truncated download only on an exact byte-range response."""
    size = record["bytes"]
    for attempt in range(5):
        start = out.tell()
        if start == size:
            return
        headers = {"Accept-Encoding": "identity", "User-Agent": "InSAR-STFormer-reproduction/0.19"}
        if start:
            headers["Range"] = f"bytes={start}-"
        try:
            with opener.open(Request(record["url"], headers=headers), timeout=60) as r:
                need(r.status == (206 if start else 200), "Unexpected HTTP status")
                if start:
                    need(r.headers.get("Content-Range") == f"bytes {start}-{size-1}/{size}",
                         "Unverified HTTP range")
                if r.headers.get("Content-Length"):
                    need(int(r.headers["Content-Length"]) == size-start, "Unexpected byte count")
                while block := r.read(1024 * 1024):
                    need(out.tell() + len(block) <= size, "Response exceeded locked length")
                    out.write(block)
                if out.tell() == size:
                    return
        except (OSError, http.client.IncompleteRead) as exc:
            if attempt == 4:
                raise RuntimeError(f"Transfer failed ({type(exc).__name__})") from None
        if attempt < 4:
            time.sleep(1 + attempt)
    raise ValueError("Incomplete archive")


def _span(url: str, start: int, stop: int, size: int, opener) -> bytes:
    """Refuse an ignored or shifted Range. Never append an incomplete response."""
    headers = {"Range": f"bytes={start}-{stop-1}", "Accept-Encoding": "identity",
               "User-Agent": "InSAR-STFormer-reproduction/0.19"}
    for attempt in range(5):
        try:
            with opener.open(Request(url, headers=headers), timeout=45) as r:
                need(r.status == 206 and
                     r.headers.get("Content-Range") == f"bytes {start}-{stop-1}/{size}",
                     "Unverified HTTP range")
                chunk = r.read(stop-start+1)
                if len(chunk) != stop-start:
                    raise EOFError("Incomplete range")
                return chunk
        except (OSError, EOFError, http.client.IncompleteRead) as exc:
            if attempt == 4:
                raise RuntimeError(f"Range failed ({type(exc).__name__})") from None
            time.sleep(1+attempt)


def _ranges(out, record: dict) -> None:
    """Fetch a fixed CEDA archive in bounded batches with sequential writes."""
    from concurrent.futures import ThreadPoolExecutor

    size, block = record["bytes"], 4*1024*1024

    def request(start):
        return _span(record["url"], start, min(start+block, size), size, build_opener(_HTTPS()))

    with ThreadPoolExecutor(max_workers=4) as pool:
        for batch in range(0, size, 8*block):
            starts = range(batch, min(batch+8*block, size), block)
            for chunk in pool.map(request, starts):
                out.write(chunk)
            out.flush()
            print(f"Verified range headers through {out.tell()} of {size}", flush=True)


def acquire(base: Path, download: bool = False) -> tuple[dict, dict]:
    """Verify an offline mirror or download missing artifacts without overwriting a file."""
    root = base.absolute()
    need(root.resolve() == root, "Redirected or noncanonical data root")
    paths, receipt = {}, {}
    for s in SOURCES:
        info = spec(s)
        name = FILENAMES[s]
        path = root / s / name
        need(path.resolve() == path, "Redirected product path")
        mode = "verified-local"
        if not path.exists():
            if not download:
                raise FileNotFoundError(f"Missing {s}/{name}. Supply the original or use --download")
            print(f"Obtaining {s} ({info['bytes']} bytes)", flush=True)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False)
            with tmp:
                if s == "marand":
                    _ranges(tmp, info)
                else:
                    _transfer(tmp, info, build_opener(_HTTPS()))
            partial = Path(tmp.name)
            verify(partial, info)
            # Atomic publication to an absent target. Never replace even in a race.
            os.link(partial, path)
            partial.unlink()
            mode = "downloaded"
        verify(path, info)
        receipt[s] = dict(**info, name=name, acquisition=mode)
        paths[s] = path
        print(f"Verified {s} {info['sha256']}", flush=True)
    return paths, receipt
