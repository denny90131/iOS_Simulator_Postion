# Changelog

## v1.1.0

- 新增 Windows 支援：跨平台 `simulate_location.py` 與 Windows 啟動器 `simulate_location.bat`
- 新增 Windows 空環境一鍵安裝 `install_windows.ps1`（winget 裝 Python 3.15.3、安裝 pymobiledevice3、檢查 Apple USB 驅動；舊版 Python 有重大資安漏洞，低於 3.15.3 會自動升級）
- Windows 執行前檢查系統管理員權限，並提示安裝 Apple Devices / iTunes USB 驅動程式
- 新增 `--clear` 清除模擬位置、`--timeout` 與 `--no-install` 選項
- 新增座標範圍驗證與 RSD 位址解析的單元測試
- README 新增 Windows 使用方式與常見問題

## v1.0.0

- macOS 一鍵腳本 `simulate_location.sh`，透過 pymobiledevice3 模擬 iOS 17+ GPS 位置
