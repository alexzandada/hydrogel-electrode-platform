"""Run with .venv/Scripts/python.exe -m unittest discover -s tests -p test_experiments.py."""
import csv
import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))

import runtime_protocol as protocol
from experiment_plan import compile_plan
from experiment_runner import Workbench
from experiment_server import Server


def wave(mv=4500, duration=100, **kwargs):
    return dict(mv=mv, wave="continuous", duration_ms=duration, **kwargs)


def phase_config(mode):
    return dict(mode=mode, sample_id="HG 样品/02", upper=[14], lower=[5])


class ExperimentsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.wb = Workbench(self.root)
        self.wb.connect("simulation")
        self.owner = str(uuid4())

    def tearDown(self):
        self.wb.shutdown()
        self.tmp.cleanup()

    def until(self, *statuses, timeout=10):
        start = time.monotonic()
        while time.monotonic() - start < timeout:
            run = self.wb.state_for(self.owner)["run"]
            if run["status"] in statuses:
                return run
            if run["status"] in ("stopped", "fault", "error", "completed"):
                self.fail(run)
            time.sleep(.012)
        self.fail(f"Timed out waiting for {statuses}; got {run}")

    def begin(self, req):
        return self.root / self.wb.start(req, self.owner, False)

    def test_pulse_has_explicit_off_and_tagged_samples(self):
        request = phase_config("01") | dict(stimulus=dict(mv=4600, wave="pulse", period_ms=600,
                                                          duty=40, count=5, rest_ms=10))
        target = self.begin(request)
        result = self.until("completed")
        self.assertEqual(result["summary"]["integrity"], dict.fromkeys(
            ["packet_gaps", "sample_gaps", "drdy_gaps", "time_errors"], 0))
        Decoder = protocol.Decoder()
        packets = list(Decoder.feed((target / "raw.pnn").read_bytes()))
        samples = [protocol.sample(p) for p in packets if p.kind == 1]
        self.assertEqual({s["sample"] for s in samples if s["flags"] & 1}, set(range(1, 6)))
        self.assertTrue(any(s["stage"] == "rest" and s["upper_mask"] == 0 for s in samples))
        self.assertTrue(all(s["flags"] & 32 for s in samples))
        with (target / "samples.csv").open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
            self.assertTrue(all(not r["B05_A"] for r in rows))
            self.assertTrue(all(r["B05_mA"] for r in rows))
            self.assertTrue(any(r["valid_current"] == "1" for r in rows))
        request["stimulus"]["duty"] = 1
        with self.assertRaisesRegex(ValueError, "每个 ON/OFF"):
            compile_plan(request)

    def test_voltage_waits_for_manual_confirmation(self):
        req = phase_config("02") | dict(steps=[
            dict(kind="segment", **wave(4500)),
            dict(kind="manual", message="更换串联电阻"),
            dict(kind="segment", **wave(5000))])
        target = self.begin(req)
        self.assertEqual(self.until("manual")["done"], 1)
        with self.assertRaises(ValueError):
            self.wb.resume(str(uuid4()), {})
        self.wb.resume(self.owner, {"ohm": 220.1, "wiring": "公共端"})
        self.assertEqual(self.until("completed")["done"], 2)
        self.assertIn("220.1", (target / "manual.csv").read_text(encoding="utf-8-sig"))

    def test_scan_covers_all_70_pairs_and_saves_matrix(self):
        req = phase_config("03") | dict(stimulus=wave(), scan=True, repeat=1)
        target = self.begin(req)
        summary = self.until("completed")["summary"]
        self.assertEqual(summary["segments_done"], 70)
        grid = summary["analysis"]["scan"]
        self.assertEqual([len(row) for row in grid], [5] * 14)
        self.assertTrue(all(x is not None for row in grid for x in row))
        self.assertTrue((target / "scan.csv").exists())

    def test_training_preserves_all_200_cycles_and_matched_readout(self):
        req = phase_config("04") | dict(group="trained", cycles=200, read_wave=wave(),
            readouts=[{"name":"A","upper":[1,14],"lower":[1,5]}],
            training=[{"name":"A","upper":[2],"lower":[4],**wave(5000)}])
        plan = compile_plan(req)
        first, *middle, last = plan["actions"]
        self.assertEqual(len(middle), 200)
        self.assertEqual(middle[-1]["cycle"], 200)
        for key in ("upper", "lower", "pattern", "mv", "on_ms", "off_ms", "count"):
            self.assertEqual(first[key], last[key])
        self.assertNotEqual(first["pattern"], middle[0]["pattern"])
        req["cycles"] = 2
        target = self.begin(req)
        entry, = self.until("completed")["summary"]["analysis"]["training"]
        self.assertEqual((entry["n_before"], entry["n_after"]), (1, 1))
        self.assertEqual(len(entry["delta"]), 5)
        self.assertEqual(entry["before_vexc_mv"],4500)
        self.assertEqual(entry["after_vexc_mv"],4500)
        self.assertTrue((target / "training.csv").exists())

    def test_training_then_read_without_baseline(self):
        req = phase_config("04") | dict(group="trained", cycles=2, before_rounds=0, after_rounds=2,
            read_wave=wave(), readouts=[dict(name="A", upper=[1], lower=[1]), dict(name="B", upper=[2], lower=[1])],
            training=[dict(name="刺激", upper=[1], lower=[2], **wave(5000))])
        target = self.begin(req)
        summary = self.until("completed")["summary"]
        self.assertEqual(summary["segments_done"], 6)
        with (target / "steps.csv").open(encoding="utf-8-sig", newline="") as f:
            steps = list(csv.DictReader(f))
        self.assertEqual([(s["stage"], s["name"], s["read_round"]) for s in steps],
                         [("training", "刺激", ""), ("training", "刺激", ""),
                          ("after", "A", "1"), ("after", "B", "1"), ("after", "A", "2"), ("after", "B", "2")])
        for result in summary["analysis"]["training"]:
            self.assertEqual((result["expected_before"], result["n_before"], result["n_after"]), (0, 0, 2))
            self.assertEqual(len(result["after"]), 5)
            self.assertIsNone(result["delta"])

    def test_interleaved_readouts_stay_separate_from_asymmetric_final_comparison(self):
        req = phase_config("04") | dict(group="trained", cycles=3, before_rounds=1, after_rounds=2,
            read_after_cycles=[2,1], checkpoint_rounds=2, wait_s=1, read_wave=wave(),
            readouts=[dict(name="A", upper=[1], lower=[1])],
            training=[dict(name="刺激", upper=[1], lower=[2], **wave(5000))])
        plan = compile_plan(req)
        self.assertEqual([(s.get("stage", s["kind"]), s.get("cycle")) for s in plan["actions"]],
                         [("before", None), ("training", 1), ("checkpoint", 1), ("checkpoint", 1),
                          ("training", 2), ("checkpoint", 2), ("checkpoint", 2), ("training", 3),
                          ("wait", None), ("after", None), ("after", None)])
        self.begin(req)
        result = self.until("completed")["summary"]["analysis"]
        self.assertEqual([(x["cycle"], x["n"]) for x in result["training_checkpoints"]], [(1, 2), (2, 2)])
        comparison, = result["training"]
        self.assertEqual((comparison["n_before"], comparison["n_after"]), (1, 2))
        self.assertTrue(comparison["comparison_complete"])
        self.assertEqual(len(comparison["delta"]), 5)
        with self.assertRaisesRegex(ValueError, "训练轮号"):
            compile_plan(req | {"read_after_cycles": [4]})

    def test_legacy_training_recipe_keeps_pattern_repeat_order(self):
        req = phase_config("04") | dict(group="untrained", read_repeat=2, read_wave=wave(),
            readouts=[dict(name="A", upper=[1], lower=[1]), dict(name="B", upper=[2], lower=[1])])
        plan = compile_plan(req)
        self.assertEqual([s["name"] for s in plan["actions"]], ["A", "A", "B", "B"] * 2)

    def test_stopping_during_pause_preserves_only_completed_step(self):
        req = phase_config("02") | dict(steps=[
            dict(kind="segment", **wave(4500)),
            dict(kind="manual"),
            dict(kind="segment", **wave(5000))])
        target = self.begin(req)
        self.until("manual")
        self.wb.stop()
        self.assertEqual(self.until("stopped")["summary"]["segments_done"], 1)
        self.assertFalse((target / "manual.csv").exists())

    def test_missing_page_heartbeat_stops_active_run(self):
        req = phase_config("01") | dict(stimulus=wave(duration=5000))
        with patch("experiment_runner.PAGE_TIMEOUT", .04):
            target = self.begin(req)
            time.sleep(.15)
            final = self.until("stopped")
        self.assertEqual(final["done"], 0)
        self.assertTrue((target / "raw.pnn").is_file())

    def test_record_routes_open_exact_folder_and_download(self):
        target = self.begin(phase_config("01") | dict(stimulus=wave()))
        ref = self.until("completed")["run"]
        with Server(0, self.wb) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            base = server.origin + "/api/"
            try:
                with urlopen(base + "runs") as result:
                    self.assertEqual(json.load(result)[0]["ref"], ref)
                with urlopen(base + "file?ref=" + quote(ref) + "&name=samples.csv") as result:
                    self.assertEqual(result.read(), (target / "samples.csv").read_bytes())
                with self.assertRaises(HTTPError):
                    urlopen(base + "file?ref=" + quote(ref) + "&name=../board")
                body = json.dumps(dict(ref=ref)).encode()
                req = Request(base + "open-folder", data=body,
                              headers={"Origin":server.origin,"X-PNN-Console":"1","Content-Type":"application/json"})
                with patch("experiment_server.open_explorer", return_value=True) as open_dir, urlopen(req) as result:
                    self.assertEqual(result.status, 200)
                    self.assertEqual(json.load(result), {"ok": True, "path": str(target), "shown": True})
                    open_dir.assert_called_once_with(target)
            finally:
                server.shutdown()
                t.join()

    def test_bulk_exports_csvs_and_only_deletes_the_confirmed_records(self):
        first = self.begin(phase_config("01") | dict(stimulus=wave()))
        first_ref = self.until("completed")["run"]
        second = self.begin(phase_config("01") | dict(stimulus=wave()))
        second_ref = self.until("completed")["run"]
        extra = first / "attachments"
        extra.mkdir()
        (extra / "manual.csv").write_bytes(b"channel,number\n1,7\n")
        with tempfile.TemporaryDirectory() as directory, Server(0, self.wb) as server:
            destination = Path(directory).resolve()
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def post(route, **data):
                req = Request(server.origin + "/api/records/" + route, data=json.dumps(data).encode(),
                              headers={"Origin":server.origin,"X-PNN-Console":"1","Content-Type":"application/json"})
                with urlopen(req) as response:
                    return json.load(response)

            try:
                with patch("experiment_server.choose_folder", return_value=None):
                    self.assertTrue(post("export-csv", refs=[first_ref])["cancelled"])
                    self.assertFalse(list(destination.iterdir()))
                with patch("experiment_server.choose_folder", return_value=destination):
                    exported = post("export-csv", refs=[first_ref, second_ref])
                    self.assertFalse(exported["failed"])
                    self.assertEqual(len(exported["files"]), 11)
                    samples_file = next(name for name in exported["files"] if name.endswith("__samples.csv"))
                    self.assertIn("B05_mA", (destination / samples_file).read_text(encoding="utf-8-sig"))
                    original_file = next(name for name in exported["files"] if name.endswith("__samples_original.csv"))
                    self.assertEqual((destination / original_file).read_bytes(), (first / "samples.csv").read_bytes())
                    current_files = [name for name in exported["files"] if name.endswith("__current.csv")]
                    self.assertEqual(len(current_files), 2)
                    self.assertIn("电流1_T15_mA", (destination / current_files[0]).read_text(encoding="utf-8-sig"))
                    self.assertEqual(sum(name.endswith("__pulses.csv") for name in exported["files"]),2)
                    prefix = first_ref.replace("/", "__")
                    self.assertEqual((destination / (prefix + "__attachments__manual.csv")).read_bytes(),
                                     (extra / "manual.csv").read_bytes())
                    self.assertNotIn("raw.pnn", " ".join(exported["files"]))
                repeated = post("export-csv", refs=[first_ref], folder=str(destination))
                self.assertIn(prefix + "__samples__2.csv", repeated["files"])
                with self.assertRaises(HTTPError):
                    post("delete", refs=[second_ref], confirmed=False)
                self.assertTrue((second / "raw.pnn").is_file())
                result = post("delete", refs=[second_ref], confirmed=True)
                self.assertEqual(result["deleted"], [second_ref])
                self.assertFalse(result["failed"])
                self.assertFalse(second.exists())
                self.assertTrue((first / "raw.pnn").is_file())
                self.assertEqual(self.wb.state_for()["run"]["status"], "idle")
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    unittest.main()
