; Inno Setup script for ThumbForge
; Build: ISCC.exe installer.iss   (expects dist\ThumbForge\ from PyInstaller)

#define MyAppName "ThumbForge"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Sam Web Business Services (SWBS)"
#define MyAppExeName "ThumbForge.exe"

[Setup]
AppId={{3D7A9B21-64E2-4C58-9F1A-52B8C6D4E7A3}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename=ThumbForge-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
MinVersion=10.0

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[InstallDelete]
; Une seule icône Bureau : le Bureau public. On retire un éventuel raccourci personnel.
Type: files; Name: "{userdesktop}\{#MyAppName}.lnk"

[Files]
Source: "dist\ThumbForge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\Désinstaller {#MyAppName}"; Filename: "{uninstallexe}"
; Une seule icône sur le Bureau : Bureau public (visible par tous les utilisateurs).
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Lancer {#MyAppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
Type: files; Name: "{userdesktop}\{#MyAppName}.lnk"
