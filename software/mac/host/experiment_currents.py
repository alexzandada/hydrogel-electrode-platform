"""Derived, baseline-aware current views; original acquisition records stay intact."""
import csv
import io
import json
import math
import statistics
from collections import defaultdict

MA_PER_CODE = 1.2 / (1 << 23) / .05 * 1000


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
            if not calibrated and (finite(row.get("baseline_samples")) or 0) < 4:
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
