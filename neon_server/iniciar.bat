@echo off
cd /d "%~dp0.."
python -m neon_server.main %*
