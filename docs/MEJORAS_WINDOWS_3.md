# Tercera lista de mejoras — NEON PC CONTROL (Windows)

Escrita al terminar la tanda 2 (`docs/MEJORAS_WINDOWS_2.md`). La ventana ya permite controlar
seguridad y dispositivos desde el propio panel. Esto es lo que queda para seguir mejorando.

## Estado de implementación

- ✅ **Tanda 3 completada (01-12-2026)**: puntos **1 a 6**. Sparklines CPU/GPU/RAM, tres temas,
  indicador USB/Wi-Fi, geometría/pestaña recordadas, DPI-aware, tooltips y atajos. Verificado con
  prueba de cambio de tema, reconstrucción de la ventana, sparklines dibujadas, persistencia de
  geometría/pestaña y enlaces de teclado.
- ⏳ Siguiente lista: `docs/MEJORAS_WINDOWS_4.md` (diagnóstico y funciones nuevas).

## Tanda 3 — Visual (IMPLEMENTADA)

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 1 | **Gráficas en vivo embebidas** (sparklines CPU/GPU/RAM) en vez de barras | Ver tendencias sin mirar el móvil | Medio |
| 2 | **Temas** como en Android: HUD cian, rojo neón, verde matrix | Coherencia con la app y personalización | Medio |
| 3 | **Indicador del móvil**: USB / Wi-Fi / desconectado y último dispositivo | Saber de un vistazo cómo está conectado | Bajo |
| 4 | **Recordar tamaño, posición y pestaña activa** | No reajustar la ventana cada arranque | Bajo |
| 5 | **DPI-aware** y layout adaptable a 125 %/150 % | Evitar texto cortado en portátiles | Bajo |
| 6 | **Tooltips y atajos** (F5 reiniciar, Ctrl+I IP, Ctrl+P PIN, Esc a bandeja) | Uso rápido con teclado | Bajo |

## Tanda 4 — Diagnóstico y mantenimiento

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 7 | **Visor de registro mejorado**: colores por nivel, filtro de texto, limpiar/copiar | Encontrar errores sin abrir el archivo | Medio |
| 8 | **Prueba de conexión integrada** (HTTP, WebSocket, UDP y `adb reverse`) | Diagnosticar "no conecta" en un clic | Medio |
| 9 | **Estado de sensores** LibreHardwareMonitor (tarea `NEON-LHM`, `data.json`) | Saber si temp/potencia son reales o `N/D` | Medio |
| 10 | **Acciones rápidas de audio** desde Windows: silenciar todo, 20 %, modo noche | Control sin ir al móvil | Bajo |
| 11 | **Acerca de** con versión, equipo, IP y enlace a documentación | Información y ayuda en un mismo lugar | Bajo |

## Tanda 5 — Funciones nuevas

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 12 | **Programador de apagado/suspensión** (minutos o hora) | Apagar el PC con temporizador | Medio |
| 13 | **Perfiles de servidor** (rendimiento / ahorro / silencioso) | Cambiar intervalo, alertas y sensores de golpe | Medio |
| 14 | **Captura de pantalla remota** con visor en la ventana | Ver el escritorio sin otro programa | Alto |
| 15 | **Control remoto ligero** (teclado/mouse) | Presentaciones desde el móvil | Alto |
| 16 | **Actualización desde carpeta local** con comparación de versión | No reconstruir el instalador a mano | Alto |

## Calidad transversal

- Repetir `tests/integration_test.py` y actualizar `docs/PRUEBAS.md` tras cada tanda.
- Recompilar `NEON-PC-CONTROL.exe` y el instalador al cerrar cada tanda, copiando los archivos
  actualizados a la carpeta del escritorio **NEON PC CONTROL - Instalador**.

## Recomendación

Hacer la **tanda 3 completa**. Es la que más cambia la percepción visual y ya no toca seguridad,
así que el riesgo es bajo: gráficas, temas, indicador de conexión y atajos sobre la ventana actual.
Después, la tanda 4 deja el panel listo para diagnosticar problemas sin salir de la app.
