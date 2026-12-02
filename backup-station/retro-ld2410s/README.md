# NEXTpage — Retro Backup Station / Estación secundaria retro

[🇪🇸 Guía en español](./README.es.md) · [🇬🇧 English guide](./README.en.md)

**Secondary / backup prototype** — this is **not the main NEXTpage base station**.

**Prototipo secundario de respaldo:** no sustituye a la estación principal NEXTpage.

| | Primary station | Retro backup station |
|--|--|--|
| Radar | DFRobot SEN0609 / C4001 | Hi-Link LD2410S |
| Raspberry Pi | Raspberry Pi 5 | Raspberry Pi 5 |
| UI | Modern, purple NEXT branding | English monochrome CRT terminal |
| Radar driver | `next_mmwave_uart.py` | [`next_ld2410s.py`](./next_ld2410s.py) |
| Data/API | JSON + FastAPI | JSON + FastAPI |

The retrofit is standalone and retains manual startup for explaining the engineering to WRO judges.

- Python reader: [`next_ld2410s.py`](./next_ld2410s.py)
- Local API: [`next_station_api.py`](./next_station_api.py)
- User interface: [`static/`](./static/)
- Validation tests: [`tests/test_parser.py`](./tests/test_parser.py)
- Estimation methodology: [`docs/MOVEMENT_ESTIMATION.md`](./docs/MOVEMENT_ESTIMATION.md)

> **Caution:** the LD2410S minimal protocol reports presence and distance, not verified reading or concentration. The “reading” labels are experimental estimates from variations in distance.

**Not for automatic startup:** there are no systemd service files or desktop autostart entries in this project.
