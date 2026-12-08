# Quinta lista de mejoras — NEON PC CONTROL (Windows)

Escrita al terminar la tanda 4 (`docs/MEJORAS_WINDOWS_4.md`). El panel ya puede diagnosticar
conexión, sensores y registro sin salir de la aplicación. Esto es lo que queda para seguir.

## Estado de implementación

- ✅ **Tanda 5 completada (01-12-2026)**: puntos **1 a 5**. Programador de apagado con cuenta atrás
  y cancelación, perfiles, exportar informe, F6 + aviso de sensores y abrir unidades.
- ⏳ Siguiente lista: `docs/MEJORAS_WINDOWS_6.md` (funciones avanzadas y cierre del proyecto).
- **Arreglo importante**: los resultados de los hilos secundarios ya no llaman a `root.after()`
  directamente (no es seguro en Tkinter); se entregan mediante una cola que drena `_poll()` en el
  hilo principal. Afecta a diagnósticos, sensores, audio, perfiles, informe y bandeja.

## Tanda 5 — Funciones nuevas (IMPLEMENTADA)

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 1 | **Programador de apagado/suspensión** con cuenta atrás y botón Cancelar | Apagar el PC con temporizador sin usar comandos | Medio |
| 2 | **Perfiles de servidor**: rendimiento / ahorro / silencioso | Cambiar intervalo, alertas, tema y sensores de golpe | Medio |
| 3 | **Exportar diagnóstico y registro** a un `.txt` en el escritorio | Enviar el estado del sistema a alguien | Bajo |
| 4 | **Atajo F6** para prueba de conexión y aviso si los sensores caen | Acceso rápido y detección automática de LibreHardwareMonitor | Bajo |
| 5 | **Abrir unidades** desde la ventana (Explorador) | Equivalente a la acción ya existente en Android | Bajo |

## Tanda 6 — Funciones avanzadas

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 6 | **Captura de pantalla remota** con visor en la ventana | Ver el escritorio sin instalar otro programa | Alto |
| 7 | **Control remoto ligero** (teclado/mouse) para presentaciones | Manejar el PC desde el móvil o la ventana | Alto |
| 8 | **Actualización desde carpeta local** con comparación de versión | No reconstruir el instalador a mano | Alto |
| 9 | **Modo kiosco / HUD a pantalla completa** en un monitor secundario | Panel de telemetría siempre visible | Medio |
| 10 | **Integración con Tasker/MacroDroid** mediante intents y API local | Automatizaciones desde el móvil | Alto |

## Calidad y cierre

- Repetir `tests/integration_test.py`, actualizar `docs/PRUEBAS.md` y recompilar el `.exe` y el
  instalador al terminar cada tanda, copiando los archivos a la carpeta del escritorio.
- `qrcode` ya está en `requirements.txt` (tanda 2); el instalador debe incluirlo.
- Las pruebas automatizadas temporales viven en `%TEMP%\opencode\`; conviene convertirlas en
  tests permanentes dentro de `tests\` antes de la siguiente gran tanda.

## Recomendación

Hacer la **tanda 5 completa**: son mejoras pequeñas y medianas que aprovechan lo ya construido
(programador de apagado sobre `/api/system/power`, perfiles sobre `config.json`, exportación del
diagnóstico y atajos). Después, las funciones avanzadas (captura y control remoto) merecen un
trabajo dedicado y conviene decidirlas según el uso real.
