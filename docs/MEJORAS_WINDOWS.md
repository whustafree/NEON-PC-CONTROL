# Mejoras propuestas para la aplicación de Windows

Estado actual: `neon_server/gui.py` es un panel único (Tkinter) con PIN, estado del servidor,
métricas CPU/GPU/RAM, temperaturas y 5 acciones: copiar IP, copiar PIN, reiniciar servidor,
minimizar a bandeja y el check **Iniciar con Windows**. El servidor ya guarda muchos ajustes en
`neon_server/config.py` (`config.json` en `%APPDATA%\NEON PC Control`) que hoy **no se pueden
cambiar desde la ventana**: `host`, `port`, `discovery_port`, `interval_seconds`, `tray`,
`alerts_enabled`, `alert_cpu_temp`, `alert_disk_free_percent`, `usb_watchdog`, `paired_devices`,
`token` y `pin`.

La idea es convertir la ventana en un **panel de control real**, con pestañas e interruptores,
manteniendo el estilo HUD (cian/rosa/amarillo) y el comportamiento de bandeja.

## Estado de implementación

- ✅ **Primera tanda completada (01-12-2026)**: puntos **1 a 10**. La ventana pasó a 4 pestañas
  (Estado / Ajustes / Dispositivos / Registro), con interruptores conectados a `config.json` y al
  controlador del servidor. Verificado con `py_compile`, prueba de persistencia de ajustes y prueba
  de construcción de la ventana (4 pestañas, PIN ocultable, tarjetas configurables).
- ⏳ Pendiente: puntos 11-27 (ver lista nueva en `docs/MEJORAS_WINDOWS_2.md`).
- Para ver los cambios en el `.exe` hay que cerrar la app y recompilar (`build\build_exe.bat` y
  `installer\build_installer.bat`); con `python -m neon_server.main` se ven al instante.

## Prioridad 1 — Interruptores y ajustes que ya existen en el servidor (IMPLEMENTADO)

| # | Mejora | Dónde se conecta |
|---|---|---|
| 1 | **Pestaña "Ajustes"** con interruptores (Checkbutton/toggle) en vez de un panel único | `gui.py` → `ttk.Notebook`: Estado / Ajustes / Dispositivos / Registro |
| 2 | **Alertas**: activar/desactivar + umbrales de temperatura CPU (40-110 °C) y espacio libre (1-50 %) | `config.alerts_enabled`, `alert_cpu_temp`, `alert_disk_free_percent`; ya hay API en `app.py` (`/api/settings/alerts`) |
| 3 | **Vigilante USB**: activar/desactivar la restauración automática de `adb reverse` | `config.usb_watchdog` + `UsbReverseWatchdog` en `main.py` (requiere reinicio del vigilante, no del servidor) |
| 4 | **Descubrimiento UDP**: activar/desactivar el anuncio en red (`NEON_DISCOVER`) | `config.discovery_port` + `DiscoveryService` en `main.py` |
| 5 | **Icono en bandeja**: activar/desactivar `config.tray` (con aviso de "requiere reiniciar") | `config.tray` + `create_icon()` en `main.py` |
| 6 | **Intervalo de muestreo**: deslizador 0,25-60 s | `config.interval_seconds` + `/api/settings/interval` |
| 7 | **Modo solo USB**: un botón que fija `host=127.0.0.1` y apaga descubrimiento (no abre puerto LAN) | `config.host` + `DiscoveryService` |
| 8 | **Mostrar/Ocultar PIN**: el PIN deja de estar siempre visible; botón "Mostrar" y auto-ocultado tras 30 s | `gui.py` (`vars["pin"]`) |
| 9 | **Mostrar/Ocultar tarjetas**: checkboxes para CPU, GPU, RAM, temperaturas y equipo | `gui.py` (`_build`) |
| 10 | **Registro detallado del servidor**: activar `access_log` de uvicorn desde la UI | `uvicorn.Config(...)` en `main.py` (requiere reinicio) |

## Prioridad 2 — Seguridad y dispositivos (valor alto, esfuerzo medio)

| # | Mejora | Dónde se conecta |
|---|---|---|
| 11 | **Gestión de dispositivos emparejados**: lista con nombre/IP/fecha y botón **Revocar** | `config.paired_devices` + `PairingManager` (`auth.py`) |
| 12 | **Cambiar / regenerar PIN** desde la ventana con confirmación | `config.pin` + `--reset-pin` en `main.py` |
| 13 | **Bloquear nuevas vinculaciones**: solo dispositivos ya emparejados pueden conectarse | `PairingManager.pair()` en `auth.py` |
| 14 | **Regenerar token** y ver estado del token actual | `config.token` + `/api/pair` |
| 15 | **Copiar dirección de conexión** (IP:puerto y PIN) en un solo botón / generar QR local | `gui.py` + `local_ip()` |
| 16 | **Notificaciones del sistema** (toast) al conectar/desconectar móvil o saltar una alerta | `winotify`/`plyer` opcional + eventos de `app.py` |

## Prioridad 3 — Visual e información en vivo (experiencia)

| # | Mejora | Dónde se conecta |
|---|---|---|
| 17 | **Gráficas en vivo embebidas** (sparklines de CPU/GPU/RAM) en lugar de barras estáticas | `gui.py` (`_set_bar` → Canvas con búfer de muestras) |
| 18 | **Temas** como en Android: HUD cian, rojo neón, verde matrix; persistidos en `config.json` | nueva clave `theme` en `Config` + paleta en `gui.py` |
| 19 | **Indicador de conexión del móvil**: USB / Wi-Fi / desconectado y último dispositivo visto | estado de `config.paired_devices` + `UsbReverseWatchdog` |
| 20 | **Recordar tamaño y posición** de la ventana y opción de iniciar minimizada | `config.json` + `root.geometry()` / `--minimized` |
| 21 | **DPI-aware y layout adaptable** (la ventana se ve bien en pantallas 125 %/150 %) | `ctypes.windll.shcore.SetProcessDpiAwareness` al iniciar |
| 22 | **Tooltips y atajos de teclado** (F5 reiniciar, Ctrl+I copiar IP, Ctrl+P copiar PIN, Esc a bandeja) | `gui.py` (`bind`) |

## Prioridad 4 — Diagnóstico y mantenimiento

| # | Mejora | Dónde se conecta |
|---|---|---|
| 23 | **Visor de logs** en la propia ventana con colores, filtro por texto, "Abrir archivo" y "Limpiar" | `LOG_FILE` (`%APPDATA%\NEON PC Control\server.log`) |
| 24 | **Prueba de conexión integrada**: HTTP `/api/status`, WebSocket, UDP y estado de `adb reverse` | botón que llama a las mismas comprobaciones de `tests/integration_test.py` |
| 25 | **Estado de sensores**: si LibreHardwareMonitor responde en `localhost:8085`, ver CPU °C/W y botón para reinstalar | `instalar_sensores.bat` + `vendor\LibreHardwareMonitor` |
| 26 | **Acciones rápidas** desde Windows: silenciar todo, volumen 20 %, modo noche y abrir unidades | endpoints `/api/audio/*` y `/api/storage/open` |
| 27 | **Abrir carpeta de datos** (`%APPDATA%\NEON PC Control`) y **Acerca de** con versión | `config.APPDATA_DIR` / `VERSION` |

## Notas de implementación

- Todo cambio de configuración debe llamar a `config.save()` y reflejarse en la UI con un mensaje
  en la barra de estado (ya existe `self.vars["hint"]`).
- Los cambios que requieren reinicio (host, puerto, bandeja, access_log) se marcan con
  **"Requiere reiniciar servidor"** y se aplican con el botón Reiniciar existente.
- Las acciones lentas (reinicio, prueba de conexión, revocar dispositivo) deben ir en `threading.Thread`
  para no congelar la ventana, como ya hace `_restart()`.
- Mantener `WS_EX_TOOLWINDOW` y el menú de bandeja intactos; las pestañas van dentro del `body` actual.

## Sugerencia de primera tanda

Implementar primero los puntos **1-10** (pestaña Ajustes + interruptores de lo que ya existe),
después **11-16** (seguridad) y dejar las gráficas/temas para una segunda pasada. Así la ventana
gana utilidad inmediata sin cambiar el protocolo ni la app Android.
