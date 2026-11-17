"""Per-run capture, scalar readouts and analyses based on tagged stable windows."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import datetime

from experiment_plan import bounded, label, number

CHANNELS = [f"B{i + 1:02d}" for i in range(5)]
FILES = {"experiment.json", "commands.pnn", "raw.pnn", "samples.csv", "events.jsonl",
         "summary.json", "steps.csv", "scan.csv", "training.csv", "readout.csv", "manual.csv"}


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
        self.cal = calibration if not self.sim else None
        self.units = "A" if self.cal else "code"
        self.sample_n = 0
        self.stats = {}
        self.completed = set()
        self.integrity = dict(packet_gaps=0, sample_gaps=0, drdy_gaps=0, time_errors=0)
        self.files = []
        path.mkdir(parents=True)
        try:
            json_file(path / "experiment.json", dict(created_at=time_iso(), source=device["source"],
                      device=device, run_id=run_id, configuration=request, compiled_plan=plan,
                      calibration=self.cal, channels=CHANNELS,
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
                                 [f"{ch}_raw_code" for ch in CHANNELS] + [f"{ch}_A" for ch in CHANNELS])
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

    def record(self, s, step):
        good = bool(s["flags"] & 1 and not s["flags"] & (2 | 4 | 8 | 64 | 128) and
                    s["routes_confirmed"] and s["stage"] == "pulse")
        raw = s["raw"]
        cur = ([(x - off) * gain for x, off, gain in zip(raw, self.cal["offset_codes"], self.cal["amps_per_code"])]
               if self.cal and not s["flags"] & (2 | 4 | 8 | 128) else None)
        self.writer.writerow([s[k] for k in ("session", "packet_sequence", "sequence", "drdy", "time_us")] +
                             [step["index"], s["sample"], s["pattern"], step["stage"], s["stage"],
                              s["upper_mask"], s["lower_mask"], s["routes_confirmed"], s["flags"],
                              s["voltage_mv"], s["adc_status"], *raw, *(cur or [""] * 5)])
        self.sample_n += 1
        if good:
            stats = self.stats.setdefault(step["index"], [0, 0, [0] * 5])
            stats[0] += 1
            stats[1] += s["voltage_mv"]
            for i, x in enumerate(cur or raw):
                stats[2][i] += x
        return cur or raw

    def flush(self):
        for f in self.files:
            f.flush()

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
            if complete and n:
                populated.append((a, vals))
        csv_file(self.path / "steps.csv", ["step", "stage", "name", "cycle", "repeat", "upper_mask",
                 "lower_mask", "target_mv", "completed", "valid_samples", "mean_vexc_mv"] +
                 [f"{ch}_mean_{self.units}" for ch in CHANNELS], rows)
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
        if self.plan["mode"] == "04":
            windows = defaultdict(list)
            for a, vals in populated:
                if a["stage"] in ("before", "after"):
                    windows[a["name"], a["stage"]].append(vals)
            names = [a["name"] for a in steps if a["stage"] == "before" and a["repeat"] == 1]
            analysis["training"] = []
            table = []
            for name in names:
                before, after = (windows[name, s] for s in ("before", "after"))
                pre, post = ([sum(v) / len(arr) for v in zip(*arr)] if arr else None for arr in (before, after))
                diff = [y - x for x, y in zip(pre, post)] if pre is not None and post is not None else None
                analysis["training"].append(dict(pattern=name, before=pre, after=post, delta=diff,
                                                 n_before=len(before), n_after=len(after)))
                table.append([csv_text(name), len(before), len(after),
                              *(pre or [""] * 5), *(post or [""] * 5), *(diff or [""] * 5)])
            csv_file(self.path / "training.csv", ["pattern", "n_before", "n_after"] + [
                f"{ch}_{stage}_{self.units}" for stage in ("before", "after", "delta") for ch in CHANNELS], table)
        summary = dict(status=status, detail=detail, ended_at=time_iso(), units=self.units,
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
