$ErrorActionPreference = 'Continue'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\preflight.ps1'
$env:MINERU_PYTHON = 'C:\Users\LENOVO\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'

$output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -ProjectRoot $projectRoot 2>&1
$text = ($output | Out-String)

if ($text -match 'Free space on D:\\ 0 GB') {
    throw "Drive free space was incorrectly reported as zero.`n$text"
}
if ($text -notmatch 'Free space on D:\\ ([2-9][5-9]|[3-9][0-9]|[1-9][0-9]{2,})') {
    throw "Expected at least 25 GB free on D:.`n$text"
}

Write-Host 'PASS: preflight reads D-drive free space through the Windows drive API.'
