# Limitaciones reales de hardware y alternativas

El servidor **nunca inventa datos**: si Windows o el hardware no expone un valor, envía `null` y la app muestra `N/D`.

| Dato | Situación | Alternativa / solución |
|---|---|---|
| Temperatura de CPU | Windows no expone una API universal. | Ejecuta **`instalar_sensores.bat`** como administrador: instala PawnIO, deja LibreHardwareMonitor incluido en `vendor\` con servidor web local y lo registra con privilegios elevados. El servidor lee `http://127.0.0.1:8085/data.json`. Sin hacerlo se muestra `N/D`. |
| Consumo eléctrico de CPU | No hay contador de potencia en la mayoría de CPUs de escritorio. | Con el instalador anterior se lee `CPU Package Power`. Sin él: `N/D`. |
| GPU NVIDIA | Completo: nombre, uso, temperatura, VRAM usada/total, reloj, ventilador y potencia vía `nvidia-smi`. | Funciona con drivers NVIDIA estándar. |
| GPU AMD / Intel | WMI da modelo y VRAM total; el resto depende del fabricante. | Con `instalar_sensores.bat` se leen uso, temperatura, reloj, ventilador y potencia desde LibreHardwareMonitor. Sin él se muestra modelo + aviso. |
| Velocidad de ventiladores | Muchas GPUs no reportan RPM. | Con LHM o nvidia-smi cuando está disponible; si no, `N/D`. |
| Tipo de unidad | Se obtiene de `Get-PhysicalDisk.MediaType`. En discos sin metadatos se muestra “Fijo” o el bus (NVMe/SATA/USB). | El modelo del disco también se envía. |
| Cambio de dispositivo de audio | Windows 10/11 mediante `IPolicyConfig::SetDefaultEndpoint` (rol Multimedia). | Si Windows bloquea el cambio, el servidor devuelve error real a la app. No se simula. |
| Emparejamiento | PIN de 6 dígitos + token Bearer aleatorio de 32 bytes. | Sin servidores externos. Cambia el PIN con `--reset-pin`. |
| Wi-Fi local | Requiere que PC y móvil estén en la misma red; la app también permite escribir la IP manualmente. | Reglas de firewall en `docs/INSTALACION.md`. |

## Seguridad

- El token se guarda en `%APPDATA%\NEON PC Control\config.json` y en el teléfono.
- El PIN caduca tras 5 intentos fallidos (bloqueo de 30 s).
- Sólo se aceptan comandos de apertura de unidades con formato `X:\` y existentes en el PC.
- Todo el tráfico es local; no hay dependencias de pago ni nube.
