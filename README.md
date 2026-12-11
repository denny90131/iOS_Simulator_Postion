# iOS GPS Simulate Location Script

一鍵腳本，自動透過 `pymobiledevice3` 在 iOS 17+ 裝置上模擬 GPS 位置（適用 **Windows** / macOS + USB 連線）。

> ⚠️ **免責聲明**
> 本工具僅供開發測試使用（如測試地理圍欄功能、App 定位邏輯等）。
> 請勿用於違反 App 服務條款或法律規範的用途，使用者需自行承擔相關風險與責任。

---

## 環境需求

- Windows 10 / 11 或 macOS
- Python 3.15.3（目前最新版；舊版有重大資安漏洞修補，請勿使用較舊版本）
- iPhone（iOS 17 / 18.x）
- USB 連接線
- Windows 另外需要 Apple 的 USB 驅動程式：安裝 Microsoft Store 的 **Apple Devices**，或安裝 **iTunes**

---

## 前置條件

- iPhone 已開啟 **開發者模式**
  設定 → 隱私權與安全性 → 開發者模式
- iPhone 透過 **USB** 連接電腦，並點選「信任此電腦」
- iPhone 螢幕保持解鎖狀態
- 已安裝 `pymobiledevice3`（腳本會自動檢查，缺少時自動安裝）：

```bash
pip install pymobiledevice3
```

---

## 安裝

```bash
git clone https://github.com/denny90131/iOS_Simulator_Postion.git
cd iOS_Simulator_Postion
```

---

## 使用方式

### Windows

**空環境（還沒裝 Python）**：以系統管理員身分開啟 PowerShell，先跑一鍵安裝，它會透過 winget 裝 Python 3.15.3（已裝舊版也會自動升級）、安裝 `pymobiledevice3`，並檢查 Apple USB 驅動：

```powershell
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
```

> Apple USB 驅動（Apple Devices / iTunes）和 iPhone 的「信任此電腦」、開發者模式需要使用者本人操作，腳本會在缺少時提示，不會卡住等待。

tunneld 需要建立 TUN 裝置，請先以**系統管理員身分**開啟 PowerShell 或命令提示字元，再執行。

**直接輸入地址 / 地點名稱**（自動轉成經緯度後修改定位）：

```bat
simulate_location.bat 台北101
simulate_location.bat --address "台南市中西區中正路1號"
simulate_location.bat
```

不帶參數會進入互動模式，請你輸入地址；查無此地點時會提示並請你重新輸入，不會直接結束。解析結果會印出完整地點名稱與經緯度，方便確認有沒有找錯地方。台灣門牌地址查不到精確門牌時，會退而使用路段位置並標示「近似位置」。

**輸入經緯度**（原本的方式）：

```bat
simulate_location.bat 22.98667112038 120.233674915616
```

或直接用 Python：

```powershell
py simulate_location.py 22.98667112038 120.233674915616
```

### macOS

```bash
python3 simulate_location.py 台北101
python3 simulate_location.py 22.98667112038 120.233674915616
```

原本的 shell 腳本仍可使用：

```bash
chmod +x simulate_location.sh
./simulate_location.sh 22.98667112038 120.233674915616
```

---

## 清除模擬位置

```bat
simulate_location.bat --clear
```

或：

```bash
python simulate_location.py --clear
```

腳本執行完成後也會印出對應的手動指令，格式如下：

```bash
python -m pymobiledevice3 developer dvt simulate-location clear --rsd <IPv6位址> <Port>
```

---

## 腳本執行流程

1. 若輸入的是地址，先透過 OpenStreetMap Nominatim（備援 Photon）轉成經緯度；查無地點會請使用者重新輸入
2. 檢查 Python 與 `pymobiledevice3`，缺少時自動安裝
3. 在背景啟動 `tunneld`，建立 USB 通道（Windows 需系統管理員權限，macOS 透過 `sudo`）
4. 自動輪詢並擷取 **RSD IPv6 位址與 Port**（最長等待 30 秒，可用 `--timeout` 調整）
5. 自動帶入 `simulate-location set` 指令，設定模擬位置
6. 按下 `Enter` 結束時自動關閉 tunneld，避免殘留背景程序

---

## 常見問題

| 錯誤訊息 | 原因 | 解決方法 |
|---|---|---|
| `Windows 需要系統管理員權限` | tunneld 建立 TUN 裝置需要高權限 | 以系統管理員身分重新開啟 PowerShell / 命令提示字元 |
| 找不到 Python（Windows） | 未安裝 Python 或未加入 PATH | 安裝 Python 3.15.3，並勾選「Add python.exe to PATH」 |
| `Unable to connect to Tunneld` | tunneld 沒有執行 | 確認腳本是否正常啟動 tunneld |
| `QuicProtocolNotSupportedError` | iOS 18.2+ 不支援 QUIC（WiFi） | 改用 USB 連線（腳本預設使用 USB） |
| `DeveloperDiskImage already mounted` | 正常訊息，不影響使用 | 忽略即可 |
| `Waiting user pairing consent` | iPhone 尚未授權此電腦 | 手機畫面點選「信任」 |
| `Failed to start service` | CoreDevice 服務卡死 | 重新開機 iPhone，再重新執行腳本 |
| 查無此地點 | 地址太模糊或拼寫錯誤 | 加上縣市重新輸入，例如「台南市中西區中正路1號」；互動模式會自動請你重輸 |
| 抓不到 RSD 位址（逾時） | iPhone 未連接 USB 或未信任；Windows 也可能是缺 USB 驅動 | 確認 USB 連線與信任狀態；Windows 請安裝 Apple Devices / iTunes 後重試 |

---

## 常用座標參考

| 地點 | 緯度 | 經度 |
|---|---|---|
| 台北 101 | 25.033964 | 121.564468 |
| 台南市區 | 22.98667 | 120.23367 |

---

## 注意事項

- iOS 18.2+ 的 WiFi 隧道已不支援 QUIC，**僅支援 USB 連線**
- 每次重新連接 USB 或重啟 tunneld，RSD 位址都會變動（腳本會自動重新擷取）
- 模擬位置期間請保持 USB 連接；拔除連接線後，位置會恢復正常

---

## 開發

```bash
python -m unittest discover -s tests -v
```

---

## License

MIT
