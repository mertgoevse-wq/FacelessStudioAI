<#
.SYNOPSIS
    Dünner Entwicklungs-Wrapper für den kanonischen Studio-Launcher.

.DESCRIPTION
    Der verbindliche Runtime-Einstieg ist desktop_launcher.py. Dieses Skript
    prüft nur die lokale virtuelle Umgebung und startet ihn; es startet keinen
    zweiten Server und keine separate Node-/Remotion-Pipeline.
#>
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    Write-Error "Python-Umgebung fehlt: $python. Zuerst 'python -m venv .venv' und 'pip install -r requirements.txt' ausführen."
    exit 1
}

& $python (Join-Path $PSScriptRoot "desktop_launcher.py")
exit $LASTEXITCODE
