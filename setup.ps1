$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-ReturnLensStep {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed to run $Program $Arguments" }
}
if (!(Test-Path '.venv/Scripts/python.exe')) {
    Invoke-ReturnLensStep py @('-3.14','-m','venv','.venv')
}
$env:MPLCONFIGDIR = Join-Path $PSScriptRoot '.venv/mpl'
$python = '.venv/Scripts/python.exe'
Invoke-ReturnLensStep $python @('-m','pip','install','-r','backend/requirements.txt')
foreach ($module in 'ml.acquire_data','ml.baskets','ml.v2','ml.monitor') {
    Invoke-ReturnLensStep $python @('-m',$module)
}
Invoke-ReturnLensStep npm.cmd @('--prefix','frontend','ci')
Invoke-ReturnLensStep npm.cmd @('--prefix','frontend','run','build')
Write-Host 'Ready. Run .\start.ps1'
