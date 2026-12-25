; Inno Setup 6 script. build.py passes AppVersion, SourceDir and OutputDir.
#ifndef AppVersion
  #error Run this script through build.py
#endif

[Setup]
AppId={{6C0E4F52-3B0A-4B8F-9E57-0C6D7A1F2E90}
AppName=GSMR Analyzer
AppVersion={#AppVersion}
AppVerName=GSMR Analyzer {#AppVersion} Desktop Preview
AppPublisher=GSMR-Research project
AppPublisherURL=https://github.com/Shahar373/GSMR-Research
VersionInfoVersion={#AppVersion}
VersionInfoDescription=GSMR Analyzer Setup (laboratory preview)
DefaultDirName={autopf}\GSMR Analyzer
DefaultGroupName=GSMR Analyzer
DisableProgramGroupPage=yes
; Installs for the current user without administrator rights. The dialog offers an installation for all users.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir={#OutputDir}
OutputBaseFilename=GSMR-Analyzer-Setup-{#AppVersion}-win64
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\GSMR-Analyzer.exe
UninstallDisplayName=GSMR Analyzer {#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ShowLanguageDialog=auto
CloseApplications=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "he"; MessagesFile: "compiler:Languages\Hebrew.isl"

[CustomMessages]
en.PreviewNote=This is an unsigned preview. The Laboratory menu offers separate RF measurements and offline ETCS examples. Your experiments are kept in your local application data folder and are not removed when you uninstall.
he.PreviewNote=זו גרסת תצוגה מקדימה לא חתומה. תפריט המעבדה כולל מדידות רדיו ודוגמאות ETCS לא מקוונות. הניסויים נשמרים בתיקיית הנתונים המקומית שלך, ואינם נמחקים בהסרת ההתקנה.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Files of an earlier version must not mix with this one.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Excludes: "portable.txt"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GSMR Analyzer"; Filename: "{app}\GSMR-Analyzer.exe"
Name: "{group}\{cm:UninstallProgram,GSMR Analyzer}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\GSMR Analyzer"; Filename: "{app}\GSMR-Analyzer.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GSMR-Analyzer.exe"; Description: "{cm:LaunchProgram,GSMR Analyzer}"; Flags: nowait postinstall skipifsilent

[Code]
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo, MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := MemoDirInfo + NewLine + NewLine + MemoTasksInfo + NewLine + NewLine + CustomMessage('PreviewNote');
end;
