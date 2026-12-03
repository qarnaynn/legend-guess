#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{8C6F2C1E-5B1A-4E7B-9A51-4C1E6B2A7D90}
AppName=Legend Guess
AppVersion={#AppVersion}
AppPublisher=Legend Guess Team
DefaultDirName={autopf}\Legend Guess
DefaultGroupName=Legend Guess
OutputDir=..\dist
OutputBaseFilename=LegendGuess-Setup-{#AppVersion}
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\LegendGuess.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\LegendGuess\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Legend Guess"; Filename: "{app}\LegendGuess.exe"
Name: "{group}\Uninstall Legend Guess"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Legend Guess"; Filename: "{app}\LegendGuess.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\LegendGuess.exe"; Description: "Play Legend Guess now"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\LegendGuess');
    if DirExists(DataDir) then
      if MsgBox('Also remove my data (accounts, games and settings)?', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(DataDir, True, True, True);
  end;
end;
