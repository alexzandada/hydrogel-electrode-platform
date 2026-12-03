import json
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
import runtime_protocol as pnn
from experiment_feedback import REASONS, fault_message, failure_detail
from experiment_link import SimSerial, Wire, raw_limit_for_ma
from experiment_runner import Workbench
from experiment_server import record_feedback
from experiment_plan import compile_plan


class ChannelFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.wb = Workbench(Path(self.tmp.name))
        self.addCleanup(self.wb.shutdown)

    def request(self):
        return dict(mode="02", sample_id="fault-test", upper=[1], lower=[1], steps=[
            dict(kind="segment", mv=3000, wave="continuous", duration_ms=100),
            dict(kind="segment", mv=4000, wave="continuous", duration_ms=100)])

    def execute(self, stream):
        self.wb.wire = Wire(stream)
        self.wb.device = dict(self.wb.wire.info(), source="simulation", port=None)
        owner = str(uuid4())
        ref = self.wb.start(self.request(), owner, False)
        deadline = time.monotonic() + 5
        while self.wb.state_for(owner)["run"]["status"] not in ("fault", "error", "completed", "stopped"):
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.01)
        return self.wb.state_for(), json.loads((self.wb.root / ref / "summary.json").read_text())

    def test_defaults_and_device_reboot_keep_last_applied_pair(self):
        storage = {}
        wire = Wire(SimSerial(storage))
        info = wire.info()
        self.assertEqual(info["current_limit_ma"], 500)
        self.assertEqual(info["current_limit_scope"], "channel")
        self.assertTrue(info["settings_persistent"])
        wire.set_settings(2048, 650)
        wire.close()
        # A new device instance represents reset/power loss, not page storage.
        boot = Wire(SimSerial(storage)).info()
        self.assertEqual((boot["sample_interval_us"], boot["current_limit_ma"]), (2048, 650))
        wire = Wire(SimSerial(storage))
        wire.set_rate(512)
        boot = Wire(SimSerial(storage)).info()
        self.assertEqual((boot["sample_interval_us"], boot["current_limit_ma"]), (512, 650))

    def test_second_step_overcurrent_is_short_chinese_and_retains_diagnostics(self):
        class Fault(SimSerial):
            def _schedule(s):
                if s.config[1] == 2:
                    # Terminal event reports confirmed-off routes and trip T19.
                    s._packet(2, struct.pack("<QHH", s.last_time + 1000, 6, 12) +
                        pnn.CONTEXT.pack(1, 2, 1, s.config[2], s.config[5], 8, 0, 0, 1) +
                        struct.pack("<II", 5, raw_limit_for_ma(650)))
                else:
                    super()._schedule()
        state, summary = self.execute(Fault())
        detail = state["run"]["detail"]
        self.assertEqual(summary["status"], "fault")
        self.assertEqual(summary["segments_done"], 1)
        for text in ("第2步", "电压步骤 2", "T19过流", "650.0>500mA", "已确认关断"):
            self.assertIn(text, detail)
        self.assertNotIn("overcurrent", detail)
        self.assertLess(len(detail), 100)
        self.assertEqual(summary["failure"]["code"], "overcurrent")
        self.assertEqual(summary["failure"]["event"]["arg0"], 5)
        self.assertEqual(summary["current_limit_scope"], "channel")
        self.assertTrue(summary["settings_persistent"])

    def test_driver_error_has_step_and_does_not_claim_shutdown_confirmation(self):
        class Broken(SimSerial):
            def _schedule(s):
                raise OSError("device disappeared")
        state, summary = self.execute(Broken())
        self.assertIn("第1步", summary["detail"])
        self.assertIn("请检查USB", summary["detail"])
        self.assertIn("关断未确认", summary["detail"])
        self.assertNotIn("device disappeared", summary["detail"])
        self.assertIn("device disappeared", summary["failure"]["technical_detail"])
        self.assertIsNone(state["device"])

    def test_all_protocol_failure_codes_have_chinese_and_all_stages_have_context(self):
        self.assertEqual(set(pnn.REASONS.values()), set(REASONS))
        for reason in pnn.REASONS.values():
            for stage in ("before", "training", "checkpoint", "after", "excitation", "scan", "combination"):
                action = dict(kind="segment", index=9, stage=stage, name="P0")
                text = failure_detail(fault_message(reason, {"current_limit_ma":500,"current_limit_scope":"channel"}), action)
                self.assertIn("第9步", text)
                self.assertNotIn(reason, text)
                self.assertLess(len(text), 100)
        self.assertIn("第9步后·换阻", failure_detail("等待确认超时", {"kind":"manual"}, 9))
        self.assertIn("第9步后·静置", failure_detail("连接超时", {"kind":"wait"}, 9))

    def test_old_total_limit_firmware_is_identified_and_blocked(self):
        class Old(SimSerial):
            def _packet(s, kind, payload):
                if kind == 3:
                    payload = bytearray(payload)
                    struct.pack_into("<I", payload, 32, 7 | 256)
                super()._packet(kind, payload)
        self.wb.wire = Wire(Old())
        self.wb.device = dict(self.wb.wire.info(), source="usb", port="OLD")
        self.assertEqual(self.wb.device["current_limit_scope"], "total")
        with self.assertRaisesRegex(ValueError,"旧版总电流"):
            self.wb.configure_device(512, 500)
        with self.assertRaisesRegex(ValueError,"更新固件"):
            self.wb.start(self.request(), str(uuid4()), True)

    def test_historical_failure_is_explained_without_rewriting_record(self):
        meta = dict(device={"current_limit_ma":200}, compiled_plan=compile_plan(self.request()))
        summary = dict(status="fault",detail="overcurrent",segments_done=0)
        text = record_feedback(meta, summary)
        self.assertIn("第1步", text)
        self.assertIn("总电流超过200mA", text)
        self.assertEqual(summary["detail"], "overcurrent")

    def test_validation_names_invalid_sequence_item(self):
        request = self.request()
        request["steps"][1]["mv"] = 99999
        with self.assertRaisesRegex(ValueError,"电压序列第2项"):
            compile_plan(request)

    def test_old_fault_event_confirms_shutdown_and_last_operation(self):
        meta = dict(device={"current_limit_ma":200}, compiled_plan=compile_plan(self.request()))
        path = Path(self.tmp.name)
        (path/"events.jsonl").write_text("\n".join(json.dumps(row) for row in [
            {"event":"board_transition","step":1,"board":{"stage":"settling"}},
            {"event":"board_fault","step":1,"board":{"stage":"fault","routes_confirmed":1,"upper_mask":0,"lower_mask":0}}
        ]))
        text = record_feedback(meta, dict(detail="overcurrent",segments_done=0), path)
        self.assertIn("接通检查", text)
        self.assertIn("已确认关断", text)


if __name__ == "__main__":
    unittest.main()
