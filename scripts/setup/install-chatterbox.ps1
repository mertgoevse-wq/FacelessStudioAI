# Install Chatterbox Multilingual for the Studio voice path.
#
# This script is intentionally separate from the main venv: chatterbox-tts
# pins torch 2.6 and must run on Python 3.11/3.12. It downloads about 3.2 GB
# of weights and needs about 2 GB for the isolated runtime. Run it only when
# the target disk has at least 7 GB free.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup\install-chatterbox.ps1
#
# The Studio adapter reads FACELESS_CHATTERBOX_DIR. It never downloads weights
# on its own.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$models = Join-Path $root "models"
$modelDir = Join-Path $models "chatterbox"
$venv = Join-Path $models "chatterbox-env"

function Get-FreeGb {
    $letter = [System.IO.Path]::GetPathRoot($root).Substring(0, 1)
    $drive = Get-PSDrive -Name $letter
    return [math]::Round($drive.Free / 1GB, 2)
}

$free = Get-FreeGb
Write-Host "Free space: $free GB"
if ($free -lt 7) {
    Write-Host "BLOCKED: Chatterbox needs about 7 GB free (3.2 GB weights + runtime)." -ForegroundColor Yellow
    Write-Host "Move the library to a larger disk, then rerun this script."
    exit 2
}

$py = (py -3.12 -c "import sys; print(sys.executable)" 2>$null)
if (-not $py) {
    Write-Host "BLOCKED: Python 3.12 is required. Install it, then rerun." -ForegroundColor Yellow
    exit 2
}
Write-Host "Python: $py"

if (-not (Test-Path $venv)) {
    & $py -m venv $venv
}
$venvPy = Join-Path $venv "Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cpu
& $venvPy -m pip install chatterbox-tts==0.1.7

New-Item -ItemType Directory -Force -Path $modelDir | Out-Null
& $venvPy (Join-Path $PSScriptRoot "download_chatterbox.py") --dest $modelDir
if ($LASTEXITCODE -ne 0) { throw "Chatterbox weight download failed." }

Write-Host ""
Write-Host "Chatterbox is installed in an isolated Python 3.12 environment."
Write-Host "Set these variables before starting Studio:"
Write-Host "  FACELESS_CHATTERBOX_DIR=$modelDir"
Write-Host "  FACELESS_CHATTERBOX_PYTHON=$venvPy"
Write-Host ""
Write-Host "Available files:"
Get-ChildItem $modelDir | Select-Object Name, Length | Format-Table -AutoSize
