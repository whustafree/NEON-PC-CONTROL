# Instalación y conexión paso a paso

## 1. Windows (servidor)

### Opción A: ejecutable (recomendado)
1. Copia `build\NEON-PC-CONTROL.exe` a la carpeta donde quieras dejarlo.
2. Haz doble clic. Se crea el icono neón en la bandeja del sistema.
3. Haz clic derecho sobre el icono → **Abrir panel de emparejamiento**.
   Verás la IP del PC y el PIN de 6 dígitos.

### Opción B: desde código fuente
1. Instala Python 3.12 (https://www.python.org/downloads/).
2. `cd NEON-PC-CONTROL\neon_server`
3. `install.bat` (instala FastAPI, uvicorn, psutil, pycaw, pystray, etc.).
4. `iniciar.bat`
5. Menú de la bandeja → **Abrir panel de emparejamiento**.

### Iniciar con Windows
Icono de bandeja → **Iniciar con Windows** (escribe `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`).
También puedes activarlo desde la app Android: Ajustes → iniciar con Windows.

### Firewall
Si Android no conecta, abre el puerto **8765 TCP** y **8766 UDP** en el firewall de Windows para la red privada:

```powershell
New-NetFirewallRule -DisplayName "NEON PC CONTROL TCP" -Direction Inbound -Protocol TCP -LocalPort 8765 -Action Allow -Profile Private
New-NetFirewallRule -DisplayName "NEON PC CONTROL UDP" -Direction Inbound -Protocol UDP -LocalPort 8766 -Action Allow -Profile Private
```

## 2. Android (app)

1. Instala el APK (`app-debug.apk`) desde `neon_android/app/build/outputs/apk/debug/`.
   En el celular: Ajustes → Seguridad → permitir instalación de fuentes desconocidas para el archivo.
2. Abre **NEON PC CONTROL**.
3. En pantalla **SETTINGS**:
   - Escribe la IP mostrada en el panel del PC (por defecto `192.168.x.x`).
   - Pulsa **Buscar en la red** para detectarlo automáticamente (UDP 8766).
   - Escribe el PIN de 6 dígitos y pulsa **Vincular**.
4. La app guarda el token y conecta por WebSocket. El estado “CONECTADO” aparece arriba.

La app usa HTTP/WS **sin cifrar** porque todo queda dentro de tu Wi-Fi local; no se envía nada a internet.

## 2b. Conexión por USB (sin Wi-Fi)

1. Activa la **depuración USB** en el móvil y conéctalo al PC por cable.
2. Con el servidor NEON ejecutándose, ejecuta en el PC `usb\conectar_usb.bat`.
3. En la app: **SETTINGS → Usar USB (127.0.0.1)**.

La app conecta a `127.0.0.1:8765` y `adb reverse` redirige ese puerto al servidor del PC por el cable.
Si ya habías emparejado por Wi-Fi, el token se conserva (no repitas el PIN). El descubrimiento UDP no aplica por USB, por eso la IP se fija automáticamente. Para volver a Wi-Fi, vuelve a introducir la IP del PC en SETTINGS. Más detalles en `usb\README.md`.

## 3. Uso diario

- **DASHBOARD**: resumen en vivo (CPU, GPU, RAM, discos), control rápido de volumen.
- **CPU / GPU**: gráficas animadas con datos reales cada segundo.
- **AUDIO**: toca una tarjeta para cambiar la salida; desliza el volumen; botón de mute.
- **STORAGE**: toca una unidad para abrirla en el Explorador del PC.
- **SYSTEM**: información general y estado de conexión.
- **SETTINGS**: IP, PIN, reconexión, frecuencia de actualización.

## 4. Cambiar el PIN

- Bandeja → (reiniciar con `--reset-pin`) o desde línea de comandos:
  `python -m neon_server.main --reset-pin`
- El token se renueva cada vez que vinculas; un dispositivo antiguo deja de tener acceso.
