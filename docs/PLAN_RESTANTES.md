# Plan de funciones restantes (ECC)

## Contrato de API (fuente de verdad)

Autenticación: `Authorization: Bearer <token>` en todas las rutas nuevas.

1. `GET /api/screenshot` → `200 image/jpeg` (pantalla principal del PC). Errores: 401/500 JSON.
2. `POST /api/input` body:
   - `{"type":"move","x":0.0..1.0,"y":0.0..1.0}`
   - `{"type":"click","button":"left"|"right"}`
   - `{"type":"key","key":"up"|"down"|"left"|"right"|"space"|"escape"|"pageup"|"pagedown"|"home"|"end"|"enter"}`
   Respuesta `{"ok": true, "action": "..."}`; 400 si tipo/key inválidos.
   Implementación con `ctypes` (sin dependencias nuevas).
3. Ninguna ruta nueva modifica PIN/token ni configuración.

## Reparto

- **Servidor** (`neon_server/remote.py`, `neon_server/app.py`, `tests/test_remote.py`): subagente A.
- **Android** (`neon_android/.../RemoteScreen.kt`, `NeonScreen.kt`, `AppNavigation.kt`, `ApiClient.kt`): subagente B.
- **Windows** (`neon_server/gui.py`): modo kiosco y actualización local (yo).
- Integración final, build de APK/.exe, pruebas y documentación: yo.

## Progreso

- Servidor: `neon_server\remote.py` y rutas `/api/screenshot`, `/api/input` añadidas; 8/8 tests de contrato.
- Windows: modo kiosco (pantalla completa, monitor secundario si existe) y búsqueda de
  actualización local (`version.txt` en la carpeta del instalador); 13/13 tests de la ventana.
- Android: `RemoteScreen` con visor de `/api/screenshot`, pad de movimiento/click y 11 teclas;
  BUILD SUCCESSFUL. Registrada en `NeonScreen.all`, navegación y TopAppBar.
- Integración final: `test_remote.py` 8/8, `test_windows_gui.py` 13/13, `integration_test.py`
  19/19 sin tocar el token real; `/api/screenshot` devuelve JPEG válido (200, 158 KB).
- Entregables recompilados: .exe, Setup (con version.txt) y APK en `build\` y escritorio, hashes
  coincidentes. El móvil no estaba conectado al instalar la APK; instalar desde la carpeta.

## Criterios de aceptación

- Servidor: 19/19 integración existente + nuevos tests de contrato.
- Android: BUILD SUCCESSFUL; pantalla nueva con visor y pad táctil.
- Windows: 11/11 pruebas; interruptores sin romper secciones.
- Entregables: .exe, Setup y APK en escritorio con hashes coincidentes.
