"""Artificial-only checks of registered support, geometry and native file readers."""
from __future__ import annotations

from copy import deepcopy
from io import BytesIO
from pathlib import Path
import unittest
from unittest.mock import patch

import h5py
import numpy as np

from insar_stformer import inputs, meta
from insar_stformer.native import plans, storage, synthetic


class TestInputs(unittest.TestCase):
    def test_all_synthetic_windows(self):
        expected = {
            "ncp": [(1198, 1196), (1198, 1195), (1197, 1195), (1197, 1194),
                    (1197, 1195), (1197, 1195), (1197, 1194), (1197, 1195)],
            "marand": [(1175, 1164), (1167, 1158), (1165, 1158),
                       (1167, 1158), (1165, 1159), (1168, 1163)],
        }
        identity = {"source", "origin", "version", "component", "ids"}
        for source in meta.SOURCES:
            p = meta.entry(source, True)
            for row, (n, valid) in zip(p["calendar"], expected[source], strict=True):
                with self.subTest(source=source, origin=row["origin"]):
                    args = p, None, row["role"], row["origin"]
                    h = inputs.read(*args, "history")
                    ids = h["ids"]
                    label = inputs.read(*args, "label", ids)
                    self.assertEqual(set(h), identity | {"rows", "cols", "lat", "lon", "group", "x"})
                    self.assertEqual(set(label), identity | {"supervision", "y"})
                    for k in identity:
                        np.testing.assert_array_equal(h[k], label[k])
                    self.assertEqual(h["x"].shape, (n, 8))
                    self.assertEqual(label["y"].shape, (n, 4))
                    self.assertEqual(h["x"].dtype, np.float64)
                    self.assertEqual(label["y"].dtype, np.float64)
                    self.assertTrue(np.isfinite(h["x"]).all())
                    self.assertTrue((np.diff(ids) > 0).all())
                    rr, cc = np.divmod(ids, 48)
                    self.assertTrue(((3 <= rr) & (rr < 38) & (4 <= cc) & (cc < 39)).all())
                    np.testing.assert_array_equal(h["group"], (rr - 3) // 25 * 2 + (cc - 4) // 25)
                    mask = label["supervision"]
                    self.assertEqual(mask.sum(), valid)
                    self.assertTrue(np.all(np.bincount(h["group"][mask], minlength=4) >= 25))
                    self.assertTrue(np.isnan(label["y"][~mask]).all())
                    self.assertTrue(np.isfinite(label["y"][mask]).all())
                    self.assertTrue(all(not v.flags.writeable for d in (h, label)
                                        for v in d.values() if isinstance(v, np.ndarray)))
                    self.assertIn(4 * 48 + 5, ids)
                    np.testing.assert_array_equal(h["x"][ids == 4 * 48 + 5], 0.)

    def test_support_ends_and_lag(self):
        for source in meta.SOURCES:
            p = meta.entry(source, True)
            with self.assertRaises(ValueError):
                plans.check_schedule(p["calendar"], lag=1)
            for row in p["calendar"]:
                args = p, row["role"], row["origin"]
                x, y = (inputs.support(*args, k) for k in ("history", "label"))
                self.assertEqual(x["last"], y["first"])
                self.assertEqual(x["support_to"], row["origin"])
                self.assertEqual(y["support_to"], row["latest_label"])
                if source == "ncp":
                    self.assertIn(plans.day(y["support_to"]) - plans.day(row["horizon_end"]), (5, 6))
                    self.assertIsNone(x["gap_last"])
                else:
                    self.assertEqual(x["gap_last"] + 1, y["gap_first"])
                    self.assertEqual(y["gap_last"], y["last"] - 1)
            if source == "marand":
                self.assertEqual((y["support_to"], y["gap_last"]), ("2024-02-09", 314))

    def test_invalid_requests_stop_before_io(self):
        p = meta.entry("ncp", True)
        t = p["calendar"][0]["origin"]
        changed = deepcopy(p)
        changed["calendar"][0]["x_right"][-1] += 1
        with patch.object(storage, "_load", side_effect=AssertionError("unexpected read")):
            for bad in (changed, dict(p, synthetic=False), dict(p, core=p["reserve"]),
                        dict(p, name="other"), dict(p, count=float(p["count"]))):
                with self.assertRaises(ValueError):
                    inputs.read(bad, None, "train", t, "history")
            for req in (("test", t, "history"), ("train", "2017-10-01", "history"),
                        ("train", t, "both"), ("train", t, "history", np.array([197]))):
                with self.assertRaises(ValueError):
                    inputs.read(p, None, *req)
            for ids in (None, [], np.array([], dtype=np.int64), np.array([197.]),
                        np.array([197, 197]), np.array([197, 196]), np.array([-1]),
                        np.array([4 * 48 + 43], dtype=np.int64), np.array([10**9], dtype=np.int64)):
                with self.assertRaises(ValueError):
                    inputs.read(p, None, "train", t, "label", ids)
        with self.assertRaisesRegex(ValueError, "Synthetic"):
            inputs.read(p, Path("unexpected"), "train", t, "history")

    def test_forged_file_and_changed_request_never_reach_decoders(self):
        # Simulate a right-named, right-sized file entirely in memory. Only the
        # embedded public metadata is read. Neither native product is required.
        original_open = Path.open
        for source in meta.SOURCES:
            p = meta.entry(source, False)
            req = inputs.support(p, "train", p["calendar"][0]["origin"], "history")
            fake = Path("artificial") / meta.FILENAMES[source]

            def simulated_open(path, *args, **opts):
                if path == fake:
                    return BytesIO(b"unrecognized artificial bytes")
                return original_open(path, *args, **opts)

            with patch.object(storage, "_stat", return_value=(1,)) as stat, \
                    patch.object(Path, "open", simulated_open), \
                    patch.object(storage, "_daily", side_effect=AssertionError("unexpected HDF5")), \
                    patch.object(storage, "_monthly", side_effect=AssertionError("unexpected TIFF")):
                with self.assertRaisesRegex(ValueError, "request"):
                    storage._load(p, fake, dict(req, last=req["last"] + 1))
                stat.assert_not_called()
                with self.assertRaisesRegex(ValueError, "fingerprint"):
                    storage._load(p, fake, req)
                stat.assert_called_once_with(fake, p["inputs"][fake.name])

    def test_exterior_and_future_perturbations(self):
        generate = synthetic._artificial
        for source in meta.SOURCES:
            p = meta.entry(source, True)
            t = next(row["origin"] for row in p["calendar"] if row["role"] == "validation")
            cutoff = p["dates"].index(t)
            args = p, None, "validation", t
            h = inputs.read(*args, "history")
            lab = inputs.read(*args, "label", h["ids"])
            zero = h["ids"] == 4 * 48 + 5
            self.assertTrue(lab["supervision"][zero].item())
            for change_later in (False, True):
                def altered(product, first, last):
                    z, gaps = generate(product, first, last)
                    outside = np.ones(z.shape[1:], dtype=bool)
                    outside[3:38, 4:39] = False
                    z[:, outside] = np.nan
                    gaps[:, outside] = 1
                    if change_later:
                        times = np.arange(first, last + 1)
                        z[times > cutoff, 4, 5] = np.nan
                        gaps[times[:-1] >= cutoff, 4, 6] = 1
                    return z, gaps

                with patch.object(synthetic, "_artificial", side_effect=altered):
                    after = inputs.read(*args, "history")
                    target = inputs.read(*args, "label", after["ids"])
                for k in h:
                    np.testing.assert_array_equal(h[k], after[k])
                np.testing.assert_array_equal(target["ids"], h["ids"])
                lost = zero & change_later
                if change_later and source == "marand":
                    lost |= h["ids"] == 4 * 48 + 6
                np.testing.assert_array_equal(target["supervision"], lab["supervision"] & ~lost)
                self.assertTrue(np.isnan(target["y"][lost]).all())
                np.testing.assert_array_equal(target["y"][~lost], lab["y"][~lost])

    def test_non_bracketing_epoch_still_controls_label_eligibility(self):
        for source, origin, interior in (("marand", "2022-02-19", "2022-03-03"),
                                         ("ncp", "2024-09-30", "2024-10-31")):
            p = meta.entry(source, True)
            args = p, None, "test", origin
            h = inputs.read(*args, "history")
            ids = h["ids"]
            req = inputs.support(p, "test", origin, "label")
            idx = p["dates"].index(interior)
            self.assertNotIn(idx, req["left"] + req["right"])
            self.assertTrue(req["first"] < idx < req["last"])
            original = storage._load(p, None, req)
            baseline = inputs.read(*args, "label", ids)
            constant = np.flatnonzero(ids == 4*48+5).item()
            self.assertTrue(baseline["supervision"][constant])
            for flag in ([False, True] if source == "marand" else [False]):
                z, gaps = (v.copy() for v in original)
                if flag:
                    gaps[idx-req["first"], 1, 1] = 1
                else:
                    z[idx-req["first"], 1, 1] = np.nan
                with patch.object(storage, "_load", return_value=(z, gaps)):
                    result = inputs.read(*args, "label", ids)
                np.testing.assert_array_equal(ids, result["ids"])
                self.assertFalse(result["supervision"][constant])
                self.assertTrue(np.isnan(result["y"][constant]).all())
                self.assertEqual(baseline["supervision"].sum()-1, result["supervision"].sum())

    def test_local_interpolation(self):
        days, ticks = np.array([0, 60, 120, 180]), np.array([0, 90, 180])
        z = np.array([[1., 13., 7., 4.]] * 2).T
        gaps = np.zeros((3, 2))
        gaps[1, 1] = 1
        good, delta = plans.split_values(days, z, gaps, ticks)
        np.testing.assert_array_equal(good, [True, False])
        np.testing.assert_array_equal(delta[0], [9., -6.])
        self.assertTrue(np.isnan(delta[1]).all())
        with self.assertRaises(ValueError):
            plans.supports(np.array([0, 91, 180]), ticks)
        with self.assertRaises(ValueError):
            plans.split_values(days, z, gaps, ticks[:2])

    def test_malformed_native_headers(self):
        p = meta.entry("marand", True)
        z, gaps = synthetic._artificial(p, 0, 2)
        for bad in ("dates", "grid", "link"):
            with synthetic._hdf(p, 0, z, gaps) as buf:
                with h5py.File(buf, "r+") as f:
                    if bad == "dates":
                        f["imdates"][1] += 1
                    elif bad == "grid":
                        f["post_lon"][()] += 0.1
                    else:
                        f.move("gap", "original")
                        f["gap"] = h5py.SoftLink("original")
                with self.assertRaises(ValueError):
                    storage._daily(buf, p, 0, 2)
        p = meta.entry("ncp", True)
        with synthetic._tiff(p["grid"], z[0]) as mem, mem.open(driver="GTiff") as f:
            with self.assertRaises(ValueError):
                storage._frame(f, dict(p["grid"], dx=0.5), storage.Window(4, 3, 35, 35))


if __name__ == "__main__":
    unittest.main()
