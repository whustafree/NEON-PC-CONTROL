@echo off
setlocal
cd /d "%~dp0.."
set PY=C:\Users\whustaf\AppData\Local\Programs\Python\Python312\python.exe
if not exist "%PY%" set PY=python

"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "NEON-PC-CONTROL-Setup" ^
  --icon "build\neon.ico" ^
  --add-data "build\NEON-PC-CONTROL.exe;assets" ^
  --add-data "build\NEON-PC-CONTROL.apk;assets" ^
  --add-data "vendor\LibreHardwareMonitor;assets\LibreHardwareMonitor" ^
  --add-data "usb;assets\usb" ^
  --add-data "docs;assets\docs" ^
  --add-data "instalar_sensores.bat;assets" ^
  --add-data "README.md;assets" ^
  --hidden-import=comtypes.client ^
  --hidden-import=tkinter ^
  installer\installer.py

move /Y "dist\NEON-PC-CONTROL-Setup.exe" "build\NEON-PC-CONTROL-Setup.exe" >nul
echo.
echo Instalador generado: build\NEON-PC-CONTROL-Setup.exe
pause
