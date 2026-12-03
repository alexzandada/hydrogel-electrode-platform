"""Experiment runner. One owner keeps the page alive; the board owns every edge."""
from __future__ import annotations

import binascii
import json
import threading
import time
from collections import deque
from pathlib import Path

import runtime_protocol as pnn
from experiment_link import Wire, SimSerial, ident, CONFIG, START, STOP, KEEP, SAMPLE_INTERVALS
from experiment_plan import SIGNATURE, PHASE, compile_plan, encode, run_name
from experiment_records import Capture, manual_input, record_manual, time_iso
from experiment_currents import MIN_ZERO_SAMPLES
from experiment_feedback import fault_message, failure_detail, location, OPERATIONS

PAGE_TIMEOUT = 8.0
MANUAL_TIMEOUT = 600.0
# ADS131M08: 8 MHz clock / 2 / OSR 4096. USB arrival time is not the ADC clock.
SAMPLE_INTERVAL_US = 1024


class Stopped(Exception):
    pass


class BoardFault(OSError):
    def __init__(self, reason, event=None):
        super().__init__(reason)
        self.reason, self.event = reason, event


class Workbench:
    def __init__(self, root: Path, calibration=None):
        self.root = root.resolve()
        self.cal = calibration
        self.lock = threading.RLock()
        self.wire = self.device = None
        self.worker = None
        self.owner_seen = 0
        self.points = deque(maxlen=720)
        self.generation = 0
        self.state = dict(status="idle", run=None)
        self.cancelled = threading.Event()
        self.disconnect_requested = False
        self.continue_data = None

    def connect(self, source, port=None):
        with self.lock:
            if self.worker is not None or self.wire is not None:
                raise ValueError("请先停止实验并断开当前连接")
            if source == "simulation":
                serial = SimSerial()
                port = None
            elif source == "usb":
                import serial as pyserial
                from serial.tools.list_ports import comports
                if port not in {p.device for p in comports()}:
                    raise ValueError("请选择列表里的 USB 串口")
                serial = pyserial.Serial(port, 115200, timeout=.022, write_timeout=.15)
            else:
                raise ValueError("未知设备模式")
            wire = Wire(serial)
            try:
                device = wire.info()
            except BaseException:
                wire.close()
                raise
            self.wire, self.device = wire, dict(device, source=source, port=port)
            return self.device.copy()

    def refresh_device(self):
        with self.lock:
            if self.worker is not None or self.wire is None:
                raise ValueError("仅可在设备空闲时检查状态")
            try:
                self.device.update(self.wire.info())
            except (OSError, ValueError):
                self._close_locked()
                raise
            return self.device.copy()

    def configure_device(self, interval, current_ma):
        with self.lock:
            if self.worker is not None:
                raise ValueError("实验运行或暂停期间不能修改设备设置")
            if self.wire is None:
                raise ValueError("请先连接主控")
            if type(interval) is not int or interval not in SAMPLE_INTERVALS or type(current_ma) is not int:
                raise ValueError("请选择采样速率并输入整数 mA 保护上限")
            self.refresh_device()
            if not self.device.get("device_settings_supported"):
                raise ValueError("当前固件不支持可调电流保护，请烧录新版 Mac 固件")
            if self.device.get("current_limit_scope") != "channel" or not self.device.get("settings_persistent"):
                raise ValueError("当前是旧版总电流保护，请更新固件后设置每通道保护")
            if not self.device["ready"] or not self.device["routes_off"]:
                raise ValueError("主控必须就绪且所有路由关断")
            if not self.device["min_current_limit_ma"] <= current_ma <= self.device["max_current_limit_ma"]:
                raise ValueError("电流保护上限超出主控允许范围")
            try:
                self.device.update(self.wire.set_settings(interval, current_ma))
            except (OSError, ValueError):
                self._close_locked()
                raise
            return self.device.copy()

    def _close_locked(self):
        self.state.update(observed_upper=None, observed_lower=None,
                          routes_confirmed=None, board_stage="unknown")
        if self.wire is not None:
            try:
                self.wire.close()
            finally:
                self.wire = self.device = None

    def disconnect(self):
        with self.lock:
            if self.worker is not None:
                self.disconnect_requested = True
                self.cancelled.set()
            else:
                self._close_locked()

    def stop(self):
        with self.lock:
            if self.worker is not None:
                self.cancelled.set()

    def forget_removed_runs(self, refs):
        with self.lock:
            if self.worker is None and self.state["run"] in refs:
                self.state = dict(status="idle", run=None)
                self.points.clear()
                self.generation += 1

    def _state(self, **kwargs):
        with self.lock:
            self.state.update(kwargs)

    def state_for(self, owner=None, since=0, generation=0):
        with self.lock:
            if self.worker and owner and owner == self.state["owner"]:
                self.owner_seen = time.monotonic()
            if generation != self.generation:
                since = 0
            return dict(device=self.device, run={k: v for k, v in self.state.items() if k != "owner"},
                        generation=self.generation, points=[p for p in self.points if p[0] > since])

    def start(self, request, owner, confirmed):
        if not isinstance(owner, str) or len(owner) != 36:
            raise ValueError("请从工作台网页开始实验")
        plan = compile_plan(request)
        with self.lock:
            if self.worker is not None:
                raise ValueError("已有实验在运行")
            if self.wire is not None:
                self.refresh_device()
            if not self.wire or not self.device["ready"] or not self.device["routes_off"]:
                raise ValueError("先在设备连接页连接并检查主控状态")
            sim = self.device["source"] == "simulation"
            if not sim and (self.device.get("current_limit_scope") != "channel" or
                            not self.device.get("settings_persistent")):
                raise ValueError("开始检查：请先更新固件，启用每通道保护和设置记忆")
            if not sim and confirmed is not True:
                raise ValueError("实板运行前需确认已经检查限流、负载及接线")
            lo, hi, step = (self.device[k] for k in ("min_mv", "max_mv", "step_mv"))
            for segment in plan["actions"]:
                if segment["kind"] != "segment":
                    continue
                mv = segment["mv"]
                if not lo <= mv <= hi or mv % step:
                    raise ValueError(f"步骤 {segment['index']} 超出当前固件的电压设置范围 "
                                     f"({lo / 1000:g}–{hi / 1000:g} V，步进 {step / 1000:g} V)")
            interval = plan["sample_interval_us"] or self.device.get("sample_interval_us", SAMPLE_INTERVAL_US)
            if interval != self.device.get("sample_interval_us", SAMPLE_INTERVAL_US):
                raise ValueError("采样速率与设备当前设置不一致，请先在设备连接页应用设置")
            if "current_limit_ma" in request and (
                    type(request["current_limit_ma"]) is not int or
                    request["current_limit_ma"] != self.device.get("current_limit_ma")):
                raise ValueError("电流保护已改变，请重新检查设备连接页并确认实验")
            plan.update(sample_interval_us=interval, sample_rate_hz=1e6 / interval)
            run_id = ident()
            name = run_name(plan, sim)
            ref = f"{plan['mode']}_{plan['experiment']}/{name}"
            path = self.root / ref
            capture = Capture(path, plan, request, self.device.copy(), self.cal, run_id)
            capture.log("sampling_rate_confirmed", sample_interval_us=interval, sample_rate_hz=1e6 / interval)
            self.cancelled.clear()
            self.disconnect_requested = False
            self.continue_data = None
            self.owner_seen = time.monotonic()
            self.points.clear()
            self.generation += 1
            self.state = dict(status="starting", run=ref, mode=plan["mode"], owner=owner,
                              source=self.device["source"], units="mA", step=0,
                              total=plan["segments"], done=0, samples=0, board_stage="idle",
                              sample_interval_us=interval, sample_rate_hz=1e6 / interval,
                              detail="", started_at=time_iso())
            self.worker = threading.Thread(target=self._run, args=(capture, run_id), daemon=True)
            self.worker.start()
            return ref

    def resume(self, owner, data):
        with self.lock:
            if (self.worker is None or self.state["status"] != "manual" or self.cancelled.is_set()
                    or self.continue_data is not None or self.state["owner"] != owner):
                raise ValueError("当前没有可继续的换阻步骤")
            if self.device["source"] == "usb" and data.get("confirmed") is not True:
                raise ValueError("请重新确认本次换阻后的接线与供电检查")
            self.continue_data = manual_input(data)

    def _check(self):
        if self.cancelled.is_set():
            raise Stopped("界面请求停止")
        with self.lock:
            if time.monotonic() - self.owner_seen > PAGE_TIMEOUT:
                raise Stopped("控制页心跳超时")

    def _run(self, cap, run_id):
        wire = self.wire
        session = None
        disconnect = False
        status, detail = "completed", "所有步骤已完成"
        point = 0
        simulated = cap.sim
        sample_interval_us = self.device.get("sample_interval_us", SAMPLE_INTERVAL_US)
        action, idx = None, 0
        operation = "开始检查"
        failure = None

        def send(kind, sid, payload=b""):
            cap.commands.write(wire.send(kind, sid, payload))

        try:
            for action in cap.plan["actions"]:
                self._check()
                kind = action["kind"]
                if kind != "segment":
                    operation = "等待确认" if kind == "manual" else "静置"
                    self._state(action_label=location(action, idx))
                    self._pause(cap, action)
                    continue
                step = action
                idx = step["index"]
                operation = "下发配置"
                session = ident()
                last = idx == cap.plan["segments"]
                self._state(status="configuring", action_label=location(action), step=idx, name=step["name"], stage=step["stage"],
                            cycle=step.get("cycle"), read_round=step.get("read_round"),
                            board_stage="idle", target_mv=step["mv"], upper=step["upper"],
                            lower=step["lower"], pulse=0, pulses=step["count"], detail="")
                payload = encode(run_id, step, last)
                send(CONFIG, session, payload)
                cap.log("config_sent", step=idx, session=session, crc32=binascii.crc32(payload))
                acked = started = pending_stop = False
                packet_seq = sample_seq = 0
                prev_sample = prev_drdy = None
                first_sample = None
                prev_point_at = 0
                prev_stage = None
                zero_confirmed = False
                result = None
                now = time.monotonic()
                timeout = now + 2
                keep_at = now
                while result is None:
                    try:
                        self._check()
                    except Stopped as exc:
                        if not pending_stop:
                            pending_stop = True
                            self._state(status="stopping", detail=str(exc))
                            send(STOP, session)
                            if not acked:
                                raise
                            timeout = time.monotonic() + 1.1
                    now = time.monotonic()
                    if now > timeout:
                        if pending_stop:
                            disconnect = True
                            raise Stopped("停止已发送，未收到板端确认；串口已释放，板端心跳保护将关闭激励")
                        raise OSError("等待主控应答或步骤结束超时")
                    if acked and not pending_stop and now >= keep_at:
                        send(KEEP, session)
                        keep_at = now + .18
                    for p in wire.receive(cap.raw.write):
                        if p.session != session:
                            raise OSError("收到非当前步骤的 USB 会话")
                        if p.sequence != packet_seq:
                            cap.integrity["packet_gaps"] += 1
                            raise OSError("USB 帧序号不连续")
                        packet_seq = (packet_seq + 1) & 0xFFFFFFFF
                        if p.kind == 2:
                            e = pnn.event(p)
                            if e["stage"] in OPERATIONS and e["event"] != "configured":
                                operation = OPERATIONS[e["stage"]]
                            cap.log("board_" + e["event"], step=idx, board=e)
                            self._state(board_stage=e["stage"], pulse=e["sample"],
                                        observed_upper=e["upper_mask"], observed_lower=e["lower_mask"],
                                        routes_confirmed=bool(e["routes_confirmed"]))
                            if e["event"] == "configured":
                                if (acked or e["arg0"] != SIGNATURE or e["arg1"] != binascii.crc32(payload)):
                                    raise OSError("配置确认与已发送参数不一致")
                                if e["reason"] != "none":
                                    raise BoardFault(e["reason"], e)
                                if (e["round"], e["pattern"], e["phase"]) != (
                                        idx, step["pattern"], pnn.PHASES[PHASE[step["stage"]]]):
                                    raise BoardFault("配置确认的步骤、图案或阶段不一致")
                                self._check()
                                operation = "启动激励"
                                send(START, session)
                                acked = True
                                timeout = time.monotonic() + 7
                                self._state(status="running")
                            elif e["event"] == "started":
                                if not acked or started:
                                    raise OSError("重复或未确认配置的启动事件")
                                started = True
                                timeout = time.monotonic() + ((step["on_ms"] + step["off_ms"]) *
                                           step["count"] + step["rest_ms"]) / 1000 + 20
                                if not pending_stop:
                                    self._state(status="running")
                            elif e["event"] in ("completed", "stopped", "fault"):
                                if e["event"] == "completed" and (
                                        (e["round"], e["pattern"], e["phase"]) !=
                                        (idx, step["pattern"], pnn.PHASES[PHASE[step["stage"]]])
                                        or e["sample"] != step["count"] or e["stage"] != "complete"):
                                    raise OSError("完成事件的步骤、图案、阶段或脉冲编号与计划不一致")
                                if e["event"] == "fault":
                                    raise BoardFault(e["reason"], e)
                                if not e["routes_confirmed"] or e["upper_mask"] or e["lower_mask"]:
                                    raise BoardFault("主控未确认所有路由关断")
                                if e["event"] == "completed" and (
                                        e["reason"] != "none" or e["arg0"] or e["arg1"]):
                                    raise BoardFault("步骤结束报告异常、ADC 校验错误或丢失采样")
                                result = e["event"]
                                if result == "stopped":
                                    detail = ("主控确认已关断" if e["reason"] == "none" else
                                              f"主控停止：{e['reason']}")
                            elif e["event"] == "gap":
                                raise OSError("主控报告采集断点")
                        elif p.kind == 1:
                            if not acked or result:
                                raise OSError("采样出现在配置前或结束后")
                            s = pnn.sample(p)
                            if s["flags"] & (2 | 4 | 8 | 128) or s["adc_status"] & 0x4000:
                                raise OSError("采样质量异常：CRC、断点、饱和或 ADC 状态错误")
                            if bool(s["flags"] & 32) != simulated:
                                raise OSError("采样来源与模拟/实板连接不一致")
                            if s["sequence"] != sample_seq:
                                cap.integrity["sample_gaps"] += 1
                                raise OSError("样本序号不连续")
                            if prev_drdy is not None and (s["drdy"] - prev_drdy) & 0xFFFFFFFF != 1:
                                cap.integrity["drdy_gaps"] += 1
                                raise OSError("ADC 就绪计数不连续")
                            if prev_sample is not None and s["time_us"] <= prev_sample:
                                cap.integrity["time_errors"] += 1
                                raise OSError("ADC 时间戳倒退")
                            if prev_sample is not None:
                                dt = s["time_us"] - prev_sample
                                expected = sample_seq * sample_interval_us
                                span = s["time_us"] - first_sample
                                if (abs(dt - sample_interval_us) > sample_interval_us * .20
                                        or abs(span - expected) > max(256, expected * .05)):
                                    cap.integrity["time_errors"] += 1
                                    raise OSError(f"ADC 采样时间尺度异常（预期约 {sample_interval_us} 微秒/帧）")
                            else:
                                first_sample = s["time_us"]
                            if (s["round"], s["pattern"], s["phase"]) != (
                                    idx, step["pattern"], pnn.PHASES[PHASE[step["stage"]]]):
                                raise OSError("采样标签与计划不一致")
                            if (s["flags"] & 1 and (s["upper_mask"], s["lower_mask"], s["stage"],
                                    s["routes_confirmed"]) != (step["upper"], step["lower"], "pulse", 1)):
                                raise OSError("有效窗口的实际路由与计划不一致")
                            if s["flags"] & 1:
                                if s["flags"] & 64 or not 1 <= s["sample"] <= step["count"]:
                                    raise OSError("有效采样的脉冲编号或路由质量标记异常")
                                if abs(s["voltage_mv"] - step["mv"]) > 75:
                                    raise OSError("有效采样 VEXC 超出目标 ±75 mV")
                            sample_seq = (sample_seq + 1) & 0xFFFFFFFF
                            prev_drdy, prev_sample = s["drdy"], s["time_us"]
                            if s["flags"] & 1 and not zero_confirmed:
                                base = cap.baselines[idx]
                                if not cap.cal and base.n < MIN_ZERO_SAMPLES:
                                    raise OSError("自动校零未完成，请重新连接后重试")
                                cap.log("zero_confirmed", step=idx, zero_samples=base.n,
                                        offsets=base.mean, kind="calibrated" if cap.cal else "nominal")
                                zero_confirmed = True
                            cap.record(s, step)
                            values = cap.current_ma(s["raw"], idx)
                            if s["stage"] != prev_stage or prev_sample - prev_point_at >= 16000:
                                prev_stage, prev_point_at = s["stage"], prev_sample
                                with self.lock:
                                    point += 1
                                    self.points.append([point, idx, prev_sample, s["voltage_mv"], *values])
                                    self.state.update(voltage_mv=s["voltage_mv"], samples=cap.sample_n)
                                    if prev_sample > first_sample:
                                        self.state["measured_rate_hz"] = (sample_seq - 1) * 1e6 / (prev_sample - first_sample)
                        else:
                            raise OSError("主控在采集中发回未知消息")
                operation = "结束检查"
                if result != "completed" or pending_stop:
                    raise Stopped(detail if result == "stopped" else "实验已停止")
                if not started or idx not in cap.stats:
                    raise OSError("步骤已结束但缺少启动事件或有效采样")
                if cap.valid_pulses[idx] != set(range(1, step["count"] + 1)):
                    raise OSError("步骤结束但部分脉冲缺少有效采样")
                if any(cap.pulse_moments[idx, pulse].n < 4 for pulse in cap.valid_pulses[idx]):
                    raise OSError("部分脉冲有效采样不足 4 帧")
                # Allow the firmware's bounded settling time, but require at least
                # half each ON window. Long pulses may lose at most 100 ms plus
                # two edge samples. Integrate contiguous valid frames only.
                on_us = step["on_ms"] * 1000
                minimum = max(on_us / 2, on_us - 100000) - 2 * sample_interval_us
                for pulse in cap.valid_pulses[idx]:
                    covered = cap.pulse_integral_us[idx, pulse]
                    if not minimum <= covered <= on_us + 2 * sample_interval_us:
                        raise OSError("脉冲有效采样窗口覆盖不足或超过计划 ON 时长")
                cap.completed.add(idx)
                cap.flush()
                self._state(done=len(cap.completed), samples=cap.sample_n)
            self._check()
        except Stopped as e:
            status, detail = "stopped", str(e)
        except BoardFault as e:
            status = "fault"
            failure = dict(code=e.reason, event=e.event, location=location(action, idx), operation=operation)
            detail = fault_message(e.reason, self.device, e.event) if e.reason in pnn.REASONS.values() else str(e)
            with self.lock:
                self.device.update(ready=False, fault=detail)
        except Exception as e:
            status, detail = "error", str(e)
            failure = dict(code="host_error", technical_detail=repr(e), location=location(action, idx), operation=operation)
            disconnect = True
        finally:
            if status != "completed" and session is not None:
                try:
                    send(STOP, session)
                except (OSError, ValueError):
                    disconnect = True
            # No further commands may be sent after an I/O failure.
            with self.lock:
                if disconnect or self.disconnect_requested:
                    try:
                        self._close_locked()
                    except OSError:
                        pass
            try:
                if status != "completed":
                    off = (self.state.get("routes_confirmed") is True and
                           self.state.get("observed_upper") == self.state.get("observed_lower") == 0)
                    detail = failure_detail(detail, action, idx, off, operation)
                    cap.failure = failure
                cap.log("run_" + status, detail=detail)
                if failure:
                    cap.log("failure_diagnostic", diagnostic=failure)
                summary = cap.finish(status, detail)
            except Exception as e:
                if failure is not None:
                    failure["record_error"] = repr(e)
                for f in cap.files:
                    if not f.closed:
                        f.close()
                status, detail, summary = "error", failure_detail("记录保存失败，请检查磁盘空间与权限", action, idx), None
            with self.lock:
                if self.disconnect_requested:
                    try:
                        self._close_locked()
                    except OSError:
                        pass
                self.state.update(status=status, detail=detail, failure=failure, summary=summary, samples=cap.sample_n,
                                  ended_at=time_iso())
                self.worker = None

    def _pause(self, cap, action):
        manual = action["kind"] == "manual"
        delay = MANUAL_TIMEOUT if manual else action["duration_ms"] / 1000
        if cap.sim and not manual:
            delay = min(.3, delay)
        deadline = time.monotonic() + delay
        cap.log("manual_wait" if manual else "off_wait", action=action)
        with self.lock:
            self.continue_data = None
            self.state.update(status="manual" if manual else "waiting", detail=action["message"],
                              remaining_s=round(delay), board_stage="idle")
        while True:
            self._check()
            remain = deadline - time.monotonic()
            with self.lock:
                val = self.continue_data
                self.state["remaining_s"] = max(0, round(remain))
            if manual and val is not None:
                record_manual(cap.path, action, val)
                cap.log("manual_confirmed", row=action["row"], **val)
                return
            if remain <= 0:
                if manual:
                    raise Stopped("等待换阻确认超时")
                cap.log("off_wait_finished")
                return
            self.cancelled.wait(min(.08, remain))

    def shutdown(self):
        self.disconnect()
        with self.lock:
            thread = self.worker
        if thread is not None:
            thread.join(3)
