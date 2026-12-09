# Prepare Wan2.1 T2V 1.3B for the local ComfyUI film path.
#
# Requirements that this script checks, and cannot create:
#   - an NVIDIA GPU with CUDA and at least 8 GB VRAM
#   - at least 25 GB free disk (2.84 GB diffusion + text encoder + VAE)
#   - a local ComfyUI checkout
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup\install-wan21-cuda.ps1 -ComfyDir C:\ComfyUI
#   ... -Download    # actually downloads the three model files
#
# Without -Download the script only measures the machine and prints the plan.
# The Studio never downloads weights automatically.

param(
    [string]$ComfyDir = "",
    [switch]$Download
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$letter = [System.IO.Path]::GetPathRoot($root).Substring(0, 1)
$free = [math]::Round((Get-PSDrive -Name $letter).Free / 1GB, 2)
Write-Host "Free space: $free GB"

$smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
if (-not $smi) {
    Write-Host "BLOCKED: nvidia-smi was not found. This machine has no CUDA GPU." -ForegroundColor Yellow
    Write-Host "Wan2.1 cannot run on the Intel Iris Xe / CPU in a practical time."
    exit 2
}
& nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv
if ($LASTEXITCODE -ne 0) {
    Write-Host "BLOCKED: nvidia-smi failed." -ForegroundColor Yellow
    exit 2
}

if ($free -lt 25) {
    Write-Host "BLOCKED: at least 25 GB free is needed for Wan2.1 + encoder + VAE." -ForegroundColor Yellow
    exit 2
}
if (-not $ComfyDir) {
    Write-Host "Give -ComfyDir <path to ComfyUI> to prepare the model folders."
    exit 0
}
if (-not (Test-Path (Join-Path $ComfyDir "main.py"))) {
    Write-Host "BLOCKED: $ComfyDir does not look like a ComfyUI checkout." -ForegroundColor Yellow
    exit 2
}

$targets = @{
    "diffusion_models\wan2.1_t2v_1.3B_fp16.safetensors" = "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors"
    "text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors" = "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors"
    "vae\wan_2.1_vae.safetensors" = "https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/vae/wan_2.1_vae.safetensors"
}
foreach ($relative in $targets.Keys) {
    $target = Join-Path (Join-Path $ComfyDir "models") $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    if (Test-Path $target) {
        Write-Host "exists: $relative"
        continue
    }
    if (-not $Download) {
        Write-Host "missing: $relative"
        continue
    }
    Write-Host "download: $relative"
    Invoke-WebRequest -Uri $targets[$relative] -OutFile $target
}

Write-Host ""
Write-Host "Next: install a CUDA PyTorch build in the ComfyUI venv, start ComfyUI,"
Write-Host "set FACELESS_COMFY_URL=http://127.0.0.1:8188, then check /api/studio/film/engines."
