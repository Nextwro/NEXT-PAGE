# NEXTpage Retro Station — V3 (English UI + green team logo + reading-mode estimates)

**Raspberry Pi 5 · Hi-Link LD2410S · Python + FastAPI · Retro CRT interface**

Esta versión modifica la estación **RETRO / BACKUP**. No cambia la estación principal (SEN0609) ni exige reinstalar Python.

## Novedades

1. Logotipo NEXT en verde fósforo, transparente, alineado a la izquierda con `NEXT_PAGE` y el texto `RETRO STATION // BASE 02`.
2. Interfaz **completamente en inglés** (incluidos estados, botones, consola, pantallas de espera y aviso de modo demo).
3. Cuatro resultados para el cuadro central: `NO PRESENCE`, `RELAXED READING`, `RESTLESS READING`, `POSSIBLE LOW FOCUS`. Aparecen adicionalmente `CALIBRATING` al arrancar y `DISTANCE UNAVAILABLE` si la distancia no es válida.
4. Historial temporal (~35 s) de los cambios en la distancia del radar. Se necesita un mínimo de **15 segundos y 6 observaciones** antes de mostrar una estimación.
5. Modo **manual**: lector, FastAPI y Chromium se ejecutan por separado, de forma explicable ante el jurado. Ningún servicio ni arranque automático se instala desde este ZIP.

### Atención: limitaciones del radar

El LD2410S en formato mínimo (tramas de 5 bytes) entrega **presencia y distancia**, no un valor de movimiento corporal ni una medida de concentración. La salida `reading_mode_estimate` es una **clasificación experimental de los cambios en la distancia registrada**, no de la atención ni de la lectura real. Los movimientos laterales pueden pasar inadvertidos, otras personas pueden alterar la distancia y el sensor puede fluctuar con el entorno.

Los nombres de las categorías sirven como interfaz conceptual para la demostración, **no son afirmaciones científicas**. La lectura no está confirmada hasta integrar el marcapáginas y probar el conjunto. Los umbrales son iniciales y requieren calibración con vuestro montaje.

## Cómo actualizar SIN perder lo que ya funciona

### 1. Detener los programas abiertos

En la terminal del sensor pulsa **Ctrl+C** y haz lo mismo en la terminal de Uvicorn. Sal de Chromium con **Alt+F4**. Comprueba que no hay dos lectores usando `/dev/ttyAMA0`:

```bash
sudo fuser -v /dev/ttyAMA0
```

Si estabas usando servicios automáticos, deben seguir **desactivados**.

### 2. Copiar el paquete al Raspberry Pi

Descarga `NEXTpage_Retro_v3_English.zip` y cópialo, por ejemplo, a:

```text
/media/mmmacademy/Public/next/Nextpage2/NEXTpage_Retro_v3_English.zip
```

Esta ruta es un **ejemplo** basado en vuestra carpeta compartida. En los comandos siguientes usa el lugar real donde lo hayas guardado.

### 3. Descomprimir EN UNA CARPETA TEMPORAL

```bash
mkdir -p ~/NEXTpage/update_v3
unzip -o "/media/mmmacademy/Public/next/Nextpage2/NEXTpage_Retro_v3_English.zip" -d ~/NEXTpage/update_v3
```

### 4. Aplicar cambios de forma segura

El paquete incluye un script que crea primero una **copia de seguridad** de los archivos que va a sustituir:

```bash
cd ~/NEXTpage/update_v3
bash apply_update.sh
```

El script copia `next_ld2410s.py`, `next_station_api.py`, y los recursos de `static/` a `~/NEXTpage/station`. **No toca `.venv` ni el archivo de lecturas `mmwave_state.json`**. Tampoco altera `systemd`, `labwc` o `config.txt`.

Como alternativa, puedes copiar esos cuatro archivos y el nuevo logo manualmente. El original de logo de la conversación también se conserva fuera del proyecto.

### 5. Comprobar pruebas del programa

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
python3 -m unittest discover -s tests -v
```

### 6. Arranque manual para presentar al jurado

**Terminal A: sensor REAL LD2410S**

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
python3 next_ld2410s.py
```

**Terminal B: servidor FastAPI**

```bash
cd ~/NEXTpage/station
source .venv/bin/activate
uvicorn next_station_api:app --host 127.0.0.1 --port 8000
```

**Terminal C: navegador en modo kiosko**

```bash
chromium --user-data-dir="$HOME/.config/chromium-next-retro" \
  --kiosk --noerrdialogs --no-first-run \
  http://127.0.0.1:8000
```

En caso de que Chromium ya estuviera abierto con ese perfil, ciérralo antes. Si solo ves datos anteriores, actualiza con **Ctrl+Shift+R** o reinicia Chromium.

**Prueba sin radar, opcional:** ejecuta `python3 next_ld2410s.py --demo` EN LUGAR del lector real. La interfaz mostrará `SIMULATION`. Nunca deben ejecutarse los dos lectores a la vez.

## Estructura de archivos

```text
NEXTpage/station/
├── next_ld2410s.py              # UART LD2410S + historial de distancias
├── next_station_api.py          # FastAPI / y /api/state
├── requirements.txt             # Dependencias (no modificadas)
├── static/
│   ├── index.html               # Interfaz inglesa con logo y estados
│   ├── style.css                # Estilo fósforo verde/ámbar
│   ├── app.js                   # Actualización del dashboard
│   └── logo_next_phosphor.png   # Logo verde transparente
├── tests/
│   └── test_parser.py           # Parser + clasificación experimental
└── docs/
    └── MOVEMENT_ESTIMATION.md   # Explicación técnica y limitaciones
```

No se debe compartir `.venv`, tokens de servicios, ni archivos temporales de telemetría por GitHub. `requirements.txt` se instala una vez: no hace falta volver a crear el entorno virtual.

## Protocolo del sensor

- Alimentación del módulo LD2410S: **3,3 V**.
- Serie: **115200 baudios**, en GPIO14/15 configurados para UART0.
- Trama mínima: `6E <estado> <distancia_le16> 62`.
- Estados `0/1` = ausencia, `2/3` = presencia. **No identifican por sí mismos movimiento o reposo.**
- Lector probado en la conversación con lecturas reales de presencia/distancia. **La estimación de movimiento de esta V3 aún necesita prueba física.**

Manual/protocolo: https://h.hlktech.com/download/HLK-LD2410S-24G/1/HLK-LD2410S-%E4%B8%B2%E5%8F%A3%E9%80%9A%E4%BF%A1%E5%8D%8F%E8%AE%AE-V1.00%20.pdf
