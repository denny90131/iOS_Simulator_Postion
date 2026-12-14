@echo off
rem Launcher used by the installed package. Keep this file ASCII-only (see simulate_location.bat).
chcp 65001 >nul
"%~dp0python\python.exe" "%~dp0simulate_location.py" %*
echo.
pause
