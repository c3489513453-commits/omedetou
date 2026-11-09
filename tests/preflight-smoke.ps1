$ErrorActionPreference = 'Stop'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\preflight.ps1'
$operationalRoot = if (Test-Path (Join-Path $projectRoot 'runtime\python312\python.exe')) {
    $projectRoot
} else {
    Split-Path -Parent (Split-Path -Parent $projectRoot)
}
if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Preflight script is missing: $scriptPath"
}

$stdout = Join-Path $env:TEMP 'mineru-preflight-smoke.stdout.txt'
$stderr = Join-Path $env:TEMP 'mineru-preflight-smoke.stderr.txt'
$process = Start-Process powershell.exe -ArgumentList @(
    '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$scriptPath`"",
    '-ProjectRoot', "`"$operationalRoot`""
) -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$exitCode = $process.ExitCode
$text = ((Get-Content -Raw $stdout), (Get-Content -Raw $stderr) -join "`n")

if ($exitCode -ne 0) {
    throw "Preflight failed with exit code $exitCode`n$text"
}

foreach ($expected in @('Python 3.12', 'Free space', '127.0.0.1:8000 available', 'Preflight passed')) {
    if ($text -notmatch [regex]::Escape($expected)) {
        throw "Preflight output did not contain '$expected'`n$text"
    }
}

Write-Host 'PASS: preflight validates Python, disk space, and port availability.'
