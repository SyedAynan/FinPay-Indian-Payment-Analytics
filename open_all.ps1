# Open & Wire All FinPay Components: SQL Server + FastAPI (:8600) + Simulator + Power BI + DBeaver Tabs
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "0. Ensuring Docker & SQL Server (fintech-ops-mssql) are healthy..." -ForegroundColor Cyan
$dockerExe = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
docker info 2>$null | Out-Null
if ($LASTEXITCODE -ne 0 -and (Test-Path $dockerExe)) {
    Start-Process $dockerExe
    for ($i = 0; $i -lt 30; $i++) {
        docker info 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 2
    }
}
$st = docker inspect -f "{{.State.Health.Status}}" fintech-ops-mssql 2>$null
if ($st -ne "healthy") {
    docker start fintech-ops-mssql 2>$null | Out-Null
    for ($i = 0; $i -lt 30; $i++) {
        $st = docker inspect -f "{{.State.Health.Status}}" fintech-ops-mssql 2>$null
        if ($st -eq "healthy") { break }
        Start-Sleep -Seconds 2
    }
}
if ($st -ne "healthy") {
    throw "fintech-ops-mssql is not healthy (status: $st)"
}

Write-Host "1. Ensuring FinPay FastAPI (:8600) is running..." -ForegroundColor Cyan
$listening = Get-NetTCPConnection -LocalPort 8600 -State Listen -ErrorAction SilentlyContinue
if (-not $listening) {
    Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\python.exe" `
        -ArgumentList "-m uvicorn backend.main:app --host 0.0.0.0 --port 8600" `
        -WorkingDirectory $PSScriptRoot -WindowStyle Minimized
    Start-Sleep -Seconds 2
}

Write-Host "2. Launching DBeaver with FinPay cockpit layout & all 4 tabs..." -ForegroundColor Cyan
$workspace = Join-Path $env:APPDATA "DBeaverData\workspace6"
$scriptsDir = Join-Path $workspace "General\Scripts"
$diagramsDir = Join-Path $workspace "General\Diagrams"
$erdPath = Join-Path $diagramsDir "FinPay_India_Schema.erd"

# Deploy FinPay scripts & ERD from the repo into the DBeaver workspace (idempotent)
New-Item -ItemType Directory -Force -Path $scriptsDir, $diagramsDir | Out-Null
Copy-Item (Join-Path $PSScriptRoot "database\dbeaver\*.sql") $scriptsDir -Force
Copy-Item (Join-Path $PSScriptRoot "database\FinPay_India_Schema.erd") $erdPath -Force

$dbvRunning = Get-Process -Name dbeaver -ErrorAction SilentlyContinue
if (-not $dbvRunning) {
    $backup = Join-Path $PSScriptRoot "database\layout_backup\workbench.xmi"
    $target = Join-Path $workspace ".metadata\.plugins\org.eclipse.e4.workbench\workbench.xmi"
    if (Test-Path $backup) {
        New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
        $layoutXml = Get-Content -Path $backup -Raw
        $layoutXml = $layoutXml -replace 'C:\\Users\\[^\\"]+\\AppData\\Roaming', $env:APPDATA
        Set-Content -Path $target -Value $layoutXml -Encoding ASCII
    }
    $dbeaverExe = Join-Path $env:LOCALAPPDATA "DBeaver\dbeaver.exe"
    if (Test-Path $dbeaverExe) {
        Start-Process $dbeaverExe
        Start-Sleep -Seconds 6
    } else {
        Write-Host "   DBeaver not found at $dbeaverExe - open DBeaver manually." -ForegroundColor Yellow
    }
}
$dbeaverc = Join-Path $env:LOCALAPPDATA "DBeaver\dbeaverc.exe"
if (Test-Path $dbeaverc) {
    & $dbeaverc `
        -con "name=FinPay India (FinTechOpsDB)|connect=true" `
        -f $erdPath `
           (Join-Path $scriptsDir "01_FinPay_Live_Monitor.sql") `
           (Join-Path $scriptsDir "02_FinPay_CRUD_and_Execution_Plans.sql") `
           (Join-Path $scriptsDir "03_FinPay_Classroom_Demo_Rahul.sql")
} else {
    Write-Host "   dbeaverc.exe not found at $dbeaverc - open the FinPay tabs manually from $scriptsDir" -ForegroundColor Yellow
}

Write-Host "3. Opening FinPay Simulator & Power BI (FinPay_Dashboard.pbip)..." -ForegroundColor Cyan
Start-Process "http://127.0.0.1:8600/"
if (-not (Get-Process -Name PBIDesktop -ErrorAction SilentlyContinue)) {
    Start-Process "$PSScriptRoot\powerbi\FinPay_Dashboard.pbip"
} else {
    Write-Host "Power BI Desktop is already running (close old window and re-run if you want a fresh reload)." -ForegroundColor Yellow
}

Write-Host "All FinPay components launched." -ForegroundColor Green
