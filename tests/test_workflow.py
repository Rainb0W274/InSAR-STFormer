"""Small fault injections. No network, model fitting or provider inputs."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from insar_stformer import contract as c, evaluate, fetch, meta, runtime, workflow


class TestGuards(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.home = Path(d.name).resolve()
        self.log = runtime.Log(self.home)
        self.job = workflow.Session("synthetic", self.log, dict.fromkeys(meta.SOURCES), "cpu")

    def test_stage_order(self):
        with patch("insar_stformer.inputs.read") as reader:
            for task in [("label", "train", "ncp", "2017-09-30"),
                         ("history", "train", "marand", "2018-02-28"),
                         ("history", "validation", "ncp", "2021-09-30"),
                         ("label", "test", "marand", "2022-02-19")]:
                with self.assertRaises(ValueError):
                    self.job.read(*task)
            reader.assert_not_called()
        tasks = self.job.tasks
        for role in ("validation", "test"):
            joint = tasks.index(("joint", role))
            for s, t in workflow.order(self.job.p, role):
                self.assertLess(tasks.index(("seal", role, s, t)), joint)
                self.assertGreater(tasks.index(("label", role, s, t)), joint)
        for mode in ("portable", "development"):
            session = workflow.Session(mode, self.log, {}, "cpu")
            self.assertNotIn("test", session.roles)
        self.assertLess(tasks.index(("audit", "validation")),
                        tasks.index(("history", "test", "ncp", "2023-09-30")))

    def test_wrong_cohort_and_repeat(self):
        task = ("train", "ncp", "2017-09-30")
        history = self.job.read("history", *task)
        with patch("insar_stformer.inputs.read") as reader:
            with self.assertRaises(ValueError):
                self.job.read("label", *task, history["ids"][1:])
            reader.assert_not_called()
        self.job.read("label", *task, history["ids"])
        with self.assertRaises(ValueError):
            self.job.read("label", *task, history["ids"])

    def test_forecast_binding(self):
        ids = np.arange(15, dtype=np.int64)
        pred = {k: np.zeros((1 if k in c.ONE else 3, len(ids), 4)) for k in c.OUTPUTS}
        group = ids // 5
        key = ("ncp", "2021-09-30")
        values = ids, group, pred
        self.job.held[key] = values
        self.job.receipts[key] = workflow.bind(*values)
        self.job.check_held(*key)
        for a in [group, ids, pred["F.LM"]]:
            a.flat[-1] += 1
            with self.assertRaises(ValueError):
                self.job.check_held(*key)
            a.flat[-1] -= 1
        del pred["ridge"]
        with self.assertRaises(ValueError):
            workflow.bind(*values)

    def test_prior_seal_blocks_next_history(self):
        with patch.object(self.job, "check_models"), patch.object(self.job, "read") as read:
            key = ("ncp", "2021-09-30")
            ids = np.arange(14, dtype=np.int64)
            pred = {k: np.zeros((1 if k in c.ONE else 3, len(ids), 4)) for k in c.OUTPUTS}
            self.job.held[key] = ids, ids // 5, pred
            self.job.receipts[key] = workflow.bind(*self.job.held[key])
            pred["F.LM"][1, 0, 0] = .5
            with self.assertRaisesRegex(ValueError, "Changed cohort"):
                self.job.forecast("validation", "marand", "2020-03-01")
            read.assert_not_called()

    def test_journal_and_overwrite(self):
        self.log.event("request", kind="history")
        self.log.check()
        path = self.home/"001-request.json"
        with self.assertRaises(FileExistsError):
            self.log.save(path.name, {})
        path.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.log.check()
        with self.assertRaises(FileExistsError):
            runtime.fresh(self.home, self.home.parent/"mirror")
        with self.assertRaises(ValueError):
            runtime.fresh(self.home/"raw"/"out", self.home/"raw")

    def test_close_calls(self):
        obs = evaluate.compare({"gain": c.EPS+1e-12}, {"gain": c.EPS})
        self.assertLess(obs["worst"]["abs"], evaluate.TOL)
        self.assertFalse(obs["matched"])
        self.assertEqual(obs["counts"]["changed_direction"], 1)
        status = dict(mode="replay", products={s: dict(eligible=True) for s in meta.SOURCES},
                      check=dict(matched=False, counts=dict(directions=472)))
        with self.assertRaises(ValueError):
            workflow.authorize(status, "replay")
        status["check"]["matched"] = True
        workflow.authorize(status, "replay")
        status["products"]["marand"]["eligible"] = False
        with self.assertRaises(ValueError):
            workflow.authorize(status, "replay")

    def test_lock_and_file_identity(self):
        plan = meta.protocol()
        plan["training"]["updates"] += 1
        with self.assertRaises(ValueError):
            c.closed(plan)
        with self.assertRaises(ValueError):
            meta.locked("protocol.json", "f"*64)
        raw = b"abcd"
        record = dict(bytes=4, sha256=hashlib.sha256(raw).hexdigest(),
                      md5=hashlib.md5(raw, usedforsecurity=False).hexdigest())
        dest = self.home/"orig"
        dest.write_bytes(raw)
        fetch.verify(dest, record)
        for changed in (b"ab", b"abce"):
            dest.write_bytes(changed)
            with self.assertRaises(ValueError):
                fetch.verify(dest, record)

    def test_ceda_ranges(self):
        class Fake:
            header = "bytes 2-3/4"
            def open(self, request, timeout):
                self.asked = request.get_header("Range")
                r = io.BytesIO(b"cd")
                r.status, r.headers = 206, {"Content-Range": self.header}
                return r

        op = Fake()
        url = "https://example.org/original"
        self.assertEqual(fetch._span(url, 2, 4, 4, op), b"cd")
        self.assertEqual(op.asked, "bytes=2-3")
        op.header = "bytes 0-1/4"
        with self.assertRaises(ValueError):
            fetch._span(url, 2, 4, 4, op)

    def test_chunk_identity(self):
        class Opener:
            def __init__(self, header):
                self.header = header

            def open(self, request, timeout):
                response = io.BytesIO(b"cd")
                response.status = 206
                response.headers = {"Content-Range": self.header}
                return response

        for header in ["bytes 2-3/4", "bytes 0-1/4"]:
            out = io.BytesIO()
            out.write(b"ab")
            record = dict(bytes=4, url="https://example.org/file")
            if header.startswith("bytes 2"):
                fetch._transfer(out, record, Opener(header))
                self.assertEqual(out.getvalue(), b"abcd")
            else:
                with self.assertRaises(ValueError):
                    fetch._transfer(out, record, Opener(header))
                self.assertEqual(out.getvalue(), b"ab")
