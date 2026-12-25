; Inno Setup 6 script. build.py passes AppVersion, SourceDir, OutputDir and IconFile.
#ifndef AppVersion
  #error Run this script through build.py
#endif

[Setup]
AppId={{B7A5D0E4-52C1-4B0E-9A36-7E1F0D3C8A51}
AppName=GSMR RF Measurement
AppVersion={#AppVersion}
AppVerName=GSMR RF Measurement {#AppVersion} Preview
AppPublisher=GSMR-Research project
AppPublisherURL=https://github.com/Shahar373/GSMR-Research
VersionInfoVersion={#AppVersion}
VersionInfoDescription=GSMR RF Measurement Setup
DefaultDirName={autopf}\GSMR RF Measurement
DefaultGroupName=GSMR RF Measurement
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#OutputDir}
OutputBaseFilename=GSMR-RF-Setup-{#AppVersion}-win64
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\GSMR-RF.exe
UninstallDisplayName=GSMR RF Measurement {#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=auto
CloseApplications=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "he"; MessagesFile: "compiler:Languages\Hebrew.isl"

[CustomMessages]
en.Note=This is an unsigned preview. For measurements with an SDRplay RSP1B, install the SDRplay API 3.15 from https://www.sdrplay.com/api/ separately. It is not part of this program.
he.Note=זו גרסת תצוגה מקדימה לא חתומה. כדי למדוד עם SDRplay RSP1B יש להתקין בנפרד את SDRplay API 3.15 מהאתר https://www.sdrplay.com/api/. הוא אינו חלק מהתוכנה הזו.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Files of an earlier version must not mix with this one.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Excludes: "portable.txt"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GSMR RF Measurement"; Filename: "{app}\GSMR-RF.exe"
Name: "{group}\{cm:UninstallProgram,GSMR RF Measurement}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\GSMR RF Measurement"; Filename: "{app}\GSMR-RF.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GSMR-RF.exe"; Description: "{cm:LaunchProgram,GSMR RF Measurement}"; Flags: nowait postinstall skipifsilent

[Code]
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo + NewLine + NewLine + MemoTasksInfo + NewLine + NewLine + CustomMessage('Note');
end;
