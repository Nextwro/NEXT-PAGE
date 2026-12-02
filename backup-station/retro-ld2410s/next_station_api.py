"""Servidor web NEXTpage Retro OS para la Raspberry Pi 5."""
import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent
STATE_PATH = ROOT / 'mmwave_state.json'
WEB = ROOT / 'static'
app = FastAPI(title='NEXTpage Retro Station - LD2410S')
app.mount('/static', StaticFiles(directory=str(WEB)), name='static')


def default_state(reason='waiting'):
    return {
        'sensor': 'Hi-Link HLK-LD2410S 24GHz mmWave',
        'connection_status': reason,
        'presence_detected': False,
        'target_state_code': None,
        'distance_m': None,
        'report_format': None,
        'baud_rate': 115200,
        'port': None,
        'reading_state': 'WAITING FOR SENSOR',
        'timestamp': None,
        'mode': 'real',
        'online': False,
        'reading_mode_estimate': 'unavailable',
        'movement_estimate_score': None,
        'reading_confirmed': False,
    }


@app.get('/api/state')
def get_state():
    if not STATE_PATH.exists():
        return default_state()
    try:
        state = json.loads(STATE_PATH.read_text(encoding='utf-8'))
        timestamp = state.get('timestamp')
        if timestamp:
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            if dt.tzinfo is None:
                return default_state('unverified_timestamp')
            age = (datetime.now(timezone.utc) - dt).total_seconds()
            if age > 15 or age < -30:
                d = default_state('stale')
                d['mode'] = state.get('mode', 'real')
                d['timestamp'] = timestamp
                return d
        else:
            return default_state('missing_timestamp')
        state['online'] = state.get('connection_status') == 'online'
        return state
    except (OSError, ValueError, TypeError, KeyError):
        return default_state('read_error')


@app.get('/')
def index():
    return FileResponse(WEB / 'index.html')
