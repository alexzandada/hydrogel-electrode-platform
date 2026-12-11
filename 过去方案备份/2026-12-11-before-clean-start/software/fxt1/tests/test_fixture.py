"""Exercise the fixture through its actual PNN2 runner and local HTTP entry."""
import csv
import json
import struct
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from fixture_test import Console, Server, FixtureSerial, assess_response, assess_voltage, expected_ma, plan_for, query_fixture
from experiment_link import SimSerial, Wire
import runtime_protocol as pnn
import fixture_test


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.console = Console(self.temp.name)

    def tearDown(self):
        self.console.stop()
        if self.console.worker:
            self.console.worker.join(3)
        self.console.disconnect()
        self.temp.cleanup()

    def wait_done(self, seconds=8, heartbeat=True):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            state = self.console.snapshot("fixture-test" if heartbeat else "wrong-tab")
            if not state["active"]:
                return state
            time.sleep(.03)
        self.fail("Fixture did not finish")

    def test_actual_fixture_and_route_plans(self):
        self.assertEqual(expected_ma(0x3FFF, 31), [95, 85, 95, 95, 45])
        self.assertEqual(expected_ma(2, 31), [0, 5, 0, 0, 0])
        self.assertEqual(expected_ma(1, 2), [0]*5)
        self.assertEqual(len(plan_for(dict(mode="scan"))), 14)
        self.assertEqual(len(plan_for(dict(mode="groups"))), 5)
        for value in (0, -1, 0x4000, True):
            with self.assertRaises(ValueError):
                plan_for(dict(upper=value))

    def test_old_firmware_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "专用固件"):
            query_fixture(Wire(SimSerial()))

    def test_cross_wiring_budget_rejects_the_observed_overcurrent_plan(self):
        mapping = (0,1,2,4,4,0,1,2,4,3,0,1,2,4)
        with patch.object(fixture_test, 'RETURN_CHANNELS', mapping):
            self.assertEqual(expected_ma(0x3fff,16,6000), [0,0,0,0,132])
            with self.assertRaisesRegex(ValueError, '负载过大'):
                plan_for(dict(upper=0x3fff,lower=16,voltage_mv=6000))
            with self.assertRaisesRegex(ValueError, '负载过大'):
                plan_for(dict(mode='groups',voltage_mv=5000))
            step=plan_for(dict(upper=(1<<8)|(1<<9),lower=24,voltage_mv=9000))[0]
            self.assertEqual(step['expected'],[0,0,0,54,54])
            groups=plan_for(dict(mode='groups',voltage_mv=3000))
            self.assertEqual(groups[3]['upper'],1<<9)
            self.assertEqual(groups[4]['upper'],(1<<3)|(1<<4)|(1<<8)|(1<<13))
        with patch.object(fixture_test, 'RETURN_CHANNELS', tuple(4 if i==9 else ch for i,ch in enumerate(mapping))):
            groups=plan_for(dict(mode='groups',voltage_mv=3000))
            self.assertEqual(len(groups),4)
            self.assertTrue(all(s['upper'] for s in groups))

    def test_invalid_wiring_does_not_replace_the_active_mapping(self):
        original=fixture_test.RETURN_CHANNELS
        p=Path(self.temp.name)/'wiring.json'
        for mapping in ([0]*13,[True]*14,[5]*14):
            p.write_text(json.dumps(dict(name='bad',return_channels=mapping)),encoding='utf8')
            with self.assertRaises(ValueError):fixture_test.load_wiring(p)
            self.assertEqual(fixture_test.RETURN_CHANNELS,original)

    def test_missing_load_is_not_reported_as_a_pass(self):
        self.assertFalse(assess_response([0]*5, [10, 0, 0, 0, 0])["response_ok"])
        self.assertTrue(assess_response([9.8, .02, -.01, 0, .03], [10, 0, 0, 0, 0])["response_ok"])
        self.assertFalse(assess_response([10, 2, 0, 0, 0], [10, 0, 0, 0, 0])["response_ok"])

    def test_voltage_quality_uses_target_window_not_protection_headroom(self):
        self.assertTrue(assess_voltage(9008, 8980, 9040, 9000)["voltage_ok"])
        self.assertFalse(assess_voltage(9400, 9380, 9420, 9000)["voltage_ok"])
        self.assertFalse(assess_voltage(9008, 8980, 9100, 9000)["voltage_ok"])

    def test_zero_voltage_sample_is_retained_in_reported_minimum(self):
        class ZeroFirstVoltage(FixtureSerial):
            dropped = False
            def _packet(device, kind, payload):
                if kind == 1 and struct.unpack_from('<I', payload, 32)[0] & 1 and not device.dropped:
                    payload = bytearray(payload)
                    struct.pack_into('<I', payload, 36, 0)
                    device.dropped = True
                super()._packet(kind, payload)
        self.console.wire = Wire(ZeroFirstVoltage())
        self.console.device = query_fixture(self.console.wire)
        self.console.source = "simulation"
        self.console.start(dict(owner="fixture-test"))
        state = self.wait_done()
        self.assertEqual(state["status"], "attention")
        self.assertEqual(state["results"][0]["min_vexc_mv"], 0)

    def test_voltage_plan_checks_load_before_enabling_it(self):
        steps = plan_for(dict(mode="voltages"))
        self.assertEqual([s["voltage_mv"] for s in steps], [3000, 5000, 7000, 9000])
        self.assertTrue(all(s["upper"] == 1 for s in steps))
        for target in (3000, 7000, 9000):
            self.assertEqual(plan_for(dict(voltage_mv=target))[0]["expected"][0], target/500)
        with self.assertRaisesRegex(ValueError, "负载过大"):
            plan_for(dict(mode="single", upper=0x3FFF, voltage_mv=9000))
        with self.assertRaisesRegex(ValueError, "负载过大"):
            plan_for(dict(mode="groups", voltage_mv=7000))
        for value in (2999, 9001, True, float("nan")):
            with self.assertRaises(ValueError):
                plan_for(dict(voltage_mv=value))

    def test_custom_voltage_sequence_preserves_order_and_rejects_bad_limits(self):
        values = [8170, 3270, 6540, 9000, 4160, 5730]
        steps = plan_for(dict(mode="voltages", voltages_mv=values))
        self.assertEqual([s["voltage_mv"] for s in steps], values)
        self.assertTrue(all(s["upper"] == 1 and s["lower"] == 31 for s in steps))
        for bad in ([], [9500], [10000], [2999], [True], [3.5], [5000]*13, "3,5"):
            with self.assertRaises(ValueError):
                plan_for(dict(mode="voltages", voltages_mv=bad))

    def test_zero_current_run_finishes_with_attention(self):
        class NoLoad(FixtureSerial):
            def _packet(device, kind, payload):
                if kind == 1:
                    payload = bytearray(payload)
                    struct.pack_into('<5i', payload, 44, 40, 47, 54, 61, 68)
                super()._packet(kind, payload)
        self.console.wire = Wire(NoLoad())
        self.console.device = query_fixture(self.console.wire)
        self.console.source = "simulation"
        self.console.start(dict(owner="fixture-test"))
        state = self.wait_done()
        self.assertEqual(state["status"], "attention")
        self.assertFalse(state["results"][0]["response_ok"])

    def test_bad_sample_quality_is_rejected(self):
        class BadQuality(FixtureSerial):
            def _packet(device, kind, payload):
                if kind == 1:
                    payload = bytearray(payload)
                    struct.pack_into('<I', payload, 32, struct.unpack_from('<I', payload, 32)[0] | 2)
                super()._packet(kind, payload)
        self.console.wire = Wire(BadQuality())
        self.console.device = query_fixture(self.console.wire)
        self.console.source = "simulation"
        self.console.start(dict(owner="fixture-test"))
        state = self.wait_done()
        self.assertEqual(state["status"], "error")
        self.assertIn("质量标记异常", state["detail"])

    def test_fault_between_config_and_started_is_reported(self):
        class FaultOnStart(FixtureSerial):
            def _schedule(device):
                device.faulted = True
                _, index, pattern, _, _, phase, *_ = device.config
                ctx = pnn.CONTEXT.pack(2, index, 0, pattern, phase, 8, 0, 0, 1)
                device._packet(2, struct.pack('<QHH', 100, 6, 9) + ctx + struct.pack('<II', 1, 0))

            def _packet(device, kind, payload):
                if kind == 3 and getattr(device, 'faulted', False):
                    payload = bytearray(payload)
                    struct.pack_into('<HBBH', payload, 4, 9, 0, 1, 4261)
                super()._packet(kind, payload)

        self.console.wire = Wire(FaultOnStart())
        self.console.device = query_fixture(self.console.wire)
        self.console.source = "simulation"
        self.console.start(dict(owner="fixture-test", mode="single"))
        state = self.wait_done()
        self.assertEqual(state["status"], "error")
        self.assertIn("ADC 采样序号中断", state["detail"])
        self.assertIn("故障时 VEXC 4.26 V", state["detail"])
        self.assertEqual(state["voltage_mv"], 4261)
        self.assertNotIn("等待主控超时", state["detail"])
        self.assertEqual(state["samples"], 0)
        self.assertIsNone(state["device"])

    def test_binary_roundtrip_and_csv(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="single", upper=0x3FFF, lower=31))
        state = self.wait_done()
        self.assertEqual(state["status"], "completed", state["detail"])
        result = state["results"][0]
        self.assertEqual(result["expected"], [95, 85, 95, 95, 45])
        for actual, target in zip(result["nominal"], result["expected"]):
            self.assertAlmostEqual(actual, target * .99, delta=.1)
        folder = Path(state["folder"])
        self.assertGreater((folder/"raw.pnn").stat().st_size, 0)
        report = json.loads((folder/"summary.json").read_text(encoding="utf8"))
        self.assertFalse(report["calibrated"])
        with (folder/"samples.csv").open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertTrue(any(row["valid"] == "1" for row in rows))
        ramp = [row for row in rows if row["stage"] == "ramp_down"]
        self.assertTrue(ramp)
        self.assertTrue(all(row["valid"] == "0" and int(row["upper"]) == 0
                            and int(row["lower"]) == 0 for row in ramp))
        transitions = [pnn.event(packet) for packet in pnn.Decoder().feed((folder/"raw.pnn").read_bytes())
                       if packet.kind == 2]
        ramp_at = next(event["time_us"] for event in transitions if event["stage"] == "ramp_down")
        open_at = next(event["time_us"] for event in transitions if event["stage"] == "open_routes")
        rest_at = next(event["time_us"] for event in transitions if event["stage"] == "rest")
        self.assertLess(open_at, ramp_at)
        self.assertEqual(rest_at-ramp_at, 500_000)
        self.assertTrue(all(row["source"] == "simulation" for row in rows))
        self.assertEqual(state["upper"], 0)
        self.assertEqual(state["lower"], 0)

    def test_scan_uses_all_fourteen_and_second_channel_is_85(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="scan"))
        state = self.wait_done(seconds=35)
        self.assertEqual(state["status"], "completed", state["detail"])
        self.assertEqual(len(state["results"]), 14)
        self.assertEqual(state["results"][1]["expected"], [0, 5, 0, 0, 0])

    def test_stop_has_confirmed_terminal(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="scan"))
        time.sleep(.3)
        self.console.stop()
        state = self.wait_done()
        self.assertEqual(state["status"], "stopped", state["detail"])
        self.assertIn("确认关断", state["detail"])

    def test_stop_during_ramp_down_is_immediate(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="single"))
        deadline = time.monotonic()+4
        while time.monotonic() < deadline:
            if self.console.snapshot("fixture-test").get("stage") == "ramp_down":
                break
            time.sleep(.01)
        else:
            self.fail("Ramp-down stage was not observed")
        stopped_at = time.monotonic()
        self.console.stop()
        state = self.wait_done()
        self.assertLess(time.monotonic()-stopped_at, .4)
        self.assertEqual(state["status"], "stopped", state["detail"])
        self.assertEqual((state["upper"], state["lower"]), (0, 0))

    def test_reconnect_clears_simulated_readout(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="single"))
        self.assertEqual(self.wait_done()["status"], "completed")
        self.console.connect("simulation", None)
        state = self.console.snapshot("fixture-test")
        self.assertEqual(state["points"], [])
        self.assertNotIn("folder", state)
        self.assertNotIn("nominal", state)

    def test_disappearing_owner_stops_run(self):
        self.console.connect("simulation", None)
        self.console.start(dict(owner="fixture-test", mode="scan"))
        self.console.seen -= 5
        state = self.wait_done(heartbeat=False)
        self.assertIn(state["status"], ("stopped", "error"))
        self.assertFalse(state["active"])

    def test_local_http_origin_and_preview(self):
        server = Server(0, self.console)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urlopen(server.origin) as reply:
                self.assertIn("电阻测试板", reply.read().decode())
            with self.assertRaises(HTTPError) as error:
                urlopen(Request(server.origin+"/api/connect", data=b'{"source":"simulation"}', method="POST"))
            self.assertEqual(error.exception.code, 403)
            request = Request(server.origin+"/api/connect", data=b'{"source":"simulation"}', method="POST", headers={"Origin": server.origin, "Content-Type": "application/json"})
            with urlopen(request) as reply:
                self.assertTrue(json.load(reply)["ok"])
            with urlopen(server.origin+"/api/state") as reply:
                state = json.load(reply)
                self.assertEqual(state["device"]["firmware"], "FXT1")
                self.assertEqual(state["api_revision"], "fixture-20261120-6")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(2)


if __name__ == "__main__":
    unittest.main()
