# Start & Wire All FinPay Components (SQL Server + FastAPI :8600 + Simulator + Power BI)
param(
    [switch]$OpenUI
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "1. Checking SQL Server (fintech-ops-mssql)..." -ForegroundColor Cyan
$st = docker inspect -f "{{.State.Health.Status}}" fintech-ops-mssql 2>$null
if ($st -ne "healthy") {
    Write-Host "   Container status: $st (ensure Docker Desktop & fintech-ops-mssql are running)" -ForegroundColor Yellow
} else {
    Write-Host "   FinTechOpsDB: healthy (localhost,1433)" -ForegroundColor Green
}

Write-Host "2. Checking FinPay FastAPI Backend (port 8600)..." -ForegroundColor Cyan
$listening = Get-NetTCPConnection -LocalPort 8600 -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\python.exe" `
        -ArgumentList "-m uvicorn backend.main:app --host 0.0.0.0 --port 8600" `
        -WorkingDirectory $PSScriptRoot -WindowStyle Minimized
    Start-Sleep -Seconds 2
}

Write-Host "3. Ready:" -ForegroundColor Green
Write-Host "   Simulator UI : http://127.0.0.1:8600/"
Write-Host "   Power BI     : $PSScriptRoot\powerbi\FinPay_Dashboard.pbip (10s APR)"
Write-Host "   SQL / DBeaver: localhost,1433 | FinTechOpsDB | india schema"

if ($OpenUI) {
    Start-Process "http://127.0.0.1:8600/"
    Start-Process "$PSScriptRoot\powerbi\FinPay_Dashboard.pbip"
}
