$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$startScript = Join-Path $projectRoot 'scripts\mineru\start-api.ps1'
$checkScript = Join-Path $projectRoot 'scripts\mineru\check-api.ps1'

foreach ($script in @($startScript, $checkScript)) {
    if (-not (Test-Path -LiteralPath $script)) {
        throw "API helper script is missing: $script"
    }
}

$startText = Get-Content -Raw -LiteralPath $startScript
foreach ($required in @('127.0.0.1', '8000', 'api-server', '--tier', 'basic', 'MINERU_MODEL_SOURCE', 'modelscope')) {
    if ($startText -notmatch [regex]::Escape($required)) {
        throw "Start script does not contain required setting: $required"
    }
}

$checkText = Get-Content -Raw -LiteralPath $checkScript
if ($checkText -notmatch '/v1/health') {
    throw 'Health script does not call /v1/health.'
}

Write-Host 'PASS: API scripts enforce the loopback basic-tier contract.'
