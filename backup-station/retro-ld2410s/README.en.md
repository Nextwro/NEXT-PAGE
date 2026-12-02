# NEXTpage Retro Backup Station — English installation guide

[← Repository guide](./README.md) · [Guía en español](./README.es.md)

This Raspberry Pi 5 station is a **secondary backup** for the main NEXTpage station. It uses a Hi-Link LD2410S mmWave radar and a retro CRT-inspired interface. The primary station continues to use DFRobot SEN0609.

## Hardware and sensor

- LD2410S 3V3 → Pi physical pin 1 (3.3 V)
- LD2410S GND → Pi physical pin 6
- LD2410S OT1 (UART output) → Pi physical pin 10 (GPIO15 / RX)
- LD2410S RX → Pi physical pin 8 (GPIO14 / TX)
- LD2410S OT2 → not connected

**Never connect the sensor to 5 V or the Pi's GPIO to a 5 V UART output.** Shut down and disconnect power before wiring.

The UART was configured for `/dev/ttyAMA0` at **115200 baud** on Raspberry Pi 5. Confirm that GPIO14/15 are in TXD0/RXD0 alternate functions using `pinctrl get 14` and `pinctrl get 15`.

## Install in the Raspberry Pi

Copy this directory to `~/NEXTpage/station` on the **backup Raspberry Pi**, not to the main station.

```bash
cd ~/NEXTpage/station
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The repository intentionally excludes the `.venv` directory, runtime JSON and secrets.

## Manual demonstration (recommended for the WRO jury)

**Terminal 1 — actual LD2410S radar**:

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
python3 next_ld2410s.py
```

**Terminal 2 — FastAPI dashboard**:

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
uvicorn next_station_api:app --host 127.0.0.1 --port 8000
```

**Terminal 3 — full-screen Chromium**:

```bash
chromium --user-data-dir="$HOME/.config/chromium-next-retro" \
  --kiosk --noerrdialogs --no-first-run \
  http://127.0.0.1:8000
```

Simulation without radar (do not run alongside real sensor):

```bash
python3 next_ld2410s.py --demo
```

Live JSON: http://127.0.0.1:8000/api/state

## Important scientific limitation

The LD2410S minimal UART output contains **presence and distance**. Distance variation over time is an imperfect motion proxy; it cannot confirm reading or quantify concentration. “Relaxed reading”, “restless reading”, and “possible low focus” are demonstrative interface labels, **not validated assessments**. For details see [Movement estimation](./docs/MOVEMENT_ESTIMATION.md).

## Tests

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
python3 -m unittest discover -s tests -v
```

No automatic boot services are installed by these files.
