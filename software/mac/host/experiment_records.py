"""Per-run capture, scalar readouts and analyses based on tagged stable windows."""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from datetime import datetime

from experiment_plan import bounded, label, number
from experiment_currents import MA_PER_CODE, MIN_ZERO_SAMPLES, SAMPLE_CURRENT_FIELDS, sample_current_fields, finalize_sample_currents

CHANNELS = [f"B{i + 1:02d}" for i in range(5)]
FILES = {"experiment.json", "commands.pnn", "raw.pnn", "samples.csv", "events.jsonl",
         "summary.json", "steps.csv", "scan.csv", "training.csv", "readout.csv", "manual.csv", "pulses.csv"}


class Moments:
    """Stable online moments; no need to retain a whole long experiment in RAM."""
    def __init__(self):
        self.n = 0
        self.mean = [0.0] * 5
        self.m2 = [0.0] * 5

    def add(self, values):
        self.n += 1
        for i, x in enumerate(values):
            delta = x - self.mean[i]
            self.mean[i] += delta / self.n
            self.m2[i] += delta * (x - self.mean[i])

    def sd(self):
        return [math.sqrt(max(0, x) / (self.n - 1)) for x in self.m2] if self.n > 1 else [None] * 5


def time_iso():
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def json_file(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def csv_text(text):
    # Preserve the original text in JSON; avoid spreadsheet formula evaluation in CSV.
    return "'" + text if isinstance(text, str) and text.lstrip().startswith(("=", "+", "-", "@")) else text


def csv_file(path, header, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


class Capture:
    def __init__(self, path, plan, request, device, calibration, run_id):
        self.path = path
        self.plan = plan
        self.sim = device["source"] == "simulation"
        self.cal = calibration if not self.sim and calibration and calibration.get("measured") else None
        self.units = "A" if self.cal else "code"
        self.sample_interval_us = device.get("sample_interval_us", 1024)
        self.current_limit_ma = device.get("current_limit_ma")
        self.current_limit_scope = device.get("current_limit_scope", "total")
        self.settings_persistent = device.get("settings_persistent", False)
        self.failure = None
        self.raw_limit = device.get("raw_limit")
        self.sample_n = 0
        self.stats = {}
        self.moments = defaultdict(Moments)
        self.raw_moments = defaultdict(Moments)
        self.baselines = defaultdict(Moments)
        self.pulse_moments = defaultdict(Moments)
        self.valid_pulses = defaultdict(set)
        self.voltage_ranges = {}
        self.integrals = defaultdict(lambda: [0.0] * 5)
        self.integral_us = defaultdict(int)
        self.pulse_integral_us = defaultdict(int)
        self.previous_valid = None
        self.completed = set()
        self.integrity = dict(packet_gaps=0, sample_gaps=0, drdy_gaps=0, time_errors=0)
        self.files = []
        path.mkdir(parents=True)
        try:
            json_file(path / "experiment.json", dict(created_at=time_iso(), source=device["source"],
                      device=device, run_id=run_id, configuration=request, compiled_plan=plan,
                      calibration=self.cal, channels=CHANNELS,
                      sample_current=dict(units="mA", zero_method="每步关断窗口自动校零", minimum_zero_samples=MIN_ZERO_SAMPLES,
                                          kind="calibrated" if self.cal else "nominal",
                                          nominal_amps_per_code=MA_PER_CODE / 1000,
                                          valid_rows="valid_current=1", calibrated_values="独立标定参数换算，不重复扣零"),
                      valid_window="verified routes, after switching blank time; VEXC is asynchronous",
                      vexc_meaning="common excitation voltage, not sample terminal voltage"))
            self.raw = self._open("raw.pnn", "wb")
            self.commands = self._open("commands.pnn", "wb")
            self.events = self._open("events.jsonl", "w", encoding="utf-8")
            self.sample_file = self._open("samples.csv", "w", encoding="utf-8-sig", newline="")
            self.writer = csv.writer(self.sample_file)
            self.writer.writerow(["session", "packet_sequence", "sequence", "drdy", "time_us", "step",
                                  "pulse", "pattern", "experiment_stage", "board_stage", "upper_mask",
                                  "lower_mask", "routes_confirmed", "flags", "vexc_mv", "adc_status"] +
                                 [f"{ch}_raw_code" for ch in CHANNELS] + [f"{ch}_A" for ch in CHANNELS] + SAMPLE_CURRENT_FIELDS)
        except BaseException:
            for f in self.files:
                f.close()
            raise

    def _open(self, name, *args, **kwargs):
        f = (self.path / name).open(*args, **kwargs)
        self.files.append(f)
        return f

    def log(self, event, **extra):
        self.events.write(json.dumps(dict(host_time=time_iso(), event=event, **extra),
                                     ensure_ascii=False, separators=(",", ":")) + "\n")
        self.events.flush()

    def readout_results(self, steps, populated):
        planned = defaultdict(int)
        windows = defaultdict(list)
        voltages = defaultdict(list)
        stages = ("before", "after", "checkpoint")

        def key(step):
            return step["name"], step["stage"], step.get("cycle", 0)

        for step in steps:
            if step["stage"] in stages:
                planned[key(step)] += 1
        for step, values in populated:
            if step["stage"] in stages:
                group = key(step)
                windows[group].append(values)
                n, volts, _ = self.stats[step["index"]]
                voltages[group].append(volts / n)

        def readout(group):
            rows = windows[group]
            return dict(expected=planned.get(group, 0), n=len(rows),
                        mean=[statistics.mean(v) for v in zip(*rows)] if rows else None,
                        sd=[statistics.stdev(v) for v in zip(*rows)] if len(rows) > 1 else None,
                        vexc_mv=statistics.mean(voltages[group]) if rows else None)

        names = dict.fromkeys(name for name, stage, _ in planned if stage != "checkpoint")
        training, checkpoints, table = [], [], []
        for name in names:
            pre, post = (readout((name, stage, 0)) for stage in ("before", "after"))
            both = bool(pre["expected"] and post["expected"])
            complete = both and all(r["n"] == r["expected"] for r in (pre, post))
            delta = [y - x for x,y in zip(pre["mean"], post["mean"])] if complete else None
            same_count = pre["expected"] if pre["expected"] == post["expected"] else None
            training.append(dict(pattern=name, before=pre["mean"], after=post["mean"], delta=delta,
                                 n_before=pre["n"], n_after=post["n"], expected_readouts=same_count,
                                 expected_before=pre["expected"], expected_after=post["expected"],
                                 comparison_complete=complete, before_sd=pre["sd"], after_sd=post["sd"],
                                 before_vexc_mv=pre["vexc_mv"], after_vexc_mv=post["vexc_mv"]))
            table.append([csv_text(name), pre["n"], post["n"],
                          *(pre["mean"] or [None] * 5), *(post["mean"] or [None] * 5), *(delta or [None] * 5),
                          same_count, complete, *(pre["sd"] or [None] * 5), *(post["sd"] or [None] * 5),
                          pre["vexc_mv"], post["vexc_mv"], pre["expected"], post["expected"]])
        for group in planned:
            name, stage, cycle = group
            if stage == "checkpoint":
                checkpoints.append(dict(pattern=name, cycle=cycle, **readout(group)))
        if training:
            csv_file(self.path / "training.csv", ["pattern", "n_before", "n_after"] + [
                f"{ch}_{stage}_{self.units}" for stage in ("before", "after", "delta") for ch in CHANNELS] +
                ["expected_readouts", "comparison_complete"] + [f"{ch}_{stage}_sd_{self.units}" for stage in ("before", "after") for ch in CHANNELS] +
                ["before_vexc_mv", "after_vexc_mv", "expected_before", "expected_after"], table)
        analysis = {"training": training} if training else {}
        if checkpoints:
            analysis["training_checkpoints"] = checkpoints
        return analysis

    def record(self, s, step):
        good = bool(s["flags"] & 1 and not s["flags"] & (2 | 4 | 8 | 64 | 128) and
                    s["routes_confirmed"] and s["stage"] == "pulse")
        raw = s["raw"]
        cur = ([(x - off) * gain for x, off, gain in zip(raw, self.cal["offset_codes"], self.cal["amps_per_code"])]
               if self.cal and not s["flags"] & (2 | 4 | 8 | 128) else None)
        idx = step["index"]
        if (not s["upper_mask"] and s["routes_confirmed"] and
                s["stage"] in ("idle", "off_guard", "lower_settle") and
                not s["flags"] & (2 | 4 | 8 | 64 | 128)):
            self.baselines[idx].add(raw)
        base = self.baselines[idx]
        extra = sample_current_fields(raw, self.cal, base.mean, base.n, s["flags"], good, self.sim)
        self.writer.writerow([s[k] for k in ("session", "packet_sequence", "sequence", "drdy", "time_us")] +
                             [step["index"], s["sample"], s["pattern"], step["stage"], s["stage"],
                              s["upper_mask"], s["lower_mask"], s["routes_confirmed"], s["flags"],
                              s["voltage_mv"], s["adc_status"], *raw, *(cur or [""] * 5), *extra.values()])
        self.sample_n += 1
        if good:
            values = cur or raw
            self.moments[idx].add(values)
            self.raw_moments[idx].add(raw)
            self.pulse_moments[idx, s["sample"]].add(values)
            self.valid_pulses[idx].add(s["sample"])
            bounds = self.voltage_ranges.setdefault(idx, [s["voltage_mv"], s["voltage_mv"]])
            bounds[0], bounds[1] = min(bounds[0], s["voltage_mv"]), max(bounds[1], s["voltage_mv"])
            key = (idx, s["sample"])
            if self.previous_valid is not None and self.previous_valid[0] == key:
                _, when, prev = self.previous_valid
                dt = s["time_us"] - when
                if dt > 0:
                    self.integral_us[idx] += dt
                    self.pulse_integral_us[key] += dt
                    for i, x in enumerate(values):
                        self.integrals[idx][i] += (prev[i] + x) / 2 * dt / 1e6
            self.previous_valid = (key, s["time_us"], list(values))
            stats = self.stats.setdefault(idx, [0, 0, [0] * 5])
            stats[0] += 1
            stats[1] += s["voltage_mv"]
            for i, x in enumerate(cur or raw):
                stats[2][i] += x
        else:
            self.previous_valid = None
        return cur or raw

    def flush(self):
        for f in self.files:
            f.flush()

    def current_ma(self, raw, index):
        if self.cal:
            return [(x - off) * gain * 1000 for x, off, gain in
                    zip(raw, self.cal["offset_codes"], self.cal["amps_per_code"])]
        base = self.baselines[index]
        return [(x - zero) * MA_PER_CODE for x, zero in zip(raw, base.mean)] if base.n >= MIN_ZERO_SAMPLES else [None] * 5

    def finish(self, status, detail):
        for f in self.files:
            f.close()
        steps = [x for x in self.plan["actions"] if x["kind"] == "segment"]
        populated = []
        rows = []
        for a in steps:
            idx = a["index"]
            n, volts, sums = self.stats.get(idx, (0, 0, []))
            vals = [x / n for x in sums] if n else None
            complete = idx in self.completed
            rows.append([idx, a["stage"], csv_text(a["name"]), a.get("cycle", ""), a["repeat"],
                         a["upper"], a["lower"], a["mv"], complete, n, volts / n if n else "",
                         *(vals or [""] * 5)])
            base = self.baselines[idx]
            centered = ([(v - zero) * (self.cal["amps_per_code"][i] if self.cal else 1)
                         for i, (v, zero) in enumerate(zip(self.raw_moments[idx].mean, base.mean))]
                        if n and base.n else [None] * 5)
            rows[-1].extend([a["count"], len(self.valid_pulses[idx]), base.n,
                             *self.voltage_ranges.get(idx, [None, None]),
                             *self.moments[idx].sd(), *(base.mean if base.n else [None] * 5),
                             *centered, self.integral_us[idx] / 1e6, *self.integrals[idx],
                             a.get("read_round", a["repeat"]) if a["stage"] in ("before", "checkpoint", "after") else ""])
            if complete and n:
                populated.append((a, vals))
        csv_file(self.path / "steps.csv", ["step", "stage", "name", "cycle", "repeat", "upper_mask",
                 "lower_mask", "target_mv", "completed", "valid_samples", "mean_vexc_mv"] +
                 [f"{ch}_mean_{self.units}" for ch in CHANNELS] +
                 ["expected_pulses", "observed_valid_pulses", "baseline_samples", "min_vexc_mv", "max_vexc_mv"] +
                 [f"{ch}_sample_sd_{self.units}" for ch in CHANNELS] +
                 [f"{ch}_baseline_raw_code" for ch in CHANNELS] +
                 [f"{ch}_baseline_subtracted_mean_{self.units}" for ch in CHANNELS] +
                 ["integrated_valid_duration_s"] + [f"{ch}_valid_window_integral_{self.units}_s" for ch in CHANNELS] +
                 ["read_round"], rows)
        sample_current = finalize_sample_currents(self.path)
        csv_file(self.path / "pulses.csv", ["step", "pulse", "valid_samples"] +
                 [f"{ch}_mean_{self.units}" for ch in CHANNELS] + [f"{ch}_sample_sd_{self.units}" for ch in CHANNELS],
                 [[idx, pulse, m.n, *m.mean, *m.sd()] for (idx, pulse), m in sorted(self.pulse_moments.items())])
        analysis = {}
        if any(a["stage"] == "scan" for a in steps):
            cells = defaultdict(list)
            for a, vals in populated:
                if a["stage"] == "scan":
                    cells[a["top"], a["bottom"]].append(vals[a["bottom"] - 1])
            grid = [[None] * 5 for _ in range(14)]
            for (t, b), values in cells.items():
                grid[t - 1][b - 1] = sum(values) / len(values)
            csv_file(self.path / "scan.csv", ["upper", *CHANNELS], [
                     [f"T{t:02d}", *row] for t, row in enumerate(grid, 1)])
            analysis["scan"] = grid
            analysis["scan_count"] = [[len(cells[t, b]) for b in range(1, 6)] for t in range(1, 15)]
            analysis["scan_expected_repeats"] = max(a["repeat"] for a in steps if a["stage"] == "scan")
        if self.plan["mode"] == "04":
            analysis.update(self.readout_results(steps, populated))
        summary = dict(status=status, detail=detail, ended_at=time_iso(), units=self.units,
                       sample_interval_us=self.sample_interval_us, sample_rate_hz=1e6 / self.sample_interval_us,
                       current_limit_ma=self.current_limit_ma, raw_limit=self.raw_limit,
                       current_limit_scope=self.current_limit_scope, settings_persistent=self.settings_persistent,
                       failure=self.failure,
                       sample_current=dict(units="mA", kind="calibrated" if self.cal else "nominal", **sample_current),
                       segments_done=len(self.completed), segments_total=self.plan["segments"],
                       samples=self.sample_n, integrity=self.integrity, analysis=analysis)
        json_file(self.path / "summary.json", summary)
        return summary


def append_csv(path, header, row):
    new = not path.exists()
    with path.open("a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerow(row)


def manual_input(d):
    ohm = d.get("ohm")
    if ohm is not None:
        ohm = number(ohm, 0, 1e12, "外接电阻（Ω）")
    return dict(ohm=ohm, wiring=label(d.get("wiring", ""), "接法", 180),
                note=label(d.get("note", ""), "备注", 800))


def record_manual(path, step, d):
    append_csv(path / "manual.csv", ["time", "sequence_row", "external_resistance_ohm", "wiring", "note"],
               [time_iso(), step["row"], d["ohm"], csv_text(d["wiring"]), csv_text(d["note"])])


def record_readout(path, d):
    state = label(d["state"], "样品状态", 80, True)
    step = d.get("step")
    if step is not None:
        plan = json.loads((path / "experiment.json").read_text(encoding="utf-8"))["compiled_plan"]
        bounded(step, 1, plan["segments"], "关联电气步骤")
    top, bottom = bounded(d["top"], 1, 14, "上电极"), bounded(d["bottom"], 1, 5, "下电极")
    ohm, v, a = d.get("ohm"), d.get("v"), d.get("a")
    if ohm is not None:
        ohm = number(ohm, 0, 1e15, "电表读数（Ω）")
    if v is not None:
        v = number(v, -1000, 1000, "独立端压（V）")
    if a is not None:
        a = number(a, -100, 100, "独立电流（A）")
    effective = v / a if v is not None and a and math.isfinite(v / a) else None
    append_csv(path / "readout.csv", ["time", "step", "sample_state", "upper", "lower", "meter_ohm",
        "sample_terminal_v", "independent_a", "apparent_ohm", "deformation", "photo_reference", "notes"],
        [time_iso(), step, csv_text(state), f"T{top:02d}", f"B{bottom:02d}", ohm, v, a, effective,
         *[csv_text(label(d.get(k, ""), k, 400)) for k in ("deformation", "photo", "notes")]])
