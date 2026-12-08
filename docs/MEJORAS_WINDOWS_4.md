# Cuarta lista de mejoras — NEON PC CONTROL (Windows)

Escrita al terminar la tanda 3 (`docs/MEJORAS_WINDOWS_3.md`). La ventana ya tiene gráficas en vivo,
temas, indicador de conexión, atajos y recuerda su estado. Esto es lo que queda.

## Estado de implementación

- ✅ **Tanda 4 completada (01-12-2026)**: puntos **1 a 5**. Visor de registro con colores y filtro,
  prueba de conexión integrada, estado de sensores, acciones rápidas de audio y Acerca de.
- ⏳ Siguiente lista: `docs/MEJORAS_WINDOWS_5.md` (funciones nuevas y cierre).
- `lhm_status()` comprobado en este PC: 246 sensores vía web local, CPU 41 °C / 16,7 W.
  La tarea `NEON-LHM` aparece como "No encontrada" al consultarla desde esta sesión; el canal
  web funciona igual.

## Tanda 4 — Diagnóstico y mantenimiento (IMPLEMENTADA)

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 1 | **Visor de registro mejorado**: colores por nivel (INFO/WARN/ERROR), filtro de texto, limpiar/copiar | Encontrar errores sin abrir el archivo | Medio |
| 2 | **Prueba de conexión integrada**: HTTP `/api/status`, WebSocket, UDP y `adb reverse` | Diagnosticar "no conecta" en un clic | Medio |
| 3 | **Estado de sensores**: tarea `NEON-LHM`, `data.json` de LibreHardwareMonitor y botón reinstalar | Saber si temp/potencia son reales o `N/D` | Medio |
| 4 | **Acciones rápidas de audio** desde Windows: silenciar todo, 20 %, modo noche | Controlar el sonido sin el móvil | Bajo |
| 5 | **Acerca de**: versión, equipo, IP, PIN enmascarado y enlace a la documentación | Información y ayuda en un mismo lugar | Bajo |

## Tanda 5 — Funciones nuevas

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 6 | **Programador de apagado/suspensión** (minutos o hora concreta) | Apagar el PC con temporizador | Medio |
| 7 | **Perfiles de servidor**: rendimiento / ahorro / silencioso | Cambiar intervalo, alertas y sensores de golpe | Medio |
| 8 | **Captura de pantalla remota** con visor en la ventana | Ver el escritorio sin otro programa | Alto |
| 9 | **Control remoto ligero** (teclado/mouse) para presentaciones | Manejar el PC desde el móvil o la ventana | Alto |
| 10 | **Actualización desde carpeta local** con comparación de versión | No reconstruir el instalador a mano | Alto |

## Calidad transversal

- Repetir `tests/integration_test.py` y actualizar `docs/PRUEBAS.md` tras cada tanda.
- Recompilar `NEON-PC-CONTROL.exe` y el instalador al cerrar cada tanda, copiando los archivos
  actualizados a la carpeta del escritorio **NEON PC CONTROL - Instalador**.
- Ojo: `qrcode` entró en `requirements.txt` en la tanda 2; el instalador debe incluirlo.

## Recomendación

Hacer la **tanda 4 completa**. Cierra el círculo del diagnóstico: el panel ya tiene temas y
seguridad, y con el visor de logs, la prueba de conexión y el estado de sensores se puede resolver
cualquier problema sin salir de la aplicación. Después, la tanda 5 son funciones nuevas de mayor
esfuerzo y conviene priorizarlas según el uso real.
