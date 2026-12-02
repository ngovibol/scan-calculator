#define AppName "Excel Name Checker"
#define AppVersion "1.0.0"

[Setup]
AppId={{C79E84D8-26C3-4A89-BC6F-BEF438E92573}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Excel Name Checker
DefaultDirName={autopf}\Excel Name Checker
UsePreviousAppDir=no
DefaultGroupName=Excel Name Checker
DisableProgramGroupPage=yes
PrivilegesRequired=admin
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
