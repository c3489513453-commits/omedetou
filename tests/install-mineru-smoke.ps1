$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\install.ps1'
$operationalRoot = if ((Split-Path -Leaf (Split-Path -Parent $projectRoot)) -eq '.worktrees') {
    Split-Path -Parent (Split-Path -Parent $projectRoot)
} else {
    $projectRoot
}

if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Install script is missing: $scriptPath"
}

& $scriptPath -ProjectRoot $projectRoot -OperationalRoot $operationalRoot
if ($LASTEXITCODE -ne 0) {
    throw "MinerU installation failed with exit code $LASTEXITCODE"
}

$mineru = Join-Path $operationalRoot '.venv\Scripts\mineru.exe'
$mineruKit = Join-Path $operationalRoot '.venv\Scripts\mineru-kit.exe'
foreach ($entryPoint in @($mineru, $mineruKit)) {
    if (-not (Test-Path -LiteralPath $entryPoint)) {
        throw "Expected MinerU entry point is missing: $entryPoint"
    }
}

$version = & $mineru --version 2>&1 | Out-String
if ($version -notmatch '4\.\d+') {
    throw "Expected MinerU 4.x, got: $version"
}

Write-Host "PASS: MinerU is installed and reports $($version.Trim())"
