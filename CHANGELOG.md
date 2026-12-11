# Changelog

## v1.1.0

- 新增 Windows 支援：跨平台 `simulate_location.py` 與 Windows 啟動器 `simulate_location.bat`
- Windows 執行前檢查系統管理員權限，並提示安裝 Apple Devices / iTunes USB 驅動程式
- 新增 `--clear` 清除模擬位置、`--timeout` 與 `--no-install` 選項
- 新增座標範圍驗證與 RSD 位址解析的單元測試
- README 新增 Windows 使用方式與常見問題

## v1.0.0

- macOS 一鍵腳本 `simulate_location.sh`，透過 pymobiledevice3 模擬 iOS 17+ GPS 位置
