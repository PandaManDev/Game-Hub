; Inno Setup script - builds installer\GameHub_Setup.exe
; Requires dist\GameHub.exe and the Game Hub wizard artwork in this folder.
#define MyAppName "Game Hub"
#define MyAppExe "GameHub.exe"
#ifndef MyAppSource
  #define MyAppSource "dist\GameHub.exe"
#endif

[Setup]
AppId={{6F1B2C3E-4A5D-4E7F-9A10-6A3D7C9E2B41}
AppName={#MyAppName}
AppVersion=1.3.0
AppPublisher=Panda Man
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
SetupIconFile=gamehub.ico
WizardImageFile=GameHub_Wizard.bmp
WizardSmallImageFile=GameHub_WizardSmall.bmp
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
OutputDir=installer
OutputBaseFilename=GameHub_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=110
WizardResizable=no
SetupLogging=yes
PrivilegesRequired=lowest
Uninstallable=yes
ShowLanguageDialog=auto
CloseApplications=force
RestartApplications=no
DisableDirPage=no
SetupMutex=GameHubSetupMutex
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesInstallIn64BitMode=x64compatible

[Messages]
WelcomeLabel1=Your library starts here
WelcomeLabel2=GAME HUB  /  WINDOWS DESKTOP%nBring your games and launchers together in one place. This quick setup installs Game Hub just for your Windows account — no separate sign-in or online account required.
SelectDirLabel3=Choose where Game Hub should live, then continue.
SelectDirBrowseLabel=Choose a different folder...
SelectTasksLabel2=Choose the shortcuts you want. You can change these later.
ReadyLabel1=Everything is ready to install Game Hub on this PC.
ReadyLabel2a=Click Install to continue, or Back to review your choices.
FinishedHeadingLabel=You’re ready to play
FinishedLabel=Game Hub is installed. Launch it now to scan for games and bring your library together.
ClickFinish=Launch Game Hub

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "SHORTCUTS:"; Flags: checkedonce

[Files]
Source: "{#MyAppSource}"; DestDir: "{app}"; DestName: "{#MyAppExe}"; Flags: ignoreversion
Source: "gamehub.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\gamehub.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; IconFilename: "{app}\gamehub.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "Launch Game Hub now"; Flags: nowait postinstall skipifsilent
