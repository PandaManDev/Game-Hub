@echo off
setlocal
REM Builds dist\GameHub.exe AND installer\GameHub_Setup.exe
REM Run in the folder containing gamehub_exe.py, gamehub.ico, GameHub_Setup.iss,
REM GameHub_Wizard.bmp, GameHub_WizardSmall.bmp, and gamehub_desktop.cpython-315.pyc.
REM The .pyc is Python 3.15 bytecode, so the build must use Python 3.15.
set PY=py -3.15

%PY% --version || (echo Python 3.15 not found. Install it or edit PY in this file. & pause & exit /b 1)
%PY% -m pip install --upgrade pyinstaller pywebview pypresence || (pause & exit /b 1)

%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name GameHub --icon gamehub.ico ^
  --add-data "gamehub_desktop.cpython-315.pyc;." ^
  --add-data "gamehub_patch.py;." ^
  --hidden-import gamehub_patch ^
  --collect-all webview ^
  --hidden-import webview --hidden-import winreg --hidden-import ctypes ^
  --hidden-import hashlib --hidden-import base64 --hidden-import uuid ^
  --hidden-import shutil --hidden-import socket --hidden-import platform ^
  --hidden-import http.server --hidden-import socketserver ^
  --hidden-import urllib.parse --hidden-import urllib.request ^
  --hidden-import threading --hidden-import subprocess --hidden-import json ^
  --hidden-import pypresence ^
  gamehub_exe.py
if errorlevel 1 (echo PyInstaller failed. & pause & exit /b 1)

REM ---- Installer (setup.exe) via Inno Setup ----
set ISCC=
call :findiscc
if defined ISCC goto :runiscc
echo Inno Setup not found - installing it with winget...
winget install -e --id JRSoftware.InnoSetup --silent --accept-package-agreements --accept-source-agreements
call :findiscc
if defined ISCC goto :runiscc
echo Could not find Inno Setup. Install it from https://jrsoftware.org/isinfo.php and re-run.
pause & exit /b 1

:runiscc
"%ISCC%" GameHub_Setup.iss
if errorlevel 1 (echo Installer build failed. & pause & exit /b 1)
echo.
echo Done.
echo   App:       dist\GameHub.exe
echo   Installer: installer\GameHub_Setup.exe
pause
exit /b 0

:findiscc
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
exit /b 0
