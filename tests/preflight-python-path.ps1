$ErrorActionPreference = 'Continue'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\preflight.ps1'
$env:MINERU_PYTHON = 'C:\Users\LENOVO\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'

$output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -ProjectRoot $projectRoot 2>&1
$text = ($output | Out-String)

if ($text -notmatch 'Python 3\.12 found: 3\.12\.') {
    throw "Explicit Python 3.12 path was not recognized.`n$text"
}

Write-Host 'PASS: preflight recognizes an explicit Python 3.12 executable.'
