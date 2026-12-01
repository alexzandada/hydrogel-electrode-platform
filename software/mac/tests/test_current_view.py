"""Current conversion must not turn different zero offsets into a training effect."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "host"))
from experiment_currents import current_view, current_csv, MA_PER_CODE


class CurrentViewTests(unittest.TestCase):
    def view(self, calibrated=False, missing=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name)
        actions = [dict(kind="segment", index=i, name="A", stage=stage, upper=1, lower=1, mv=2000)
                   for i, stage in enumerate(("before", "after"), 1)]
        (path / "experiment.json").write_text(json.dumps(dict(compiled_plan=dict(actions=actions),
            calibration=dict(measured=True) if calibrated else None)))
        columns = ["step", "completed", "valid_samples", "baseline_samples", "mean_vexc_mv"]
        columns += [f"B{i:02d}_baseline_subtracted_mean_code" for i in range(1,6)]
        columns += [f"B{i:02d}_mean_A" for i in range(1,6)]
        columns += [f"B{i:02d}_mean_code" for i in range(1,6)]
        with (path / "steps.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(columns)
            for i in range(1,3):
                # Raw means differ by 1000 codes; their step-specific zero changes equally.
                writer.writerow([i, True, 50, 0 if missing else 20, 2000,
                                 *([1000]*5), *([.001]*5), *([1000+i*1000]*5)])
        original = (path / "steps.csv").read_bytes()
        view = current_view(path)
        self.assertEqual((path / "steps.csv").read_bytes(), original)
        return view

    def test_nominal_uses_step_zero_and_not_raw_mean_difference(self):
        view = self.view()
        row = view["analysis"]["training"][0]
        self.assertAlmostEqual(row["before"][0], 1000*MA_PER_CODE)
        self.assertEqual(row["delta"], [0]*5)
        self.assertTrue(row["comparison_complete"])

    def test_missing_zero_is_unavailable(self):
        row = self.view(missing=True)["analysis"]["training"][0]
        self.assertIsNone(row["before"])
        self.assertIsNone(row["delta"])
        self.assertFalse(row["comparison_complete"])

    def test_calibrated_amperes_are_not_zero_subtracted_twice(self):
        view = self.view(calibrated=True)
        self.assertEqual(view["steps"][0]["currents_ma"], [1]*5)
        self.assertEqual(view["kind"], "calibrated")

    def test_csv_has_current_units_and_physical_terminals(self):
        text = current_csv(self.view()).decode("utf-8-sig")
        self.assertIn("电流1_T15_mA", text)
        self.assertIn("电流5_T19_mA", text)


if __name__ == "__main__":
    unittest.main()
