# NEON PC CONTROL

Repositorio público: https://github.com/whustafree/NEON-PC-CONTROL

Centro de control remoto para PC Windows desde un teléfono Android, por Wi-Fi local o cable USB.
Telemetría **real** y comandos **reales** (sin servidores externos).

## Descargas: ¿qué archivo necesito?

Todo está en la sección de descargas:
https://github.com/whustafree/NEON-PC-CONTROL/releases/tag/v1.0.0

| Archivo | Qué es | Cuándo usarlo | Cómo se usa |
|---|---|---|---|
| **NEON-PC-CONTROL-Setup.exe** | Instalador completo para Windows | La primera vez, al reinstalar o al pasar el sistema a otro PC | Doble clic y **ejecutar como administrador**. Instala el servidor, la ventana de control, el APK, los sensores (LibreHardwareMonitor), el firewall, los accesos directos y el inicio con Windows. |
| **NEON-PC-CONTROL.exe** | Programa suelto, sin instalación | Cuando ya está instalado y solo quieres abrirlo, o para probarlo sin instalar | Doble clic. Se abre una ventana con el PIN, la IP y la telemetría en vivo. **No instala nada ni crea accesos directos.** |
| **NEON-PC-CONTROL.apk** | App para el teléfono Android | Para controlar el PC desde el móvil | Pásala al móvil e instálala. Dentro de la app emparejas con el PIN que muestra la ventana de Windows. |
| **version.txt** | Indica la versión (`1.0.0`) | Para saber si hay una versión más nueva | Se lee con un editor de texto; no se ejecuta. |

**Resumen rápido:** ¿quieres abrir el programa ahora? → `NEON-PC-CONTROL.exe`.
¿Quieres instalar todo desde cero? → `NEON-PC-CONTROL-Setup.exe`.
¿Quieres la app del celular? → `NEON-PC-CONTROL.apk`.

### Puesta en marcha recomendada

1. Windows: ejecuta **NEON-PC-CONTROL-Setup.exe** como administrador (una sola vez).
2. Móvil: instala **NEON-PC-CONTROL.apk**.
3. Conecta el móvil por USB o usa Wi-Fi; en la app pulsa **Emparejar** e introduce el PIN que aparece en la ventana de Windows.
4. La app conecta por USB y, si el cable falla, cambia sola a Wi‑Fi.

Si solo quieres probar sin instalar: abre `NEON-PC-CONTROL.exe` y usa la app con el PIN que muestra esa ventana.

## Estructura

```
NEON-PC-CONTROL/
├─ neon_server/        Servidor Python (FastAPI + WebSocket) para Windows
├─ neon_android/       App Android (Kotlin + Jetpack Compose)
├─ tests/              Prueba de integración real
├─ docs/               Instalación, uso, limitaciones, pruebas y mejoras
├─ build/              Ejecutable Windows (.exe), APK (.apk) e icono
├─ usb/                Scripts para conectar el móvil por cable USB
├─ CONTRACT.md         Contrato de API REST/WebSocket
└─ requirements.txt    Dependencias Python
```

## Instalador todo-en-uno

`build\NEON-PC-CONTROL-Setup.exe` (o la copia en el escritorio, carpeta **NEON PC CONTROL - Instalador**) instala el servidor, el APK, LibreHardwareMonitor, firewall, accesos directos, inicio con Windows y sensores. Ejecutarlo como administrador. La carpeta del escritorio también incluye el `.apk` suelto y un `LEEME.txt`.

## Inicio rápido (Windows)

1. Instala Python 3.12 y ejecuta `neon_server\install.bat` (o usa el `.exe` ya compilado en `build\`).
2. Ejecuta `neon_server\iniciar.bat` o `build\NEON-PC-CONTROL.exe`.
3. Se abre una **ventana propia** con el PIN, la IP, el estado y la telemetría en vivo. No se abre el navegador. El icono de la bandeja permite recuperar la ventana o salir.
4. En Android: introduce la IP (o pulsa **Buscar en la red**), escribe el PIN y empareja.
   **Por USB:** conecta el cable, ejecuta `usb\conectar_usb.bat` y pulsa **Usar USB (127.0.0.1)** en Ajustes. El servidor incluye un vigilante que restaura `adb reverse` automáticamente si se desconecta y vuelve el cable; `usb\evitar_desconexion_usb.bat` desactiva la suspensión USB de Windows (ejecutar como administrador).
5. Para temperatura de CPU, potencia y sensores AMD/Intel: ejecuta **`instalar_sensores.bat`** como administrador (una sola vez).

El servidor escucha en `0.0.0.0:8765` (HTTP + WS) y `8766/UDP` (descubrimiento). Probado por USB en un Android real.

## Funciones

| Módulo | Datos / acciones |
|---|---|
| CPU | Nombre, % de uso, GHz, núcleos/hilos, temperatura*, consumo*, gráfico en vivo |
| GPU | NVIDIA completa (nvidia-smi); AMD/Intel con LibreHardwareMonitor*, gráfico |
| Audio | Lista real de salidas, cambio de dispositivo predeterminado, volumen y mute |
| Storage | Unidades reales (SSD/HDD/USB), espacios, tipo, datos SMART, aviso de poco espacio, botón abre `explorer.exe <unidad>\` |
| Energía | Apagar / reiniciar / suspender / bloquear con confirmación por PIN |
| Alertas | Avisos de temperatura de CPU y espacio libre, con notificación en el móvil |
| Históricos | SQLite local con 30 días de CPU/GPU/temperatura/RAM y gráficos 1 h / 24 h / 7 d |
| System | Nombre, OS, RAM, uptime, IP local, clientes conectados |
| Seguridad | PIN de 6 dígitos, token Bearer rotado al emparejar, WS con token |
| Conexión | Wi-Fi local o **USB por `adb reverse`**, con **respaldo automático Wi-Fi** si falla el USB; vigilante que restaura `adb reverse`; WebSocket en tiempo real y reconexión automática |

\* Si el hardware o el software no expone el dato, se envía `null` y la app muestra `N/D`.

## Ejecutable

`build\NEON-PC-CONTROL.exe` — one-file, sin consola, con icono de bandeja.
Opciones útiles: `--port 9000`, `--interval 0.5`, `--reset-pin`, `--no-tray`, `--minimized`.

## APK de Android

El código completo está en `neon_android/`. Compilación:

```powershell
cd neon_android
.\gradlew.bat assembleDebug
```

El wrapper Gradle 8.9 ya está incluido; la primera compilación descarga AGP y Kotlin desde Maven.

El APK queda en `app/build/outputs/apk/debug/app-debug.apk` (copia lista en `build\NEON-PC-CONTROL.apk`).
Requisitos: JDK 17, Android SDK platform 35 + build-tools 35.0.0. Ya compilado y verificado con `aapt2`.

## Pruebas

Con el servidor corriendo:

```powershell
python tests\integration_test.py
```

Verifica PIN, token, HTTP, WebSocket, telemetría real, volumen, mute, cambio de salida, apertura de unidad y descubrimiento UDP. Resultado en este equipo: **19/19**.

Pruebas de la ventana de Windows (sin servidor ni móvil, 11/11):

```powershell
python -m unittest discover -s tests -p "test_windows_gui.py" -v
```

Más detalles en `docs/`. Ventana de Windows: mejoras implementadas en `docs/MEJORAS_WINDOWS.md` a
`docs/MEJORAS_WINDOWS_5.md`; rediseño macOS en `docs/REDISENO_MACOS.md`;
siguiente lista y cierre en `docs/MEJORAS_WINDOWS_6.md`.
