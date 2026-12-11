import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_link import SimSerial, Wire, INFO


class RateInfoTests(unittest.TestCase):
    def test_old_firmware_without_rate_defaults_to_976_hz(self):
        class Legacy(SimSerial):
            def _packet(s, kind, payload):
                super()._packet(kind, payload[:INFO.size] if kind == 3 else payload)
        info = Wire(Legacy()).info()
        self.assertEqual(info["sample_interval_us"], 1024)
        self.assertEqual(info["sample_intervals_us"], [])

    def test_extended_info_reports_rate_and_rejects_invalid_period(self):
        for interval in (256, 512, 0, 999):
            class Extended(SimSerial):
                def _packet(s, kind, payload):
                    if kind == 3:
                        payload = payload[:INFO.size] + struct.pack("<III", interval, 180, 150)
                    super()._packet(kind, payload)
            if interval in (256, 512):
                info = Wire(Extended()).info()
                self.assertEqual(info["sample_rate_hz"], 1e6/interval)
                self.assertEqual(info["max_adc_read_us"], 180)
            else:
                with self.assertRaises(ValueError):
                    Wire(Extended()).info()

    def test_rate_switch_requires_matching_acknowledgement(self):
        wire = Wire(SimSerial())
        self.assertEqual(wire.info()["sample_intervals_us"], [512,1024,2048])
        for interval in (2048, 512, 1024, 512):
            self.assertEqual(wire.set_rate(interval)["sample_interval_us"], interval)
        class IgnoresRate(SimSerial):
            def write(s, data):
                size = super().write(data)
                s.interval_us = 1024
                return size
            def _packet(s, kind, payload):
                if kind == 3:
                    payload = bytearray(payload)
                    struct.pack_into("<I", payload, INFO.size, 1024)
                super()._packet(kind, payload)
        with self.assertRaises(OSError):
            Wire(IgnoresRate()).set_rate(512)
