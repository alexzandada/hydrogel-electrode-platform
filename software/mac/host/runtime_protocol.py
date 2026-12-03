"""PNN2协议：显式小端字段、CRC32和可恢复的字节流解析。所有时间单位为微秒。"""
from __future__ import annotations

import binascii
import math
import struct
from dataclasses import dataclass

HEADER = struct.Struct('<4sBBHII')
CONTEXT = struct.Struct('<IIIHBBHBB')
MAX_PAYLOAD = 2048
PHASES = {0: 'none', 1: 'train', 2: 'test', 3: 'calibration'}
STAGES = dict(enumerate(['idle', 'off_guard', 'lower_settle', 'power_settle',
                         'settling', 'pulse', 'rest', 'complete', 'fault', 'ramp_down', 'open_routes']))
REASONS = dict(enumerate(['none', 'not_integrated', 'not_ready', 'config', 'busy',
    'route', 'voltage', 'transport', 'crc', 'sequence', 'timestamp', 'saturation',
    'overcurrent', 'sample_overflow', 'event_overflow', 'drdy_timeout', 'host_timeout',
    'resync', 'aborted', 'settings_storage']))
EVENTS = {1: 'configured', 2: 'started', 3: 'transition', 4: 'stopped',
          5: 'completed', 6: 'fault', 7: 'gap'}
TIMES = ('off_guard_us', 'lower_settle_us', 'power_settle_us', 'settle_us',
         'pulse_us', 'rest_us', 'drdy_timeout_us', 'host_timeout_us')


def integer(value, lo, hi, name):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f'{name}: 需要 {lo}..{hi} 范围内的整数')
    return value


def number(value, name):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f'{name}: 需要有限数值')
    try:
        result = struct.unpack('<f', struct.pack('<f', value))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError(f'{name}: 超出float32范围') from exc
    if not math.isfinite(result):
        raise ValueError(f'{name}: 超出float32范围')
    return result


def encode_config(c: dict) -> bytes:
    """配置不补猜电压、限流或标定值；不接受被移除的第15/16输入位。"""
    session = integer(c['session'], 1, 0xFFFFFFFF, 'session')
    clock = integer(c['clock_hz'], 8000000, 8000000, 'clock_hz')
    osr = c['osr']
    if type(osr) is not int or osr not in (1024, 4096):
        raise ValueError('osr: 仅支持1024或4096')
    pga = integer(c['pga'], 1, 1, 'pga')
    stop = c['stop_on_host_loss']
    cal = c['calibration']
    if type(stop) is not bool or type(cal['measured']) is not bool:
        raise ValueError('就绪/标定标志必须是JSON布尔值')
    mv = integer(c['voltage_mv'], 1, 65535, 'voltage_mv')
    tolerance = integer(c['voltage_tolerance_mv'], 1, mv // 4, 'voltage_tolerance_mv')
    code = (1.221 * (1 + 31.6 / 5.6 + 3.16) - mv / 1000) * 1024 / (3.16 * 3.3)
    if not 0 <= code <= 1023:
        raise ValueError('voltage_mv: 超出硬件指引给定DAC公式范围')
    times = [integer(c[k], 0, 3600000000, k) for k in TIMES]
    if times[0] < 5000 or times[1] < 10000 or times[2] < 1000 or times[4] == 0:
        raise ValueError('保护/稳定/脉冲时长不合法')
    if not 4096 <= times[6] <= 1000000 or (stop and times[7] < 10000):
        raise ValueError('DRDY/主机看门狗时长不合法')
    limit = number(c['channel_limit_a'], 'channel_limit_a')
    total = number(c['total_limit_a'], 'total_limit_a')
    if limit <= 0 or total < limit:
        raise ValueError('电流限值必须大于零，且总限值不能小于单路限值')
    cal_id = integer(cal['id'], 1, 0xFFFFFFFF, 'calibration.id')
    offsets, gains = cal['offset_codes'], cal['amps_per_code']
    if len(offsets) != 5 or len(gains) != 5:
        raise ValueError('五路标定必须各有5个偏置和5个系数')
    offsets = [integer(x, -8388608, 8388607, 'offset') for x in offsets]
    gains = [number(x, 'amps_per_code') for x in gains]
    if any(x <= 0 for x in gains):
        raise ValueError('amps_per_code必须大于零')
    patterns, steps = c['patterns'], c['steps']
    integer(len(patterns), 1, 16, '图案数量')
    integer(len(steps), 1, 128, '步骤数量')
    ids, labels = set(), set()
    pattern_bytes = bytearray()
    for p in patterns:
        ident = integer(p['id'], 0, 65535, 'pattern.id')
        upper = integer(p['upper_mask'], 1, 0x3FFF, 'upper_mask（仅14路）')
        lower = integer(p['lower_mask'], 1, 0x1F, 'lower_mask（仅5路）')
        if ident in ids:
            raise ValueError('图案ID重复')
        ids.add(ident)
        pattern_bytes += struct.pack('<HHBB', ident, upper, lower, 0)
    step_bytes = bytearray()
    for s in steps:
        ident = integer(s['pattern'], 0, 65535, 'step.pattern')
        phase = {v: k for k, v in PHASES.items()}.get(s['phase'])
        round_id = integer(s['round'], 1, 0xFFFFFFFF, 'step.round')
        sample = integer(s['sample'], 1, 0xFFFFFFFF, 'step.sample')
        if ident not in ids or phase not in (1, 2, 3) or (round_id, sample) in labels:
            raise ValueError('步骤图案/阶段不合法，或同一轮内sample标签重复')
        labels.add((round_id, sample))
        step_bytes += struct.pack('<HBBII', ident, phase, 0, round_id, sample)
    return (struct.pack('<IIHBBHH8IffIBBH5i5fHH', session, clock, osr, pga, stop,
            mv, tolerance, *times, limit, total, cal_id, cal['measured'], 0, 0,
            *offsets, *gains, len(patterns), len(steps)) + pattern_bytes + step_bytes)


def packet(kind: int, session: int, sequence: int, payload: bytes) -> bytes:
    if len(payload) > MAX_PAYLOAD:
        raise ValueError('载荷超长')
    data = HEADER.pack(b'PNN2', 1, kind, len(payload), session, sequence) + payload
    return data + struct.pack('<I', binascii.crc32(data))


@dataclass(frozen=True)
class Packet:
    kind: int
    session: int
    sequence: int
    payload: bytes


class Decoder:
    """逐字节与大块输入均可；损坏包丢一个字节后重找魔数，不信任长度字段。"""
    def __init__(self):
        self.buffer = bytearray()
        self.crc_errors = self.discarded = 0

    def feed(self, data: bytes):
        self.buffer.extend(data)
        while len(self.buffer) >= 4:
            if self.buffer[:4] != b'PNN2':
                del self.buffer[0]
                self.discarded += 1
                continue
            if len(self.buffer) < HEADER.size:
                break
            _, version, kind, length, session, sequence = HEADER.unpack_from(self.buffer)
            if version != 1 or length > MAX_PAYLOAD:
                del self.buffer[0]
                self.discarded += 1
                continue
            size = length + 20
            if len(self.buffer) < size:
                break
            expected, = struct.unpack_from('<I', self.buffer, size - 4)
            if binascii.crc32(self.buffer[:size - 4]) != expected:
                self.crc_errors += 1
                del self.buffer[0]
                self.discarded += 1
                continue
            payload = bytes(self.buffer[16:size - 4])
            del self.buffer[:size]
            yield Packet(kind, session, sequence, payload)

    def finish(self):
        """文件或采集结束时，任何残留字节都必须报告，不能把半帧当完整数据。"""
        return len(self.buffer)


def context(data: bytes, offset: int) -> dict:
    values = CONTEXT.unpack_from(data, offset)
    names = ('context_version', 'round', 'sample', 'pattern', 'phase', 'stage',
             'upper_mask', 'lower_mask', 'routes_confirmed')
    result = dict(zip(names, values))
    if result['phase'] not in PHASES or result['stage'] not in STAGES or result['routes_confirmed'] not in (0, 1):
        raise ValueError('上下文枚举/确认标志不合法')
    if result['upper_mask'] > 0x3FFF or result['lower_mask'] > 0x1F:
        raise ValueError('上下文路数超出14+5')
    result['phase'] = PHASES[result['phase']]
    result['stage'] = STAGES[result['stage']]
    return result


def sample(p: Packet) -> dict:
    if p.kind != 1 or len(p.payload) != 68:
        raise ValueError('采样载荷必须恰好68字节')
    time_us, sequence = struct.unpack_from('<QI', p.payload)
    flags, voltage, status, reserved, *tail = struct.unpack_from('<IIHH5iI', p.payload, 32)
    if reserved or flags & ~255:
        raise ValueError('采样保留位不为零')
    return dict(session=p.session, packet_sequence=p.sequence, time_us=time_us,
                sequence=sequence, **context(p.payload, 12), flags=flags,
                voltage_mv=voltage, adc_status=status, raw=tail[:5], drdy=tail[5])


def event(p: Packet) -> dict:
    if p.kind != 2 or len(p.payload) != 40:
        raise ValueError('事件载荷必须恰好40字节')
    time_us, kind, reason = struct.unpack_from('<QHH', p.payload)
    if kind not in EVENTS or reason not in REASONS:
        raise ValueError('未知事件/故障枚举')
    a, b = struct.unpack_from('<II', p.payload, 32)
    return dict(session=p.session, packet_sequence=p.sequence, time_us=time_us,
                event=EVENTS[kind], reason=REASONS[reason], **context(p.payload, 12), arg0=a, arg1=b)
