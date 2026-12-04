<#
.SYNOPSIS
    Startet den Faceless Studio AI Produktions-Server und öffnet die Web-Steuerzentrale.

.DESCRIPTION
    Dieser PowerShell-Skript startet den kompletten Faceless Studio AI Stack:
    - Python Backend Server (FastAPI) auf Port 8080
    - Remotion Studio für Video-Preview (optional)
    - Öffnet die Web-UI im Browser

.NOTES
    Erfordert: Node.js LTS, Python 3.12+, pnpm
#>

param(
    [switch]$OpenStudio,
    [switch]$OpenBrowser = $true,
    [string]$Port = "8080"
)

Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║           FACELESS STUDIO AI — Autonome Videoproduktion          ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Prüfe Abhängigkeiten
Write-Host "🔍 Prüfe Abhängigkeiten..." -ForegroundColor Yellow

$nodeVersion = node --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Node.js nicht gefunden. Bitte installieren Sie Node.js LTS." -ForegroundColor Red
    exit 1
}
Write-Host "✅ Node.js: $nodeVersion" -ForegroundColor Green

$pythonVersion = python --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python nicht gefunden. Bitte installieren Sie Python 3.12+." -ForegroundColor Red
    exit 1
}
Write-Host "✅ Python: $pythonVersion" -ForegroundColor Green

$pnpmVersion = pnpm --version 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  pnpm nicht gefunden. Versuche npm als Fallback..." -ForegroundColor Yellow
    $useNpm = $true
} else {
    Write-Host "✅ pnpm: $pnpmVersion" -ForegroundColor Green
    $useNpm = $false
}

Write-Host ""

# Projektverzeichnis
$projectDir = "C:\Users\Win11 Pro\Projects\FacelessStudioAI"
Set-Location $projectDir

# Prüfe ob node_modules existiert
if (-not (Test-Path "node_modules")) {
    Write-Host "📦 Installiere Node.js Abhängigkeiten..." -ForegroundColor Yellow
    if ($useNpm) {
        npm install
    } else {
        pnpm install
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Installation fehlgeschlagen." -ForegroundColor Red
        exit 1
    }
}

# Prüfe Python Virtual Environment
$venvPath = Join-Path $projectDir ".venv"
if (-not (Test-Path $venvPath)) {
    Write-Host "🐍 Erstelle Python Virtual Environment..." -ForegroundColor Yellow
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Virtual Environment Erstellung fehlgeschlagen." -ForegroundColor Red
        exit 1
    }
}

# Aktiviere venv und installiere Python Dependencies
Write-Host "📦 Installiere Python Abhängigkeiten..." -ForegroundColor Yellow
& "$venvPath\Scripts\pip.exe" install -q -r requirements.txt 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  requirements.txt nicht gefunden, installiere Basis-Pakete..." -ForegroundColor Yellow
    & "$venvPath\Scripts\pip.exe" install -q fastapi uvicorn pyttsx3 requests playwright
    & "$venvPath\Scripts\playwright.exe" install chromium 2>$null
}

Write-Host ""
Write-Host "🚀 Starte Backend Server auf Port $Port..." -ForegroundColor Green

# Starte Provider-Hub im Hintergrund (FastAPI, Port über STUDIO_PORT)
$env:STUDIO_PORT = $Port
$env:PYTHONPATH = (Join-Path $projectDir "scripts")
$serverProcess = Start-Process -FilePath "$venvPath\Scripts\python.exe" `
    -ArgumentList "-m", "providers.entry" `
    -WorkingDirectory $projectDir `
    -PassThru

# Warte kurz bis Server bereit ist
Start-Sleep -Seconds 3

# Prüfe ob Server läuft
try {
    $response = Invoke-RestMethod -Uri "http://localhost:$Port/api/health" -Method Get -ErrorAction Stop
    Write-Host "✅ Backend Server läuft: $($response.status)" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend Server nicht erreichbar." -ForegroundColor Red
    Stop-Process -Id $serverProcess.Id -Force
    exit 1
}

Write-Host ""

if ($OpenBrowser) {
    Write-Host "🌐 Öffne Provider-Settings: http://localhost:$Port/providers/" -ForegroundColor Cyan
    Start-Process "http://localhost:$Port/providers/"
}

if ($OpenStudio) {
    Write-Host "🎬 Öffne Remotion Studio..." -ForegroundColor Cyan
    if ($useNpm) {
        Start-Process "npx" -ArgumentList "remotion studio" -WorkingDirectory $projectDir
    } else {
        Start-Process "pnpm" -ArgumentList "remotion studio" -WorkingDirectory $projectDir
    }
}

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  Studio läuft. Drücken Sie STRG+C zum Beenden.                   ║" -ForegroundColor Cyan
Write-Host "║  Web-UI: http://localhost:$Port                                   ║" -ForegroundColor Cyan
Write-Host "║  API Health: http://localhost:$Port/api/health                    ║" -ForegroundColor Cyan
Write-Host "║  Generate Video: POST http://localhost:$Port/api/generate         ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

# Warte auf User Input zum Beenden
try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "`n🛑 Beende Server..." -ForegroundColor Yellow
    Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue
    Write-Host "✅ Server beendet." -ForegroundColor Green
}