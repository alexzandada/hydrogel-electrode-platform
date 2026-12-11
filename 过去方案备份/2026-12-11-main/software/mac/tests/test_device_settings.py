import json
import struct
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_link import Wire, SimSerial, INFO, raw_limit_for_ma, SET_DEVICE_SETTINGS
from experiment_runner import Workbench
from experiment_server import Server


class DeviceSettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wb = Workbench(Path(self.tmp.name))
        self.addCleanup(self.wb.shutdown)
        self.wb.connect("simulation")

    def request(self, **extra):
        return dict(mode="01",sample_id="settings",upper=[1],lower=[1],
                    stimulus=dict(mv=2000,wave="continuous",duration_ms=200),**extra)

    def test_boundaries_and_all_rates_are_confirmed_with_raw_threshold(self):
        for interval in (512, 1024, 2048):
            for current in (1, 200, 500, 1000):
                info = self.wb.configure_device(interval, current)
                self.assertEqual((info["sample_interval_us"], info["current_limit_ma"]), (interval, current))
                self.assertEqual(info["raw_limit"], raw_limit_for_ma(current))

    def test_invalid_values_do_not_change_either_setting(self):
        before = self.wb.refresh_device()
        for interval, current in ((256,200),(512,0),(512,1001),(512,True),(512,"200"),(512,200.0),(True,200)):
            with self.subTest(interval=interval,current=current), self.assertRaises(ValueError):
                self.wb.configure_device(interval,current)
            self.assertEqual(self.wb.refresh_device(),before)

    def test_ack_failure_clears_connection_and_route_certainty(self):
        with patch.object(self.wb.wire,"set_settings",side_effect=OSError("no acknowledgement")):
            with self.assertRaises(OSError):
                self.wb.configure_device(512,500)
        self.assertIsNone(self.wb.device)
        self.assertIsNone(self.wb.state["routes_confirmed"])

    def test_start_cannot_override_connection_settings_or_use_stale_limit(self):
        self.wb.configure_device(512,500)
        for change in (dict(sample_interval_us=1024), dict(current_limit_ma=200)):
            with self.assertRaises(ValueError):
                self.wb.start(self.request(**change),str(uuid4()),False)
        self.assertFalse(list(Path(self.tmp.name).rglob("experiment.json")))
        self.assertEqual(self.wb.refresh_device()["current_limit_ma"],500)

    def test_settings_lock_and_record_snapshot(self):
        self.wb.configure_device(512,500)
        owner=str(uuid4())
        ref=self.wb.start(self.request(sample_interval_us=512,current_limit_ma=500),owner,False)
        with self.assertRaises(ValueError):
            self.wb.configure_device(1024,200)
        deadline=time.monotonic()+4
        while self.wb.state_for(owner)["run"]["status"] not in ("completed","error","fault","stopped"):
            self.assertLess(time.monotonic(),deadline)
            time.sleep(.01)
        self.assertEqual(self.wb.state["status"],"completed")
        path=Path(self.tmp.name)/ref
        meta=json.loads((path/"experiment.json").read_text())
        summary=json.loads((path/"summary.json").read_text())
        self.assertEqual(meta["device"]["current_limit_ma"],500)
        self.assertEqual(summary["current_limit_ma"],500)
        self.assertEqual(summary["raw_limit"],raw_limit_for_ma(500))

    def test_legacy_info_remains_readable_but_cannot_apply_new_settings(self):
        class Legacy(SimSerial):
            def _packet(s,kind,payload):
                super()._packet(kind,payload[:36] if kind==3 else payload)
        self.wb.wire.close()
        self.wb.wire=Wire(Legacy())
        self.assertFalse(self.wb.refresh_device()["device_settings_supported"])
        with self.assertRaisesRegex(ValueError,"新版"):
            self.wb.configure_device(512,200)

    def test_firmware_ack_with_wrong_raw_threshold_is_rejected(self):
        class Bad(SimSerial):
            def _packet(s,kind,payload):
                if kind==3:
                    payload=bytearray(payload)
                    struct.pack_into("<I",payload,16,1)
                super()._packet(kind,payload)
        with self.assertRaises(ValueError):
            Wire(Bad()).info()

    def test_raw_invalid_combined_command_keeps_both_settings(self):
        wire=self.wb.wire
        before=wire.info()
        after=wire.info(SET_DEVICE_SETTINGS,struct.pack("<II",512,1001))
        self.assertEqual(after,before)

    def test_settings_http_endpoint_and_range_errors(self):
        with Server(0,self.wb) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def post(current):
                return urlopen(Request(server.origin+"/api/device-settings",
                    data=json.dumps(dict(sample_interval_us=512,current_limit_ma=current)).encode(),
                    headers={"Origin":server.origin,"X-PNN-Console":"1","Content-Type":"application/json"}))
            try:
                with post(1000) as response:
                    self.assertEqual(json.load(response)["current_limit_ma"],1000)
                with self.assertRaises(HTTPError):post(1001)
                self.assertEqual(self.wb.device["current_limit_ma"],1000)
            finally:
                server.shutdown();thread.join()
