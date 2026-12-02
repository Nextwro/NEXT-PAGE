import unittest
from next_ld2410s import (
    LD2410SStream, parse_minimal, parse_standard, build_state, demo_frame,
    STANDARD_HEADER, STANDARD_TAIL, MovementEstimator
)


class TestLD2410S(unittest.TestCase):
    def test_present_2(self):
        d = parse_minimal(bytes.fromhex('6E 02 58 02 62'))  # 600 cm
        self.assertEqual(d['distance_cm'], 600)
        self.assertTrue(build_state(d, 'test')['presence_detected'])
        self.assertEqual(build_state(d, 'test')['distance_m'], 6.0)
        self.assertIsNone(build_state(d, 'test')['moving_energy'])

    def test_present_3_is_not_a_movement_category(self):
        d = parse_minimal(bytes.fromhex('6E 03 5F 00 62'))
        s = build_state(d, 'test')
        self.assertEqual(s['activity_state'], 'present')
        self.assertEqual(s['movement_level'], 'calibrating')
        self.assertIsNone(s['focus_level'])

    def test_absence_0_and_1(self):
        for status in (0, 1):
            d = parse_minimal(demo_frame(status, 0))
            self.assertFalse(build_state(d, 'test')['presence_detected'])
            self.assertIsNone(build_state(d, 'test')['distance_m'])

    def test_no_distance_if_zero(self):
        self.assertIsNone(build_state(parse_minimal(demo_frame(2, 0)), 'test')['distance_m'])

    def test_noise_and_fragmentation(self):
        stream = LD2410SStream()
        self.assertEqual(stream.feed(b'abc' + demo_frame(2, 90)[:2]), [])
        r = stream.feed(demo_frame(2, 90)[2:] + demo_frame(0, 0))
        self.assertEqual([x['status'] for x in r], [2, 0])

    def test_standard(self):
        # 0x01 tipo estándar: 1 estado + 2 distancia + 2 reservados + 64 puertas
        payload = bytes([1, 2]) + (142).to_bytes(2, 'little') + b'\x00\x00' + b'\x11'*64
        frame = STANDARD_HEADER + len(payload).to_bytes(2, 'little') + payload + STANDARD_TAIL
        self.assertEqual(parse_standard(frame)['distance_cm'], 142)
        r = LD2410SStream().feed(frame)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]['report_format'], 'standard')

    def test_reject_bad(self):
        self.assertIsNone(parse_minimal(b'\x6e\x07\x00\x00\x62'))
        self.assertIsNone(parse_minimal(b'\x6e\x02\x00\x00\x65'))
        self.assertIsNone(parse_standard(b'\x00'*18))

    def test_multi_frame(self):
        stream = LD2410SStream()
        frames = demo_frame(2, 105) + demo_frame(3, 93) + demo_frame(1, 0)
        self.assertEqual(len(stream.feed(frames)), 3)

    def test_false_partial_header(self):
        s = LD2410SStream()
        self.assertEqual(s.feed(bytes.fromhex('F4 F3')), [])
        self.assertEqual(s.feed(bytes.fromhex('F2 F1 00 00 6E 02 64 00 62')), [
            {'status': 2, 'distance_cm': 100, 'report_format': 'minimal'}
        ])


class TestMovementEstimator(unittest.TestCase):
    """Movement labels are experimental outputs, not concentration readings."""

    def series(self, readings):
        estimator = MovementEstimator()
        for i, cm in enumerate(readings):
            value = estimator.update(True, cm/100, now=2*i)
        return value, estimator

    def test_requires_calibration(self):
        model=MovementEstimator()
        result=model.update(True,.84,0)
        self.assertEqual(result['reading_mode_estimate'], 'calibrating')
        self.assertIsNone(result['movement_estimate_score'])

    def test_stable_distance_is_relaxed(self):
        v,_=self.series([85,86,85,84,85,84,85,84,85,84,85,86])
        self.assertEqual(v['reading_mode_estimate'], 'low')
        self.assertEqual(v['reading_state'], 'RELAXED READING')

    def test_moderate_distance_change_is_restless(self):
        v,_=self.series([88,88,103,95,119,105,89,106,94,103,84,110,97,82,98,102])
        self.assertEqual(v['reading_mode_estimate'], 'moderate')

    def test_large_distance_change_is_possible_low_focus(self):
        v,_=self.series([78,162,85,173,92,178,80,161,74,190,96,181,85,169,97,187])
        self.assertEqual(v['reading_mode_estimate'], 'high')
        self.assertFalse(v['reading_confirmed'])

    def test_no_presence_resets_calibration(self):
        v,m=self.series([85]*12)
        self.assertEqual(v['reading_mode_estimate'], 'low')
        gone=m.update(False,None,25)
        self.assertEqual(gone['reading_mode_estimate'], 'no_presence')
        again=m.update(True,.85,27)
        self.assertEqual(again['reading_mode_estimate'], 'calibrating')

    def test_missing_distance_is_unavailable(self):
        model=MovementEstimator()
        v=model.update(True,None,0)
        self.assertEqual(v['reading_mode_estimate'], 'unavailable')
        self.assertIsNone(v['movement_estimate_score'])

if __name__ == '__main__':
    unittest.main()
