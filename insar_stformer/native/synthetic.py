"""Small deterministic codec fixtures using only the approved native epochs."""
from __future__ import annotations

from io import BytesIO

import h5py
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import Affine

from ..meta import need


def _artificial(product: dict, first: int, last: int) -> tuple[np.ndarray, np.ndarray]:
    """Generate only the granted support. Absolute epoch, row and column define every cell.

    Return synthetic float32 mm [time,row,col] and int8 gaps [time-1,row,col].
    The gaps at an epoch describe its following interval. No RNG or running statistics.
    """
    need(product.get("synthetic") is True, "Only artificial layouts allowed")
    need(type(first) is int and type(last) is int and 0 <= first < last < product["count"],
         "Invalid epoch bounds")
    t, r, col = np.ogrid[first:last+1, :44, :48]
    offset = 3 if product["name"] == "ncp" else 9
    k = t+offset
    z = (0.012 * (r-col) * k + np.sin(k/4 + col/7) * 1.8 + np.cos(k/5-r/18) * 2.1
         + 0.1 * ((k * (r+1) + col * 7) % 17) + 0.003 * (r+col) * k).astype("<f4")
    # Point (4,5) is a valid constant. Every date has local loss of support elsewhere.
    z[:, 4, 5] = 0.
    bad_row = (np.arange(first, last+1)+offset) % 23 + 6
    z[np.arange(len(z)), bad_row, 12] = np.nan
    gaps = np.zeros_like(z[:-1], dtype="i1")
    if product["name"] == "marand":
        j = np.arange(first, last)
        gaps[np.arange(len(j)), 31, j % 17 + 6] = 1
    # Extra gaps and absences rotate across longer periods, including new target-only sites.
    mask = (np.arange(first, last+1) % 5 == 0)
    z[mask, 10, (np.arange(first, last+1)[mask]//5) % 28 + 6] = np.nan
    z[:, :, 43:] = -98765.
    return z, gaps


def _tiff(grid: dict, frame: np.ndarray) -> MemoryFile:
    """Return an in-memory geographic TIFF containing a single synthetic frame."""
    transform = Affine(grid["dx"], 0, grid["west"] - grid["dx"] / 2,
                       0, grid["dy"], grid["north"] - grid["dy"] / 2)
    memory = MemoryFile(ext=".tif")
    with memory.open(driver="GTiff", count=1, dtype="float32", crs="EPSG:4326",
                     transform=transform, width=grid["width"], height=grid["height"]) as f:
        f.write(frame, 1)
    return memory


def _hdf(p: dict, first: int, z: np.ndarray, gaps: np.ndarray) -> BytesIO:
    """Make a synthetic full-axis HDF5 file. Populate only the requested epochs."""
    n = len(p["dates"])
    end = first + len(z)
    buf = BytesIO()
    with h5py.File(buf, "w") as f:
        for k, name in (("west", "corner_lon"), ("north", "corner_lat"),
                        ("dx", "post_lon"), ("dy", "post_lat")):
            f[name] = p["grid"][k]
        f["refarea"] = np.bytes_(p["area"]["reference"])
        f["imdates"] = np.array([int(v.replace("-", "")) for v in p["dates"]], dtype="i4")
        values = f.create_dataset("cum", shape=(n, *z.shape[1:]), fillvalue=np.nan, dtype="f4")
        flags = f.create_dataset("gap", shape=(n - 1, *z.shape[1:]), fillvalue=1, dtype="i1")
        values[first:end] = z
        flags[first:end - 1] = gaps
    buf.seek(0)
    return buf
