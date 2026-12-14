# iOS GPS Simulate Location Script

一鍵腳本，自動透過 `pymobiledevice3` 在 iOS 17+ 裝置上模擬 GPS 位置（適用 **Windows** / macOS + USB 連線）。

> ⚠️ **免責聲明**
> 本工具僅供開發測試使用（如測試地理圍欄功能、App 定位邏輯等）。
> 請勿用於違反 App 服務條款或法律規範的用途，使用者需自行承擔相關風險與責任。

---

## Windows 快速開始（建議）

不需要安裝 Python、不需要輸入指令，也不需要系統管理員權限。

### 開始前準備

- Windows 10（2004 以上）或 Windows 11，64 位元，並已連上網路
- iPhone（iOS 17.4 以上）。iOS 17.0 ~ 17.3 請看[從原始碼執行](#從原始碼執行windows)
- 可以**傳輸資料**的 USB 線（有些線只能充電）

### 步驟 1：下載並安裝

1. 到 [Releases](https://github.com/denny90131/iOS_Simulator_Postion/releases/latest) 下載 `iOS-GPS-Simulator-Setup-<版本>.exe`
2. 雙擊執行，按「安裝」到完成
3. 若出現藍色的「Windows 已保護您的電腦」，點「其他資訊」→「仍要執行」（安裝檔沒有購買數位簽章，所以會出現這個提醒）

安裝後桌面會多出兩個圖示：

| 圖示 | 用途 |
|---|---|
| **iPhone 定位模擬** | 修改定位 |
| **iPhone 定位模擬（恢復真實定位）** | 恢復真實定位 |

### 步驟 2：接上 iPhone

1. 用 USB 線把 iPhone 直接接到電腦（不要經過 USB Hub）
2. **解鎖 iPhone**，停在主畫面

### 步驟 3：輸入地點

雙擊桌面的 **iPhone 定位模擬**，輸入地點後按 Enter，例如 `台北101`，或座標 `25.033964,121.564468`。

### 步驟 4：第一次使用，跟著畫面提示操作

程式會逐項檢查，缺什麼就提示什麼。做過一次之後，通常就會直接全部通過：

| 畫面提示 | 你要做的事 |
|---|---|
| 尚未安裝 Apple Devices，要現在安裝嗎？ | 按 Enter 同意。這是 Apple 官方程式，電腦要有它才能連接 iPhone；詢問是否同意條款時輸入 `Y` |
| 請用 USB 線接上 iPhone 並解鎖螢幕 | 解鎖 iPhone。已經接上的話，**拔掉重新接一次** |
| 在「信任這部電腦？」點選「信任」 | 在 iPhone 點「信任」並輸入密碼 |
| iPhone 尚未開啟開發者模式 | 照[開啟開發者模式](#開啟開發者模式)操作，完成後重新執行程式 |

全部通過時會看到：

```text
✅ Apple 連線服務正常
✅ 已連接 iPhone
✅ iPhone 已信任這部電腦
✅ 開發者模式已開啟
```

### 步驟 5：確認定位

出現 `Press ENTER to exit>` 就代表**定位已經生效**，打開 iPhone 的「地圖」確認位置。

> ⚠️ **使用期間不要按 Enter、不要關閉視窗、不要拔線**，否則連線會中斷，定位可能恢復。

### 步驟 6：結束並恢復真實定位

1. 回到程式視窗按 Enter 結束
2. 若 iPhone 仍停在模擬位置，雙擊桌面的 **iPhone 定位模擬（恢復真實定位）**

### 開啟開發者模式

1. iPhone 進入「設定 → 隱私權與安全性」，滑到最下方點「開發者模式」
2. 打開開關，依畫面重新開機
3. 開機解鎖後會再詢問一次，點「開啟」並輸入密碼

找不到「開發者模式」選項時，保持 iPhone 接著電腦並執行一次本程式，程式會讓選項出現。接著把「設定」App 完全關閉再重新打開。

---

## 從原始碼執行（Windows）

適合開發者，或 iOS 17.0 ~ 17.3 的使用者。需要 Python 3.15.3（舊版有重大資安漏洞修補，請勿使用較舊版本）。

```powershell
git clone https://github.com/denny90131/iOS_Simulator_Postion.git
cd iOS_Simulator_Postion
```

還沒裝 Python 的話，以系統管理員身分開啟 PowerShell，執行一鍵安裝：

```powershell
powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
```

接著執行：

```powershell
.\simulate_location.bat                                  # 互動輸入
.\simulate_location.bat 台北101                          # 地址 / 地點名稱
.\simulate_location.bat --address "台南市中西區中正路1號"
.\simulate_location.bat 22.98667112038 120.233674915616  # 緯度 經度
.\simulate_location.bat --clear                          # 恢復真實定位
```

- 一般權限即可執行。**iOS 17.0 ~ 17.3 請以系統管理員身分執行**，程式會改用 tunneld 建立通道。
- 查無地點時會請你重新輸入。查不到精確門牌時，會使用路段位置並標示「近似位置」。
- 執行後會印出找到的完整地點名稱，請確認縣市是否正確。國外地點建議直接輸入座標。

---

## macOS

需要 Python 3.15.3、USB 線，以及已開啟[開發者模式](#開啟開發者模式)並信任電腦的 iPhone（iOS 17 以上）。

```bash
git clone https://github.com/denny90131/iOS_Simulator_Postion.git
cd iOS_Simulator_Postion
pip install pymobiledevice3
```

```bash
python3 simulate_location.py 台北101
python3 simulate_location.py 22.98667112038 120.233674915616
```

原本的 shell 腳本仍可使用：

```bash
chmod +x simulate_location.sh
./simulate_location.sh 22.98667112038 120.233674915616
```

清除模擬位置：

```bash
python3 simulate_location.py --clear
```

---

## 腳本執行流程

1. 若輸入的是地址，先透過 OpenStreetMap Nominatim（備援 Photon）轉成經緯度；查無地點會請使用者重新輸入
2. 檢查 Python 與 `pymobiledevice3`，缺少時自動安裝
3. Windows：依序檢查 Apple Devices、USB 連線、信任狀態與開發者模式，缺少時提示並等待
4. 建立 USB 通道並設定模擬位置
   - Windows 一般權限：由 `pymobiledevice3` 自行建立通道；失敗時會掛載開發者映像檔並重試一次
   - Windows 系統管理員 / macOS：在背景啟動 `tunneld`，取得 RSD 位址後設定（最長等待 30 秒，可用 `--timeout` 調整）
5. 按下 `Enter` 結束連線，並關閉背景程式

---

## 常見問題

| 狀況 | 解決方法 |
|---|---|
| 一直顯示「請用 USB 線接上 iPhone」 | 解鎖 iPhone 後拔掉重接 → 改接電腦本身的 USB 孔 → 換一條可傳輸資料的線 → 重新啟動電腦 |
| iPhone 沒有跳出「信任這部電腦？」 | 解鎖後重新接線。仍沒有的話，到「設定 → 一般 → 移轉或重置 iPhone → 重置 → 重置定位服務與隱私權」後再接一次（其他 App 的定位與隱私權授權也會一併重設） |
| Apple Devices 無法安裝 | 公司電腦可能封鎖 Microsoft Store，請洽 IT 人員，或改從 Apple 官網安裝 iTunes |
| 「Apple Devices 沒有正常啟動」 | 從開始功能表手動開啟 Apple Devices，或重新啟動電腦 |
| 「操作失敗」 | 保持 iPhone 解鎖並確認電腦有網路；仍失敗就重新開機 iPhone 再試 |
| 查無此地點 | 加上縣市重新輸入，例如「台南市中西區中正路1號」，或直接輸入座標 |
| 定位沒有恢復 | 執行「恢復真實定位」；仍未恢復就重新開機 iPhone |
| `< was unexpected at this time.` | v1.2.0 以前的 `.bat` 在繁中 Windows 的問題，請更新到 v1.3.0 |
| 找不到 Python（從原始碼執行） | 執行 `install_windows.ps1`，或安裝 Python 3.15.3 並勾選「Add python.exe to PATH」 |
| 無法取得 RSD 位址（系統管理員 / macOS） | 確認 iPhone 已解鎖、信任電腦並開啟開發者模式，再重新接線 |

---

## 常用座標參考

| 地點 | 緯度 | 經度 |
|---|---|---|
| 台北 101 | 25.033964 | 121.564468 |
| 台南市區 | 22.98667 | 120.23367 |

---

## 注意事項

- 僅支援 USB 連線
- 一次只接一支 iPhone
- 模擬位置期間請保持 USB 連接並開著程式視窗

---

## 開發

```bash
python -m unittest discover -s tests -v
```

建置 Windows 安裝檔（需要 Python 與 [Inno Setup 6](https://jrsoftware.org/isinfo.php)），結果會輸出到 `dist\`：

```powershell
winget install JRSoftware.InnoSetup
powershell -ExecutionPolicy Bypass -File .\packaging\build.ps1
```

---

## License

MIT

Windows 安裝檔另外包含 Python 與 `pymobiledevice3`（GPL-3.0）等第三方軟體，各自依其授權條款散布，詳見 [THIRD_PARTY_NOTICES.txt](packaging/THIRD_PARTY_NOTICES.txt)。
