"""Local console for the 2026-11-18 resistor fixture and FXT1 firmware."""
from __future__ import annotations

import argparse
import binascii
from collections import deque
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import re
import struct
import threading
import time
from urllib.parse import parse_qs, urlsplit
import webbrowser

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from experiment_link import Wire, SimSerial, INFO, QUERY, CONFIG, START, STOP, KEEP, ident
from experiment_plan import SEGMENT
import runtime_protocol as pnn

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).with_name("fixture_web")
SIGNATURE = 0x31545846
API_REVISION = "fixture-20261120-6"
# Read from the PCB pad nets in the user's 2026-11-18 project, including T02=1.
COUNTS = (2, 1, 3, 4, 3, 7, 6, 7, 6, 6, 10, 10, 9, 9)
RETURN_CHANNELS = tuple(i % 5 for i in range(14))
WIRING_NAME = "默认接线"
MA_PER_CODE = 1.2 / (1 << 23) / .05 * 1000
TOTAL_RAW_LIMIT = 192000
MIN_MV, MAX_MV = 3000, 9000
FAULT_TEXT = {
    "sequence": "ADC 采样序号中断",
    "timestamp": "采样时间标签不连续",
    "voltage": "VEXC 电压未进入允许范围",
    "overcurrent": "电流超出保护范围",
    "host_timeout": "电脑保活超时",
    "route": "开关路由读回不一致",
    "drdy_timeout": "ADC 未按时返回采样",
    "crc": "ADC 数据校验失败",
}


def fault_text(reason):
    return f"{FAULT_TEXT.get(reason, '设备故障')}（{reason}）"


def expected_ma(upper, lower, mv=5000):
    return [round(sum(n * mv / 1000 for i, n in enumerate(COUNTS)
                      if RETURN_CHANNELS[i] == ch and upper & (1 << i) and lower & (1 << ch)), 3)
            for ch in range(5)]

def load_wiring(path):
    """Select a physically confirmed mapping before opening the serial port."""
    global RETURN_CHANNELS, WIRING_NAME
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    channels, name = data.get("return_channels"), data.get("name")
    if not isinstance(channels, list) or len(channels) != 14:
        raise ValueError("接线映射必须包含 14 个回流通道")
    if any(type(ch) is not int or not 0 <= ch < 5 for ch in channels):
        raise ValueError("回流通道必须为 0～4 的整数")
    if not isinstance(name, str) or not name.strip() or len(name) > 100:
        raise ValueError("接线名称无效")
    RETURN_CHANNELS, WIRING_NAME = tuple(channels), name


def assess_response(measured, expected):
    issues = []
    for ch, (value, target) in enumerate(zip(measured, expected)):
        if not math.isfinite(value):
            issues.append(f"CH{ch} 没有有效读数")
        elif target and abs(value-target) > max(.5, target * .15):
            issues.append(f"CH{ch} 偏离名义负载响应")
        elif not target and abs(value) > .5:
            issues.append(f"CH{ch} 未选通却有电流")
    return dict(response_ok=not issues, issues=issues)


def assess_voltage(mean, low, high, target):
    ok = all(math.isfinite(v) for v in (mean, low, high)) and target-75 <= low <= mean <= high <= target+75
    return dict(voltage_ok=ok, voltage_issues=[] if ok else ["有效采样 VEXC 超出目标 ±75 mV"])


def masks(data):
    upper, lower = data.get("upper", 1), data.get("lower", 31)
    if type(upper) is not int or not 1 <= upper <= 0x3FFF:
        raise ValueError("至少选择一路 T01～T14")
    if type(lower) is not int or not 1 <= lower <= 31:
        raise ValueError("至少选择一路 T15～T19")
    return upper, lower


def plan_for(data):
    voltage = data.get("voltage_mv", 5000)
    if type(voltage) is not int or not MIN_MV <= voltage <= MAX_MV:
        raise ValueError("测试电压须在 3～9 V 之间")
    mode = data.get("mode", "single")
    if mode == "single":
        upper, lower = masks(data)
        choices = [("当前选择", upper, lower)]
    elif mode == "scan":
        choices = [(f"T{i+1:02d}", 1 << i, 31) for i in range(14)]
    elif mode == "groups":
        choices = [(f"CH{ch} / T{ch+15}", sum(1 << i for i in range(14) if RETURN_CHANNELS[i] == ch), 1 << ch)
                   for ch in range(5) if ch in RETURN_CHANNELS]
    elif mode == "pattern":
        choices = [("奇数端口", 0x1555, 31), ("偶数端口", 0x2AAA, 31), ("全部端口", 0x3FFF, 31)] * 2
    elif mode == "voltages":
        values = data.get("voltages_mv", [3000, 5000, 7000, 9000])
        if (not isinstance(values, list) or not 1 <= len(values) <= 12 or
                any(type(v) is not int or not MIN_MV <= v <= MAX_MV for v in values)):
            raise ValueError("核对序列需要 1～12 个 3～9 V 的电压")
        choices = [(f"{v/1000:g} V / T01", 1, 31) for v in values]
    else:
        raise ValueError("未知测试方式")
    steps = []
    for i, (name, up, lo) in enumerate(choices, 1):
        mv = values[i-1] if mode == "voltages" else voltage
        expected = expected_ma(up, lo, mv)
        if max(expected) > 100 or sum(expected) > 450:
            raise ValueError(f"{name} 在 {mv/1000:g} V 时负载过大，请减少端口或降低电压")
        steps.append(dict(index=i, name=name, upper=up, lower=lo, voltage_mv=mv, expected=expected))
    return steps


class FixtureSerial(SimSerial):
    """Preview traverses the same binary CONFIG/sample/event parser as USB."""
    def write(self, data):
        for packet in self.host.feed(data):
            if packet.kind == QUERY and not self.todo:
                self.session, self.seq = packet.session, 0
                self._packet(3, INFO.pack(SIGNATURE, 0, 1, 1, 0, MIN_MV, MAX_MV, 1, TOTAL_RAW_LIMIT))
            elif packet.kind == CONFIG and not self.todo and len(packet.payload) == SEGMENT.size:
                self.session, self.seq, self.sample = packet.session, 0, 0
                self.config = SEGMENT.unpack(packet.payload)
                self._emit(1, 0, self.last_time, 0, 0, SIGNATURE, binascii.crc32(packet.payload))
            elif packet.kind == START and packet.session == self.session and self.config and not self.todo:
                self._schedule()
            elif packet.kind == STOP and packet.session == self.session:
                self.todo.clear()
                self._emit(4, 0, self.last_time, 0, 0)
        return len(data)

    def _schedule(self):
        _, _, _, _, _, _, _, count, on, off, rest, _ = self.config
        origin, base, version = time.monotonic(), self.last_time+1000, 0

        def add(kind, stage, ms, pulse=0):
            self.todo.append((origin+ms/2000, kind, stage, base+ms*1000, pulse, version))

        def phase(stage, ms, duration, pulse=0):
            nonlocal version
            version += 1
            add(3, stage, ms, pulse)
            for delta in range(0, duration, max(1, duration//20)):
                add(0, stage, ms+delta, pulse)

        add(2, 1, 0)
        phase(1, 0, 10)
        phase(2, 10, 10)
        phase(3, 20, 55)
        t = 75
        for pulse in range(1, count+1):
            phase(4, t, 20, pulse)
            phase(5, t+20, on-20, pulse)
            t += on
            if pulse < count:
                phase(6, t, off, pulse)
                t += off
        phase(10, t, 10, count)
        t += 10
        phase(9, t, 500, count)
        t += 500
        phase(6, t, rest)
        add(5, 7, t+rest)

    def _emit(self, kind, stage, at, pulse, context_version, a=0, b=0):
        if kind and stage != 9:
            return super()._emit(kind, stage, at, pulse, context_version, a, b)
        _, index, pattern, upper, lower, phase, mv, *_ = self.config
        when = self.last_time = max(self.last_time + 1, at)
        up = upper if stage in (4, 5) else 0
        lo = lower if stage in (2, 3, 4, 5) or (stage == 6 and pulse) else 0
        ctx = pnn.CONTEXT.pack(context_version, index, pulse, pattern, phase, stage, up, lo, 1)
        if kind:
            self._packet(2, struct.pack("<QHH", when, kind, 0) + ctx + struct.pack("<II", a, b))
            return
        self.drdy += 1
        voltage = 1800 if stage == 9 else mv if stage in (3, 4, 5) or (stage == 6 and pulse) else 0
        target = expected_ma(up, lo, voltage)
        codes = [round(40+j*7+target[j]*.99/MA_PER_CODE+4*math.sin(self.sample*.9+j)) for j in range(5)]
        self._packet(1, struct.pack("<QI", when, self.sample) + ctx +
                     struct.pack("<IIHH5iI", 32 | 16 | (stage == 5), voltage, 0x011F, 0, *codes, self.drdy))
        self.sample += 1


def query_fixture(wire):
    sid = ident()
    wire.send(QUERY, sid)
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        for packet in wire.receive():
            if packet.kind != 3 or packet.session != sid or len(packet.payload) != INFO.size:
                continue
            sig, fault, ready, off, mv, low, high, step, raw = INFO.unpack(packet.payload)
            if sig != SIGNATURE or (low, high) not in ((5000, 5000), (MIN_MV, MAX_MV)) or (step, raw) != (1, TOTAL_RAW_LIMIT):
                raise ValueError("请先烧录 pnn_fixture 专用固件，旧联调固件的电流保护范围不适用")
            return dict(firmware="FXT1", ready=bool(ready), routes_off=bool(off),
                        voltage_mv=mv, min_mv=low, max_mv=high,
                        fault=pnn.REASONS.get(fault, str(fault)))
    raise OSError("主控未返回 FXT1 应答，请检查串口和固件")


class Console:
    def __init__(self, output):
        self.output = Path(output)
        self.lock = threading.RLock()
        self.wire = self.device = self.worker = None
        self.source = None
        self.cancel = threading.Event()
        self.points = deque(maxlen=1000)
        self.seen = 0
        self.owner = None
        self.generation = 0
        self.state = dict(status="idle", detail="先连接主控，或打开模拟预览", results=[])

    def connect(self, source, port):
        with self.lock:
            if self.worker:
                raise ValueError("请先停止当前测试")
            if self.wire:
                self.wire.close()
            self.wire = self.device = self.source = None
            self.points.clear()
            self.generation += 1
            self.state = dict(status="idle", detail="正在连接", results=[])
            if source == "simulation":
                stream = FixtureSerial()
            elif source == "usb":
                import serial
                from serial.tools.list_ports import comports
                if port not in {p.device for p in comports()}:
                    raise ValueError("请选择实际连接的串口")
                stream = serial.Serial(port, 115200, timeout=.015, write_timeout=.15)
            else:
                raise ValueError("未知连接方式")
            wire = Wire(stream)
            try:
                device = query_fixture(wire)
            except Exception:
                wire.close()
                raise
            self.wire, self.device, self.source = wire, device, source
            self.state.update(status="idle", detail="已连接模拟器" if source == "simulation" else "主控已连接")

    def snapshot(self, owner):
        with self.lock:
            if self.worker and owner == self.owner:
                self.seen = time.monotonic()
            return dict(app="pnn-fixture", api_revision=API_REVISION, device=self.device, source=self.source,
                        active=self.worker is not None, generation=self.generation,
                        counts=COUNTS, return_channels=RETURN_CHANNELS, wiring_name=WIRING_NAME,
                        **self.state, points=list(self.points))

    def start(self, data):
        steps = plan_for(data)
        owner = data.get("owner")
        if not isinstance(owner, str) or not re.fullmatch(r"[a-zA-Z0-9-]{8,80}", owner):
            raise ValueError("页面连接标识无效，请刷新")
        with self.lock:
            if self.worker:
                raise ValueError("测试正在运行")
            if not self.wire:
                raise ValueError("请先连接主控或模拟器")
            self.device = query_fixture(self.wire)
            if not self.device["ready"] or not self.device["routes_off"] or self.device["fault"] != "none":
                reason = self.device['fault']
                cause = fault_text(reason) if reason != "none" else "设备尚未就绪"
                raise ValueError(f"{cause}，请复位主控后重连")
            for step in steps:
                if not self.device["min_mv"] <= step["voltage_mv"] <= self.device["max_mv"]:
                    raise ValueError("当前固件只接受 5 V，请先更新多电压测试固件")
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            folder = self.output / f"{stamp}_{'SIM' if self.source == 'simulation' else 'USB'}"
            folder.mkdir(parents=True)
            (folder / "plan.json").write_text(json.dumps(dict(source=self.source,
                voltage_mv=steps[0]["voltage_mv"] if len({s["voltage_mv"] for s in steps}) == 1 else None,
                resistor_ohm=1000, parallel_counts=COUNTS, return_channels=RETURN_CHANNELS,
                wiring_name=WIRING_NAME, current_unit="nominal_mA",
                calibrated=False, steps=steps), ensure_ascii=False, indent=2), encoding="utf-8")
            self.points.clear()
            self.generation += 1
            self.cancel.clear()
            self.owner, self.seen = owner, time.monotonic()
            self.state = dict(status="running", detail="正在建立连接与基线", mode=data.get("mode", "single"),
                              voltages_mv=[s["voltage_mv"] for s in steps] if data.get("mode") == "voltages" else None,
                              step=0, total=len(steps),
                              stage="idle", samples=0, results=[], folder=str(folder),
                              nominal=[0]*5, expected=[0]*5, voltage_mv=0, upper=0, lower=0)
            self.worker = threading.Thread(target=self._run, args=(steps, folder), daemon=True)
            self.worker.start()

    def stop(self):
        self.cancel.set()

    def disconnect(self):
        with self.lock:
            if self.worker:
                raise ValueError("请先停止测试，等待主控关断确认")
            if self.wire:
                self.wire.close()
            self.wire = self.device = self.source = None
            self.points.clear()
            self.generation += 1
            self.state = dict(status="idle", detail="连接已断开", results=[])

    def _update(self, **values):
        with self.lock:
            self.state.update(values)

    def _run(self, steps, folder):
        wire = self.wire
        run_id, session = ident(), None
        results = []
        status, detail, samples = "completed", "测试完成，主控已确认关断", 0
        origin = None
        close = False
        try:
            with (folder / "samples.csv").open("w", encoding="utf-8-sig", newline="") as file, \
                    (folder / "raw.pnn").open("wb") as raw:
                writer = csv.writer(file)
                writer.writerow(["source", "step", "time_us", "stage", "upper", "lower", "vexc_mv",
                                 *[f"raw_{i}" for i in range(5)], *[f"baseline_{i}" for i in range(5)],
                                 *[f"nominal_ma_{i}" for i in range(5)], *[f"expected_ma_{i}" for i in range(5)], "valid"])
                for step in steps:
                    session = ident()
                    payload = SEGMENT.pack(run_id, step["index"], step["index"], step["upper"],
                                           step["lower"], 3, step["voltage_mv"], 1, 1000, 0, 250, step is steps[-1])
                    wire.send(CONFIG, session, payload)
                    seq = sample_seq = 0
                    drdy = last_time = None
                    baseline_sum, baseline_n = [0]*5, 0
                    averages, valid_n = [0.0]*5, 0
                    voltage_sum, voltage_min, voltage_max = 0, None, None
                    expected_sums = [0.0]*5
                    disabled_at = discharge_ms = ramp_at = ramp_ms = None
                    done = acked = started = pending_stop = False
                    until, keep_at = time.monotonic()+2, 0
                    last_point = 0
                    self._update(step=step["index"], name=step["name"], detail=step["name"],
                                 target_voltage_mv=step["voltage_mv"], expected=step["expected"])
                    while not done:
                        now = time.monotonic()
                        if now-self.seen > 4:
                            self.cancel.set()
                        if self.cancel.is_set() and not pending_stop:
                            wire.send(STOP, session)
                            pending_stop, until = True, now+1.5
                            self._update(status="stopping", detail="正在等待主控关断确认")
                        if now > until:
                            raise OSError("等待主控超时，连接已关闭，请检查主板状态")
                        if acked and not pending_stop and now >= keep_at:
                            wire.send(KEEP, session)
                            keep_at = now+.18
                        for packet in wire.receive(raw.write):
                            if packet.session != session or packet.sequence != seq:
                                raise OSError("USB 会话或序号不连续")
                            seq = (seq+1) & 0xFFFFFFFF
                            if packet.kind == 2:
                                event = pnn.event(packet)
                                if event["event"] == "configured":
                                    if (acked or event["reason"] != "none" or event["arg0"] != SIGNATURE
                                            or event["arg1"] != binascii.crc32(payload)
                                            or (event["round"], event["pattern"], event["phase"]) !=
                                            (step["index"], step["index"], "calibration")):
                                        raise OSError(f"配置确认失败（{event['reason']}）")
                                    acked = True
                                    if not pending_stop:
                                        wire.send(START, session)
                                        until = now+10
                                elif event["event"] == "started":
                                    started = True
                                    # Two bounded 20 s discharge guards, 5 s return
                                    # settle, 1 s pulse and .5 s ramp can precede completion.
                                    until = time.monotonic()+50
                                elif event["event"] in ("completed", "stopped", "fault"):
                                    if not event["routes_confirmed"] or event["upper_mask"] or event["lower_mask"]:
                                        raise OSError("主控未确认全部路由关断")
                                    if event["event"] == "fault" or event["reason"] != "none":
                                        reading = f"最近采样 VEXC {self.state.get('voltage_mv', 0)/1000:.2f} V"
                                        # A protection trip may precede the next
                                        # streamed sample. INFO retains the rail
                                        # reading at the fault, rather than the
                                        # earlier in-range value shown in a row.
                                        try:
                                            diagnosis = query_fixture(wire)
                                            if diagnosis["fault"] == event["reason"]:
                                                self._update(voltage_mv=diagnosis["voltage_mv"])
                                                reading = f"故障时 VEXC {diagnosis['voltage_mv']/1000:.2f} V"
                                        except (OSError, ValueError):
                                            pass
                                        raise OSError(f"主控已关断：{fault_text(event['reason'])}；阶段 {self.state.get('stage', 'unknown')}，{reading}。请检查后复位重连")
                                    done = True
                                    if event["event"] == "stopped":
                                        pending_stop = True
                                elif event["event"] == "gap":
                                    raise OSError("主控报告采样断点")
                                if event["routes_confirmed"] and event["stage"] == "ramp_down":
                                    ramp_at = event["time_us"]
                                if (event["routes_confirmed"] and event["stage"] == "rest"
                                        and not event["upper_mask"] and not event["lower_mask"]):
                                    disabled_at = event["time_us"]
                                    if ramp_at is not None:
                                        ramp_ms = (disabled_at-ramp_at)/1000
                                self._update(stage=event["stage"], upper=event["upper_mask"], lower=event["lower_mask"])
                            elif packet.kind == 1:
                                sample = pnn.sample(packet)
                                if not acked or done or sample["sequence"] != sample_seq:
                                    raise OSError("采样顺序不正确")
                                if drdy is not None and (sample["drdy"]-drdy) & 0xFFFFFFFF != 1:
                                    raise OSError("ADC 就绪计数不连续")
                                if last_time is not None and sample["time_us"] <= last_time:
                                    raise OSError("设备时间戳不连续")
                                if (sample["round"], sample["pattern"], sample["phase"]) != (step["index"], step["index"], "calibration"):
                                    raise OSError("采样标签与测试步骤不一致")
                                sample_seq = (sample_seq+1) & 0xFFFFFFFF
                                drdy, last_time = sample["drdy"], sample["time_us"]
                                if origin is None:
                                    origin = last_time
                                if sample["stage"] in ("idle", "off_guard", "lower_settle") and not sample["upper_mask"] and sample["routes_confirmed"]:
                                    baseline_n += 1
                                    baseline_sum = [a+b for a, b in zip(baseline_sum, sample["raw"])]
                                base = [s/baseline_n for s in baseline_sum] if baseline_n else [None]*5
                                nominal = [(code-zero)*MA_PER_CODE if zero is not None else None for code, zero in zip(sample["raw"], base)]
                                valid = bool(sample["flags"] & 1)
                                if sample["flags"] & (2 | 4 | 8 | 128):
                                    raise OSError("采样质量标记异常，停止本轮")
                                if bool(sample["flags"] & 32) != (self.source == "simulation"):
                                    raise OSError("采样来源与连接方式不一致")
                                if valid and (sample["stage"], sample["upper_mask"], sample["lower_mask"], sample["routes_confirmed"]) != ("pulse", step["upper"], step["lower"], 1):
                                    raise OSError("实际开关状态与当前选择不一致")
                                if valid and baseline_n < 4:
                                    raise OSError("未取得足够关断基线，停止本轮")
                                target = expected_ma(sample["upper_mask"], sample["lower_mask"], sample["voltage_mv"])
                                if valid:
                                    valid_n += 1
                                    averages = [a+b for a, b in zip(averages, nominal)]
                                    expected_sums = [a+b for a, b in zip(expected_sums, target)]
                                    voltage_sum += sample["voltage_mv"]
                                    voltage_min = sample["voltage_mv"] if voltage_min is None else min(voltage_min, sample["voltage_mv"])
                                    voltage_max = max(voltage_max or 0, sample["voltage_mv"])
                                if (disabled_at is not None and discharge_ms is None
                                        and sample["time_us"] >= disabled_at and sample["voltage_mv"] <= 1000):
                                    discharge_ms = (sample["time_us"]-disabled_at)/1000
                                samples += 1
                                writer.writerow([self.source, step["index"], last_time, sample["stage"], sample["upper_mask"], sample["lower_mask"], sample["voltage_mv"], *sample["raw"], *base, *nominal, *target, int(valid)])
                                if last_time-last_point >= 20000:
                                    last_point = last_time
                                    with self.lock:
                                        self.points.append([(last_time-origin)/1e6, *nominal, *target])
                                        self.state.update(samples=samples, stage=sample["stage"],
                                            nominal=nominal, voltage_mv=sample["voltage_mv"],
                                            upper=sample["upper_mask"], lower=sample["lower_mask"])
                            else:
                                raise OSError("采集期间收到未知消息")
                    if pending_stop:
                        status, detail = "stopped", "测试已停止，主控已确认关断"
                        break
                    if not started or not valid_n:
                        raise OSError("步骤结束但缺少有效数据")
                    measured = [a/valid_n for a in averages]
                    expected = [a/valid_n for a in expected_sums]
                    response = assess_response(measured, expected)
                    voltage = assess_voltage(voltage_sum/valid_n, voltage_min, voltage_max, step["voltage_mv"])
                    response["response_ok"] = response["response_ok"] and voltage["voltage_ok"]
                    response["issues"] += voltage["voltage_issues"]
                    results.append(dict(name=step["name"], expected=step["expected"], target_voltage_mv=step["voltage_mv"],
                                        expected_at_vexc=expected, nominal=measured, samples=valid_n,
                                        mean_vexc_mv=voltage_sum/valid_n,
                                        min_vexc_mv=voltage_min, max_vexc_mv=voltage_max,
                                        discharge_to_1v_ms=discharge_ms, ramp_down_ms=ramp_ms,
                                        **voltage, **response))
                    self._update(results=list(results))
                    file.flush()
                if status == "completed" and any(not r["response_ok"] for r in results):
                    status = "attention"
                    detail = "主控已关断；部分电压或电流响应需核对，请查看结果"
        except Exception as error:
            status, detail, close = "error", str(error), True
        finally:
            if status != "completed" and session is not None:
                try:
                    wire.send(STOP, session)
                except (OSError, ValueError):
                    close = True
            with self.lock:
                if close:
                    try:
                        wire.close()
                    except OSError:
                        pass
                    self.wire = self.device = None
                self.state.update(status=status, detail=detail, samples=samples, results=results, upper=0, lower=0)
                try:
                    (folder / "summary.json").write_text(json.dumps(dict(source=self.source, calibrated=False,
                        status=status, detail=detail, samples=samples, results=results), ensure_ascii=False, indent=2), encoding="utf-8")
                except OSError as error:
                    self.state.update(status="error", detail=f"记录保存失败：{error}")
                finally:
                    self.worker = None


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, console):
        super().__init__(("127.0.0.1", port), Handler)
        self.console = console
        self.origin = f"http://127.0.0.1:{self.server_port}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def respond(self, code, obj, mime="application/json; charset=utf-8"):
        data = obj if isinstance(obj, bytes) else json.dumps(obj, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        return self.headers.get("Host") == urlsplit(self.server.origin).netloc

    def do_GET(self):
        if not self.local():
            return self.respond(403, {"error": "请使用本机启动的网址"})
        route = urlsplit(self.path)
        static = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
        if route.path in static:
            name, mime = static[route.path]
            return self.respond(200, (WEB/name).read_bytes(), mime+"; charset=utf-8")
        if route.path == "/api/state":
            owner = parse_qs(route.query).get("owner", [""])[0]
            return self.respond(200, self.server.console.snapshot(owner))
        if route.path == "/api/ports":
            from serial.tools.list_ports import comports
            return self.respond(200, [dict(port=p.device, label=f"{p.device} · {p.description}") for p in sorted(comports())])
        if route.path == "/api/download":
            name = parse_qs(route.query).get("name", [""])[0]
            console = self.server.console
            with console.lock:
                folder = console.state.get("folder")
                if console.worker or not folder or name not in ("samples.csv", "summary.json"):
                    return self.respond(400, {"error": "请等待测试停止后下载本轮记录"})
                target = Path(folder) / name
                if not target.is_file():
                    return self.respond(404, {"error": "记录尚未生成"})
                body = target.read_bytes()
            return self.respond(200, body, "text/csv; charset=utf-8" if name.endswith(".csv") else "application/json")
        if route.path == "/favicon.ico":
            return self.respond(204, b"", "image/x-icon")
        self.respond(404, {"error": "页面不存在"})

    def do_POST(self):
        if not self.local() or self.headers.get("Origin") != self.server.origin:
            return self.respond(403, {"error": "仅允许此本地页面控制主板"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError("请求长度不合法")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("请求须为 JSON 对象")
            route = urlsplit(self.path).path
            console = self.server.console
            if route == "/api/connect":
                console.connect(data.get("source"), data.get("port"))
            elif route == "/api/start":
                console.start(data)
            elif route == "/api/stop":
                console.stop()
            elif route == "/api/disconnect":
                console.disconnect()
            else:
                return self.respond(404, {"error": "未知操作"})
            self.respond(200, {"ok": True})
        except (ValueError, OSError, TypeError) as error:
            self.respond(400, {"error": str(error)})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if (WEB.parent / "fixture_wiring.json").exists():
        load_wiring(WEB.parent / "fixture_wiring.json")
    console = Console(ROOT / "outputs/fixture_tests")
    try:
        server = Server(args.port, console)
    except OSError:
        from urllib.request import urlopen
        url = f"http://127.0.0.1:{args.port}"
        with urlopen(url+"/api/state", timeout=2) as reply:
            if json.load(reply).get("app") != "pnn-fixture":
                raise SystemExit("网页端口已被其他程序占用")
        if not args.no_open:
            webbrowser.open(url)
        return
    print(f"电阻测试板 {server.origin}", flush=True)
    if not args.no_open:
        webbrowser.open(server.origin)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        console.stop()
    finally:
        console.stop()
        if console.worker:
            console.worker.join(2)
        if not console.worker:
            console.disconnect()
        server.server_close()


if __name__ == "__main__":
    main()
