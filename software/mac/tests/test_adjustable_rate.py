import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_plan import compile_plan
from experiment_runner import Workbench


class AdjustableRateTests(unittest.TestCase):
    def test_all_rates_reach_records_with_matching_timestamp_checks(self):
        with tempfile.TemporaryDirectory() as folder:
            wb = Workbench(Path(folder))
            self.addCleanup(wb.shutdown)
            wb.connect("simulation")
            owner = str(uuid4())
            for interval in (2048, 1024, 512, 2048, 512):
                wb.configure_device(interval, 200)
                request = dict(mode="01", sample_id="rate-test", sample_interval_us=interval,
                               upper=[1], lower=[1], stimulus=dict(mv=2000,wave="continuous",duration_ms=200))
                ref = wb.start(request,owner,False)
                # Changing the rate cannot bypass the active-run lock.
                with self.assertRaises(ValueError):
                    wb.start(request | {"sample_interval_us":1024},owner,False)
                until = time.monotonic()+4
                while wb.state_for(owner)["run"]["status"] not in ("completed","stopped","fault","error"):
                    if time.monotonic()>until:
                        self.fail("run did not finish")
                    time.sleep(.01)
                state = wb.state_for(owner)["run"]
                self.assertEqual(state["status"],"completed",state.get("detail"))
                path = Path(folder)/ref
                metadata = json.loads((path/"experiment.json").read_text())
                summary = json.loads((path/"summary.json").read_text())
                self.assertEqual(metadata["configuration"]["sample_interval_us"],interval)
                self.assertEqual(metadata["compiled_plan"]["sample_interval_us"],interval)
                self.assertEqual(metadata["device"]["sample_interval_us"],interval)
                self.assertEqual(summary["sample_rate_hz"],1e6/interval)
                self.assertFalse(any(summary["integrity"].values()))

    def test_unstable_and_malformed_rates_are_rejected(self):
        request = dict(mode="01",sample_id="rate-test",upper=[1],lower=[1],
                       stimulus=dict(mv=2000,wave="continuous",duration_ms=200))
        for interval in (256,0,True,512.0,"512",None):
            with self.subTest(interval=interval), self.assertRaises(ValueError):
                compile_plan(request | {"sample_interval_us":interval})

    def test_rate_failure_does_not_start_capture(self):
        with tempfile.TemporaryDirectory() as folder:
            wb = Workbench(Path(folder)); self.addCleanup(wb.shutdown)
            wb.connect("simulation")
            request = dict(mode="01",sample_id="rate-test",sample_interval_us=512,upper=[1],lower=[1],
                           stimulus=dict(mv=2000,wave="continuous",duration_ms=200))
            with patch.object(wb.wire,"set_settings",side_effect=OSError("not acknowledged")):
                with self.assertRaises(OSError):
                    wb.configure_device(512, 200)
            self.assertIsNone(wb.worker)
            self.assertIsNone(wb.device)
            self.assertEqual(list(Path(folder).iterdir()),[])
