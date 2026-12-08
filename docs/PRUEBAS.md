# Pruebas realizadas

## Servidor Windows (`tests/integration_test.py`)

Ejecutado contra el servidor real en `127.0.0.1:8765` con hardware real (AMD Ryzen 5 5500, RTX 3060, 5 unidades, 2 dispositivos de audio).

| Prueba | Resultado |
|---|---|
| GET `/api/status` | OK |
| Rechazo de peticiones sin token (401) | OK |
| Rechazo de PIN incorrecto | OK |
| Emparejamiento con PIN y rotación de token | OK |
| Snapshot completo (CPU/GPU/audio/storage/system) | OK |
| CPU: nombre real, 6 núcleos / 12 hilos, GHz | OK |
| GPU: RTX 3060 detectada por nvidia-smi | OK |
| 5 unidades con capacidad real y tipo SSD/HDD | OK |
| RAM total/used/free real | OK |
| Dispositivos de audio reales | OK |
| WebSocket rechaza token inválido (cierre 4401) | OK |
| WebSocket entrega tramas `stats` | OK |
| Ping/pong sobre WebSocket | OK |
| Comando `setVolume` por WebSocket | OK |
| Cambio de volumen por REST y verificación | OK |
| Silenciar/activar por REST y verificación | OK |
| Cambio de dispositivo de salida y verificación | OK |
| Apertura de `C:\` en el Explorador | OK |
| Descubrimiento UDP (`NEON_DISCOVER`) | OK |

**Resultado: 19/19.**

## Ejecutable `.exe`

`build\NEON-PC-CONTROL.exe` compilado con PyInstaller (one-file, sin consola, icono de bandeja).
Verificado iniciándolo con `--port 8767 --no-tray` y consultando `/api/status` por HTTP: respuesta correcta, PIN y dirección escritos en `%APPDATA%\NEON PC Control\server.log`.

## Android

`gradlew assembleDebug` → **BUILD SUCCESSFUL**. APK generado y verificado con `aapt2 dump badging`:
paquete `com.neon.pccontrol`, actividad `MainActivity`, minSdk 24, targetSdk 35. Copia en `build\NEON-PC-CONTROL.apk`.

La comunicación se probó desde un cliente WebSocket/HTTP real en Python contra el mismo servidor.

## Interfaz

- Windows: ventana Tkinter propia con PIN, IP, estado y telemetría en vivo; sin abrir navegador. Icono de bandeja con “Mostrar ventana principal”. El estilo `WS_EX_TOOLWINDOW` evita el botón en la barra de tareas y el botón **Minimizar a bandeja** oculta la ventana en la esquina.
- Android: HUD ciberpunk (cian/rosa/amarillo) con marco tecnológico, medidores circulares segmentados y tarjetas con esquinas; verificado en captura real del dispositivo.

## Resiliencia de conexión verificada

- Vigilante USB: al eliminar `adb reverse tcp:8765` el servidor lo restaura solo en ~3 s (`adb reverse --list` vuelve a mostrar la regla).
- Respaldo Wi-Fi: con la dirección USB inalcanzable, la app cambió sola a `192.168.1.8`, mostró badge **Wi‑Fi** y estado **Conectado**, guardando la IP activa en preferencias. Restaurada la prioridad USB, volvió a mostrar **USB / Conectado**.

## Mejoras 1, 2 y 5 verificadas (app Android)

- Alerta **Poco espacio en G:** visible en el panel, con notificación deduplicada por id.
- CPU: temperatura real 42 °C y potencia 12,7 W; tarjeta **Histórico** con selectores 1 h / 24 h / 7 d cargando datos de SQLite.
- Sistema: sección **Control de energía** con los 4 botones; el diálogo exige PIN de 6 dígitos y no envía nada sin él.

## Mejoras 1, 2 y 5 verificadas (servidor)

- **Energía**: `POST /api/system/power` con PIN incorrecto → 401; acción no válida → 400; acciones permitidas: `shutdown`, `restart`, `sleep`, `lock` (mediante `shutdown.exe` y `rundll32`, confirmadas por código, sin ejecutar el apagado real durante la prueba).
- **Alertas**: con umbral CPU 40 °C y espacio 50 % se generaron `cpu-temp` (warning) y `disk-G` (critical); al restaurar 80 °C/15 % desaparecen. Configuración persistida en `config.json`.
- **Históricos**: `GET /api/history?range=1h` devolvió 12 puntos tras 12 s de muestreo; SQLite en `%APPDATA%\NEON PC Control\history.db`, retención 30 días y agregación a 60 puntos.

## Mejoras 4, 12 y 20 verificadas

- **#4**: LibreHardwareMonitor 0.9.6 incluido en `vendor\` con `LibreHardwareMonitor.config` (web server localhost:8085). `instalar_sensores.bat` instala PawnIO y registra tarea elevada. Tras ejecutarlo: `data.json` responde HTTP 200 (~70 KB, 246 sensores), el servidor reporta **CPU 48 °C / 20,3 W** y la app muestra **44 °C / 15,1 W** en tiempo real (valores distintos por ser lecturas en instantes diferentes). Tarea `NEON-LHM` en estado `Ready`.
- **#12**: `smart_identity()` devuelve datos reales (C: Healthy 38 °C, D: 33 °C/19517 h, E: 8 errores L/E, G: 48 °C/32177 h). La app muestra la fila SMART y el badge **POCO ESPACIO** en G: (13,5 % libre).
- **#20**: temas probados en el móvil (cambio a *Rojo neón* y *Verde matrix* con recomposición instantánea y persistencia en SharedPreferences; restaurado a *HUD cian*). Modo landscape detectado: `NavigationRail` lateral en sustitución de la barra inferior.

## Conexión USB en dispositivo real

Con un Android físico conectado por USB (`adb devices` → `device`):

| Prueba | Resultado |
|---|---|
| `adb reverse tcp:8765 tcp:8765` activo | OK |
| GET `/api/status` desde el móvil (`curl http://127.0.0.1:8765`) | OK |
| Emparejamiento con PIN desde el móvil | OK (token devuelto) |
| GET `/api/overview` con telemetría real desde el móvil | OK |
| POST volumen 55 % y verificación desde el móvil | OK (restaurado a 100 %) |
| APK instalado y lanzado en el móvil | OK, sin excepciones en `logcat` |
| Botón **Usar USB (127.0.0.1)** + emparejamiento desde la UI | OK: estado **Conectado** y dashboard con el nombre del PC |

Durante esta prueba se detectó y corrigió un fallo de inicialización en la navegación (`data object` → instancias companion), verificado de nuevo en el dispositivo.

Para probar en otro móvil, instala el APK y sigue `docs/INSTALACION.md` y `usb\README.md`.

## Interfaz de Windows ampliada (01-12-2026)

- Ventana reconstruida con 4 pestañas (Estado / Ajustes / Dispositivos / Registro) y barra de estado.
- Verificado por código: interruptores de alertas, vigilante USB, descubrimiento UDP, bandeja,
  registro detallado, intervalo de muestreo y modo solo USB escriben en `config.json`; el host
  `127.0.0.1` del modo solo USB se aplica al reiniciar el servidor.
- PIN ocultable con auto-ocultado a los 30 s; tarjetas de métricas configurables y persistentes.
- `py_compile` correcto en `gui.py`, `config.py` y `main.py`; prueba de persistencia de ajustes y
  prueba de construcción de la ventana (4 pestañas + controles) superadas.
- Pendiente de probar en el `.exe`: requiere cerrar la app y recompilar con `build\build_exe.bat`.

## Seguridad y dispositivos (01-12-2026, tanda 2)

- `PairingManager.pair()` respeta `allow_pairing`: con el interruptor desactivado devuelve `None` y
  `/api/pair` responde 401 con el mensaje "Vinculaciones bloqueadas desde el panel de Windows".
  `/api/status` expone `pairingAllowed`.
- Verificados `set_pin`, `reset_pin`, `regenerate_token` y `revoke_device` (rota el token y quita
  el dispositivo de la lista); persistencia de `allow_pairing` y `notifications_enabled` correcta.
- Ventana: botones Copiar conexión / Ver QR, Cambiar PIN / Regenerar token y Revocar seleccionado;
  notificaciones toast al conectar/desconectar móvil o aparecer una alerta (no probadas en el
  dispositivo físico, sí su construcción sin errores).
- QR generado con `qrcode` en `%TEMP%\neon_conexion_qr.png` (PNG verificado, 569 bytes).
- `py_compile` correcto en gui.py, config.py, main.py, auth.py y app.py; prueba completa de la
  ventana (4 pestañas + nuevos controles) superada.

## Interfaz visual (01-12-2026, tanda 3)

- Sparklines CPU/GPU con el histórico real del colector; RAM con búfer local de 60 muestras.
- Temas HUD cian / Rojo neón / Verde matrix aplicados por reconstrucción de la ventana; probado
  el cambio en caliente conservando pestaña activa y estado del servidor.
- Indicador **Conexión móvil** con estado USB / Wi-Fi / desconectado y último dispositivo, usando
  `ServerController.usb_status()` (`adb get-state` + `adb reverse --list`) cada 5 s.
- Geometría y pestaña activa persistidas en `config.json` al cerrar; DPI-aware al arrancar.
- Atajos F5 / Ctrl+I / Ctrl+P / Esc y tooltips en botones y casillas; verificado por enlaces.
- Prueba automatizada de la tanda 3 superada (temas, sparklines, conexión, geometría y atajos).

## Diagnóstico y mantenimiento (01-12-2026, tanda 4)

- Visor de registro con colores por nivel (ERROR/TRACEBACK rojo, WARN ámbar, INFO normal), filtro
  por texto en vivo, Copiar y Limpiar vista (no borra el archivo). Verificado con un log de prueba.
- Prueba de conexión integrada: HTTP `/api/status`, WebSocket con ping/pong, descubrimiento UDP y
  `adb reverse`; resultados en un diálogo con OK/FAIL y opción Repetir. Se suprimen los toasts
  mientras se ejecuta para no confundir al usuario.
- `lhm_status()` consulta la tarea `NEON-LHM` y `data.json` (con fallback WMI): en este equipo
  devolvió 246 sensores, CPU 41 °C / 16,7 W por el servidor web local. Botón para abrir
  `instalar_sensores.bat`.
- Acciones rápidas de audio (silenciar, 20 %, modo noche 15 %) y cuadro Acerca de con PIN enmascarado.
- `py_compile` correcto en gui.py, main.py y hardware.py; prueba automatizada de la tanda 4 superada.

## Funciones finales y corrección de hilos (01-12-2026, tanda 5)

- Programador de apagado/reinicio/suspensión/bloqueo con minutos, cuenta atrás en la barra de estado
  y botón Cancelar; verificado `schedule_power` + `cancel_power` sin ejecutar la acción real.
- Perfiles rendimiento / ahorro / silencioso sobre `config.json` (intervalo, alertas y notificaciones).
- **Exportar informe**: genera `NEON_informe_AAAAmmdd_HHMMSS.txt` en el escritorio con diagnóstico,
  sensores y últimas 100 líneas del log; verificado con un escritorio simulado.
- Atajo F6 para prueba de conexión y aviso toast cuando LibreHardwareMonitor deja de responder o
  vuelve. Menú **Abrir unidades** con las unidades del último snapshot.
- **Corrección de concurrencia**: los hilos secundarios ya no llaman a `root.after()` ni leen
  `StringVar` directamente; entregan resultados por `_ui_queue` y `_poll()` los aplica en el hilo
  principal. Sin esto, las pruebas fallaban con "main thread is not in main loop".
- Prueba automatizada de la tanda 5 superada; las cinco tandas anteriores siguen pasando.

## Cierre y entrega final (01-12-2026)

- Tests permanentes: `tests\test_windows_gui.py` con **11 pruebas** (config/auth, controlador,
  ventana, sensores). Ejecutar: `python -m unittest discover -s tests -p "test_windows_gui.py" -v`.
  Resultado: **11/11 OK**.
- Recompilados con PyInstaller 6.22.3:
  - `build\NEON-PC-CONTROL.exe` (28.895.947 bytes, hash SHA256 `10000A73…`).
  - `build\NEON-PC-CONTROL-Setup.exe` (64.038.166 bytes, hash `F7F56414…`).
  Copias en `Escritorio\NEON PC CONTROL - Instalador` con el mismo hash; `LEEME.txt` actualizado.
  El APK sigue siendo el de 29-11 (hash `DA60884B…`), coincide con `build\`.
- Integración contra el **nuevo ejecutable** (modo `--no-gui --no-tray`): **19/19 pruebas**,
  incluyendo CPU/GPU/discos/RAM/audio reales, WebSocket, volumen, mute, dispositivo, Explorador y
  descubrimiento UDP. Volumen y mute restaurados a 100 % / sin silenciar al terminar.
- La app se relanzó con ventana y bandeja; servidor escuchando en `0.0.0.0:8765`.
- Pendiente únicamente la comprobación en el móvil físico: no había dispositivo conectado por
  `adb devices` durante el cierre. Conectarlo y seguir `docs\INSTALACION.md` + `usb\README.md`.

## Rediseño de la ventana y reparación del móvil (01-12-2026)

- Ventana rediseñada: cabecera con marca y chip de estado, navegación lateral (Estado / Ajustes /
  Dispositivos / Registro), tarjetas con borde sutil y tipografía Segoe UI, temas renombrados a
  **Oscuro / Claro / Verde**. La tira de pestañas de ttk está oculta pero se conserva la API para
  las pruebas. Geometría mínima 900x640.
- Causa del bucle "Reconectando" en el móvil: la prueba de integración rotó el token y
  `SocketListener.onClosed()` trataba el cierre 4401 como una desconexión normal, por lo que la app
  reintentaba indefinidamente con un token inválido. Arreglado:
  - `onClosed(code == 4401)` y `onFailure` con 4401 → estado `AUTH_ERROR` y se cancela el bucle.
  - La bandera muestra **Emparejar de nuevo** (hace `unpair()` y abre Ajustes) en vez de
    "Reconectar", que no podía funcionar con el token caducado.
- APK recompilada (`gradlew assembleDebug`, BUILD SUCCESSFUL) y copiada a `build\` y al escritorio;
  hash SHA256 `7BB4C7B2…`. Se creó `neon_android\local.properties` con la ruta del SDK.
- `.exe` y Setup recompilados de nuevo (hashes `E4109E15…` y `689754E5…`), copias verificadas en
  el escritorio y app relanzada con el servidor en 8765.
- Pruebas: 11/11 de la ventana y 1/1 de la prueba de cambio de tema con la nueva navegación.
- Nota: el token cambió al ejecutar la integración; en el móvil hay que emparejar una vez con el
  PIN actual de la ventana. Con la APK nueva, si vuelve a caducar, la app lo indica y no se queda en bucle.

## Verificación con el móvil conectado (01-12-2026)

- `adb devices` → `a23a41cc device`, modelo M2102J20SG; `adb reverse tcp:8765 tcp:8765` activo.
- Con la APK corregida y el token actualizado, la app arranca sola y muestra **USB / Conectado**;
  `/api/system` reporta `connectedClients: 1` y el dashboard muestra telemetría real (CPU, GPU, RAM).
- Al retirar `adb reverse`, el vigilante USB lo restaura en ~3 s y la app mantiene USB (comportamiento
  esperado: si el cable sigue sirviendo, no hay motivo para saltar a Wi-Fi). El respaldo Wi-Fi se
  activa cuando la dirección USB queda inalcanzable de verdad (cable desconectado o vigilante
  desactivado), probado en la sesión anterior del 29-11 (sección "Resiliencia de conexión").
- Cuidado: cambiar el PIN o regenerar el token desde la ventana de Windows invalida la sesión del
  móvil; hay que usar **Emparejar de nuevo** en la app. Eso fue lo que causó el bucle de
  "Reconectando", no un fallo del transporte USB/Wi-Fi.

## Panel principal compacto (01-12-2026)

- Eliminada la tarjeta suelta "Poco espacio en G:": las alertas de disco (`id` que empieza por
  `disk-`) ya no se muestran como mensaje independiente; las demás alertas siguen visibles.
- Cada unidad muestra ahora **Libre X% · N GB** calculado de `freeGb/totalGb` (o de `percent` como
  respaldo), con color según el espacio libre: rojo ≤7 %, ámbar ≤15 %, verde en el resto. El borde
  de la tarjeta y la barra de progreso usan ese mismo color.
- En horizontal se muestran las 5 unidades en una fila con el porcentaje incluido; en vertical se
  listan todas (antes se limitaban a 4). El banner de conexión también se compactó en horizontal
  (3 dp de padding, una línea) para no empujar el contenido.
- Verificado en el móvil en horizontal (936×421 dp): las 5 unidades muestran su porcentaje
  (C 65 %, D 57 %, E 99 %, F 68 %, G 12 %), no aparece el aviso suelto y ningún nodo sale de la
  pantalla. APK y Setup recompilados con este cambio.

## Salida de audio en el Panel (01-12-2026)

- El bloque de volumen muestra ahora el dispositivo de salida activo (por ejemplo
  "Altavoces (Realtek(R) Audio)" o "ASUS VP228 (NVIDIA High Definition Audio)") y es pulsable:
  al tocarlo llama a `setAudioDevice` con el otro dispositivo disponible.
- En vertical, además, se muestra `Salida: <actual> → <otro>` para indicar el cambio.
- Verificado en el móvil: un toque cambió el servidor de ASUS VP228 a Altavoces (Realtek) y otro
  toque lo devolvió a ASUS VP228; `/api/audio` confirma el cambio y la app sigue recibiendo
  telemetría después (no se pierde la conexión).
- APK y Setup recompilados e instalados con este cambio.

## Barra superior y unidades pulsables (01-12-2026)

- El texto "PC en 192.168.1.8 · Panel de control" se quitó del contenido del Panel (estaba duplicado)
  y se puso como subtítulo de la barra superior, debajo de **Panel**.
- Cada unidad del Panel es pulsable: al tocarla se llama a `openDrive("<letra>:\\")` y se abre esa
  unidad en el Explorador del PC. Válido en horizontal (tarjetas de la fila) y en vertical.
- `gradlew assembleDebug` → BUILD SUCCESSFUL. No se pudo verificar en el móvil porque se desconectó
  el cable (`adb devices` sin dispositivo) al terminar la compilación; al reconectarlo se validará.
- APK y Setup actualizados en `build\` y en la carpeta del escritorio.

## Rediseño macOS de la ventana (01-12-2026)

- Interfaz rediseñada en `neon_server\gui.py`: barra superior con logo/estado/ajustes/contraer,
  sidebar translúcida, tarjetas redondeadas (`RoundedFrame`) y Dashboard reorganizado según
  `docs\REDISENO_MACOS.md`. Paleta macOS oscuro/claro/NEON verde; toasts de confirmación.
- Sin cambios en APIs ni en lógica: se conservan servidor, PIN, métricas, audio, dispositivos,
  bandeja, inicio automático, unidades, apagado, registro y ajustes.
- Verificación: `py_compile` correcto y **11/11** pruebas de `tests\test_windows_gui.py`.
  Medición de la ventana: contenido requerido ~687×434 px (1040×780 disponibles).
- Ajuste según la imagen de referencia enviada por el usuario: sidebar con luces tipo macOS y
  grupos Monitorización/Sistema con desplazamiento a la tarjeta, medidores circulares reales para
  CPU, RAM, GPU, discos y temperatura, chip "EN VIVO" con el intervalo real y tarjetas Insights /
  Conexión / Sistema.
- Verificación: 11/11 pruebas, contenido requerido ~812×434 px dentro de 1040×780.
- Eliminación de la tira de pestañas duplicada y del doble fondo "burbuja": `TabHost` sustituye a
  `ttk.Notebook` sin romper su API, y las tarjetas usan `tk.Frame` con borde sutil. Verificado con
  captura de pantalla real: solo queda la navegación lateral y las tarjetas limpias.
- Histórico real integrado en la ventana (1 h / 24 h / 7 d, CPU/GPU/RAM/temperatura) con consulta
  en segundo plano; sin bloquear la interfaz.
- `.exe` y Setup recompilados, copias en el escritorio y app relanzada.

## Sensores avanzados en pestaña propia (01-12-2026)

- Nueva pestaña **Sensores** (después de Histórico) con temperaturas, ventiladores, voltajes,
  frecuencias y cargas de LibreHardwareMonitor, cada uno con su barra y valor.
- El error "attempted relative import with no known parent package" se corrigió con importación
  condicional en `ServerController.advanced_sensors()`, igual que el resto de `main.py`.
- El Dashboard ya no incluye la tarjeta de sensores avanzados; ahora está en su propia pestaña.
- Verificación: 11/11 pruebas OK (se actualizó el número de pestañas de 5 a 6).
- Los sensores avanzados mostraban "Sin datos": había un error en `_apply_advanced`
  (`ValueError: not enough values to unpack`). Corregido y verificado: 16 temperaturas,
  10 ventiladores, 23 voltajes, 17 frecuencias y 36 cargas se muestran como tarjetas.

## PIN propio (01-12-2026)

- Añadidos `pin_locked` y `custom_pin` a la configuración. Ajustes → Seguridad permite escribir
  un PIN propio de 6 dígitos y pulsar **Usar mi PIN**; queda guardado y marcado como "Mantener mi PIN".
- `reset_pin()` ya no regenera un PIN protegido; `--reset-pin` tampoco lo cambia si está protegido.
- El PIN sigue guardándose en `config.json` y se conserva al reiniciar la aplicación.

## APK: evitar perder el emparejamiento (02-12-2026)

- Causa real del "Desconectado" con el PIN correcto: el banner de `AUTH_ERROR` ejecutaba
  `repository.unpair()`, que borraba `auth_token` de las preferencias. Ahora el botón se llama
  **Reemparejar** y solo abre Ajustes; el token se sustituye al introducir el PIN.
- El botón **Desvincular** de Ajustes pide confirmación con `AlertDialog` antes de borrar el token.
- Verificado: al reinstalar la APK con `adb install -r`, el token se conserva, la app
  se conecta sola y el servidor reporta 1 cliente con badge **USB / Conectado**.

## Funciones finales (08-12-2026)

- Servidor: `/api/screenshot` (JPEG) y `/api/input` (move/click/key). `tests\test_remote.py` 8/8.
- Windows: modo kiosco en monitor secundario y buscador de actualizaciones por `version.txt`.
- Android: pantalla **Remoto** con visor, pad táctil y botones de teclado.
- Verificación total: 8/8 + 13/13 + 19/19; screenshot 200/image/jpeg; hashes de entregables iguales.
- Verificación en móvil real (M2102J20SG): APK instalada, token conservado, pantalla **Remoto**
  abierta, visor mostrando la pantalla del PC, movimiento de ratón confirmado (cursor de 289,686
  a 459,597) y endpoints `key`/`click` respondiendo `ok`.

## Mejoras pendientes (listado entregado)

1. Visor remoto a pantalla completa con zoom/rotación.
2. Macros de teclado personalizables en Remoto.
3. Selector de monitor y contenidos configurables en modo kiosco.
4. Actualización con registro de cambios y opción de descarga automática.
5. Captura con calidad/FPS ajustables.
6. Cifrado local (HTTPS/WSS) y lista blanca de dispositivos.
7. Tests E2E de la pantalla Remoto.
8. Sincronización de tema entre Windows y Android.
9. Estado de dispositivos conectados en tiempo real en la consola.
10. Incluir captura en el informe exportado.

## Revisión completa (01-12-2026)

- Prueba de integración: el test arranca su propia instancia (puerto 8799, configuración temporal)
  y NO modifica el token del servidor real. Resultado: 19/19; token real sin cambios.
- Pruebas de la ventana (tests\test_windows_gui.py): 11/11 OK.
- Recorrido automático de la ventana: 12 secciones del menú (incluido Histórico), 21 botones,
  interruptores y deslizadores, audio (silenciar, volumen, cambio de salida), discos y temas: 0 errores.
- Nuevo: pestaña Histórico (1 h / 24 h / 7 d) con CPU, GPU, RAM y temperatura desde history.db.
- Nuevo diseño visual: cabecera tipo Linux, sidebar con estilo macOS, botones fantasma y principal relleno.
- Android: sin cambios en esta revisión.
