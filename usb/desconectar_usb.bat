@echo off
setlocal
set ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe
if not exist "%ADB%" set ADB=adb
echo Eliminando redireccion USB del puerto 8765...
"%ADB%" reverse --remove tcp:8765 2>nul
"%ADB%" reverse --list 2>nul
echo.
pause
