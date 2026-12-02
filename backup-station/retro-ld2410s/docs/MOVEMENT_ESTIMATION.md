# Experimental reading-behaviour states / Estados experimentales de lectura

## Datos realmente disponibles

El **Hi-Link LD2410S**, con su protocolo mínimo de fábrica, envía:

- estado (0/1 ausencia, 2/3 presencia);
- distancia de objetivo (cm);
- frecuencia de envío configurada por el radar.

**No proporciona** una velocidad corporal equivalente al SEN0609, una medida directa de micromovimiento, atención, lectura efectiva o concentración. Por eso **no reutilizamos** las puntuaciones de Focus Level del SEN0609 ni asignamos `estado=2` a quieto y `estado=3` a agitado.

## Qué hace la versión 3

Recoge hasta **35 s de posiciones de distancia**, guardando como máximo una observación por segundo. Descarta los primeros **6 cm de diferencia** entre dos muestras para reducir fluctuaciones de distancia. Calcula un índice arbitrario de cambios de distancia (`movement_estimate_score`) que combina:

- dispersión robusta aproximada (percentiles 10–90) de la distancia;
- suma acumulada de cambios de distancia, descontando una tolerancia de ruido.

La estimación aparece solamente tras **15 s y al menos seis muestras válidas**. Si no hay presencia, se reinicia la ventana. Si hay presencia pero el radar no proporciona una distancia válida, se indica `DISTANCE UNAVAILABLE`.

| Índice experimental | Etiqueta en pantalla | Interpretación válida |
|---|---|---|
| Menor que 18 | `RELAXED READING` | Distancia muy estable; compatible con quietud |
| Entre 18 y 54 | `RESTLESS READING` | Variaciones moderadas en distancia |
| Desde 55 | `POSSIBLE LOW FOCUS` | Variaciones mayores; **no equivale a concentración medida** |
| No hay persona | `NO PRESENCE` | Ausencia según radar |
| Menos de 15 s / menos de 6 datos | `CALIBRATING` | Todavía no hay historial suficiente |

**Los nombres son hipótesis ilustrativas para la demo.** Pueden producir falsos positivos y negativos; permanecer inmóvil no significa leer concentrado. El radar no verifica si hay un libro abierto ni si la persona está leyendo. Para obtener conclusiones sobre hábitos, hará falta integrar el marcapáginas, calibrar el radar y contrastar con observaciones y comentarios voluntarios de participantes.

## Validación física recomendada

1. Colocar el radar fijado en su carcasa definitiva y a una distancia típica del lector.
2. Esperar 15–25 segundos para calibrar cada sesión.
3. Comparar quietud, pequeños cambios de postura, cambios grandes de posición y ausencia.
4. Repetir con otra persona cerca para ver el efecto de interferencias.
5. Ajustar los umbrales solo tras observar datos y registrar ejemplos (no como diagnóstico de concentración).
6. Guardar resultados de prueba anónimos en la documentación técnica; no subir datos personales sin consentimiento.

## Integración futura

La confirmación de actividad lectora deberá venir del **smart bookmark** u otra señal específica. La estación puede aportar un indicador ambiental de presencia/variación de distancia, pero no sustituir la participación del usuario ni la validación del sistema.
