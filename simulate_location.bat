@echo off
chcp 65001 >nul
rem iOS GPS 模擬位置 - Windows 啟動器
rem 用法: simulate_location.bat <緯度> <經度>
rem 清除: simulate_location.bat --clear
rem 注意: 請以系統管理員身分執行 PowerShell / 命令提示字元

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

echo [錯誤] 找不到 Python。空環境請先以系統管理員身分執行一鍵安裝:
echo        powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
echo        或手動安裝 Python 3.15.3: https://www.python.org/downloads/windows/
exit /b 1
