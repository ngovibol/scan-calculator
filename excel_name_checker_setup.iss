#define AppName "Excel Name Checker"
#define AppVersion "1.0.0"

[Setup]
AppId={{4AF69925-01F6-43EE-85B8-8E364B87EDB7}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Excel Name Checker
DefaultDirName={localappdata}\Programs\Excel Name Checker
DefaultGroupName=Excel Name Checker
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist-setup
OutputBaseFilename=ExcelNameChecker-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\ExcelNameChecker.exe
ArchitecturesInstallIn64BitMode=x64

[Tasks]
Name: "desktopicon"; Description: "បង្កើត Shortcut លើ Desktop"; GroupDescription: "ជម្រើសបន្ថែម:"

[Files]
Source: "dist\ExcelNameChecker.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Excel Name Checker"; Filename: "{app}\ExcelNameChecker.exe"
Name: "{autodesktop}\Excel Name Checker"; Filename: "{app}\ExcelNameChecker.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ExcelNameChecker.exe"; Description: "បើក Excel Name Checker"; Flags: postinstall nowait skipifsilent
