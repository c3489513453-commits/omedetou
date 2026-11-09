param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path,
    [string]$OperationalRoot = $ProjectRoot
)

$ErrorActionPreference = 'Stop'

$python = Join-Path $OperationalRoot 'runtime\python312\python.exe'
$venv = Join-Path $OperationalRoot '.venv'
$venvPython = Join-Path $venv 'Scripts\python.exe'
$mineru = Join-Path $venv 'Scripts\mineru.exe'
$mineruKit = Join-Path $venv 'Scripts\mineru-kit.exe'
$env:MINERU_HOME = Join-Path $OperationalRoot 'data\mineru-home'

if (-not (Test-Path -LiteralPath $python)) {
    throw "Python 3.12 is missing: $python"
}

New-Item -ItemType Directory -Force -Path $env:MINERU_HOME | Out-Null

if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-Host "Creating virtual environment at $venv"
    & $python -m venv $venv
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create virtual environment (exit $LASTEXITCODE)"
    }
}

Write-Host 'Updating pip'
& $venvPython -m pip install --disable-pip-version-check --upgrade pip
if ($LASTEXITCODE -ne 0) {
    throw "Failed to update pip (exit $LASTEXITCODE)"
}

Write-Host 'Installing MinerU 4.x'
& $venvPython -m pip install --disable-pip-version-check --upgrade 'mineru>=4.0,<5'
if ($LASTEXITCODE -ne 0) {
    throw "Failed to install MinerU (exit $LASTEXITCODE)"
}

foreach ($entryPoint in @($mineru, $mineruKit)) {
    if (-not (Test-Path -LiteralPath $entryPoint)) {
        throw "MinerU entry point is missing after installation: $entryPoint"
    }
}

$version = & $mineru --version 2>&1 | Out-String
if ($LASTEXITCODE -ne 0 -or $version -notmatch '4\.\d+') {
    throw "Installed MinerU did not report a compatible 4.x version: $version"
}

Write-Host "MinerU installation ready: $($version.Trim())"
