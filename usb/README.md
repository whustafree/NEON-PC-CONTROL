# Conexión por USB (alternativa al Wi-Fi)

La app puede hablar con el servidor por cable USB usando `adb reverse`.
El móvil conecta a `127.0.0.1:8765`; Android redirige ese puerto al PC por el cable.
**No se necesita Wi-Fi** y la API es exactamente la misma que por red.

## Pasos

1. En el móvil: activa **Opciones de desarrollador** y **Depuración USB**.
2. Conecta el cable al PC y acepta el aviso de “Permitir depuración USB”.
3. En el PC, con el servidor NEON ejecutándose, ejecuta `conectar_usb.bat`.
4. En la app: **SETTINGS → Usar USB (127.0.0.1)**.

Si ya habías emparejado por Wi-Fi, el token se conserva: no vuelvas a introducir el PIN.
Para volver al Wi-Fi, introduce de nuevo la IP del PC en SETTINGS (o usa **Buscar en la red**).
Para quitar la redirección, ejecuta `desconectar_usb.bat`.

## Notas

- `adb reverse` redirige **TCP**; el descubrimiento UDP (botón *Buscar en la red*) no funciona por USB. Por eso el modo USB fija la dirección `127.0.0.1`.
- Necesitas los `platform-tools` de Android SDK (incluidos en este equipo). El script los busca en `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe`.
- Si Windows pide permisos, ejecuta el `.bat` como administrador una vez para instalar el driver USB del dispositivo.
