# 產生 Windows 安裝檔 dist\iOS-GPS-Simulator-Setup-<版本>.exe
# 需求: Python（只用來下載套件）與 Inno Setup 6（winget install JRSoftware.InnoSetup）
# 用法: powershell -ExecutionPolicy Bypass -File .\packaging\build.ps1

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$PythonVersion = "3.15.3"
$PythonSha256 = "7A81E95E5D28752C0A22B3EB6511738CE22749C78D58785BCD41678477B1BE50"

$root = Split-Path $PSScriptRoot -Parent
$build = Join-Path $root "build"
$app = Join-Path $build "app"
$zip = Join-Path $build "python-$PythonVersion-embed-amd64.zip"

if (Test-Path $app) { Remove-Item $app -Recurse -Force }
New-Item -ItemType Directory -Force $app | Out-Null

# 1. 內嵌版 Python（核對雜湊值）
if (-not (Test-Path $zip)) {
    Invoke-WebRequest "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip" `
        -OutFile $zip -UseBasicParsing
}
if ((Get-FileHash $zip -Algorithm SHA256).Hash -ne $PythonSha256) {
    throw "內嵌版 Python 的雜湊值不符，請刪除 $zip 後重試。"
}
Expand-Archive $zip "$app\python"

# 2. 相依套件（版本固定，確保每次打包結果一致）
$tag = ($PythonVersion -split "\.")[0..1] -join "."
py -m pip install --disable-pip-version-check --quiet --no-compile --no-deps `
    --target "$app\python\Lib\site-packages" --platform win_amd64 --implementation cp `
    --python-version $tag --only-binary=:all: -r "$PSScriptRoot\requirements-lock.txt"
if ($LASTEXITCODE -ne 0) { throw "相依套件下載失敗。" }
# pip 產生的命令列捷徑用不到，且內含打包電腦的使用者路徑，不可散布
Remove-Item "$app\python\Lib\site-packages\bin" -Recurse -Force
$pth = "python$($tag -replace '\.', '')"
Set-Content "$app\python\$pth._pth" -Encoding ascii -Value "$pth.zip", ".", "Lib\site-packages", "import site"

# 3. 主程式
Copy-Item "$root\simulate_location.py", "$PSScriptRoot\launcher.bat", "$PSScriptRoot\THIRD_PARTY_NOTICES.txt" $app
& "$app\python\python.exe" -B -m pymobiledevice3 version
if ($LASTEXITCODE -ne 0) { throw "打包後的 pymobiledevice3 無法執行。" }

# 4. 安裝檔
$version = [regex]::Match((Get-Content "$root\simulate_location.py" -Raw -Encoding utf8),
    '__version__ = "([\d.]+)"').Groups[1].Value
$iscc = "$env:LOCALAPPDATA\Programs", ${env:ProgramFiles(x86)}, $env:ProgramFiles |
    ForEach-Object { Join-Path $_ "Inno Setup 6\ISCC.exe" } | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "找不到 Inno Setup 6，請先執行: winget install JRSoftware.InnoSetup" }
& $iscc /Qp "/DAppVersion=$version" "$PSScriptRoot\installer.iss"
if ($LASTEXITCODE -ne 0) { throw "安裝檔編譯失敗。" }
Get-Item "$root\dist\iOS-GPS-Simulator-Setup-$version.exe"
