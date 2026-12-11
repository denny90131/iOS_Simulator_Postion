# iOS GPS 模擬位置 - Windows 空環境一鍵安裝
# 用法（以系統管理員身分開啟 PowerShell）:
#   powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
#
# 會自動處理:
#   1. 檢查 / 安裝 Python 3.12（透過 winget）
#   2. 安裝 pymobiledevice3
#   3. 檢查 Apple USB 驅動（Apple Devices / iTunes），缺少時提示安裝
# 不會自動處理（需要使用者本人操作）:
#   - iPhone 開啟開發者模式、點選「信任此電腦」
#   - 從 Microsoft Store 安裝 Apple Devices

$ErrorActionPreference = "Stop"

function Test-Admin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-Admin)) {
    Write-Host "[錯誤] 請以系統管理員身分重新開啟 PowerShell 後再執行。" -ForegroundColor Red
    exit 1
}

function Get-PythonCommand {
    if (Get-Command py -ErrorAction SilentlyContinue) { return "py" }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        # 排除 Microsoft Store 的 python 假捷徑
        $version = & python --version 2>&1
        if ($LASTEXITCODE -eq 0 -and "$version" -match "Python 3") { return "python" }
    }
    return $null
}

$python = Get-PythonCommand
if (-not $python) {
    Write-Host "未偵測到 Python，正在透過 winget 安裝 Python 3.12..."
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "[錯誤] 找不到 winget。請先從 https://www.python.org/downloads/windows/ 安裝 Python 3.10+，" -ForegroundColor Red
        Write-Host "       安裝時勾選 'Add python.exe to PATH'，完成後重新執行本腳本。"
        exit 1
    }
    winget install -e --id Python.Python.3.12 --source winget `
        --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[錯誤] Python 安裝失敗，請手動安裝後重新執行本腳本。" -ForegroundColor Red
        exit 1
    }
    # 重新整理目前視窗的 PATH，讓剛安裝的 Python 立即可用
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
    $python = Get-PythonCommand
    if (-not $python) {
        Write-Host "[提示] Python 已安裝，但目前視窗還抓不到。請關閉 PowerShell，" -ForegroundColor Yellow
        Write-Host "       以系統管理員身分重新開啟後，再執行一次本腳本。"
        exit 1
    }
}

Write-Host "使用 Python: $(& $python --version)"

Write-Host "正在安裝 / 更新 pymobiledevice3（首次安裝可能需要幾分鐘）..."
& $python -m pip install --user --upgrade pymobiledevice3
if ($LASTEXITCODE -ne 0) {
    Write-Host "[錯誤] pymobiledevice3 安裝失敗，請確認網路後重試。" -ForegroundColor Red
    exit 1
}

$appleService = Get-Service -Name "Apple Mobile Device Service" -ErrorAction SilentlyContinue
if ($appleService) {
    Write-Host "已偵測到 Apple Mobile Device Service（USB 驅動正常）。"
} else {
    Write-Host "[提醒] 未偵測到 Apple USB 驅動。請從 Microsoft Store 安裝 'Apple Devices'，" -ForegroundColor Yellow
    Write-Host "       或安裝 iTunes，否則電腦抓不到 iPhone，tunnel 會逾時失敗。"
}

Write-Host ""
Write-Host "安裝完成。接下來："
Write-Host "  1. iPhone 開啟開發者模式（設定 > 隱私權與安全性 > 開發者模式）"
Write-Host "  2. USB 連接 iPhone，點選「信任此電腦」，保持螢幕解鎖"
Write-Host "  3. 執行: .\simulate_location.bat <緯度> <經度>"
