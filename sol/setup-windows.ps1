# Sol — Windows Setup Script
# Run this in PowerShell as Administrator (right-click > Run as Administrator)
# Usage: .\setup-windows.ps1

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Sol — Mirror Soul Setup (Windows)     " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# --- 1. Check Python ---
Write-Host "[1/5] Checking Python..." -ForegroundColor Yellow
try {
    $pyVersion = python --version 2>&1
    if ($pyVersion -match "Python (\d+)\.(\d+)") {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
        if ($major -ge 3 -and $minor -ge 10) {
            Write-Host "  OK: $pyVersion" -ForegroundColor Green
        } else {
            Write-Host "  Python 3.10+ required. Found $pyVersion" -ForegroundColor Red
            Write-Host "  Download from https://python.org/downloads" -ForegroundColor Red
            exit 1
        }
    }
} catch {
    Write-Host "  Python not found. Install from https://python.org/downloads" -ForegroundColor Red
    Write-Host "  Make sure to check 'Add Python to PATH' during install." -ForegroundColor Red
    exit 1
}

# --- 2. Check/Install Ollama ---
Write-Host "[2/5] Checking Ollama..." -ForegroundColor Yellow
try {
    $ollamaVersion = ollama --version 2>&1
    Write-Host "  OK: $ollamaVersion" -ForegroundColor Green
} catch {
    Write-Host "  Ollama not found." -ForegroundColor Red
    Write-Host "  Download from https://ollama.com/download/windows" -ForegroundColor Yellow
    Write-Host "  Install Ollama, then re-run this script." -ForegroundColor Yellow
    exit 1
}

# --- 3. Pull model ---
Write-Host "[3/5] Pulling Ollama model (llama3.2 — ~2GB, CPU-friendly)..." -ForegroundColor Yellow
Write-Host "  This may take a few minutes on first run." -ForegroundColor DarkGray
ollama pull llama3.2
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Failed to pull model. Is Ollama running? Try: ollama serve" -ForegroundColor Red
    exit 1
}
Write-Host "  OK: llama3.2 ready" -ForegroundColor Green

# --- 4. Install Sol ---
Write-Host "[4/5] Installing Sol..." -ForegroundColor Yellow
$solDir = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path "$solDir\pyproject.toml")) {
    $solDir = $PSScriptRoot
}
Push-Location $solDir
pip install -e ".[web]" 2>&1 | Select-Object -Last 3
if ($LASTEXITCODE -ne 0) {
    Write-Host "  pip install failed. Check errors above." -ForegroundColor Red
    Pop-Location
    exit 1
}
Pop-Location
Write-Host "  OK: Sol installed" -ForegroundColor Green

# --- 5. Create config and directories ---
Write-Host "[5/5] Setting up directories and config..." -ForegroundColor Yellow

$solHome = Join-Path $env:USERPROFILE ".sol"
$journalsDir = Join-Path $env:USERPROFILE "journals"

New-Item -ItemType Directory -Force -Path $solHome | Out-Null
New-Item -ItemType Directory -Force -Path $journalsDir | Out-Null

$configDest = Join-Path $solHome "config.yaml"
if (-not (Test-Path $configDest)) {
    $configSrc = Join-Path $solDir "config.yaml.example"
    if (Test-Path $configSrc) {
        Copy-Item $configSrc $configDest
        Write-Host "  Config created at $configDest" -ForegroundColor Green
    } else {
        Write-Host "  config.yaml.example not found — using defaults" -ForegroundColor Yellow
    }
} else {
    Write-Host "  Config already exists at $configDest" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Setup complete!                       " -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "  1. Put your journal files in: $journalsDir"
Write-Host "  2. Ingest them:               sol ingest"
Write-Host "  3. Run Sol:                    sol serve"
Write-Host "  4. Open in browser:            http://localhost:7860"
Write-Host "  5. Auto-start on boot:         .\install-service.ps1"
Write-Host ""
