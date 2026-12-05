@echo off
setlocal EnableExtensions
if "%FACELESS_UNINSTALL_TEMP%"=="1" goto run

if "%FACELESS_INSTALL_DIR%"=="" set "FACELESS_INSTALL_DIR=%~dp0"
if "%FACELESS_REGISTRY_KEY%"=="" set "FACELESS_REGISTRY_KEY=HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FacelessStudioAI"
if "%FACELESS_START_MENU_DIR%"=="" set "FACELESS_START_MENU_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs"

set "FACELESS_UNINSTALL_TEMP=1"
set "TMPDIR=%TEMP%\faceless_uninstall_%RANDOM%%RANDOM%"
mkdir "%TMPDIR%" >nul 2>&1
copy /Y "%~f0" "%TMPDIR%\uninstall.cmd" >nul 2>&1
copy /Y "%~dp0uninstall.ps1" "%TMPDIR%\uninstall.ps1" >nul 2>&1
if errorlevel 1 (
    echo Uninstaller payload is incomplete: uninstall.ps1 is missing.
    rmdir /s /q "%TMPDIR%" >nul 2>&1
    exit /b 1
)
set "FACELESS_UNINSTALL_TMPDIR=%TMPDIR%"
rem Launch detached: this batch lives in the directory being removed.
start "" /b cmd.exe /c ""%TMPDIR%\uninstall.cmd""
exit /b 0

:run
if "%FACELESS_REGISTRY_KEY%"=="" set "FACELESS_REGISTRY_KEY=HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FacelessStudioAI"
if "%FACELESS_START_MENU_DIR%"=="" set "FACELESS_START_MENU_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs"
set "PS1=%TEMP%\faceless_uninstall_%RANDOM%%RANDOM%.ps1"
copy /Y "%~dp0uninstall.ps1" "%PS1%" >nul 2>&1
if errorlevel 1 (
    echo Uninstaller payload is incomplete: uninstall.ps1 is missing.
    exit /b 1
)
set "FACELESS_UNINSTALL_SCRIPT=%PS1%"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%PS1%"
set "RC=%ERRORLEVEL%"
if not "%FACELESS_SILENT%"=="1" pause
exit /b %RC%
