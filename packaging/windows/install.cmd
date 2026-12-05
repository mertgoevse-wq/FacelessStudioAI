@echo off
setlocal EnableExtensions
rem Faceless Studio AI - per-user installer.
rem All paths can be redirected for an isolated install test.
if "%FACELESS_INSTALL_DIR%"=="" set "FACELESS_INSTALL_DIR=%LOCALAPPDATA%\Programs\FacelessStudioAI"
if "%FACELESS_REGISTRY_KEY%"=="" set "FACELESS_REGISTRY_KEY=HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FacelessStudioAI"
if "%FACELESS_START_MENU_DIR%"=="" set "FACELESS_START_MENU_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs"
if "%FACELESS_VERSION%"=="" if exist "%~dp0version.txt" set /p FACELESS_VERSION=<"%~dp0version.txt"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
set "RC=%ERRORLEVEL%"
if not "%FACELESS_SILENT%"=="1" pause
exit /b %RC%
