# Rediseño UI/UX — NEON PC CONTROL (Windows)

Fecha: 01-12-2026. Archivo principal: `neon_server\gui.py` (entero, no fragmentos).

## Concepto

Interfaz de escritorio premium inspirada en macOS Sequoia / Tahoe y en la referencia visual
proporcionada por el usuario (dashboard de monitorización con luces de ventana, sidebar de
secciones, medidores circulares, gráficos y tarjetas). Se mantiene **toda la lógica existente**
(servidor, PIN, métricas, audio, dispositivos, bandeja, inicio automático, unidades, apagado
programado, registro y configuración). No se cambió ninguna API ni se sustituyeron datos reales
por simulados.

La barra lateral tiene grupos **MONITORIZACIÓN** (Dashboard, CPU, Memoria, GPU, Discos,
Temperatura, Conexión, **Histórico**) y **SISTEMA** (Audio, Ajustes, Dispositivos, Registro).
Las entradas de monitorización desplazan el Dashboard hasta la tarjeta correspondiente; las de
sistema cambian de sección. Las tarjetas usan medidores circulares construidos con Canvas (`Gauge`)
alimentados por las métricas reales del servidor.

**Histórico (nuevo):** pestaña con rangos de 1 h, 24 h y 7 días y gráfica de CPU, GPU, RAM y
temperatura desde `history.db`, con leyenda y último valor de cada serie. Los datos se leen en un
hilo secundario y se entregan por `_enqueue` al hilo de Tkinter, sin bloquear la interfaz.

**Corrección visual posterior:** se eliminó por completo la tira de pestañas de `ttk.Notebook`
(mostraba Estado/Ajustes/Dispositivos/Registro duplicados y aspecto de "burbujas" blancas).
Se sustituyó por `TabHost`, un contenedor propio con la misma API (`add/select/index/tabs/bind`)
que solo muestra la sección activa. También se retiró el doble fondo redondeado de las tarjetas:
ahora son `tk.Frame` limpios con borde sutil, sin sombra ni efecto Windows XP.

**Formato único en todas las secciones:** cada sección usa la misma cabecera de página (título
grande + subtítulo), las mismas tarjetas con etiqueta en mayúsculas, interruptores tipo macOS
(`Switch`) y deslizadores planos con su valor a la derecha. Tablas, desplazamientos y desplegables
comparten un único estilo (`_apply_ttk_style`). Ajustes se organiza en una rejilla de 2 columnas.

**Discos:** muestra todas las unidades con barra de uso y porcentaje libre (color por nivel), no
solo la más llena.

**Audio:** tarjeta propia en el Dashboard con las salidas activas (pulsar cambia la salida
predeterminada), volumen real y silenciar. Se enlaza con la entrada "Audio" del menú lateral.
Las acciones llaman a `audio_ctl` mediante el controlador (`set_audio_volume`, `set_audio_mute`,
`set_audio_device`).

## Paleta

| Uso | Color |
|---|---|
| Fondo | `#0B0D12` |
| Sidebar | `#141720` |
| Tarjetas | `#1A1F2B` |
| Bordes | blanco con baja opacidad (`#2C313D`) |
| Acento | `#0A84FF` |
| Éxito | `#30D158` |
| Error | `#FF453A` |
| Texto | `#F5F5F7` |
| Texto secundario | `#989BA5` |

Temas: **Oscuro** (macOS), **Claro** (macOS) y **NEON verde** (mismo oscuro con acento verde).
Tipografía: Segoe UI / Consolas, equivalentes Windows de SF Pro / SF Mono.

## Estructura

- **Barra superior**: logotipo NEON en pastilla redondeada, nombre del producto, versión,
  indicadores de servidor y conexión en tiempo real, botón de ajustes y botón para contraer/expandir
  la barra lateral.
- **Sidebar translúcida**: Dashboard / Ajustes / Dispositivos / Registro con iconos, elemento activo
  resaltado y transición breve al cambiar de sección. Se puede contraer.
- **Dashboard** en tarjetas independientes con esquinas de 14 px y borde sutil:
  1. Estado del servidor (IP, puerto, clientes, estado).
  2. PIN de emparejamiento con mostrar/ocultar y copiar.
  3. CPU / GPU / RAM con valor grande, barra y gráfico en vivo (sparkline real del colector).
  4. Temperaturas con color dinámico (verde → ámbar → rojo).
  5. Equipo y conexión (nombre del PC, USB/Wi-Fi, último dispositivo).
  6. Centro de acciones agrupado en Conexión / Sistema / Audio / Energía, con iconos y etiquetas.
- **Toasts** discretos abajo a la derecha al confirmar acciones.
- Tarjetas redondeadas dibujadas con `Canvas` (`RoundedFrame`), sin romper la API de `pack()`.

## Conservación funcional

- Se mantuvieron las firmas y claves usadas por las pruebas (`notebook`, `vars`, `bars`, `cards`,
  `_pin_label`, `_poll`, `_apply_theme`, `_refresh_log`, `_export_report`, etc.).
- Los resultados de hilos secundarios siguen entregándose por `_ui_queue` al hilo de Tkinter.
- `tests\test_windows_gui.py` sigue pasando al 100 % (11/11).

## Verificación

- `py_compile` correcto.
- 11/11 pruebas automáticas de la ventana, incluido cambio de tema y persistencia de geometría.
- Medición de la ventana: contenido requerido ~687×434 px dentro de 1040×780; sin desbordamiento.
- `.exe` y Setup recompilados y copiados a `Escritorio\NEON PC CONTROL - Instalador`.
