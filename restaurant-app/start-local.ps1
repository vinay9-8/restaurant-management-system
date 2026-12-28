# Run from PowerShell: .\start-local.ps1
$ErrorActionPreference = "Stop"
$Backend = Join-Path $PSScriptRoot "backend"
$Frontend = Join-Path $PSScriptRoot "frontend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    python -m venv (Join-Path $Backend ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Could not create Python virtual environment." }
}
& $Python -m pip install -r (Join-Path $Backend "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
if (-not (Test-Path (Join-Path $Backend ".env"))) {
    & $Python (Join-Path $Backend "setup_local.py")
    if ($LASTEXITCODE -ne 0) { throw "Local configuration failed." }
}
Push-Location $Frontend
try {
    npm ci
    if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
} finally { Pop-Location }
& $Python (Join-Path $Backend "check_schema.py")
if ($LASTEXITCODE -ne 0) { throw "Database schema check failed. No database changes were made." }
Write-Host "Existing local MySQL schema verified (read-only)."
$Api=Start-Process -FilePath $Python -ArgumentList "run.py" -WorkingDirectory $Backend -PassThru
try {
    Push-Location $Frontend
    try {
        Start-Process "http://localhost:5173"
        npm run dev -- --host 127.0.0.1
    } finally { Pop-Location }
} finally {
    if (-not $Api.HasExited) { Stop-Process -Id $Api.Id }
}
