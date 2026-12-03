"""Normalize the four editors into explicit, ordered VEXC segments and pauses."""
from __future__ import annotations

import math
import re
import random
import struct
from datetime import datetime
from uuid import uuid4

SIGNATURE = 0x31585045
MIN_MV, MAX_MV, STEP_MV = 2000, 9000, 1
MIN_EDGE, MAX_ON, MAX_WAVE, MAX_REST, MAX_PULSES, MAX_STEPS = 100, 5000, 60000, 60000, 100, 1024
MODES = {"01": "single_pair", "02": "voltage_sequence", "03": "electrode_matrix", "04": "encoded_training"}
PHASE = {"before": 2, "training": 1, "checkpoint": 2, "after": 2, "excitation": 3, "scan": 3, "combination": 3}
SEGMENT = struct.Struct("<IHHHBBHHIIIB")


def bounded(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label}须为 {low}～{high} 的整数")
    return value


def number(value, low, high, label):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{label}须为 {low}～{high} 的数值")
    return value


def label(value, name, maximum=80, required=False):
    if not isinstance(value, str) or len(value.strip()) > maximum or (required and not value.strip()):
        raise ValueError(f"{name}须为{'非空、' if required else ''}最多 {maximum} 字的文字")
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"{name}含无法保存的字符")
    return value.strip()


def entries(value, maximum, name, minimum=1):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{name}需要 {minimum}～{maximum} 项")
    return value


def mask(value, upper, single=False):
    ceiling, prefix = (14, "上电极") if upper else (5, "下电极")
    values = entries(value, 1 if single else ceiling, prefix)
    n = 0
    for i in values:
        bit = 1 << (bounded(i, 1, ceiling, prefix) - 1)
        if n & bit:
            raise ValueError(f"{prefix}不能重复")
        n |= bit
    return n


def routes(d, single=False):
    return mask(d["upper"], True, single), mask(d["lower"], False, single)


def stimulus(d):
    mv = d["mv"]
    if type(mv) is not int or not MIN_MV <= mv <= MAX_MV:
        raise ValueError("目标 VEXC 须在 2～9 V 之间，最多三位小数")
    rest = bounded(d.get("rest_ms", 0), 0, MAX_REST, "段后休息（ms）")
    if d["wave"] == "continuous":
        on, off, count = bounded(d["duration_ms"], MIN_EDGE, MAX_ON, "持续时间（ms）"), 0, 1
    elif d["wave"] == "pulse":
        period = bounded(d["period_ms"], 2 * MIN_EDGE, MAX_WAVE, "脉冲周期（ms）")
        duty = bounded(d["duty"], 1, 99, "占空比（%）")
        count = bounded(d["count"], 1, MAX_PULSES, "脉冲次数")
        on = (period * duty + 50) // 100
        off = period - on
        if min(on, off) < MIN_EDGE or on * count > MAX_ON or period * count > MAX_WAVE:
            raise ValueError("每个 ON/OFF 至少 100 ms；每段累计 ON ≤ 5000 ms，脉冲全段 ≤ 60000 ms")
    else:
        raise ValueError("未知导通方式")
    return dict(mv=mv, on_ms=on, off_ms=off, count=count, rest_ms=rest, wave=d["wave"])


def checked(context, fn, *args):
    try:
        return fn(*args)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "参数缺失或格式错误"
        raise ValueError(f"{context}：{message}") from exc


def _compile(d):
    mode = d["mode"]
    if mode not in MODES:
        raise ValueError("未知实验")
    sample_interval = d.get("sample_interval_us")
    if "sample_interval_us" in d and (type(sample_interval) is not int or sample_interval not in (512, 1024, 2048)):
        raise ValueError("每路采样速率请选择 488.3、976.6 或 1953.1 次/秒")
    sample = label(d.get("sample_id", d.get("experiment_no")), "样品编号", 48, True)
    metadata = {k: label(d.get(k, ""), k, limit) for k, limit in (
        ("material", 160), ("batch", 80), ("notes", 1500))}
    actions, names = [], {}
    segment_count = 0
    stage_ms = 0

    def add(upper, lower, wave, stage, name, repeat=1, **extra):
        nonlocal segment_count, stage_ms
        ident = names.setdefault(("train" if stage == "training" else "read", name), len(names) + 1)
        for rep in range(1, repeat + 1):
            segment_count += 1
            if segment_count > MAX_STEPS:
                raise ValueError(f"展开后的电气步骤不能超过 {MAX_STEPS} 段")
            stage_ms += (wave["on_ms"] + wave["off_ms"]) * wave["count"] + wave["rest_ms"]
            actions.append(dict(kind="segment", index=segment_count, upper=upper, lower=lower,
                                stage=stage, pattern=ident, name=name, repeat=rep, **wave, **extra))

    if mode == "01":
        add(*checked("第1步电极", routes, d, True), checked("第1步波形", stimulus, d["stimulus"]), "excitation", "单对激励")
    elif mode == "02":
        upper, lower = routes(d, True)
        resistance = None
        rows = entries(d["steps"], 128, "电压序列")
        for i, row in enumerate(rows, 1):
            if row.get("kind") == "manual":
                if not actions or actions[-1]["kind"] != "segment" or i == len(rows):
                    raise ValueError("换阻操作须夹在两个激励步骤之间")
                text = label(row.get("message", ""), "操作提示", 240) or "断电更换外接电阻"
                actions.append(dict(kind="manual", message=text, row=i))
                resistance = i
            elif row.get("kind") == "segment":
                rep = bounded(row.get("repeat", 1), 1, 200, "步骤重复次数")
                add(upper, lower, checked(f"电压序列第{i}项", stimulus, row), "excitation", f"电压步骤 {i}", rep,
                    manual_row=resistance)
            else:
                raise ValueError("未知电压步骤")
    elif mode == "03":
        wave = stimulus(d["stimulus"])
        rep = bounded(d.get("repeat", 1), 1, 20, "每组重复次数")
        metadata["matrix_state"] = label(d.get("matrix_state", ""), "样品测量状态", 120)
        if d.get("scan") is True:
            order = d.get("scan_order", "sequential")
            if order not in ("sequential", "random"):
                raise ValueError("未知扫描顺序")
            pairs = [(t, b) for t in range(14) for b in range(5)]
            metadata["scan_order"] = order
            if order == "random":
                seed = bounded(d.get("random_seed", 0), 0, 2147483647, "扫描随机种子")
                random.Random(seed).shuffle(pairs)
                metadata["random_seed"] = seed
            for upper, lower in pairs:
                add(1 << upper, 1 << lower, wave, "scan",
                    f"T{upper + 1:02d}–B{lower + 1:02d}", rep, top=upper + 1, bottom=lower + 1)
        elif d.get("scan") is False:
            for i, row in enumerate(entries(d["routes"], 70, "电极组合"), 1):
                add(*checked(f"电极组合第{i}项", routes, row), wave, "combination", f"组合 {i}", rep)
        else:
            raise ValueError("请选择扫描或组合")
    else:
        group = d.get("group")
        if group not in ("trained", "sham", "untrained"):
            raise ValueError("请选择训练组或对照组")
        metadata["group"] = group
        legacy = not any(k in d for k in ("before_rounds", "after_rounds", "read_after_cycles", "checkpoint_rounds"))
        default_reads = bounded(d.get("read_repeat", 1), 1, 20, "每个读出图案的重复次数") if legacy else 1
        before = bounded(d.get("before_rounds", default_reads), 0, 20, "前测轮数")
        after = bounded(d.get("after_rounds", default_reads), 0, 20, "最终后测轮数")
        order = d.get("read_order", "pattern" if legacy else "round")
        if order not in ("pattern", "round"):
            raise ValueError("未知读出顺序")
        cycles = 0 if group == "untrained" else bounded(d.get("cycles", 1), 1, 200, "训练轮数")
        checkpoints = set()
        for cycle in entries(d.get("read_after_cycles", []), 200, "训练中读出位置", 0):
            if not cycles:
                raise ValueError("未训练对照没有训练轮后读出，请使用前测与最终后测")
            cycle = bounded(cycle, 1, cycles, "插入读出的训练轮号")
            if cycle in checkpoints:
                raise ValueError("插入读出的训练轮号不能重复")
            checkpoints.add(cycle)
        checkpoint_rounds = bounded(d.get("checkpoint_rounds", 1), 1, 20, "每个节点的读出轮数") if checkpoints else 0
        has_readout = before or after or checkpoints
        if not (has_readout or cycles):
            raise ValueError("请至少安排一轮读出或训练")
        metadata.update(before_rounds=before, after_rounds=after, read_order=order,
                        read_after_cycles=sorted(checkpoints), checkpoint_rounds=checkpoint_rounds)
        read_wave = checked("读出波形", stimulus, d["read_wave"]) if has_readout else None
        readouts, seen = [], set()
        for row in entries(d["readouts"], 40, "读出图案") if has_readout else []:
            name = label(row["name"], "读出图案名", 48, True)
            if name in seen:
                raise ValueError("读出图案名称不能重复")
            seen.add(name)
            readouts.append((checked(f"读出图案 {name}", routes, row), name))
        def add_readout(stage, rounds, **extra):
            if not rounds:
                return
            if order == "pattern":
                for masks, name in readouts:
                    add(*masks, read_wave, stage, name, rounds, **extra)
            else:
                for read_round in range(1, rounds + 1):
                    for masks, name in readouts:
                        add(*masks, read_wave, stage, name, read_round=read_round, **extra)

        add_readout("before", before)
        if cycles:
            training = []
            names_seen = set()
            for row in entries(d["training"], 100, "训练序列"):
                name = label(row["name"], "训练图案名", 48, True)
                if name in names_seen:
                    raise ValueError("同一训练序列内的图案名称不能重复")
                names_seen.add(name)
                training.append((checked(f"训练图案 {name}", routes, row), checked(f"训练图案 {name}", stimulus, row), name,
                                 checked(f"训练图案 {name}", bounded, row.get("repeat", 1), 1, 200, "图案重复次数")))
            for cycle in range(1, cycles + 1):
                for masks, wave, name, rep in training:
                    add(*masks, wave, "training", name, rep, cycle=cycle)
                if cycle in checkpoints:
                    add_readout("checkpoint", checkpoint_rounds, cycle=cycle)
        wait_ms = bounded(d.get("wait_s", 0), 0, 600, "最终后测前静置秒数") * 1000 if after else 0
        if wait_ms:
            stage_ms += wait_ms
            actions.append(dict(kind="wait", duration_ms=wait_ms, message="后测前静置（激励已关断）"))
        add_readout("after", after)
    if stage_ms > 6 * 3600 * 1000:
        raise ValueError("计划中的波形与休息合计不能超过 6 小时")
    return dict(schema_version=1, mode=mode, experiment=MODES[mode], sample_id=sample,
                metadata=metadata, segments=segment_count, nominal_ms=stage_ms, actions=actions,
                sample_interval_us=sample_interval)


def compile_plan(d):
    try:
        return _compile(d)
    except (KeyError, TypeError, AttributeError, OverflowError) as exc:
        raise ValueError(f"实验配置缺少字段或格式错误：{exc}") from exc


def encode(run, step, last):
    return SEGMENT.pack(run, step["index"], step["pattern"], step["upper"], step["lower"],
                        PHASE[step["stage"]], step["mv"], step["count"],
                        step["on_ms"], step["off_ms"], step["rest_ms"], last)


def run_name(plan, simulated):
    sample = re.sub(r"[^\w.-]+", "_", plan["sample_id"], flags=re.UNICODE).strip("._")[:32] or "sample"
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    return f"{stamp}_{'SIM' if simulated else 'USB'}_{sample}_{uuid4().hex[:8]}"


def native_calibration(d):
    if not isinstance(d, dict) or d.get("measured") is not True:
        raise ValueError("电流标定文件须已独立验证并标注 measured=true")
    bounded(d.get("id"), 1, 0xFFFFFFFF, "标定编号")
    for o in entries(d.get("offset_codes"), 5, "零点码", 5):
        bounded(o, -8388608, 8388607, "零点码")
    for g in entries(d.get("amps_per_code"), 5, "每码安培数", 5):
        number(g, 1e-15, 1.0, "每码安培数")
    return d
