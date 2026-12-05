$ErrorActionPreference = 'Stop'

function Get-Setting([string]$Name, [string]$Default) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if ([string]::IsNullOrWhiteSpace($value)) { return $Default }
    return $value
}

$installDir = Get-Setting 'FACELESS_INSTALL_DIR' ''
$registryKey = Get-Setting 'FACELESS_REGISTRY_KEY' 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FacelessStudioAI'
$startMenuDir = Get-Setting 'FACELESS_START_MENU_DIR' (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs')
$silent = (Get-Setting 'FACELESS_SILENT' '0') -eq '1'

if ([string]::IsNullOrWhiteSpace($installDir)) {
    throw 'FACELESS_INSTALL_DIR is not set; refusing to guess what to delete.'
}
if ($registryKey -notmatch '^[A-Za-z]+:') {
    $registryKey = 'HKCU:\' + $registryKey.TrimStart('\')
}

$shortcuts = @(
    (Join-Path $startMenuDir 'Faceless Studio AI.lnk'),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Faceless Studio AI.lnk')
)
foreach ($shortcut in $shortcuts) {
    if (Test-Path -LiteralPath $shortcut) {
        Remove-Item -LiteralPath $shortcut -Force -ErrorAction SilentlyContinue
    }
}

if (Test-Path -Path $registryKey) {
    Remove-Item -Path $registryKey -Recurse -Force -ErrorAction SilentlyContinue
}

# Older builds left a Start menu shortcut behind; remove a stale file even if
# the current install did not own it.
$legacyShortcut = Join-Path $startMenuDir 'Faceless Studio AI.lnk'
if (Test-Path -LiteralPath $legacyShortcut) {
    Remove-Item -LiteralPath $legacyShortcut -Force -ErrorAction SilentlyContinue
}

if (Test-Path -LiteralPath $installDir) {
    Remove-Item -LiteralPath $installDir -Recurse -Force -ErrorAction SilentlyContinue
}
if (Test-Path -LiteralPath $installDir) {
    throw "Installation directory could not be removed: $installDir"
}

# The launcher may leave a log in the user's temp folder. Only remove the
# files this product names; never touch unrelated temp content.
$tempFiles = @(
    (Join-Path $env:TEMP 'faceless_studio_launcher.log'),
    (Join-Path $env:TEMP 'FacelessStudioAI-launcher.log')
)
foreach ($path in $tempFiles) {
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    }
}

Write-Host 'Faceless Studio AI uninstalled.'

$tempDir = Get-Setting 'FACELESS_UNINSTALL_TMPDIR' ''
$tempScript = Get-Setting 'FACELESS_UNINSTALL_SCRIPT' ''
if ($tempDir -or $tempScript) {
    $cleanup = 'ping -n 3 127.0.0.1 >nul'
    if ($tempDir) { $cleanup += ' & rmdir /s /q "' + $tempDir + '"' }
    if ($tempScript) { $cleanup += ' & del /f /q "' + $tempScript + '"' }
    Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', $cleanup) -WindowStyle Hidden | Out-Null
}

if (-not $silent) {
    Read-Host 'Press Enter to close' | Out-Null
}
