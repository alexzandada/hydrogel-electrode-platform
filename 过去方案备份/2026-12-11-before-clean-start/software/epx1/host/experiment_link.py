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

    def info(self):
        sid = ident()
        self.send(QUERY, sid)
        until = time.monotonic() + 1.25
        while time.monotonic() < until:
            for packet in self.receive():
                if packet.kind == 3 and packet.session == sid and len(packet.payload) == INFO.size:
                    sig, fault, ready, off, mv, lo, hi, step, max_raw = INFO.unpack(packet.payload)
                    if sig != SIGNATURE or not (MIN_MV <= lo <= hi <= MAX_MV and 0 < step <= hi):
                        raise ValueError("固件版本不匹配，请烧录 pnn_experiments")
                    return dict(firmware="EPX1", ready=bool(ready), routes_off=bool(off),
                                voltage_mv=mv, min_mv=lo, max_mv=hi, step_mv=step,
                                fault=pnn.REASONS.get(fault, str(fault)), raw_limit=max_raw)
        raise OSError("未收到 EPX1 固件应答，请检查串口和所烧录固件")

    def close(self):
        self.port.close()


class SimSerial:
    """Implements the same transaction boundary as the real board, no hardware access."""
    def __init__(self):
        self.buf = bytearray()
        self.todo = deque()
        self.host = pnn.Decoder()
        self.session = self.seq = self.sample = self.drdy = 0
        self.config = None
        self.last_time = 0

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
                self._packet(3, INFO.pack(SIGNATURE, 0, 1, 1, 0, MIN_MV, MAX_MV, STEP_MV, 1750))
            elif p.kind == CONFIG and not self.todo and len(p.payload) == SEGMENT.size:
                self.session, self.seq, self.sample = p.session, 0, 0
                self.config = SEGMENT.unpack(p.payload)
                self._emit(1, 0, self.last_time, 0, 0, SIGNATURE, binascii.crc32(p.payload))
            elif p.kind == START and p.session == self.session and self.config and not self.todo:
                self._schedule()
            elif p.kind == STOP and p.session == self.session and self.todo:
                self.todo.clear()
                self._emit(4, 0, self.last_time, 0, 0)
        return len(data)

    def _schedule(self):
        _, _, _, _, _, _, _, count, on, off, rest, _ = self.config
        origin = time.monotonic()
        base = self.last_time + 1000
        span = 75 + count * (on + off) + rest
        speed = max(10, span / 320)
        context_version = 0

        def add(kind, stage, ms, pulse=0):
            self.todo.append((origin + ms / speed / 1000, kind, stage, base + ms * 1000, pulse, context_version))

        def stage(enum, ms, length, pulse=0):
            nonlocal context_version
            context_version += 1
            add(3, enum, ms, pulse)
            if length:
                for delta in range(0, length, max(1, length // 20)):
                    add(0, enum, ms + delta, pulse)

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
        add(5, 7, span)
