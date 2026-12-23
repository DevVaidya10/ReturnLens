$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:MPLCONFIGDIR = Join-Path $PSScriptRoot '.venv/mpl'
if (!(Test-Path '.venv/Scripts/python.exe') -or !(Test-Path 'reports/monitor.json') -or !(Test-Path 'frontend/dist/index.html')) {
    throw 'Run .\setup.ps1 first.'
}
Write-Host 'ReturnLens will be available at http://127.0.0.1:8000'
& .venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
exit $LASTEXITCODE
