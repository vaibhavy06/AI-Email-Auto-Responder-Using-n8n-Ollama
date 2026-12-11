#!/usr/bin/env pwsh
# LAER quick setup for Windows/PowerShell
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "== Local AI Email Responder setup ==" -ForegroundColor Cyan

# 1. Env file
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "Created .env — edit it before continuing (API keys, Google OAuth)." -ForegroundColor Yellow
}

# 2. Ollama check
try {
    $null = Invoke-RestMethod http://localhost:11434/api/tags -TimeoutSec 3
    Write-Host "Ollama: running" -ForegroundColor Green
} catch {
    Write-Host "Ollama not reachable. Install from https://ollama.com then: ollama pull llama3.1:8b" -ForegroundColor Yellow
}

# 3. Docker compose path (recommended)
if (Get-Command docker -ErrorAction SilentlyContinue) {
    Write-Host "Docker found. Starting services..." -ForegroundColor Cyan
    docker compose up -d --build
    Write-Host "Done. Frontend: http://localhost:5173  n8n: http://localhost:5678  API: http://localhost:8000/docs" -ForegroundColor Green
} else {
    Write-Host "Docker not found. See docs/setup.md for local dev instructions." -ForegroundColor Yellow
}
