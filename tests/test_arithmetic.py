"""Independent, CPU-only counterexamples to common forecast and scoring errors."""
from __future__ import annotations

import unittest

import numpy as np
import torch

from insar_stformer import contract as c, engine, score
from insar_stformer.kernels import graph, linear, neural


def _steps(values):
    return np.repeat(np.asarray(values, dtype=np.float64)[:, None], 4, axis=1)


def _blank(n):
    return {k: np.zeros((1 if k in c.ONE else 3, n, 4)) for k in c.OUTPUTS}


class Arithmetic(unittest.TestCase):
    def test_missing_targets_do_not_change_the_ridge_scaler(self):
        # Scale^2 is 8/3 for all three histories. The loss has only two rows.
        # Raw slope is 6 / (2 + 0.1 * 2 * 8/3) = 45/19, mean fit = 5 at x=1.
        x = np.array([[0.], [2.], [4.]])
        reg = linear._ridge(x, _steps([2, 8, np.nan]))
        np.testing.assert_allclose(reg.scale ** 2, [8/3])
        np.testing.assert_allclose(reg(x), _steps([50/19, 140/19, 230/19]))

    def test_forward_errors_exclude_each_target_origin(self):
        # Constant histories leave just an intercept. Prefix means are 2 and 16/5.
        def pair(y):
            return {"x": np.zeros((3, 8))}, {"y": _steps(y)}

        pairs = [pair([0, 3, 3]), pair([2, 8, np.nan]), pair([7, 7, 10])]
        err = linear._forward(pairs)
        np.testing.assert_allclose(err, _steps([0, 6, np.nan, 19/5, 19/5, 34/5]))
        pairs[-1][1]["y"] += 1000
        changed = linear._forward(pairs)
        np.testing.assert_array_equal(changed[:3], err[:3])
        np.testing.assert_allclose(changed[3:] - err[3:], 1000)

    def test_training_centers_use_two_different_populations(self):
        # A whole group is unlabelled. In group 3 the historical center is 5
        # but the center of the two observable targets is 3.
        h = dict(source="example", component="mm", version="v", origin="year",
                 ids=np.arange(5), group=np.array([3, 3, 3, 8, 8]))
        mask = np.array([True, False, True, False, False])
        lab = dict(h, supervision=mask, y=_steps([1, np.nan, 5, np.nan, np.nan]))
        rows, targets = neural._local_target(h, lab, "cpu")
        np.testing.assert_array_equal(rows.numpy(), [0, 2])
        np.testing.assert_array_equal(targets.numpy(), _steps([-2, 2]))
        p = torch.tensor(_steps([1, 9, 5, 8, 6]), device="cpu", dtype=torch.float32)
        centered = neural._center(p, neural._membership(h, "cpu"))
        np.testing.assert_array_equal(centered.numpy(), _steps([-4, 4, 0, 1, -1]))

    def test_ring_uses_second_draw_at_four_km(self):
        # A regular 11x11 grid at one kilometre spacing. Enumerate offsets at
        # the center without the kernel's padded lookup or slot builder.
        axis = np.arange(11)
        row, col = np.repeat(axis, 11), np.tile(axis, 11)
        deg = 180 / (6371.0088 * np.pi)
        h = dict(ids=np.arange(121), rows=row, cols=col, lat=-row*deg, lon=col*deg)
        idx, km = graph.ring(h, 0.)
        offsets = []
        for dr in range(6):
            for dc in range(-5, 6):
                if dr > 0 or dc > 0:
                    d = round((dr*dr + dc*dc) ** .5, 9)
                    offsets.append((round(abs(d - 4), 9), dr, dc, d))
        selected = sorted(offsets)[:8]
        rng = np.random.default_rng(139)
        first = rng.integers(2, size=(121, 8))[60]
        signs = rng.integers(2, size=(121, 8))[60]
        self.assertFalse(np.array_equal(first, signs))
        delta = np.array([dr * 11 + dc for _, dr, dc, _ in selected])
        np.testing.assert_array_equal(idx[60], 60 + (2*signs - 1)*delta)
        np.testing.assert_array_equal(km[60], [d for _, _, _, d in selected])

    def test_h4_corners_with_unequal_blocks(self):
        # Pure algebra, below the data support thresholds. Sparse block IDs with
        # sizes 2 and 1 distinguish a site mean from an unweighted block mean.
        def triple(v):
            return np.stack([_steps(v)] * 3)

        g = np.array([3, 3, 8])
        base = {"res_self": _steps([2, 6, 7])[None]}
        raw = {"D": _steps([1, 3, 1]), "Q": _steps([10, 10, 3]),
               "R": _steps([4, -4, 0]), "Z": triple([3, 1, 1]),
               "selfkm.g25.1111": triple([5, 1, 7]),
               "selfkm.all.1111": triple([8, 12, 5]),
               "real.g25.1111": triple([2, -2, 0])}
        # F has mean 5. Half the between-block adjustment is (4,4,-8)/3.
        # The separate D control uses delta = mean(Q-D) = 6.
        expected = {
            "F.L": [4, 4, 7], "F.LM": [16/3, 16/3, 13/3],
            "F.LC": [2, 6, 7], "F.G": [10/3, 22/3, 13/3],
            "F.R": [5, 3, 7], "F.RM": [19/3, 13/3, 13/3],
            "F.S": [4.5, 4.5, 6], "F.Z": [3.5, 4.5, 7],
            "shrink46": [3, 5, 7], "real.g25.L": [4, 4, 7],
            "P00": [2.5, 1.5, 1], "P10": [8.5, 7.5, 7],
            "P01": [4.5, 3.5, -3], "P11": [10.5, 9.5, 3],
            "D.L": [2.5, 1.5, 1], "D.LM": [19/6, 13/6, -1/3],
            "D.LC": [.5, 3.5, 1], "D.G": [7/6, 25/6, -1/3],
        }
        out = engine._compose(base, raw, g)
        self.assertEqual(set(out), set(base) | set(expected))
        for name, v in expected.items():
            with self.subTest(name=name):
                known = _steps(v)[None] if name in ("F.R", "shrink46") else triple(v)
                np.testing.assert_allclose(out[name], known, atol=1e-13, rtol=0)

    def test_seed_cancellation_missing_support_and_block_contrasts(self):
        # The first two prediction errors cancel across seeds, but their losses
        # must survive. One extraneous historical site has no complete target.
        y = _steps([0, 0, np.nan, 0])
        mask = np.array([True, True, False, True])
        g = np.array([3, 3, 3, 8])
        e = np.array([[2, -1, 1, 0], [-1, -2, 1, 0], [999]*4, [3, -2, -1, 3.]])
        pred = _blank(4)
        pred["F.LM"] = np.stack([e, -e, e*0])
        pred["hgb"][:, :, 0] = 3
        result = score.window(pred, g, y, mask)
        self.assertFalse(result["coverage"]["passed"])
        self.assertEqual((result["history"], result["n"]), (4, 3))
        a = result["methods"]["F.LM"]
        self.assertEqual([v["seed"] for v in a["seeds"]], [42, 123, 2026])
        self.assertEqual([v["seed"] for v in result["methods"]["hgb"]["seeds"]], [43])
        # First net errors are (2,-2,3). The block means after masking are 0,3.
        first = a["seeds"][0]
        for k, v in dict(net=7/3, step=17/12, bias=1, region=1, between=2,
                         within=8/3, mse=17/3).items():
            self.assertAlmostEqual(first[k], v)
        np.testing.assert_allclose(first["by_step"], [2, 5/3, 1, 1])
        np.testing.assert_allclose(first["cumulative"], [2, 5/3, 4/3, 7/3])
        self.assertAlmostEqual(a["bias"], 0)
        self.assertAlmostEqual(a["region"], 2/3)
        self.assertAlmostEqual(a["net"], 14/9)
        self.assertAlmostEqual(a["step"], 17/18)
        p = result["primary"]["hgb"]
        self.assertAlmostEqual(p["net"]["gain"], 13/9)
        self.assertAlmostEqual(p["step"]["gain"], -7/36)
        self.assertEqual(p["step"]["signs"], [-1, -1, 1])
        self.assertEqual((p["net"]["block_wins"], p["step"]["block_wins"]), (2, 1))
        self.assertIsNone(result["primary"]["zero"]["step"]["relative_pct"])
        self.assertAlmostEqual(result["secondary"]["F.LM vs F.G"]["net"]["gain"], -14/9)
        self.assertEqual((len(result["primary"]), len(result["secondary"])), (46, 13))

    def test_paired_block_draws_weight_sites_and_repeated_blocks(self):
        sizes = [25, 47, 92, 130, 206]
        gains = [4, -3, 9, -1, 2]
        group = np.repeat([1, 3, 8, 9, 13], sizes)
        n = len(group)
        pred = _blank(n)
        pred["F.LM"][:, :, 0] = 4
        pred["ridge"][:, :, 0] = 4 + np.repeat(gains, sizes)
        result = score.window(pred, group, np.zeros((n, 4)), np.ones(n, dtype=bool))
        self.assertTrue(result["coverage"]["passed"])
        # Recompute with a scalar site count per sampled block occurrence.
        draws = np.random.default_rng(4300).integers(0, 5, (2000, 5))
        values = [sum(gains[i] * sizes[i] for i in sample) / sum(sizes[i] for i in sample)
                  for sample in draws]
        bounds = np.quantile(values, [.025, .975])
        for k, scale in (("net", 1), ("step", .25)):
            p = result["primary"]["ridge"][k]
            self.assertEqual(p["block_wins"], 3)
            np.testing.assert_allclose([p["low"], p["high"]], bounds*scale)

    def test_one_tie_blocks_the_joint_claim(self):
        self.assertEqual(c.CANDIDATE, "F.LM")
        self.assertEqual((len(set(c.REFS)), len(set(c.ONE)), len(set(c.OUTPUTS))), (46, 27, 51))
        above = float(np.nextafter(1e-10, np.inf))
        d = {k: [[above, above], [above, above]] for k in c.REFS}
        self.assertEqual(c.decision(d, True), "pass")
        d["F.S"][1][1] = 1e-10
        self.assertEqual(c.decision(d, True), "fail")
        self.assertEqual(c.combine("pass", "fail"), "fail")
        self.assertEqual(c.combine("fail", c.decision(d, False)), "indeterminate")
        del d["F.S"]
        with self.assertRaises(ValueError):
            c.decision(d, True)


if __name__ == "__main__":
    unittest.main()
