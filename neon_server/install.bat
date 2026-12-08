@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo  NEON PC CONTROL - Instalacion
echo ============================================
python -m pip install --upgrade pip
python -m pip install -r ..\requirements.txt
if errorlevel 1 (
  echo Error instalando dependencias
  pause
  exit /b 1
)
echo.
echo Instalacion completada.
echo Ejecuta iniciar.bat o: python -m neon_server.main
pause
