#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="$HOME/NEXTpage/station"
STAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP="$HOME/NEXTpage/station_backup_$STAMP"

if [[ ! -d "$DEST" ]]; then
  echo "ERROR: project not found at $DEST" >&2
  exit 1
fi
for file in next_ld2410s.py next_station_api.py static/index.html static/style.css static/app.js static/logo_next_phosphor.png; do
  if [[ ! -f "$SOURCE_DIR/$file" ]]; then
    echo "ERROR: source is incomplete; missing $file" >&2
    exit 1
  fi
done

echo "NEXTpage RETRO v3 update"
echo "Stop the LD2410S program, FastAPI and Chromium BEFORE applying changes."
read -r -p "Are these applications stopped? Type YES to continue: " reply
if [[ "$reply" != "YES" ]]; then
  echo "Cancelled; nothing changed."
  exit 1
fi
mkdir -p "$BACKUP/static" "$DEST/static" "$DEST/tests" "$DEST/docs"
for f in next_ld2410s.py next_station_api.py; do
  if [[ -f "$DEST/$f" ]]; then cp -a "$DEST/$f" "$BACKUP/$f"; fi
done
for f in index.html style.css app.js logo_next_phosphor.png; do
  if [[ -f "$DEST/static/$f" ]]; then cp -a "$DEST/static/$f" "$BACKUP/static/$f"; fi
done

for f in next_ld2410s.py next_station_api.py; do cp -a "$SOURCE_DIR/$f" "$DEST/$f"; done
for f in index.html style.css app.js logo_next_phosphor.png; do cp -a "$SOURCE_DIR/static/$f" "$DEST/static/$f"; done
cp -a "$SOURCE_DIR/tests/test_parser.py" "$DEST/tests/test_parser.py"
cp -a "$SOURCE_DIR/docs/MOVEMENT_ESTIMATION.md" "$DEST/docs/MOVEMENT_ESTIMATION.md"
cp -a "$SOURCE_DIR/README.md" "$DEST/README.md"

echo "Updated successfully. Backup: $BACKUP"
echo "The virtualenv, mmwave_state.json and startup configuration have not been changed."
echo "Manual startup: python3 next_ld2410s.py  /  uvicorn next_station_api:app --host 127.0.0.1 --port 8000"
