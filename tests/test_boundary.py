"""Observe logical I/O directly. All payloads here are artificial."""
from __future__ import annotations

from contextlib import nullcontext
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import zipfile

import h5py
import numpy as np
from rasterio.windows import Window

from insar_stformer import inputs, meta
from insar_stformer.native import storage, synthetic


# Independent inclusive native indices (first history, origin, last label).
# Do not derive these from the reader or from the metadata under test.
SUPPORT = {
    "ncp": ((8, 32, 44), (20, 44, 56), (32, 56, 68), (44, 68, 80),
            (56, 80, 92), (68, 92, 104), (80, 104, 116), (92, 116, 128)),
    "marand": ((0, 52, 108), (15, 108, 152), (54, 152, 204),
               (109, 204, 257), (152, 257, 286), (204, 286, 315)),
}
CORE = {"ncp": [516, 655, 389, 528], "marand": [28, 128, 136, 236]}


class _MemoryZip(BytesIO):
    def as_posix(self):
        return "artificial.zip"


class Boundary(TestCase):
    def test_registered_bounds_against_coordinates_and_native_indices(self):
        for s, windows in SUPPORT.items():
            p = meta.entry(s, False)  # Only the published metadata.
            grid = p["grid"]
            west, south, east, north = p["area"]["core"]
            r, stop, c, end = CORE[s]
            y = grid["north"] + grid["dy"] * np.arange(grid["height"])
            x = grid["west"] + grid["dx"] * np.arange(grid["width"])
            np.testing.assert_array_equal(np.flatnonzero((y >= south) & (y < north)),
                                          np.arange(r, stop))
            np.testing.assert_array_equal(np.flatnonzero((x >= west) & (x < east)),
                                          np.arange(c, end))
            self.assertLessEqual(end, p["reserve"][2])
            for row, (lo, cut, hi) in zip(p["calendar"], windows, strict=True):
                self.assertEqual(row["origin"], p["dates"][cut])
                for kind, a, b in (("history", lo, cut), ("label", cut, hi)):
                    q = inputs.support(p, row["role"], row["origin"], kind)
                    self.assertEqual((q["core"], q["first"], q["last"]), (CORE[s], a, b))
                    gaps = (a, b - 1) if s == "marand" else (None, None)
                    self.assertEqual((q["gap_first"], q["gap_last"]), gaps)

    def test_zip_reader_requests_exact_months_and_only_unmasked_core(self):
        # Exercise the ZIP branch on inert members, with a spy at the GDAL boundary.
        p = meta.entry("ncp", True)
        names = [f"InSAR_Deformation/{2015+i//12}{i%12+1:02d}01.tif" for i in range(129)]
        calls = []

        class Frame:
            def __init__(self, name):
                self.name = name

            def __getattr__(self, key):
                if key not in ("transform", "width", "height", "driver", "crs", "count", "tags",
                               "dtypes", "nodata", "scales", "offsets"):
                    raise AssertionError(f"Unexpected raster API {key}")
                return getattr(tiff, key)

            def read(self, band, *, window, masked):
                calls.append((self.name, band, window, masked))
                return tiff.read(band, window=window, masked=masked)

        def open_frame(path, mode, *, driver, sharing):
            self.assertEqual((mode, driver, sharing), ("r", "GTiff", False))
            return nullcontext(Frame(path))

        zeros = np.zeros((44, 48), dtype=np.float32)
        with synthetic._tiff(p["grid"], zeros) as mem, mem.open(driver="GTiff") as tiff, \
                _MemoryZip() as buf, patch.object(storage.rio, "open", new=open_frame):
            with zipfile.ZipFile(buf, "w") as z:
                for name in names:
                    z.writestr(name, b"x")
            for lo, cut, hi in SUPPORT["ncp"]:
                for a, b in ((lo, cut), (cut, hi)):
                    calls.clear()
                    storage._monthly(buf, p, a, b)
                    expected = [("/vsizip/artificial.zip/" + name, 1, Window(4, 3, 35, 35), False)
                                for name in names[a:b+1]]
                    self.assertEqual(calls, expected)
            with zipfile.ZipFile(buf, "a") as z:
                z.writestr("other.tif", b"x")
            calls.clear()
            with self.assertRaises(ValueError):
                storage._monthly(buf, p, 8, 32)
            self.assertEqual(calls, [])

    def test_hdf_reader_requests_exact_slices_before_any_subsetting(self):
        p = meta.entry("marand", True)
        get = h5py.Dataset.__getitem__
        calls = []

        def observe(d, index, *args, **kwargs):
            if d.name not in ("/corner_lon", "/corner_lat", "/post_lon", "/post_lat", "/refarea"):
                calls.append((d.name, index))
            return get(d, index, *args, **kwargs)

        for lo, cut, hi in SUPPORT["marand"]:
            for a, b in ((lo, cut), (cut, hi)):
                calls.clear()
                z, gaps = synthetic._artificial(p, a, b)
                with synthetic._hdf(p, a, z, gaps) as buf, \
                        patch.object(h5py.Dataset, "__getitem__", new=observe):
                    storage._daily(buf, p, a, b)
                spatial = (slice(3, 38), slice(4, 39))
                self.assertEqual(calls, [
                    ("/imdates", (slice(a, b+1),)),
                    ("/cum", (slice(a, b+1), *spatial)),
                    ("/gap", (slice(a, b), *spatial)),
                ])
