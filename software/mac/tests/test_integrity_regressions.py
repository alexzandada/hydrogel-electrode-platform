"""Fault injections for the audit findings; these are not hardware measurements."""
import json
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host'))
from experiment_link import SimSerial, Wire
from experiment_runner import Workbench


class IntegrityRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.wb = Workbench(Path(self.tmp.name))
        self.owner = str(uuid4())

    def tearDown(self):
        self.wb.shutdown()
        self.tmp.cleanup()

    def execute(self, stream, duration=5000):
        self.wb.disconnect()
        self.wb.wire = Wire(stream)
        self.wb.device = dict(self.wb.wire.info(), source='simulation', port=None)
        req = dict(mode='01', sample_id='fault-injection', upper=[1], lower=[1],
                   stimulus=dict(mv=3000, wave='continuous', duration_ms=duration))
        ref = self.wb.start(req, self.owner, False)
        until = time.monotonic() + 5
        while time.monotonic() < until:
            state = self.wb.state_for(self.owner)
            if state['run']['status'] in ('completed', 'error', 'fault', 'stopped'):
                return state, json.loads((self.wb.root / ref / 'summary.json').read_text())
            time.sleep(.01)
        self.fail('test did not finish')

    def test_compressed_device_clock_is_rejected(self):
        class Compressed(SimSerial):
            def _packet(s, kind, payload):
                if kind in (1, 2):
                    payload = bytearray(payload)
                    struct.pack_into('<Q', payload, 0, struct.unpack_from('<Q', payload)[0] // 1000)
                super()._packet(kind, payload)
        state, summary = self.execute(Compressed())
        self.assertEqual(state['run']['status'], 'error')
        self.assertIn('时间尺度', state['run']['detail'])
        self.assertEqual(summary['segments_done'], 0)
        self.assertEqual(summary['integrity']['time_errors'], 1)

    def test_short_valid_window_does_not_complete_five_second_plan(self):
        class ShortWindow(SimSerial):
            valid = 0
            def _packet(s, kind, payload):
                if kind == 1 and struct.unpack_from('<I', payload, 32)[0] & 1:
                    s.valid += 1
                    if s.valid > 25:
                        payload = bytearray(payload)
                        flags = struct.unpack_from('<I', payload, 32)[0]
                        struct.pack_into('<I', payload, 32, flags & ~1)
                super()._packet(kind, payload)
        state, summary = self.execute(ShortWindow())
        self.assertEqual(state['run']['status'], 'error')
        self.assertIn('窗口覆盖', state['run']['detail'])
        self.assertEqual(summary['segments_done'], 0)

    def test_valid_frames_only_at_edges_cannot_hide_a_middle_gap(self):
        class Gapped(SimSerial):
            valid = 0
            def _packet(s, kind, payload):
                if kind == 1 and struct.unpack_from('<I', payload, 32)[0] & 1:
                    s.valid += 1
                    if 200 < s.valid < 4600:
                        payload = bytearray(payload)
                        struct.pack_into('<I', payload, 32, struct.unpack_from('<I', payload, 32)[0] & ~1)
                super()._packet(kind, payload)
        state, _ = self.execute(Gapped())
        self.assertEqual(state['run']['status'], 'error')
        self.assertIn('窗口覆盖', state['run']['detail'])

    def test_completed_event_must_match_all_plan_labels(self):
        for offset, fmt, value in ((16, '<I', 2), (20, '<I', 2), (24, '<H', 2), (26, '<B', 1), (27, '<B', 0)):
            class WrongEnd(SimSerial):
                def _packet(s, kind, payload):
                    if kind == 2 and struct.unpack_from('<H', payload, 8)[0] == 5:
                        payload = bytearray(payload)
                        struct.pack_into(fmt, payload, offset, value)
                    super()._packet(kind, payload)
            with self.subTest(offset=offset):
                state, summary = self.execute(WrongEnd(), 100)
                self.assertEqual(state['run']['status'], 'error')
                self.assertIn('完成事件', state['run']['detail'])
                self.assertEqual(summary['segments_done'], 0)
                self.assertIsNone(state['run']['routes_confirmed'])

    def test_crc_failure_clears_previously_observed_routes(self):
        class Corrupted(SimSerial):
            changed = False
            def _packet(s, kind, payload):
                super()._packet(kind, payload)
                if kind == 1 and struct.unpack_from('<I', payload, 32)[0] & 1 and not s.changed:
                    s.buf[-1] ^= 1
                    s.changed = True
        state, summary = self.execute(Corrupted(), 100)
        self.assertEqual(state['run']['status'], 'error')
        self.assertIn('CRC', state['run']['detail'])
        self.assertIsNone(state['device'])
        for key in ('routes_confirmed', 'observed_upper', 'observed_lower'):
            self.assertIsNone(state['run'][key])
        self.assertEqual(state['run']['board_stage'], 'unknown')
        self.assertEqual(summary['segments_done'], 0)

    def test_idle_info_failure_also_clears_routes(self):
        self.wb.connect('simulation')
        self.wb.state.update(routes_confirmed=True, observed_upper=1, observed_lower=1)
        with patch.object(self.wb.wire, 'info', side_effect=OSError('transport lost')):
            with self.assertRaises(OSError):
                self.wb.refresh_device()
        state = self.wb.state_for()
        self.assertIsNone(state['device'])
        self.assertIsNone(state['run']['routes_confirmed'])
        self.assertIsNone(state['run']['observed_upper'])

    def test_full_duration_data_still_completes(self):
        state, summary = self.execute(SimSerial())
        self.assertEqual(state['run']['status'], 'completed')
        self.assertEqual(summary['segments_done'], 1)
        self.assertFalse(any(summary['integrity'].values()))


if __name__ == '__main__':
    unittest.main()
