# Sexta lista de mejoras — NEON PC CONTROL (Windows)

Escrita al terminar la tanda 5. La ventana de Windows ya cubre estado, ajustes, seguridad,
diagnóstico, rendimiento y mantenimiento. Esto es lo que queda para una última fase.

## Tanda 6 — Funciones avanzadas

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 1 | **Captura de pantalla remota** con visor en la ventana | Ver el escritorio del PC desde el móvil o la ventana | Alto |
| 2 | **Control remoto ligero** (teclado/mouse) para presentaciones | Manejar el PC sin estar delante | Alto |
| 3 | **Actualización desde carpeta local** con comparación de versión | No reconstruir el instalador a mano | Alto |
| 4 | **Modo kiosco / HUD a pantalla completa** en monitor secundario | Telemetría siempre visible | Medio |
| 5 | **Integración con Tasker/MacroDroid** mediante intents y API local | Automatizaciones desde el móvil | Alto |

## Cierre y calidad (imprescindible antes de dar por terminado el proyecto)

| # | Tarea | Por qué |
|---|---|---|
| 6 | Convertir los smoke tests de `%TEMP%\opencode\` en tests permanentes en `tests\` | Que las mejoras no se rompan en el futuro |
| 7 | Repetir `tests/integration_test.py` y actualizar `docs/PRUEBAS.md` | Verificar servidor + app tras tantos cambios |
| 8 | Recompilar `NEON-PC-CONTROL.exe` y `NEON-PC-CONTROL-Setup.exe` | Los cambios viven en el código fuente, aún no en el `.exe` |
| 9 | Copiar los nuevos `.exe`/`.apk` a `Escritorio\NEON PC CONTROL - Instalador` y actualizar `LEEME.txt` | Entregable final coherente |
| 10 | Verificar en el móvil: emparejamiento, USB↔Wi-Fi, ajustes nuevos y QR | Cierre end-to-end en hardware real |

## Estado del cierre (01-12-2026)

- ✅ Puntos **6, 7, 8 y 9** hechos: tests permanentes (`tests\test_windows_gui.py`, 11/11),
  integración repetida (19/19), `.exe` y Setup recompilados y copiados al escritorio con
  `LEEME.txt` actualizado. hashes verificados.
- ⏳ Punto **10** pendiente: probar en el móvil físico (no había dispositivo conectado por USB).
- ⏳ Puntos **1-5** (funciones avanzadas) siguen disponibles si se deciden hacer.

## Notas

- `qrcode` ya está en `requirements.txt` y debe incluirse en el instalador.
- La ventana usa una cola (`_ui_queue`) para pasar resultados de los hilos al hilo de Tkinter;
  cualquier función nueva que trabaje en segundo plano debe seguir ese patrón.
- Los temas se aplican reconstruyendo los widgets; las variables de configuración se sincronizan
  con `_sync_toggles()`.

## Recomendación

Antes de seguir añadiendo funciones, hacer el **cierre y calidad (puntos 6-10)**: convertir las
pruebas en permanentes, recompilar y probar en el móvil. Las funciones avanzadas (1-5) son de
mayor esfuerzo y conviene decidirlas según el uso real; la captura de pantalla sería la primera.
