# Mejoras futuras sugeridas para NEON PC CONTROL

Lista ordenada por valor práctico. Nada de esto está implementado hoy; el proyecto actual funciona con datos y comandos reales.

## 1. Seguridad y emparejamiento
- HTTPS/WSS local con certificado autofirmado importado en el móvil (el tráfico ya es local, pero cifrado).
- PIN con caducidad y regeneración automática tras cada vinculación.
- Lista blanca de dispositivos por IP/MAC y registro de intentos fallidos en la app.
- Emparejamiento por código QR para no escribir IP/PIN a mano.

## 2. Monitoreo de hardware
- ✅ **HECHO**: LibreHardwareMonitor incluido en `vendor\LibreHardwareMonitor` + `instalar_sensores.bat` (PawnIO, inicio elevado, servidor web local en 8085). El servidor lee `data.json`: temperatura de CPU, potencia y ventiladores; métricas avanzadas de AMD/Intel.
- Soporte multi-GPU con selector de tarjeta en la app.
- ✅ **HECHO**: histórico SQLite de 30 días (CPU/GPU/temp/RAM), gráficos 1 h / 24 h / 7 d y alertas de temperatura/espacio con notificaciones en el móvil.
- Lectura de ventiladores de motherboard (fan headers) cuando el fabricante lo expone.

## 3. Audio
- Control de volumen por aplicación (silenciar/aislar procesos) usando `IAudioSessionManager2`.
- Selección independiente de dispositivo para los roles Multimedia y Comunicaciones.
- Ecualizador y efectos (APO) si el hardware los soporta.
- Atajos rápidos: “silenciar todo”, “volumen 20 %”, “modo noche”.

## 4. Almacenamiento
- Abrir una carpeta concreta (no sólo la raíz de la unidad) desde la app.
- Montar/desmontar unidades extraíbles y expulsar USB de forma segura.
- Alerta de espacio bajo y gráfico de evolución del uso por unidad.
- Información SMART (salud, horas de uso, temperatura) vía WMI.

## 5. Control del PC
- ✅ **HECHO**: apagar / reiniciar / suspender / bloquear desde la app con confirmación por PIN (`/api/system/power`).
- Captura de pantalla remota (JPEG comprimido) y visor en el móvil.
- Control básico de teclado y mouse para presentaciones (modo “remote lite”).
- Ejecutar scripts definidos por el usuario en configuración (sin comandos arbitrarios).

## 6. Conectividad
- Descubrimiento por mDNS (`_neon._tcp.local`) además del UDP actual.
- Soporte de varios teléfonos/tablets simultáneos con permisos por dispositivo.
- Modo “sólo USB” sin abrir ningún puerto LAN (adb reverse ya lo permite).
- Cola de comandos offline y sincronización al reconectar.

## 7. Interfaz Android
- Medidor circular segmentado en todas las pantallas (ya iniciado en CPU/GPU) y animaciones de barrido HUD.
- Widget de Android para CPU/RAM y control de volumen.
- Modo tablet / landscape con panel de dos columnas.
- Temas seleccionables (cian+rosa actual, rojo neón original, verde matrix) y notificaciones de conexión.
- Informes diarios y exportación de métricas.

## 8. Programa Windows
- Instalador MSI y servicio de Windows real (además del inicio con Windows por registry).
- Actualizaciones automáticas desde un repositorio local/controlado por el usuario.
- Registro rotativo, visor de logs en la propia ventana y prueba de conexión integrada.
- Perfiles de rendimiento (intervalo de muestreo, histogramas, limitación de CPU del servidor).

## 9. Calidad y pruebas
- Tests unitarios de hardware simulado y tests de integración en CI.
- Pruebas en equipos con GPU AMD e Intel, y con LibreHardwareMonitor instalado.
- Pruebas de estrés WebSocket (muchos clientes, desconexiones bruscas).

## 10. Extras
- Control por voz desde Android (volumen, mute, apertura de unidad).
- Integración con Tasker/MacroDroid mediante intents y API local.
- Modo “kiosko” para pantallas secundarias con el HUD a pantalla completa.
