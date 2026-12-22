; Inno Setup script. Installs for the current user only, so Windows asks for no permission.
[Setup]
AppId={{7E3B1C52-9A4D-4F0E-8C6B-2D5F1A9E4B73}
AppName=Digital Vibrance
AppVersion=1.0.0
VersionInfoVersion=1.0.0
DefaultDirName={autopf}\Digital Vibrance
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=installer
OutputBaseFilename=DigitalVibranceSetup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Digital Vibrance.exe
AppMutex=DigitalVibranceRunning
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: startup; Description: "Start with Windows"
Name: desktopicon; Description: "Desktop shortcut"

[Files]
Source: "dist\Digital Vibrance\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Digital Vibrance"; Filename: "{app}\Digital Vibrance.exe"
Name: "{autodesktop}\Digital Vibrance"; Filename: "{app}\Digital Vibrance.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Digital Vibrance"; ValueData: """{app}\Digital Vibrance.exe"" --tray"; Tasks: startup
; Removes the startup entry on uninstall, also when it was turned on inside the app
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "Digital Vibrance"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\Digital Vibrance.exe"; Description: "Open now"; Flags: nowait postinstall skipifsilent
