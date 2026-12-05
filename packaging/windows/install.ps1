$ErrorActionPreference = 'Stop'

function Get-Setting([string]$Name, [string]$Default) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if ([string]::IsNullOrWhiteSpace($value)) { return $Default }
    return $value
}

$sourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installDir = Get-Setting 'FACELESS_INSTALL_DIR' (Join-Path $env:LOCALAPPDATA 'Programs\FacelessStudioAI')
$registryKey = Get-Setting 'FACELESS_REGISTRY_KEY' 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\FacelessStudioAI'
$startMenuDir = Get-Setting 'FACELESS_START_MENU_DIR' (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs')
$version = Get-Setting 'FACELESS_VERSION' 'unknown'
$silent = (Get-Setting 'FACELESS_SILENT' '0') -eq '1'
$skipRegistry = (Get-Setting 'FACELESS_SKIP_REGISTRY' '0') -eq '1'
$skipShortcut = (Get-Setting 'FACELESS_SKIP_SHORTCUT' '0') -eq '1'

if ($registryKey -notmatch '^[A-Za-z]+:') {
    $registryKey = 'HKCU:\' + $registryKey.TrimStart('\')
}

$sourceExe = Join-Path $sourceDir 'FacelessStudioAI.exe'
if (-not (Test-Path -LiteralPath $sourceExe)) {
    throw "Installer payload is incomplete: $sourceExe is missing."
}

New-Item -ItemType Directory -Force -Path $installDir | Out-Null
$targetExe = Join-Path $installDir 'FacelessStudioAI.exe'
Copy-Item -LiteralPath $sourceExe -Destination $targetExe -Force

$runtimeFiles = @(
    'install.cmd', 'install.ps1',
    'uninstall.cmd', 'uninstall.ps1',
    'version.txt'
)
foreach ($name in $runtimeFiles) {
    $source = Join-Path $sourceDir $name
    if (Test-Path -LiteralPath $source) {
        Copy-Item -LiteralPath $source -Destination (Join-Path $installDir $name) -Force
    }
}

Get-ChildItem -LiteralPath $sourceDir -File |
    Where-Object { $_.Extension -in @('.md', '.txt') -and $_.Name -notin @('version.txt', 'config.txt') } |
    ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $installDir $_.Name) -Force }

$licenseSource = Join-Path $sourceDir 'licenses'
if (Test-Path -LiteralPath $licenseSource) {
    $licenseTarget = Join-Path $installDir 'licenses'
    if (Test-Path -LiteralPath $licenseTarget) {
        Remove-Item -LiteralPath $licenseTarget -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $licenseTarget | Out-Null
    Copy-Item -Path (Join-Path $licenseSource '*') -Destination $licenseTarget -Recurse -Force
}
$sbomSource = Join-Path $sourceDir 'SBOM.json'
if (Test-Path -LiteralPath $sbomSource) {
    Copy-Item -LiteralPath $sbomSource -Destination (Join-Path $installDir 'SBOM.json') -Force
}

if (-not $skipShortcut) {
    New-Item -ItemType Directory -Force -Path $startMenuDir | Out-Null
    $linkPath = Join-Path $startMenuDir 'Faceless Studio AI.lnk'
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($linkPath)
    $shortcut.TargetPath = $targetExe
    $shortcut.WorkingDirectory = $installDir
    $shortcut.IconLocation = "$targetExe,0"
    $shortcut.Description = 'Faceless Studio AI'
    $shortcut.Save()
}

if (-not $skipRegistry) {
    New-Item -Path $registryKey -Force | Out-Null
    $uninstallCmd = Join-Path $installDir 'uninstall.cmd'
    Set-ItemProperty -Path $registryKey -Name DisplayName -Value 'Faceless Studio AI'
    Set-ItemProperty -Path $registryKey -Name DisplayVersion -Value $version
    Set-ItemProperty -Path $registryKey -Name Publisher -Value 'Faceless Studio AI'
    Set-ItemProperty -Path $registryKey -Name InstallLocation -Value $installDir
    Set-ItemProperty -Path $registryKey -Name DisplayIcon -Value "$targetExe,0"
    Set-ItemProperty -Path $registryKey -Name UninstallString -Value ('"' + $uninstallCmd + '"')
    Set-ItemProperty -Path $registryKey -Name QuietUninstallString -Value ('"' + $uninstallCmd + '" /S')
    Set-ItemProperty -Path $registryKey -Name NoModify -Value 1 -Type DWord
    Set-ItemProperty -Path $registryKey -Name NoRepair -Value 1 -Type DWord
    $sizeKb = [int]([math]::Ceiling((Get-Item -LiteralPath $targetExe).Length / 1KB))
    Set-ItemProperty -Path $registryKey -Name EstimatedSize -Value $sizeKb -Type DWord
}

Write-Host "Faceless Studio AI $version installed to $installDir"
if (-not $silent) {
    Write-Host 'Start it from the Start menu: Faceless Studio AI'
}
