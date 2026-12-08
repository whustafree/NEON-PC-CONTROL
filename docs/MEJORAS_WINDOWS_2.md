# Siguiente lista de mejoras — NEON PC CONTROL (Windows)

Escrita después de terminar la primera tanda (`docs/MEJORAS_WINDOWS.md`, puntos 1-10).
La ventana ya tiene cuatro pestañas, interruptores reales, PIN ocultable y tarjetas configurables.
Esto es lo que sigue para seguir mejorándola, ordenado por valor práctico.

## Estado de implementación

- ✅ **Tanda 2 completada (01-12-2026)**: puntos **1 a 6**. Pestaña Dispositivos con revocación,
  bloqueo de nuevas vinculaciones, cambio/regeneración de PIN, regeneración de token, copia de
  datos de conexión + QR local y notificaciones toast. Verificado con `py_compile`, prueba de
  `PairingManager`, persistencia de ajustes y construcción de la ventana.
- ⏳ Siguiente lista: `docs/MEJORAS_WINDOWS_3.md` (tandas 3-5).
- `qrcode>=7.4` añadido a `requirements.txt`; se genera un PNG en `%TEMP%\neon_conexion_qr.png`.

## Tanda 2 — Seguridad y dispositivos (IMPLEMENTADA)

La pestaña **Dispositivos** ya existe pero hoy es de solo lectura; estos puntos la terminan.

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 1 | **Revocar dispositivo** desde la lista (botón por fila + confirmación) | Quitar un móvil perdido sin editar `config.json` a mano | Medio |
| 2 | **Bloquear nuevas vinculaciones** (`allowPairing: bool`) | Evitar que otro dispositivo empareje aunque sepa el PIN | Medio |
| 3 | **Cambiar / regenerar PIN** con diálogo de confirmación | No depender del argumento `--reset-pin` | Bajo |
| 4 | **Regenerar token** y ver estado (activo / nunca emparejado) | Cortar el acceso de un cliente actual | Medio |
| 5 | **Copiar datos de conexión** (IP:puerto + PIN) y generar QR local | Pasar la configuración al móvil sin dictar IP/PIN | Bajo |
| 6 | **Notificaciones toast** al conectar/desconectar móvil o saltar una alerta | Ver eventos sin mirar la ventana | Medio |

Archivos a tocar: `auth.py` (revocar / `allowPairing`), `config.py` (nuevos campos), `main.py`
(métodos del controlador), `gui.py` (pestaña Dispositivos), y `app.py` (`/api/pair`).

## Tanda 3 — Experiencia visual

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 7 | **Gráficas en vivo embebidas** (sparklines CPU/GPU/RAM) en lugar de barras | Ver tendencias sin abrir la app del móvil | Medio |
| 8 | **Temas** como en Android: HUD cian, rojo neón, verde matrix | Personalización y coherencia con el móvil | Medio |
| 9 | **Indicador del móvil**: USB / Wi-Fi / desconectado + último dispositivo | Saber de un vistazo cómo está conectado | Bajo |
| 10 | **Recordar tamaño, posición y pestaña activa** al cerrar | No reajustar la ventana cada vez | Bajo |
| 11 | **DPI-aware** y layout adaptable a pantallas 125 %/150 % | Evitar texto cortado en portátiles | Bajo |
| 12 | **Tooltips y atajos** (F5 reiniciar, Ctrl+I IP, Ctrl+P PIN, Esc a bandeja) | Uso más rápido con teclado | Bajo |

## Tanda 4 — Diagnóstico y mantenimiento

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 13 | **Visor de registro mejorado**: colores por nivel, filtro de texto, limpiar/copiar | Encontrar errores sin abrir el archivo | Medio |
| 14 | **Prueba de conexión integrada** (HTTP, WebSocket, UDP y `adb reverse`) | Diagnosticar "no conecta" en un clic | Medio |
| 15 | **Estado de sensores** LibreHardwareMonitor (tarea `NEON-LHM`, `data.json`) | Saber si la temp/potencia son reales o `N/D` | Medio |
| 16 | **Acciones rápidas de audio** desde Windows: silenciar todo, 20 %, modo noche | Control sin ir al móvil | Bajo |
| 17 | **Acerca de** con versión, equipo, IP y enlace a la documentación | Información y ayuda en un mismo lugar | Bajo |

## Tanda 5 — Funciones nuevas

| # | Mejora | Qué resuelve | Esfuerzo |
|---|---|---|---|
| 18 | **Programador de apagado/suspensión** (minutos o hora) | Apagar el PC desde la ventana con temporizador | Medio |
| 19 | **Perfiles de servidor** (rendimiento / ahorro / silencioso) | Cambiar intervalo, alertas y sensores de golpe | Medio |
| 20 | **Captura de pantalla remota** con visor en la ventana | Ver el escritorio sin otro programa | Alto |
| 21 | **Control remoto ligero** (teclado/mouse) | Presentaciones desde el móvil o la ventana | Alto |
| 22 | **Actualización desde carpeta local** con comparación de versión | No reconstruir el instalador a mano | Alto |

## Calidad (se puede mezclar con cualquier tanda)

- Pruebas unitarias de `Config` y `ServerController` con servidor simulado (ya hay smoke tests temporales).
- Repetir `tests/integration_test.py` y `docs/PRUEBAS.md` después de cada tanda.
- Recompilar `NEON-PC-CONTROL.exe` y el instalador al cerrar cada tanda, actualizando los bytes del escritorio.

## Recomendación

Hacer la **tanda 2 completa** (seguridad y dispositivos). Aprovecha la pestaña que ya está creada,
usa campos que ya existen en `config.json` y deja el panel con control real sobre quién puede
conectarse. Después, la tanda 3 (gráficas y temas) es la que más mejora la percepción visual.
