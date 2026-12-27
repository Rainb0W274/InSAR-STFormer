"""Device gates and numerical drift checks with no device allocation."""
from __future__ import annotations

import math
import unittest
from unittest.mock import patch

import compare
from insar_stformer import runtime, workflow


class Portability(unittest.TestCase):
    def test_portable_has_no_later_tasks(self):
        for mode, device in (("portable", "cpu"), ("portable-cuda", "cuda")):
            job = workflow.Session(mode, None, {}, device)
            self.assertEqual(job.roles, ["validation"])
            self.assertFalse(any("test" in task for task in job.tasks))
            self.assertNotIn(mode, runtime.STRICT)
        self.assertEqual(runtime.STRICT, ("development", "replay"))

    def test_synthetic_cuda_rejects_download_before_any_work(self):
        with patch.object(workflow.fetch, "acquire") as get:
            for mode in ("synthetic-cuda", "synthetic", "synthetic-gpu"):
                with self.assertRaisesRegex(ValueError, "offline"):
                    workflow.execute(mode, None, None, True)
            get.assert_not_called()

    def test_no_gpu_fallback(self):
        versions = {**runtime.VERSIONS, "torch": "2.5.1+cu121"}
        with (patch.object(runtime, "version", side_effect=versions.__getitem__),
              patch.object(runtime.platform, "system", return_value="Windows"),
              patch.object(runtime.platform, "machine", return_value="AMD64"),
              patch.object(runtime.torch.cuda, "is_available", return_value=False),
              patch.object(runtime.torch.cuda, "get_device_name") as query):
            for mode in ("development", "replay", "synthetic-cuda", "portable-cuda"):
                with self.assertRaisesRegex(ValueError, "Windows cu121"):
                    runtime.environment(mode)
            query.assert_not_called()

    def test_foreign_gpu_cannot_satisfy_strict_replay(self):
        versions = {**runtime.VERSIONS, "torch": "2.5.1+cu121"}
        with (patch.object(runtime, "version", side_effect=versions.__getitem__),
              patch.object(runtime.platform, "system", return_value="Windows"),
              patch.object(runtime.platform, "machine", return_value="AMD64"),
              patch.object(runtime.torch.cuda, "is_available", return_value=True),
              patch.object(runtime.torch.cuda, "get_device_name", return_value="other"),
              patch.object(runtime.torch.version, "cuda", "12.1"),
              patch.object(runtime.torch.backends.cudnn, "version", return_value=90100)):
            for mode in ("development", "replay", "synthetic-gpu"):
                with self.assertRaisesRegex(ValueError, "Unregistered device"):
                    runtime.environment(mode)

    def test_distinct_contracts(self):
        with self.assertRaisesRegex(ValueError, "source or lock"):
            compare.compare({"code": {"run": "a"}}, {"code": {"run": "b"}})

    def test_synthetic_input_drift(self):
        def sample(digest):
            return {"code": {}, "inputs": {"a": {"x": digest}}}
        with self.assertRaisesRegex(ValueError, "Input drift"):
            compare.compare(sample("a"), sample("b"))

    def test_crossing_a_small_margin(self):
        got = compare.delta({"a": compare.EPS}, {"a": compare.EPS + 1e-15}, directions=True)
        self.assertEqual(got["direction_changes"], 1)
        self.assertEqual(got["location"], "a")

    def test_metric_inventory_and_bad_numbers(self):
        with self.assertRaises(ValueError):
            compare.delta({"a": 1.}, {"b": 1.})
        with self.assertRaises(ValueError):
            compare.delta({"a": 1.}, {"a": math.nan})
        with self.assertRaises(ValueError):
            compare.metrics([])
