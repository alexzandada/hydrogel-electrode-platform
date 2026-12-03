"""Derived, baseline-aware current views; original acquisition records stay intact."""
import csv
import io
import json
import math
import os
import statistics
import tempfile
from collections import defaultdict

MA_PER_CODE = 1.2 / (1 << 23) / .05 * 1000
MIN_ZERO_SAMPLES = 4
SAMPLE_CURRENT_FIELDS = [f"B{i:02d}_mA" for i in range(1, 6)] + [
    "current_kind", "zero_samples", "current_status", "valid_current"]


def sample_current_fields(raw, calibration, baseline, zero_samples, flags, good, simulation=False):
    """One conversion for live capture, completed files and historical exports."""
    calibrated = bool(calibration and calibration.get("measured"))
    kind = "独立标定" if calibrated else "名义换算（未标定）"
    if simulation:
        kind = "模拟·" + kind
    values = [None] * 5
    if flags & (2 | 4 | 8 | 128):
        status = "采样异常"
    elif calibrated:
        offsets, gains = calibration["offset_codes"], calibration["amps_per_code"]
        values = [(x - offset) * gain * 1000 for x, offset, gain in zip(raw, offsets, gains)]
        status = "有效采样" if good else "非有效窗口"
    elif zero_samples < MIN_ZERO_SAMPLES or any(x is None for x in baseline):
        status = "校零不足"
    else:
        values = [(x - zero) * MA_PER_CODE for x, zero in zip(raw, baseline)]
        status = "有效采样" if good else "非有效窗口"
    return dict(zip(SAMPLE_CURRENT_FIELDS, [*values, kind, zero_samples, status,
                                           int(good and all(x is not None for x in values))]))


def write_sample_currents(path, output):
    """Stream an enriched CSV to a binary output; never change source records."""
    for name in ("experiment.json", "steps.csv", "samples.csv"):
        if (path / name).resolve().parent != path.resolve():
            raise PermissionError("电流换算源文件不在本轮记录目录内")
    meta = json.loads((path / "experiment.json").read_text(encoding="utf-8"))
    calibration = meta.get("calibration")
    if calibration and calibration.get("measured"):
        for key in ("offset_codes", "amps_per_code"):
            values = calibration.get(key)
            if (not isinstance(values, list) or len(values) != 5 or
                    any(finite(value) is None for value in values)):
                raise ValueError("电流标定参数不完整，无法导出mA明细")
        if any(value <= 0 for value in calibration["amps_per_code"]):
            raise ValueError("电流标定系数须大于零")
    baselines = {}
    with (path / "steps.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            baselines[int(row["step"])] = (int(row.get("baseline_samples") or 0),
                [finite(row.get(f"B{i:02d}_baseline_raw_code")) for i in range(1, 6)])
    count = valid = available = 0
    text = io.TextIOWrapper(output, encoding="utf-8-sig", newline="")
    try:
        with (path / "samples.csv").open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if reader.fieldnames is None:
                raise ValueError("采样明细缺少表头")
            required = [f"B{i:02d}_raw_code" for i in range(1, 6)] + ["step", "flags", "board_stage", "routes_confirmed"]
            if not set(required).issubset(reader.fieldnames):
                raise ValueError("采样明细缺少原始码或状态字段")
            fields = reader.fieldnames + [key for key in SAMPLE_CURRENT_FIELDS if key not in reader.fieldnames]
            writer = csv.DictWriter(text, fieldnames=fields)
            writer.writeheader()
            for row in reader:
                flags = int(row["flags"])
                good = bool(flags & 1 and not flags & (2 | 4 | 8 | 64 | 128) and
                            row["routes_confirmed"] == "1" and row["board_stage"] == "pulse")
                zero_n, zero = baselines.get(int(row["step"]), (0, [None] * 5))
                raw = [int(row[f"B{i:02d}_raw_code"]) for i in range(1, 6)]
                extra = sample_current_fields(raw, calibration, zero, zero_n, flags, good,
                                              meta.get("source") == "simulation")
                row.update(extra)
                writer.writerow(row)
                count += 1
                valid += extra["valid_current"]
                available += int(extra["B01_mA"] is not None)
        text.flush()
    finally:
        text.detach()
    return dict(rows=count, valid_rows=valid, current_rows=available)


def finalize_sample_currents(path):
    """Complete new capture files using each step's final zero, including prep rows."""
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w+b", dir=path, prefix=".samples-", suffix=".tmp", delete=False) as output:
            temporary = output.name
            result = write_sample_currents(path, output)
        os.replace(temporary, path / "samples.csv")
        return result
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass


def finite(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError):
        return None


def current_view(path):
    if not (path / "steps.csv").is_file():
        return None
    meta = json.loads((path / "experiment.json").read_text(encoding="utf-8"))
    calibrated = bool((meta.get("calibration") or {}).get("measured"))
    steps = [s for s in meta["compiled_plan"]["actions"] if s["kind"] == "segment"]
    with (path / "steps.csv").open(encoding="utf-8-sig", newline="") as f:
        recorded = {int(row["step"]): row for row in csv.DictReader(f)}
    rows, populated = [], []
    for step in steps:
        row = recorded.get(step["index"], {})
        values = []
        for ch in range(1, 6):
            key = f"B{ch:02d}_mean_A" if calibrated else f"B{ch:02d}_baseline_subtracted_mean_code"
            value = finite(row.get(key))
            if not calibrated and (finite(row.get("baseline_samples")) or 0) < MIN_ZERO_SAMPLES:
                value = None
            values.append(value * (1000 if calibrated else MA_PER_CODE) if value is not None else None)
        complete = row.get("completed") == "True" and (finite(row.get("valid_samples")) or 0) > 0
        display = dict(step=step["index"], name=step["name"], stage=step["stage"],
                       upper_mask=step["upper"], lower_mask=step["lower"], target_mv=step["mv"],
                       mean_vexc_mv=finite(row.get("mean_vexc_mv")), completed=complete,
                       currents_ma=values)
        rows.append(display)
        if complete and all(v is not None for v in values):
            populated.append((step, display))
    planned, groups = defaultdict(int), defaultdict(list)
    for step in steps:
        if step["stage"] in ("before", "after", "checkpoint"):
            planned[step["name"], step["stage"], step.get("cycle", 0)] += 1
    for step, row in populated:
        groups[step["name"], step["stage"], step.get("cycle", 0)].append(row)

    def aggregate(key):
        windows = groups[key]
        return dict(expected=planned[key], n=len(windows),
                    mean=[statistics.mean(v) for v in zip(*(r["currents_ma"] for r in windows))] if windows else None,
                    vexc_mv=statistics.mean(r["mean_vexc_mv"] for r in windows) if windows else None)

    training, checkpoints = [], []
    for name in dict.fromkeys(k[0] for k in planned if k[1] != "checkpoint"):
        pre, post = [aggregate((name, stage, 0)) for stage in ("before", "after")]
        complete = bool(pre["expected"] and post["expected"] and
                        pre["n"] == pre["expected"] and post["n"] == post["expected"])
        training.append(dict(pattern=name, before=pre["mean"], after=post["mean"],
                             delta=[b-a for a,b in zip(pre["mean"], post["mean"])] if complete else None,
                             n_before=pre["n"], n_after=post["n"], expected_before=pre["expected"],
                             expected_after=post["expected"], comparison_complete=complete,
                             before_vexc_mv=pre["vexc_mv"], after_vexc_mv=post["vexc_mv"]))
    for key in list(planned):
        if key[1] == "checkpoint":
            checkpoints.append(dict(pattern=key[0], cycle=key[2], **aggregate(key)))
    analysis = dict(training=training, training_checkpoints=checkpoints)
    if any(s["stage"] == "scan" for s in steps):
        cells = defaultdict(list)
        for step, row in populated:
            if step["stage"] == "scan":
                cells[step["top"]-1, step["bottom"]-1].append(row["currents_ma"][step["bottom"]-1])
        analysis.update(scan=[[statistics.mean(cells[t,b]) if cells[t,b] else None for b in range(5)] for t in range(14)],
                        scan_count=[[len(cells[t,b]) for b in range(5)] for t in range(14)],
                        scan_expected_repeats=max(s["repeat"] for s in steps if s["stage"] == "scan"))
    return dict(units="mA", kind="calibrated" if calibrated else "nominal", steps=rows, analysis=analysis,
                note=("SIM 模拟数据，仅验证界面。" if meta.get("source") == "simulation" else "") + ("已标定电流。" if calibrated else
                      "名义电流：按 1.2 V 参考、PGA=1、50 mΩ 分流电阻换算，并扣除每步关断零点；尚未独立仪表标定。") +
                     " 正值表示正向电流，负值表示反向电流；接近零的小正负值可能是噪声。缺少零点时显示 —。")


def current_csv(view):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["步骤", "名称", "阶段", "完成", "平均激励电压_V"] +
                    [f"电流{i+1}_T{i+15}_mA" for i in range(5)] + ["换算说明"])
    for row in view["steps"]:
        mv = row["mean_vexc_mv"]
        writer.writerow([row["step"], "'" + row["name"] if row["name"].lstrip().startswith(("=", "+", "-", "@")) else row["name"],
                         row["stage"], row["completed"], mv / 1000 if mv is not None else None,
                         *row["currents_ma"], view["note"]])
    return output.getvalue().encode("utf-8-sig")
