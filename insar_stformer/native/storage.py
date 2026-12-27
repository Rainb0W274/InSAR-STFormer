"""Read only the registered source rectangle and declared native support.

The digest covers the entire container. Native libraries may decompress blocks
outside requested slices. Only values from the requested slices enter Python.
"""
from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path
import zipfile

import h5py
import numpy as np
import rasterio as rio
from rasterio.windows import Window

from ..meta import FILENAMES, canonical, need
from . import plans, synthetic

_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_PAM_ENABLED=False,
            GDAL_GEOREF_SOURCES="INTERNAL", GDAL_CACHEMAX=0, VSI_CACHE=False,
            PROJ_NETWORK="OFF")


def _stat(path: Path, pin: dict) -> tuple[int, ...]:
    need(path.is_file() and path.resolve(strict=True) == path and not path.is_symlink(),
         "Require an ordinary absolute path with no redirection")
    st = path.stat()
    need(st.st_nlink == 1 and st.st_size == pin["bytes"], "Product size or link mismatch")
    return st.st_dev, st.st_ino, st.st_ctime_ns, st.st_mtime_ns, st.st_size


def _frame(f, grid: dict, window: Window) -> np.ndarray:
    """Validate registration and read one core window of unmasked cumulative mm."""
    t = f.transform
    x, y = t * (0.5, 0.5)
    actual = dict(width=f.width, height=f.height, west=x, north=y, dx=t.a, dy=t.e)
    need(f.driver == "GTiff" and f.crs is not None and f.crs.to_epsg() == 4326
         and f.count == 1 and not t.b and not t.d and actual == grid
         and f.tags().get("AREA_OR_POINT") == "Area" and f.dtypes == ("float32",)
         and f.nodata is None and f.scales == (1.,) and f.offsets == (0.,),
         "Changed TIFF grid, fill or scale")
    return f.read(1, window=window, masked=False)


def _monthly(path: Path | None, p: dict, first: int,
             last: int) -> tuple[np.ndarray, np.ndarray]:
    r, stop, c, end = p["core"]
    window = Window(c, r, end - c, stop - r)
    frames = []
    with rio.Env(**_ENV):
        if path is None:
            z, _ = synthetic._artificial(p, first, last)
            for frame in z:
                with synthetic._tiff(p["grid"], frame) as mem, mem.open(driver="GTiff") as f:
                    frames.append(_frame(f, p["grid"], window))
        else:
            # The files are named by month start. Support is the pinned month end.
            names = ["InSAR_Deformation/" + t[:7].replace("-", "") + "01.tif"
                     for t in p["dates"]]
            with zipfile.ZipFile(path, "r") as archive:
                members = sorted(n for n in archive.namelist() if n.endswith(".tif"))
                need(members == names, "Wrong monthly coordinates")
                for member in names[first:last + 1]:
                    info = archive.getinfo(member)
                    need(not info.flag_bits & 1 and info.file_size > 0, "Invalid TIFF member")
                    uri = "/vsizip/" + path.as_posix() + "/" + member
                    with rio.open(uri, "r", driver="GTiff", sharing=False) as f:
                        frames.append(_frame(f, p["grid"], window))
    series = np.stack(frames)
    return series, np.zeros_like(series[1:], dtype=np.int8)


def _dataset(f: h5py.File, key: str) -> h5py.Dataset:
    """Never follow soft/external links, virtual sources or external storage."""
    need(isinstance(f.get(key, getlink=True), h5py.HardLink), "Indirect HDF5 object")
    value = f[key]
    need(isinstance(value, h5py.Dataset) and not value.is_virtual and not value.external,
         "Indirect HDF5 storage")
    attrs = value.id.get_create_plist()
    # Only known built-in filters or h5py's LZF may process a pinned release.
    need(all(attrs.get_filter(i)[0] in (1, 2, 3, 4, 32000)
             for i in range(attrs.get_nfilters())), "Unexpected HDF5 filter")
    return value


def _scalar(f: h5py.File, key: str):
    value = _dataset(f, key)
    need(value.size == 1, "Expected scalar HDF5 metadata")
    item = np.asarray(value[()]).item()
    return item.decode("ascii") if isinstance(item, bytes) else item


def _daily(file: Path | BytesIO, p: dict, first: int,
           last: int) -> tuple[np.ndarray, np.ndarray]:
    with h5py.File(file, "r", rdcc_nbytes=0) as f:
        grid, n = p["grid"], len(p["dates"])
        cum, gap = _dataset(f, "cum"), _dataset(f, "gap")
        spatial = (grid["height"], grid["width"])
        need(cum.shape == (n, *spatial) and gap.shape == (n-1, *spatial)
             and cum.dtype.kind == "f" and gap.dtype.kind in "biuf"
             and np.isnan(cum.fillvalue), "Unexpected HDF5 axes, type or fill")
        for k, name in (("west", "corner_lon"), ("north", "corner_lat"),
                        ("dx", "post_lon"), ("dy", "post_lat")):
            need(abs(grid[k] - _scalar(f, name)) <= 5e-6, "Changed grid registration")
        need(_scalar(f, "refarea") == p["area"]["reference"], "Changed reference pixel")
        dates = _dataset(f, "imdates")
        need(dates.size == n and n in dates.shape, "Wrong time axis")
        r, stop, c, end = p["core"]
        t = slice(first, last + 1)
        ix = tuple(t if v == n else slice(None) for v in dates.shape)
        need([str(x) for x in dates[ix].ravel()] ==
             [d.replace("-", "") for d in p["dates"][t]], "Shifted acquisition dates")
        return cum[t, r:stop, c:end], gap[first:last, r:stop, c:end]


def _load(p: dict, path: Path | None, req: dict) -> tuple[np.ndarray, np.ndarray]:
    """Dispatch an already authorized core read, rechecking file identity at each call."""
    p = plans.locked(p)
    need(type(req) is dict, "Missing native request")
    checked = plans.support(p, req.get("role"), req.get("origin"), req.get("kind"))
    need(canonical(req) == canonical(checked), "Altered native request")
    first, last = checked["first"], checked["last"]
    if p.get("synthetic") is True:
        need(path is None, "Synthetic inputs cannot open external files")
        if p["name"] == "ncp":
            return _monthly(None, p, first, last)
        z, gaps = synthetic._artificial(p, first, last)
        with synthetic._hdf(p, first, z, gaps) as file:
            return _daily(file, p, first, last)

    filename = FILENAMES[p["name"]]
    need(isinstance(path, Path) and path.name == filename, "Unregistered native file")
    pin = p["inputs"][filename]
    before = _stat(path, pin)
    with path.open("rb") as f:
        need(hashlib.file_digest(f, "sha256").hexdigest() == pin["sha256"],
             "Native archive fingerprint mismatch")
    need(_stat(path, pin) == before, "Source changed during hash verification")
    reader = _monthly if p["name"] == "ncp" else _daily
    out = reader(path, p, first, last)
    need(_stat(path, pin) == before, "Source changed during read")
    return out
