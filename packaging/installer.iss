; 由 build.ps1 呼叫，請勿直接編譯
#define AppName "iPhone 定位模擬"

[Setup]
AppId={{8C0B7E52-6B0C-4C57-9E0B-4A1D6B2F7C31}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisherURL=https://github.com/denny90131/iOS_Simulator_Postion
DefaultDirName={localappdata}\Programs\iOS-GPS-Simulator
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableDirPage=yes
; 只安裝到目前使用者，不需要系統管理員權限
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0.19041
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
OutputDir=..\dist
OutputBaseFilename=iOS-GPS-Simulator-Setup-{#AppVersion}

[Languages]
Name: "cht"; MessagesFile: "ChineseTraditional.isl"

[InstallDelete]
; 升級時先清掉舊版套件，避免新舊檔案混用
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "..\build\app\*"; DestDir: "{app}"; Excludes: "__pycache__"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\launcher.bat"; WorkingDir: "{app}"; IconFilename: "{sys}\imageres.dll"; IconIndex: 170
Name: "{autodesktop}\{#AppName}（恢復真實定位）"; Filename: "{app}\launcher.bat"; Parameters: "--clear"; WorkingDir: "{app}"; IconFilename: "{sys}\imageres.dll"; IconIndex: 170
Name: "{group}\{#AppName}"; Filename: "{app}\launcher.bat"; WorkingDir: "{app}"
Name: "{group}\{#AppName}（恢復真實定位）"; Filename: "{app}\launcher.bat"; Parameters: "--clear"; WorkingDir: "{app}"
Name: "{group}\解除安裝"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\launcher.bat"; Description: "立即開始使用（請先用 USB 接上 iPhone）"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
