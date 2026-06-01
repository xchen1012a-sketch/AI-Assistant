@echo off
setlocal
cd /d "%~dp0\..\.."
powershell -ExecutionPolicy Bypass -File scripts\start_backend.ps1 -BindHost 127.0.0.1 -Port 8000 -Reload
endlocal
