"""CPU-only checks of the frozen trainer using generated histories and labels."""
from __future__ import annotations

from copy import deepcopy
import unittest

import numpy as np
import torch

from insar_stformer import contract, engine, inputs, meta
from insar_stformer.kernels import neural, projection


class TestEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entry = meta.entry("marand", True)
        cls.train = []
        for row in cls.entry["calendar"]:
            args = cls.entry, None, row["role"], row["origin"]
            h = inputs.read(*args, "history")
            if row["role"] == "validation":
                cls.future = h
                break
            cls.train.append((h, inputs.read(*args, "label", h["ids"])))

    def test_closed_prefix(self):
        first, last = self.train
        for pairs in ([first], [first, first], [last, first], [first, (self.future, last[1])]):
            with self.assertRaises(ValueError):
                engine.fit(self.entry, pairs, "cpu")
        altered = deepcopy(self.entry)
        altered["calendar"][0]["latest_label"] = altered["calendar"][1]["horizon_end"]
        with self.assertRaises(ValueError):
            engine.fit(altered, self.train, "cpu")
        with self.assertRaises(ValueError):
            engine.fit(meta.entry("ncp", True), self.train, "cpu")
        with self.assertRaises(ValueError):
            engine.predict(self.entry, {}, self.future, "validation")

    def test_hidden_targets_and_wrong_support(self):
        h = self.future
        for changed in (
            dict(y=np.zeros((len(h["ids"]), 4))), dict(supervision=None), dict(graphs={}),
            dict(source="ncp"), dict(version="foreign"), dict(component="foreign"),
            dict(ids=h["ids"][::-1]), dict(rows=h["rows"] - 1),
            dict(cols=h["cols"] + 1), dict(lon=h["lon"] + 1e-10),
            dict(group=h["group"] + 1), dict(x=h["x"][:, :-1]),
            dict(x=np.full_like(h["x"], np.nan)),
        ):
            with self.subTest(field=next(iter(changed))), self.assertRaises(ValueError):
                engine._history(self.entry, "validation", dict(h, **changed))
        for role in ("test", "train"):
            with self.assertRaises(ValueError):
                engine._history(self.entry, role, h)

    def test_label_alignment_and_missingness(self):
        h, lab = self.train[0]
        ok = lab["supervision"]
        self.assertTrue(ok.any() and not ok.all())
        for changed in (
            dict(origin=self.train[-1][0]["origin"]), dict(ids=lab["ids"][::-1]),
            dict(version="other"), dict(supervision=~ok), dict(supervision=ok.astype(int)),
            dict(y=np.nan_to_num(lab["y"])), dict(y=lab["y"][:, :-1]), dict(graphs={}),
        ):
            pair = h, dict(lab, **changed)
            with self.subTest(field=next(iter(changed))), self.assertRaises(ValueError):
                engine.fit(self.entry, [pair, self.train[-1]], "cpu")

    def test_target_selection_preserves_history_and_graph(self):
        initial = engine._prefix(self.entry, self.train)
        pairs = deepcopy(self.train)
        lab = pairs[0][1]
        hide = np.flatnonzero(lab["supervision"])[::3]
        lab["y"][hide] = np.nan
        lab["supervision"][hide] = False
        changed = engine._prefix(self.entry, pairs)
        left, right = initial[0][0], changed[0][0]
        for key in ("x", "ids", "group"):
            np.testing.assert_array_equal(left[key], right[key])
        self.assertEqual(neural._scale([left]), neural._scale([right]))
        for graph, slots in left["graphs"].items():
            for a, b in zip(slots, right["graphs"][graph], strict=True):
                np.testing.assert_array_equal(a, b)
        # Under the self-distance control the receiver values are repeated,
        # but the real graph's distances and active slots are unchanged.
        arms = ("selfkm.g25.1111", "real.g25.1111", "Z")
        batches = []
        for arm in arms:
            item = neural._item(left, arm)
            batches.append(neural._inputs(item, neural._scale([item]), arm, "cpu"))
        copies, real, plain = batches
        self.assertTrue(torch.equal(copies.distance, real.distance))
        self.assertTrue(torch.equal(copies.active, real.active))
        self.assertTrue(torch.equal(copies.indices, plain.indices))
        self.assertTrue(torch.all(real.indices != copies.indices))
        self.assertTrue(torch.all(plain.distance == 0))

    def test_frozen_training_and_projection(self):
        self.assertEqual((neural.SEEDS, neural.STEPS), ((42, 123, 2026), 96))
        self.assertEqual(len(set(engine._JOBS)), 36)
        self.assertEqual(sum(1 if k in contract.ONE else 3 for k in contract.OUTPUTS), 99)
        rng = np.random.default_rng(139)
        g = self.future["group"]
        anchor, q, ridge = rng.normal(size=(3, len(g), 4))
        local, region = rng.normal(size=(2, 3, len(g), 4))
        parts = projection.components(anchor, q, region, g)
        v = projection.corners(parts, g, local, ridge)
        expected = np.broadcast_to(anchor.mean(0), (3, 4))
        np.testing.assert_allclose(v["LM"].mean(1), expected, atol=1e-12, rtol=0)
        # H4 places zero weight on Q's region-wide correction.
        changed = projection.components(anchor, q + 100., region, g)
        w = projection.corners(changed, g, local, ridge)
        np.testing.assert_array_equal(v["LM"], w["LM"])
