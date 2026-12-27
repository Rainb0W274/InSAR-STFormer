"""Negative controls for aggregate checks, with no native measurements."""
from pathlib import Path
from unittest import TestCase

import report
from ci import receipts
from insar_stformer import meta


class Evidence(TestCase):
    def setUp(self):
        self.row = report.load(Path(report.ROOT/"insar_stformer/reference/test.json"),
                               report.PINS["test"])["windows"][1]
        self.z = self.row["stats"]
        report.compare(self.row)

    def test_coverage_flag_cannot_override_counts(self):
        self.z.update(history=0, n=-9)
        with self.assertRaisesRegex(ValueError, "coverage"):
            report.compare(self.row)

    def test_seed_count_is_method_specific(self):
        candidate = self.z["methods"]["F.LM"]
        candidate["seeds"] = [dict(candidate, seed=None)]
        zero = self.z["methods"]["zero"]
        zero["seeds"] = [dict(zero["seeds"][0], seed=i) for i in (42, 123, 2026)]
        self.assertEqual(sum(len(v["seeds"]) for v in self.z["methods"].values()), 99)
        with self.assertRaisesRegex(ValueError, "Seed identifiers"):
            report.compare(self.row)

    def test_loss_cannot_be_relabeled_tie_inside_numeric_tolerance(self):
        D = report.Decimal
        a = self.z["methods"]["F.LM"]
        b = self.z["methods"]["zero"]
        b["seeds"][0]["net"] = b["net"] = a["net"] - D("5e-10")
        b["net_seeds"] = [b["net"]]
        b["cumulative"][-1] = b["seeds"][0]["cumulative"][-1] = b["net"]
        self.z["primary"]["zero"]["net"].update(gain=D(0), win=False)
        with self.assertRaisesRegex(ValueError, "Inconsistent contrast"):
            report.compare(self.row)

    def test_marand_2022_sum_does_not_imply_four_improvements(self):
        m = self.z["methods"]
        gains = [a-b for a,b in zip(m["ridge"]["by_step"], m["F.LM"]["by_step"], strict=True)]
        self.assertEqual([g > 0 for g in gains], [True, False, False, True])
        self.assertAlmostEqual(float(sum(gains)), .663603, places=6)
        self.assertLess(m["ridge"]["net"], m["F.LM"]["net"])

    def test_support_is_not_an_arbitrary_range(self):
        from insar_stformer.native import plans
        for s in meta.SOURCES:
            p = meta.entry(s, True)
            for row in p["calendar"]:
                for k in ("history", "label"):
                    args = p, row["role"], row["origin"], k
                    self.assertEqual(receipts.support(*args), plans.support(*args))
