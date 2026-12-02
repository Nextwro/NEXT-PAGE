# NEXTpage: resumen histórico y compatibilidad entre estaciones

Esta documentación recoge lo comprobado en las conversaciones de desarrollo y diferencia funciones realizadas de funciones pendientes.

## Estación principal (modelo validado)

- Raspberry Pi 5, radar DFRobot SEN0609/C4001.
- Comunicación UART en `/dev/ttyAMA0`, 9600 baudios, tramas de texto `$DFDMD`.
- Python `next_mmwave_uart.py` procesa presencia, distancia, velocidad radial y energía, y guarda `mmwave_state.json`.
- FastAPI en `next_station_api.py`, rutas `/` y `/api/state`, frontend HTML/CSS/JS.
- Chromium en modo kiosko, dashboard con colores morados NEXT.
- El indicador `focus_level` anterior era una **heurística sin validación científica**, no una lectura directa del radar.
- Previsto: carga inalámbrica, Spotify y comunicación con el marcapáginas; no afirmar que están integrados si no se han probado.

## Estación 2 — sustitución del radar

Se mantiene Raspberry Pi 5, Python, archivo JSON, FastAPI y navegador. Se sustituye el radar por **LD2410S**.

| Aspecto | Estación 1 | Estación 2 |
|---|---|---|
| Radar | SEN0609 | LD2410S |
| UART | 9600 baudios, texto `$DFDMD` | 115200 baudios, binario, normalmente `6E ... 62` |
| Fuente | 3,3 V en montaje anterior | 3,3 V, **NO 5 V** |
| Datos | presencia, distancia, velocidad radial, energía | presencia y distancia en modo mínimo |
| Archivos de proceso | `next_mmwave_uart.py` | `next_ld2410s.py` |
| JSON | `mmwave_state.json` | `mmwave_state.json` |
| Servidor | FastAPI | FastAPI |
| Interfaz | morado | CRT verde/ámbar |

El LD2410S no proporciona velocidades equivalentes a SEN0609; **por ello no copiamos el Focus Level** ni inventamos categorías de movimiento. La lógica común es: presencia, distancia, actualización, dashboard, estado del sistema. Esto significa que la estación 2 es un respaldo funcional de la estación, pero **no idéntico en el detalle de las medidas del radar**.

## Protocolo de fábrica LD2410S

- Trama mínima = **5 bytes**: `6E <estado> <distancia_le16> 62`.
- Estado 0 o 1: ausencia; 2 o 3: presencia.
- Distancia: centímetros, dos bytes little-endian.
- La configuración estándar existe pero no debe confundirse con el protocolo LD2410C: `F4 F3 F2 F1`, longitud little-endian, tipo `01`, estado, distancia y otros campos, final `F8 F7 F6 F5`.
- No se envían comandos de configuración de fábrica desde este software: primero comprobamos el formato que realmente está transmitiendo el sensor.

## Fases siguientes

1. Validar UART y lectura real del LD2410S.
2. Ajustar el panel retro a las dimensiones reales de la pantalla.
3. Configurar autostart robusto.
4. Integrar marcapáginas ESP32-C3/BNO055/e-paper sin modificar los resultados físicos no validados.
5. Documentar y publicar en GitHub archivos fuente originales probados en ambos equipos.

Este documento se mantendrá con fecha y versiones de Raspberry Pi OS, sensor y firmware una vez validados.
