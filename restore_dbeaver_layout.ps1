# Restore saved DBeaver FinPay cockpit layout + deploy FinPay scripts & ERD into the DBeaver workspace
$ErrorActionPreference = "Stop"

$workspace = Join-Path $env:APPDATA "DBeaverData\workspace6"
$scriptsDir = Join-Path $workspace "General\Scripts"
$diagramsDir = Join-Path $workspace "General\Diagrams"
$layoutTarget = Join-Path $workspace ".metadata\.plugins\org.eclipse.e4.workbench\workbench.xmi"
$backup = Join-Path $PSScriptRoot "database\layout_backup\workbench.xmi"
$dbeaverScripts = Join-Path $PSScriptRoot "database\dbeaver"
$erdSource = Join-Path $PSScriptRoot "database\FinPay_India_Schema.erd"

if (-not (Test-Path $backup)) {
    throw "Backup not found: $backup"
}
if (-not (Test-Path $dbeaverScripts)) {
    throw "DBeaver scripts folder not found: $dbeaverScripts"
}
if (-not (Test-Path $erdSource)) {
    throw "ERD not found: $erdSource"
}

Stop-Process -Name dbeaver -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# 1. Deploy FinPay SQL tabs and ERD from the repo into the DBeaver workspace
New-Item -ItemType Directory -Force -Path $scriptsDir, $diagramsDir, (Split-Path $layoutTarget) | Out-Null
Copy-Item (Join-Path $dbeaverScripts "*.sql") $scriptsDir -Force
Copy-Item $erdSource (Join-Path $diagramsDir "FinPay_India_Schema.erd") -Force

# 2. Restore the cockpit layout, rewriting any saved absolute paths to this user's AppData
$layoutXml = Get-Content -Path $backup -Raw
$otherUsersPattern = 'C:\\Users\\[^\\"]+\\AppData\\Roaming'
$layoutXml = $layoutXml -replace $otherUsersPattern, $env:APPDATA
Set-Content -Path $layoutTarget -Value $layoutXml -Encoding ASCII

# 3. Launch DBeaver if installed in the default location
$dbeaverExe = Join-Path $env:LOCALAPPDATA "DBeaver\dbeaver.exe"
if (Test-Path $dbeaverExe) {
    Start-Process $dbeaverExe
    Write-Host "Restored FinPay DBeaver layout, scripts and ERD." -ForegroundColor Green
} else {
    Write-Host "Restored FinPay DBeaver layout, scripts and ERD. DBeaver not found at $dbeaverExe - start it manually." -ForegroundColor Yellow
}
