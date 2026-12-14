# iOS GPS 模擬位置 - Windows 空環境一鍵安裝
# 用法（以系統管理員身分開啟 PowerShell）:
#   powershell -ExecutionPolicy Bypass -File .\install_windows.ps1
#
# 會自動處理:
#   1. 檢查 Python 版本，低於 3.15.3 時透過 winget 安裝 / 升級至 3.15.3
#      （舊版 Python 有重大資安漏洞修補，請勿使用 3.15.3 以下版本）
#   2. 安裝 pymobiledevice3
#   3. 檢查 Apple USB 驅動（Apple Devices / iTunes），缺少時提示安裝
# 不會自動處理（需要使用者本人操作）:
#   - iPhone 開啟開發者模式、點選「信任此電腦」
#   - 從 Microsoft Store 安裝 Apple Devices

$ErrorActionPreference = "Stop"
$RequiredPython = [version]"3.15.3"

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

function Get-PythonVersion($Command) {
    if (-not $Command) { return $null }
    $output = & $Command --version 2>&1
    if ("$output" -match "Python (\d+\.\d+\.\d+)") {
        return [version]$Matches[1]
    }
    return $null
}

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
                [Environment]::GetEnvironmentVariable("Path", "User")
}

function Install-PythonFromWeb {
    $installer = Join-Path $env:TEMP "python-$RequiredPython-amd64.exe"
    $ProgressPreference = "SilentlyContinue"
    Invoke-WebRequest "https://www.python.org/ftp/python/$RequiredPython/python-$RequiredPython-amd64.exe" `
        -OutFile $installer -UseBasicParsing
    $signature = Get-AuthenticodeSignature $installer
    if ($signature.Status -ne "Valid" -or
        $signature.SignerCertificate.Subject -notmatch "O=Python Software Foundation") {
        throw "Python 安裝檔的數位簽章無效，已停止安裝。"
    }
    $process = Start-Process $installer -ArgumentList "/passive", "PrependPath=1" -Wait -PassThru
    $global:LASTEXITCODE = $process.ExitCode
}

$python = Get-PythonCommand
$pythonVersion = Get-PythonVersion $python

if (-not $python -or -not $pythonVersion -or $pythonVersion -lt $RequiredPython) {
    if ($pythonVersion) {
        Write-Host "目前 Python 版本為 $pythonVersion，低於 $RequiredPython（舊版有重大資安漏洞），正在升級..."
    } else {
        Write-Host "未偵測到 Python，正在透過 winget 安裝 Python $RequiredPython..."
    }
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "[錯誤] 找不到 winget。請先從 https://www.python.org/downloads/windows/ 安裝 Python $RequiredPython，" -ForegroundColor Red
        Write-Host "       安裝時勾選 'Add python.exe to PATH'，完成後重新執行本腳本。"
        exit 1
    }
    # 先指定精確版本 3.15.3；winget 來源若尚未同步該版本，改從 python.org 下載官方安裝檔
    winget install -e --id Python.Python.3.15 --version 3.15.3 --source winget `
        --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[提示] winget 尚無 $RequiredPython，改從 python.org 下載官方安裝檔..."
        Install-PythonFromWeb
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[錯誤] Python 安裝失敗，請手動安裝 Python $RequiredPython 後重新執行本腳本。" -ForegroundColor Red
        exit 1
    }
    Update-Path
    $python = Get-PythonCommand
    $pythonVersion = Get-PythonVersion $python
    if (-not $python) {
        Write-Host "[提示] Python 已安裝，但目前視窗還抓不到。請關閉 PowerShell，" -ForegroundColor Yellow
        Write-Host "       以系統管理員身分重新開啟後，再執行一次本腳本。"
        exit 1
    }
    if ($pythonVersion -and $pythonVersion -lt $RequiredPython) {
        Write-Host "[警告] 目前 Python 版本為 $pythonVersion，仍低於 $RequiredPython。" -ForegroundColor Yellow
        Write-Host "       請至 https://www.python.org/downloads/windows/ 下載 $RequiredPython 安裝後再繼續。"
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
$appleDevices = Get-AppxPackage AppleInc.AppleDevices
if ($appleService -or $appleDevices) {
    Write-Host "已偵測到 Apple Devices / iTunes。"
} else {
    Write-Host "[提醒] 未偵測到 Apple USB 驅動。請從 Microsoft Store 安裝 'Apple Devices'，" -ForegroundColor Yellow
    Write-Host "       或安裝 iTunes，否則電腦抓不到 iPhone，tunnel 會逾時失敗。"
}

Write-Host ""
Write-Host "安裝完成。接下來："
Write-Host "  1. iPhone 開啟開發者模式（設定 > 隱私權與安全性 > 開發者模式）"
Write-Host "  2. USB 連接 iPhone，點選「信任此電腦」，保持螢幕解鎖"
Write-Host "  3. 執行: .\simulate_location.bat <緯度> <經度>"
