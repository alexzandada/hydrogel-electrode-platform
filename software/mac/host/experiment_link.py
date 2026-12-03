"""Serial link for EPX1 and a deterministic, visibly synthetic testing device."""
from __future__ import annotations

import binascii
import math
import secrets
import struct
import time
from collections import deque

import runtime_protocol as pnn
from experiment_plan import SEGMENT, SIGNATURE, MIN_MV, MAX_MV, STEP_MV

INFO = struct.Struct("<IHBBHHHHI")
CONFIG, START, STOP, KEEP, QUERY = range(16, 21)
SET_RATE = 21
SET_DEVICE_SETTINGS = 22
SAMPLE_INTERVALS = (512, 1024, 2048)
MIN_CURRENT_MA, MAX_CURRENT_MA = 1, 1000


def raw_limit_for_ma(ma):
    return (ma * 131072 + 374) // 375


def ident():
    return secrets.randbelow(0xFFFFFFFE) + 1


class Wire:
    def __init__(self, port):
        self.port = port
        self.decoder = pnn.Decoder()

    def send(self, kind, session, payload=b""):
        data = pnn.packet(kind, session, 0, payload)
        if self.port.write(data) != len(data):
            raise OSError("USB 指令未完整写入")
        return data

    def receive(self, save=None):
        data = self.port.read(min(32768, max(1, self.port.in_waiting)))
        if save and data:
            save(data)
        packets = list(self.decoder.feed(data))
        if self.decoder.crc_errors or self.decoder.discarded:
            raise OSError("USB 数据 CRC 错误或帧失步")
        return packets

    def info(self, command=QUERY, payload=b""):
        sid = ident()
        self.send(command, sid, payload)
        until = time.monotonic() + 1.25
        while time.monotonic() < until:
            for packet in self.receive():
                if packet.kind == 3 and packet.session == sid and len(packet.payload) in (INFO.size, INFO.size + 4, INFO.size + 12, INFO.size + 16, INFO.size + 28):
                    sig, fault, ready, off, mv, lo, hi, step, max_raw = INFO.unpack(packet.payload[:INFO.size])
                    interval = struct.unpack_from("<I", packet.payload, INFO.size)[0] if len(packet.payload) > INFO.size else 1024
                    if interval not in (128, 256, 512, 1024, 2048):
                        raise ValueError("主控报告的采样周期不受支持")
                    if sig != SIGNATURE or not (MIN_MV <= lo <= hi <= MAX_MV and 0 < step <= hi):
                        raise ValueError("固件版本不匹配，请烧录 pnn_experiments")
                    profile = dict(zip(("max_adc_read_us", "max_sample_encode_us"), struct.unpack_from("<II", packet.payload, INFO.size + 4))) if len(packet.payload) >= INFO.size + 12 else {}
                    capabilities = struct.unpack_from("<I", packet.payload, INFO.size + 12)[0] if len(packet.payload) >= INFO.size + 16 else 0
                    settings = bool(capabilities & 256) and len(packet.payload) == INFO.size + 28
                    current, minimum, maximum = struct.unpack_from("<III", packet.payload, INFO.size + 16) if settings else (None, None, None)
                    if settings and (not MIN_CURRENT_MA <= minimum <= current <= maximum <= MAX_CURRENT_MA
                                     or max_raw != raw_limit_for_ma(current)):
                        raise ValueError("主控报告的电流保护范围或原始码阈值不一致")
                    return dict(firmware="EPX1", ready=bool(ready), routes_off=bool(off),
                                voltage_mv=mv, min_mv=lo, max_mv=hi, step_mv=step,
                                fault=pnn.REASONS.get(fault, str(fault)), raw_limit=max_raw,
                                sample_interval_us=interval, sample_rate_hz=1e6/interval,
                                sample_intervals_us=[dt for i,dt in enumerate(SAMPLE_INTERVALS) if capabilities & (1 << i)],
                                device_settings_supported=settings, current_limit_ma=current,
                                current_limit_scope="channel" if capabilities & 512 else "total",
                                settings_persistent=bool(capabilities & 1024),
                                min_current_limit_ma=minimum, max_current_limit_ma=maximum, **profile)
        raise OSError("未收到 EPX1 固件应答，请检查串口和所烧录固件")

    def set_rate(self, interval):
        if type(interval) is not int or interval not in SAMPLE_INTERVALS:
            raise ValueError("采样速率不受支持")
        info = self.info(SET_RATE, struct.pack("<I", interval))
        until = time.monotonic() + 2
        while not info["ready"] and info["fault"] == "none" and time.monotonic() < until:
            time.sleep(.02)
            info = self.info()
        if (not info["ready"] or not info["routes_off"] or info["fault"] != "none" or
                info["sample_interval_us"] != interval):
            raise OSError("板端未确认所选采样速率或未完成采样自检")
        return info

    def set_settings(self, interval, current_ma):
        if (type(interval) is not int or interval not in SAMPLE_INTERVALS or
                type(current_ma) is not int or not MIN_CURRENT_MA <= current_ma <= MAX_CURRENT_MA):
            raise ValueError("采样速率或电流保护上限不受支持")
        info = self.info(SET_DEVICE_SETTINGS, struct.pack("<II", interval, current_ma))
        until = time.monotonic() + 2
        while not info["ready"] and info["fault"] == "none" and time.monotonic() < until:
            time.sleep(.02)
            info = self.info()
        if (not info["ready"] or not info["routes_off"] or info["fault"] != "none" or
                not info["device_settings_supported"] or info["current_limit_scope"] != "channel" or
                not info["settings_persistent"] or info["sample_interval_us"] != interval or
                info["current_limit_ma"] != current_ma or info["raw_limit"] != raw_limit_for_ma(current_ma)):
            raise OSError("主控未确认采样速率和电流保护上限，设置状态未知")
        return info

    def close(self):
        self.port.close()


class SimSerial:
    """Implements the same transaction boundary as the real board, no hardware access."""
    def __init__(self, settings=None):
        self.buf = bytearray()
        self.todo = deque()
        self.host = pnn.Decoder()
        self.session = self.seq = self.sample = self.drdy = 0
        self.config = None
        self.last_time = 0
        # Optional backing models a device's nonvolatile settings across resets.
        self.saved_settings = settings if settings is not None else {}
        self.interval_us = self.saved_settings.get("sample_interval_us", 1024)
        self.current_limit_ma = self.saved_settings.get("current_limit_ma", 500)
        self.configured = False

    @property
    def in_waiting(self):
        self._pump()
        return len(self.buf)

    def read(self, n):
        self._pump()
        if not self.buf:
            time.sleep(.004)
            self._pump()
        out = bytes(self.buf[:n])
        del self.buf[:n]
        return out

    def close(self):
        self.todo.clear()
        self.buf.clear()

    def _pump(self):
        now = time.monotonic()
        while self.todo and self.todo[0][0] <= now:
            self._emit(*self.todo.popleft()[1:])

    def _packet(self, kind, payload):
        self.buf.extend(pnn.packet(kind, self.session, self.seq, payload))
        self.seq += 1

    def _emit(self, kind, stage, at, pulse, context_version, a=0, b=0):
        _, index, pattern, upper, lower, phase, mv, *_ = self.config
        self.last_time = max(self.last_time + 1, at)
        when = self.last_time
        top = upper if stage in (4, 5) else 0
        bottom = lower if stage in (2, 3, 4, 5) or (stage == 6 and pulse) else 0
        ctx = pnn.CONTEXT.pack(context_version, index, pulse, pattern, phase, stage, top, bottom, 1)
        if kind:
            self._packet(2, struct.pack("<QHH", when, kind, b if kind == 4 else 0) + ctx
                         + struct.pack("<II", a, b if kind != 4 else 0))
        else:
            self.drdy += 1
            i = self.sample
            rise = 16 if phase == 2 and index > 2 else 0
            codes = [round(10 * math.sin(i / 6 + j) + j * 12 + (
                mv / 40 + (upper.bit_length() + j) * 13 + rise if top and lower & (1 << j) else 0))
                for j in range(5)]
            voltage = mv if stage in (3, 4, 5) or (stage == 6 and pulse) else 0
            self._packet(1, struct.pack("<QI", when, i) + ctx +
                         struct.pack("<IIHH5iI", 32 | 16 | (stage == 5), voltage, 0x011F, 0, *codes, self.drdy))
            self.sample += 1

    def write(self, data):
        for p in self.host.feed(data):
            if p.kind == QUERY and not self.todo:
                self.session, self.seq = p.session, 0
                self._info()
            elif p.kind == SET_RATE and not self.todo and len(p.payload) == 4:
                interval = struct.unpack("<I", p.payload)[0]
                if interval in SAMPLE_INTERVALS:
                    self.interval_us = interval
                    self.saved_settings.update(sample_interval_us=interval, current_limit_ma=self.current_limit_ma)
                self.session, self.seq = p.session, 0
                self._info()
            elif p.kind == SET_DEVICE_SETTINGS and not self.todo and not self.configured and len(p.payload) == 8:
                interval, current = struct.unpack("<II", p.payload)
                if interval in SAMPLE_INTERVALS and MIN_CURRENT_MA <= current <= MAX_CURRENT_MA:
                    self.interval_us, self.current_limit_ma = interval, current
                    self.saved_settings.update(sample_interval_us=interval, current_limit_ma=current)
                self.session, self.seq = p.session, 0
                self._info()
            elif p.kind == CONFIG and not self.todo and len(p.payload) == SEGMENT.size:
                self.session, self.seq, self.sample = p.session, 0, 0
                self.config = SEGMENT.unpack(p.payload)
                self.configured = True
                self._emit(1, 0, self.last_time, 0, 0, SIGNATURE, binascii.crc32(p.payload))
            elif p.kind == START and p.session == self.session and self.config and not self.todo:
                self.configured = False
                self._schedule()
            elif p.kind == STOP and p.session == self.session and self.todo:
                self.todo.clear()
                self._emit(4, 0, self.last_time, 0, 0)
        return len(data)

    def _info(self):
        self._packet(3, INFO.pack(SIGNATURE, 0, 1, 1, 0, MIN_MV, MAX_MV, STEP_MV,
                                 raw_limit_for_ma(self.current_limit_ma)) +
                     struct.pack("<IIIIIII", self.interval_us, 0, 0, 7 | 256 | 512 | 1024,
                                 self.current_limit_ma, MIN_CURRENT_MA, MAX_CURRENT_MA))

    def _schedule(self):
        _, _, _, _, _, _, _, count, on, off, rest, _ = self.config
        origin = time.monotonic()
        base = self.last_time + 1000
        span = 75 + count * (on + off) + rest
        speed = max(10, span / 320)
        context_version = 0

        def add(kind, stage, ms, pulse=0):
            self.todo.append((origin + ms / speed / 1000, kind, stage, base + round(ms * 1000), pulse, context_version))

        def stage(enum, ms, length, pulse=0):
            nonlocal context_version
            context_version += 1
            add(3, enum, ms, pulse)
            if length:
                # Transport is accelerated; timestamps retain the selected ADC cadence.
                dt = self.interval_us
                first = (ms * 1000 + dt - 1) // dt * dt
                for tick in range(first, (ms + length) * 1000, dt):
                    add(0, enum, tick / 1000, pulse)

        add(2, 1, 0)
        stage(1, 0, 10)
        stage(2, 10, 10)
        stage(3, 20, 55)
        t = 75
        for i in range(1, count + 1):
            stage(4, t, 10, i)
            stage(5, t + 10, on - 10, i)
            t += on
            stage(6, t, off, i if i < count else 0)
            t += off
        if rest:
            stage(6, t, rest)
        add(5, 7, span, count)
