@echo off
chcp 65001 >nul
rem iOS GPS location simulator - Windows launcher
rem Usage: simulate_location.bat LATITUDE LONGITUDE  (or an address / place name)
rem Clear: simulate_location.bat --clear
rem Run from an elevated (Administrator) PowerShell / Command Prompt.
rem Keep this file ASCII-only: cmd misparses UTF-8 text when started under code page 950.

setlocal
set "SCRIPT_DIR=%~dp0"

where py >nul 2>nul
if %ERRORLEVEL%==0 (
    py "%SCRIPT_DIR%simulate_location.py" %*
    exit /b %ERRORLEVEL%
)

where python >nul 2>nul
if %ERRORLEVEL%==0 (
    python "%SCRIPT_DIR%simulate_location.py" %*
    exit /b %ERRORLEVEL%
)

echo [ERROR] Python not found. Run the installer first from an elevated PowerShell:
echo        powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
echo        or install Python 3.15.3 manually: https://www.python.org/downloads/windows/
exit /b 1
