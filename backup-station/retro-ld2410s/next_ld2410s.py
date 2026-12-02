#!/usr/bin/env python3
"""NEXTpage | Estación base 2 | HLK-LD2410S.

Lee el formato mínimo de 5 bytes 6E <estado> <distancia_le16> 62, que
es el formato de fábrica del LD2410S. También acepta la trama estándar
F4 F3 F2 F1 + len_le16 + 01 <estado> <distancia_le16> ... F8 F7 F6 F5.

No cambia la configuración del radar. No usa el protocolo LD2410C.
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timezone
from collections import deque
from pathlib import Path

MIN_HEADER = 0x6E
MIN_TAIL = 0x62
STANDARD_HEADER = bytes.fromhex('F4 F3 F2 F1')
STANDARD_TAIL = bytes.fromhex('F8 F7 F6 F5')
DEFAULT_PORT = '/dev/ttyAMA0'
DEFAULT_BAUD = 115200
OUTPUT_FILE = Path(__file__).resolve().parent / 'mmwave_state.json'


def parse_minimal(frame: bytes):
    """Devuelve lectura o None. Estado 0/1: nadie; 2/3: alguien.

    La especificación del LD2410S NO asocia 2/3 a movimiento/quietud.
    """
    if len(frame) != 5 or frame[0] != MIN_HEADER or frame[4] != MIN_TAIL:
        return None
    status = frame[1]
    if status not in (0, 1, 2, 3):
        return None
    distance_cm = int.from_bytes(frame[2:4], 'little')
    if distance_cm > 1600:  # Descartar ruido evidente; no es un umbral de lectura.
        return None
    return {'status': status, 'distance_cm': distance_cm, 'report_format': 'minimal'}


def parse_standard(frame: bytes):
    """Lee solo estado/distancia del informe estándar tipo 0x01.

    Los demás bytes del informe son reservados/datos de puertas y no
    equivalen a 'energía de movimiento' del LD2410C.
    """
    if len(frame) < 14 or not frame.startswith(STANDARD_HEADER) or not frame.endswith(STANDARD_TAIL):
        return None
    payload_len = int.from_bytes(frame[4:6], 'little')
    if len(frame) != 4 + 2 + payload_len + 4:
        return None
    payload = frame[6:-4]
    if len(payload) < 4 or payload[0] != 0x01 or payload[1] not in (0, 1, 2, 3):
        return None
    distance_cm = int.from_bytes(payload[2:4], 'little')
    if distance_cm > 1600:
        return None
    return {'status': payload[1], 'distance_cm': distance_cm, 'report_format': 'standard'}


class LD2410SStream:
    """Parser incremental para UART fragmentado; no confunde estándares."""

    def __init__(self):
        self.buffer = bytearray()

    def feed(self, chunk: bytes):
        self.buffer.extend(chunk)
        reports = []
        while self.buffer:
            # Buscar el primer inicio de trama mínima o estándar.
            i_min = self.buffer.find(bytes((MIN_HEADER,)))
            i_std = self.buffer.find(STANDARD_HEADER)
            if i_std == -1 and self.buffer[0] == STANDARD_HEADER[0]:
                # Podría ser una cabecera estándar fragmentada.
                if len(self.buffer) < 4 and STANDARD_HEADER.startswith(self.buffer):
                    break
            starts = [i for i in (i_min, i_std) if i >= 0]
            if not starts:
                # Conservar posible prefijo parcial F4 F3 F2 F1.
                keep = 0
                for length in (3, 2, 1):
                    if self.buffer.endswith(STANDARD_HEADER[:length]):
                        keep = length
                        break
                if keep:
                    del self.buffer[:-keep]
                else:
                    self.buffer.clear()
                break
            start = min(starts)
            if start:
                del self.buffer[:start]
                continue
            if self.buffer[0] == MIN_HEADER:
                if len(self.buffer) < 5:
                    break
                sample = bytes(self.buffer[:5])
                result = parse_minimal(sample)
                if result:
                    reports.append(result)
                    del self.buffer[:5]
                else:
                    del self.buffer[:1]
                continue
            if self.buffer.startswith(STANDARD_HEADER):
                if len(self.buffer) < 6:
                    break
                length = int.from_bytes(self.buffer[4:6], 'little')
                if length < 4 or length > 256:
                    del self.buffer[:1]
                    continue
                size = 4 + 2 + length + 4
                if len(self.buffer) < size:
                    break
                sample = bytes(self.buffer[:size])
                result = parse_standard(sample)
                if result:
                    reports.append(result)
                    del self.buffer[:size]
                else:
                    del self.buffer[:1]
                continue
            # Parcial de cabecera estándar al final del flujo.
            if STANDARD_HEADER.startswith(self.buffer):
                break
            del self.buffer[0]

        if len(self.buffer) > 1024:
            del self.buffer[:-4]
        return reports



class MovementEstimator:
    """Experimental distance-change proxy, NOT concentration/reading detection.

    LD2410S minimal UART gives presence and target distance only; it does not
    distinguish moving/stationary targets. We compare distance observations
    across ~35 seconds and do NOT use status codes 2/3 as motion labels.
    Changes perpendicular to the radar are invisible. Thresholds are
    illustrative and require calibration in the real enclosure.
    """

    WINDOW_SECONDS = 35.0
    WARMUP_SECONDS = 15.0
    MIN_SAMPLES = 6
    SAMPLE_SPACING_SECONDS = 1.0

    def __init__(self):
        self.history = deque()

    def update(self, presence, distance_m, now=None):
        now = time.monotonic() if now is None else float(now)
        if not presence:
            self.history.clear()
            return self._result('no_presence', None, 'NO PRESENCE', 0)
        if distance_m is None or distance_m <= 0:
            # Missing distance -> no basis for a motion or focus estimate.
            self.history.clear()
            return self._result('unavailable', None, 'DISTANCE UNAVAILABLE', 0)

        if not self.history or now - self.history[-1][0] >= self.SAMPLE_SPACING_SECONDS:
            self.history.append((now, float(distance_m)))
        while self.history and now - self.history[0][0] > self.WINDOW_SECONDS:
            self.history.popleft()

        elapsed = (self.history[-1][0] - self.history[0][0]) if self.history else 0
        if len(self.history) < self.MIN_SAMPLES or elapsed < self.WARMUP_SECONDS:
            return self._result('calibrating', None, 'CALIBRATING', len(self.history))

        distances = [p for _, p in self.history]
        ordered = sorted(distances)
        n = len(ordered)
        low = ordered[int((n - 1) * 0.10)]
        high = ordered[int((n - 1) * 0.90)]
        # Reject the first 6cm of differences to reduce normal sensor jitter.
        adjusted_travel = sum(
            max(abs(b - a) - 0.06, 0.0)
            for a, b in zip(distances, distances[1:])
        )
        spread = max(high - low, 0)
        # Arbitrary movement index, not percentage or confidence interval.
        score = round(min(100.0, 65.0 * spread / 0.75 + 35.0 * adjusted_travel / 2.0))
        if score < 18:
            return self._result('low', score, 'RELAXED READING', n, spread)
        if score < 55:
            return self._result('moderate', score, 'RESTLESS READING', n, spread)
        return self._result('high', score, 'POSSIBLE LOW FOCUS', n, spread)

    def _result(self, activity, score, label, count, spread=None):
        return {
            'reading_mode_estimate': activity,
            'reading_state': label,
            'movement_estimate_score': score,
            'movement_proxy': 'changes_in_radar_distance',
            'assessment_samples': count,
            'distance_spread_m': round(spread, 3) if spread is not None else None,
            'assessment_note': 'Experimental distance-change estimate; neither reading nor concentration is directly measured.',
            'reading_confirmed': False,
        }

def build_state(report, port: str, mode='real', estimator=None, now=None):
    state_code = report['status']
    occupied = state_code in (2, 3)
    distance_cm = report['distance_cm']
    distance_m = round(distance_cm / 100, 2) if occupied and distance_cm > 0 else None
    assessment = (estimator or MovementEstimator()).update(occupied, distance_m, now)
    return {
        'timestamp': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'sensor': 'Hi-Link HLK-LD2410S 24GHz mmWave',
        'connection': 'UART',
        'connection_status': 'online',
        'baud_rate': DEFAULT_BAUD,
        'port': port,
        'mode': mode,
        'report_format': report['report_format'],
        'presence_detected': occupied,
        'target_state_code': state_code,
        'distance_m': distance_m,
        'distance_cm_raw': distance_cm,
        'reading_state': assessment['reading_state'],
        'movement_level': assessment['reading_mode_estimate'],  # Proxy derived from distance history, NOT radar motion data.
        'activity_state': 'present' if occupied else 'absent',
        'focus_level': None,
        'speed_mps': None,
        'energy': None,
        'moving_energy': None,
        'stationary_energy': None,
        **assessment,
    }


def offline_state(port, reason, mode='real'):
    state = build_state({'status': 0, 'distance_cm': 0, 'report_format': 'unknown'}, port, mode)
    state['connection_status'] = reason
    state['reading_state'] = 'WAITING FOR SENSOR'
    state['distance_m'] = None
    return state


def write_state(state):
    tmp = OUTPUT_FILE.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, OUTPUT_FILE)


def run_real(port, baud, debug):
    try:
        import serial
    except ImportError as err:
        raise SystemExit('Falta pyserial. Instala: pip install -r requirements.txt') from err

    print(f'NEXTpage Retro OS | LD2410S | port={port} | {baud} baud')
    write_state(offline_state(port, 'connecting'))
    parser = LD2410SStream()
    estimator = MovementEstimator()
    try:
        with serial.Serial(port, baudrate=baud, timeout=0.25) as ser:
            last_reading = time.monotonic()
            offline = False
            print('UART opened. Waiting for frames 6E ... 62 (or standard F4 F3 F2 F1).')
            while True:
                raw = ser.read(ser.in_waiting or 1)
                if debug and raw:
                    print('RAW:', raw.hex(' '))
                for report in parser.feed(raw):
                    state = build_state(report, port, estimator=estimator)
                    state['baud_rate'] = baud
                    write_state(state)
                    last_reading = time.monotonic()
                    offline = False
                    print(f"STATE={report['status']} | PRESENCE={state['presence_detected']} | "
                          f"DISTANCE={state['distance_m']} m | FORMAT={report['report_format']} | "
                          f"ESTIMATE={state['reading_state']} | SCORE={state['movement_estimate_score']}")
                if time.monotonic() - last_reading > 15 and not offline:
                    print('NO VALID FRAMES: check UART, power and 115200 baud.')
                    write_state(offline_state(port, 'no_frames'))
                    offline = True
    except KeyboardInterrupt:
        print('\nSensor reader stopped.')
    except (OSError, serial.SerialException) as exc:
        write_state(offline_state(port, 'serial_error'))
        raise SystemExit(f'UART ERROR: {exc}') from exc


def demo_frame(status, cm):
    return bytes((MIN_HEADER, status)) + cm.to_bytes(2, 'little') + bytes((MIN_TAIL,))



def run_demo():
    print('*** SIMULATION MODE — NOT REAL SENSOR DATA ***')
    parser = LD2410SStream()
    estimator = MovementEstimator()
    # Each entry simulates 2 seconds of sampling; shorter wall-clock time.
    patterns = [
        [85, 86, 85, 84, 85, 84, 85, 84, 85, 84, 85, 86, 85, 85, 84, 85],
        [88, 88, 103, 95, 119, 105, 89, 106, 94, 103, 84, 110, 97, 82, 98, 102],
        [78, 162, 85, 173, 92, 178, 80, 161, 74, 190, 96, 181, 85, 169, 97, 187],
    ]
    virtual_time = 0.0
    try:
        while True:
            for distances in patterns:
                for cm in distances:
                    virtual_time += 2.0
                    for report in parser.feed(demo_frame(2, cm)):
                        state = build_state(report, 'SIMULATION', 'demo', estimator, virtual_time)
                        write_state(state)
                        print('SIMULATION:', state['reading_state'], state['distance_m'])
                    time.sleep(0.55)
            for _ in range(5):
                virtual_time += 2.0
                for report in parser.feed(demo_frame(0, 0)):
                    state = build_state(report, 'SIMULATION', 'demo', estimator, virtual_time)
                    write_state(state)
                time.sleep(0.55)
    except KeyboardInterrupt:
        print('\nSimulation stopped.')

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description='NEXTpage LD2410S UART parser')
    cli.add_argument('--port', default=DEFAULT_PORT)
    cli.add_argument('--baud', type=int, default=DEFAULT_BAUD)
    cli.add_argument('--debug', action='store_true')
    cli.add_argument('--demo', action='store_true', help='Solo para probar software, sin radar')
    args = cli.parse_args()
    if args.demo:
        run_demo()
    else:
        run_real(args.port, args.baud, args.debug)
