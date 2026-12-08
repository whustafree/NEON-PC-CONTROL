@echo off
setlocal
cd /d "%~dp0.."
echo ============================================
echo  NEON PC CONTROL - Conexion por USB
echo ============================================
echo.
echo Requisitos en el movil:
echo  1. Opciones de desarrollador activadas
echo  2. Depuracion USB activada y autorizada
echo  3. Cable USB conectado al PC
echo.

set ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe
if not exist "%ADB%" set ADB=adb

"%ADB%" devices
echo.
"%ADB%" get-state >nul 2>&1
if errorlevel 1 (
  echo No hay un dispositivo Android autorizado. Revisa el cable y la depuracion USB.
  pause
  exit /b 1
)

echo Redirigiendo el puerto 8765 del movil al PC por USB...
"%ADB%" reverse tcp:8765 tcp:8765
if errorlevel 1 (
  echo No se pudo crear la redireccion adb reverse.
  pause
  exit /b 1
)

echo.
echo Redirecciones activas:
"%ADB%" reverse --list
echo.
powershell.exe -NoProfile -Command "$c = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue; if ($c) { 'Servidor NEON detectado en el PC: OK' } else { 'AVISO: el servidor NEON no esta escuchando en 8765. Inicialo antes de conectar el movil.' }"
echo.
echo En la app: Ajustes - "Usar USB (127.0.0.1)".
echo Si ya estabas emparejado por Wi-Fi, no necesitas volver a introducir el PIN.
echo.
pause
