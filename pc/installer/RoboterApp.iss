; Inno-Setup-Skript für die Roboter-App (17.12.2026)
; Bauen:  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" RoboterApp.iss
; Ergebnis: installer\Ausgabe\RoboterSteuerung_Setup_1.0.exe

#define AppName "Roboter-Steuerung"
#define AppVersion "1.0"
#define AppExe "RoboterApp.exe"

[Setup]
AppId={{6B0E3C3A-2C55-4E57-9E1B-5A8D0F7C2A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Azubi-Projekt Roboterauto
DefaultDirName={autopf}\RoboterSteuerung
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=..\roboter.ico
OutputDir=Ausgabe
OutputBaseFilename=RoboterSteuerung_Setup_{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
; Ohne Adminrechte installierbar (dann im Benutzerordner); mit Adminrechten unter "Programme"
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "Verknüpfung auf dem Desktop anlegen"; GroupDescription: "Zusätzliche Verknüpfungen:"

[Files]
; ganzer Programmordner von PyInstaller (exe + _internal mit Python, OpenCV und Modellen)
Source: "..\exe\RoboterApp\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\{#AppName} deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{#AppName} jetzt starten"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; gelernte Dateien (Kalibrierung, Drehmodell) und Fotos mit entfernen
Type: filesandordirs; Name: "{app}\_internal\fotos"
Type: files; Name: "{app}\_internal\kalibrierung.json"
Type: files; Name: "{app}\_internal\dreh_modell.json"
