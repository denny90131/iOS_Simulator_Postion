# Changelog

## v1.3.0

- 新增 Windows 安裝檔：內含 Python 與所有相依套件，安裝後從桌面圖示即可使用
- Windows 一般權限即可執行，不再需要系統管理員身分（iOS 17.0 ~ 17.3 除外）
- Windows 執行前逐項檢查 Apple Devices、USB 連線、信任狀態與開發者模式，缺少時提示並等待；自動開啟 Apple Devices，未安裝時協助安裝
- 操作失敗時自動掛載開發者映像檔並重試一次
- 設定定位前先說明 `Press ENTER to exit>` 的意義，避免使用者誤按而中斷模擬
- 修正 `simulate_location.bat` 在繁中 Windows（字碼頁 950）出現 `< was unexpected at this time.` 而無法啟動
- 修正 `install_windows.ps1` 在 Windows PowerShell 5.1 因編碼問題無法執行
- 修正 winget 尚無 Python 3.15.3 時安裝中止，改從 python.org 下載官方安裝檔並驗證數位簽章
- README 改為逐步教學，並更新常見問題

## v1.2.0

- 新增地址輸入：直接輸入地址 / 地點名稱（或 `--address`），自動轉成經緯度後修改定位
- 不帶參數進入互動模式；查無此地點時提示並請使用者重新輸入，不會直接結束
- 地址解析使用 OpenStreetMap Nominatim（備援 Photon），免 API key；台灣地址自動加上「台灣」提高命中率，門牌查不到時退而使用路段近似位置並標示
- 新增地址解析、座標格式與重新輸入流程的單元測試

## v1.1.0

- 新增 Windows 支援：跨平台 `simulate_location.py` 與 Windows 啟動器 `simulate_location.bat`
- 新增 Windows 空環境一鍵安裝 `install_windows.ps1`（winget 裝 Python 3.15.3、安裝 pymobiledevice3、檢查 Apple USB 驅動；舊版 Python 有重大資安漏洞，低於 3.15.3 會自動升級）
- Windows 執行前檢查系統管理員權限，並提示安裝 Apple Devices / iTunes USB 驅動程式
- 新增 `--clear` 清除模擬位置、`--timeout` 與 `--no-install` 選項
- 新增座標範圍驗證與 RSD 位址解析的單元測試
- README 新增 Windows 使用方式與常見問題

## v1.0.0

- macOS 一鍵腳本 `simulate_location.sh`，透過 pymobiledevice3 模擬 iOS 17+ GPS 位置
