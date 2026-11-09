param([switch]$Check)
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
$localEnv = Join-Path $root 'infra\workflow\.env'

if (Test-Path -LiteralPath $localEnv) {
    foreach ($line in Get-Content -LiteralPath $localEnv) {
        if ($line -match '^\s*([^#][^=]+)=(.*)$') {
            [Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim(), 'Process')
        }
    }
}

$hostValue = if ($env:OMEDETOU_WORKFLOW_HOST) { $env:OMEDETOU_WORKFLOW_HOST } else { '127.0.0.1' }
$portValue = if ($env:OMEDETOU_WORKFLOW_PORT) { [int]$env:OMEDETOU_WORKFLOW_PORT } else { 8765 }
$resultRoot = if ($env:OMEDETOU_WORKFLOW_RESULT_ROOT) { $env:OMEDETOU_WORKFLOW_RESULT_ROOT } else { 'output/workflow/results' }
if ($portValue -lt 1024 -or $portValue -gt 65535) { throw 'OMEDETOU_WORKFLOW_PORT must be between 1024 and 65535' }

$config = [ordered]@{ host = $hostValue; port = $portValue; app = 'omedetou_cards.api:app'; result_root = $resultRoot }
if ($Check) { $config | ConvertTo-Json -Compress; exit 0 }

$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Create .venv and install project dependencies first' }
$resolvedResult = [IO.Path]::GetFullPath((Join-Path $root $resultRoot))
New-Item -ItemType Directory -Force -Path $resolvedResult | Out-Null
$env:OMEDETOU_WORKFLOW_RESULT_ROOT = $resolvedResult
& $python -m uvicorn 'omedetou_cards.api:app' --host $hostValue --port $portValue
exit $LASTEXITCODE
