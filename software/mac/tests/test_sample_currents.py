"""Per-frame mA must agree with step means and preserve original acquisition data."""
import csv
import io
import json
import struct
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_currents import MA_PER_CODE, SAMPLE_CURRENT_FIELDS, write_sample_currents, current_view
from experiment_records import Capture
from experiment_plan import compile_plan
from experiment_runner import Workbench
from experiment_link import Wire, SimSerial
from experiment_server import Server


class SampleCurrentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def capture(self, calibration=None, zero_count=4, bad=False):
        request = dict(mode="02", sample_id="mA-check", upper=[1], lower=[1],steps=[
            dict(kind="segment",mv=2000,wave="continuous",duration_ms=100),
            dict(kind="segment",mv=2000,wave="continuous",duration_ms=100)])
        plan = compile_plan(request)
        path = self.root / "02_voltage_sequence/20261203_120000_USB_mA-check_1234abcd"
        cap = Capture(path, plan, request, dict(source="usb"), calibration, 1)
        counter = 0
        for step in plan["actions"]:
            zero = 100 if step["index"] == 1 else 2000
            for valid in [False] * zero_count + [True] * 2:
                counter += 1
                frame = dict(session=1,packet_sequence=counter,sequence=counter,drdy=counter,time_us=counter*1024,
                    sample=int(valid),pattern=step["pattern"],stage="pulse" if valid else "off_guard",
                    upper_mask=int(valid),lower_mask=int(valid),routes_confirmed=1,flags=17 if valid else 16,
                    voltage_mv=2000 if valid else 0,adc_status=287,raw=[zero + (1000 if valid else 0)]*5)
                if bad and valid:
                    frame["flags"] |= 2
                cap.record(frame, step)
            cap.completed.add(step["index"])
        summary = cap.finish("completed", "所有步骤已完成")
        return path, summary

    def rows(self, content):
        return list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))

    def test_new_capture_has_ma_for_all_rows_and_final_zero_matches_step_means(self):
        path, summary = self.capture()
        rows = self.rows((path/"samples.csv").read_bytes())
        self.assertEqual(len(rows), 12)
        self.assertTrue(all(row["B05_mA"] != "" for row in rows))
        valid = [row for row in rows if row["valid_current"] == "1"]
        self.assertEqual(len(valid), 4)
        for row in valid:
            self.assertAlmostEqual(float(row["B01_mA"]), 1000*MA_PER_CODE)
            self.assertEqual(row["zero_samples"], "4")
            self.assertEqual(row["current_kind"], "名义换算（未标定）")
        for step in current_view(path)["steps"]:
            means = [float(row["B01_mA"]) for row in valid if int(row["step"]) == step["step"]]
            self.assertAlmostEqual(sum(means)/len(means), step["currents_ma"][0])
        self.assertEqual(summary["sample_current"],dict(units="mA",kind="nominal",rows=12,valid_rows=4,current_rows=12))

    def test_historical_export_adds_columns_without_changing_any_original_field(self):
        path, _ = self.capture()
        rows = self.rows((path/"samples.csv").read_bytes())
        fields = [key for key in rows[0] if key not in SAMPLE_CURRENT_FIELDS]
        with (path/"samples.csv").open("w",encoding="utf-8-sig",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore");writer.writeheader();writer.writerows(rows)
        original=(path/"samples.csv").read_bytes()
        output=io.BytesIO();result=write_sample_currents(path,output)
        self.assertEqual((path/"samples.csv").read_bytes(),original)
        self.assertEqual(result["current_rows"],12)
        for old,new in zip(self.rows(original),self.rows(output.getvalue())):
            self.assertEqual(old,{key:new[key] for key in fields})
            self.assertNotEqual(new["B05_mA"],"")

    def test_missing_zero_is_marked_and_never_filled_with_zero(self):
        path, _ = self.capture(zero_count=0)
        for row in self.rows((path/"samples.csv").read_bytes()):
            self.assertEqual(row["B01_mA"],"")
            self.assertEqual(row["current_status"],"校零不足")
            self.assertEqual(row["valid_current"],"0")

    def test_invalid_adc_rows_are_marked_and_never_gain_current_values(self):
        path, _ = self.capture(bad=True)
        rows=self.rows((path/"samples.csv").read_bytes())
        bad=[row for row in rows if int(row["flags"])&2]
        self.assertEqual(len(bad),4)
        self.assertTrue(all(row["B01_mA"]=="" and row["current_status"]=="采样异常" for row in bad))

    def test_measured_calibration_uses_amps_to_ma_without_subtracting_zero_twice(self):
        calibration=dict(measured=True,offset_codes=[90]*5,amps_per_code=[.001]*5)
        path, _ = self.capture(calibration=calibration)
        rows=self.rows((path/"samples.csv").read_bytes())
        for row in rows:
            self.assertAlmostEqual(float(row["B01_mA"]),(int(row["B01_raw_code"])-90))
            self.assertEqual(row["current_kind"],"独立标定")
        view=current_view(path)
        self.assertAlmostEqual(view["steps"][0]["currents_ma"][0],1010)

    def test_download_contains_ma_and_original_download_preserves_exact_bytes(self):
        path, _ = self.capture()
        wb=Workbench(self.root);self.addCleanup(wb.shutdown)
        ref=path.relative_to(self.root).as_posix()
        with Server(0,wb) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with urlopen(server.origin+"/api/file?ref="+quote(ref)+"&name=samples.csv") as response:
                    self.assertEqual(response.headers.get_content_type(),"text/csv")
                    self.assertIn("B05_mA",self.rows(response.read())[0])
                with urlopen(server.origin+"/api/file?ref="+quote(ref)+"&name=samples_original.csv") as response:
                    self.assertEqual(response.read(),(path/"samples.csv").read_bytes())
                with urlopen(server.origin+"/api/run?ref="+quote(ref)) as response:
                    self.assertIn("samples_original.csv",json.load(response)["files"])
            finally:
                server.shutdown();thread.join()

    def test_runner_stops_if_first_valid_window_has_no_usable_zero(self):
        class NoZero(SimSerial):
            def _packet(s,kind,payload):
                if kind==1 and payload[27] in (1,2):
                    payload=bytearray(payload);payload[27]=3
                super()._packet(kind,payload)
        wb=Workbench(self.root);self.addCleanup(wb.shutdown)
        wb.wire=Wire(NoZero());wb.device=dict(wb.wire.info(),source="simulation",port=None)
        request=dict(mode="01",sample_id="no-zero",upper=[1],lower=[1],stimulus=dict(mv=2000,wave="continuous",duration_ms=100))
        owner=str(uuid4());wb.start(request,owner,False)
        until=time.monotonic()+4
        while wb.state_for(owner)["run"]["status"] not in ("completed","error","fault","stopped"):
            self.assertLess(time.monotonic(),until);time.sleep(.01)
        self.assertEqual(wb.state["status"],"error")
        self.assertIn("自动校零未完成",wb.state["detail"])
        self.assertEqual(wb.state["done"],0)

    def test_derived_download_cannot_follow_a_source_symlink_outside_the_record(self):
        path, _ = self.capture()
        (path/"samples.csv").rename(self.root/"outside.csv")
        (path/"samples.csv").symlink_to(self.root/"outside.csv")
        with self.assertRaises(PermissionError):
            write_sample_currents(path,io.BytesIO())
