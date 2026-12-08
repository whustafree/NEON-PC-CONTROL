@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo  NEON PC CONTROL - Sensores avanzados (LHM)
echo ============================================
echo.
net session >nul 2>&1
if errorlevel 1 (
  echo Este instalador necesita permisos de administrador.
  echo Cierra esta ventana, pulsa clic derecho sobre el archivo y elige
  echo "Ejecutar como administrador".
  pause
  exit /b 1
)

set LHM=%~dp0vendor\LibreHardwareMonitor\LibreHardwareMonitor.exe
if not exist "%LHM%" (
  echo No se encuentra LibreHardwareMonitor en vendor\LibreHardwareMonitor\
  pause
  exit /b 1
)

echo [1/3] Instalando controlador PawnIO (necesario para sensores de CPU)...
winget list --id namazso.PawnIO >nul 2>&1
if errorlevel 1 (
  winget install --id namazso.PawnIO --exact --silent --accept-package-agreements --accept-source-agreements
) else (
  echo PawnIO ya esta instalado.
)

echo [2/3] Registrando inicio automatico elevado de LibreHardwareMonitor...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ^
  "$a = New-ScheduledTaskAction -Execute '%LHM%';" ^
  "$t = New-ScheduledTaskTrigger -AtLogOn;" ^
  "$p = New-ScheduledTaskPrincipal -UserId ('%USERDOMAIN%' + '\' + '%USERNAME%') -RunLevel Highest;" ^
  "Register-ScheduledTask -TaskName 'NEON-LHM' -Action $a -Trigger $t -Principal $p -Force | Out-Null"

echo [3/3] Iniciando LibreHardwareMonitor en segundo plano...
start "" "%LHM%"

echo.
echo Listo. LibreHardwareMonitor se iniciara con Windows con permisos elevados
echo y expondra los sensores en http://127.0.0.1:8085/data.json
echo El servidor NEON los detectara automaticamente (temperatura de CPU,
echo potencia y ventiladores, y metricas avanzadas de AMD/Intel).
echo.
pause
