@echo off
setlocal
echo ============================================
echo  NEON PC CONTROL - Evitar suspension USB
echo ============================================
echo.
net session >nul 2>&1
if errorlevel 1 (
  echo Ejecuta este archivo como administrador.
  pause
  exit /b 1
)

echo Desactivando suspension selectiva de USB...
powercfg /SETACVALUEINDEX SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a9d4-53bb8f07e226 0
powercfg /SETDCVALUEINDEX SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a9d4-53bb8f07e226 0
powercfg /S SCHEME_CURRENT
echo.
echo Listo. Windows ya no suspendera los puertos USB para ahorrar energia.
echo.
echo En el movil, activa ademas:
echo   Opciones de desarrollador - Mantener despierto mientras carga
echo   Opciones de desarrollador - Depuracion USB
echo.
pause
