$ErrorActionPreference = 'Continue'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\parse-file.ps1'
$operationalRoot = Split-Path -Parent (Split-Path -Parent $projectRoot)
$contentSha256 = '0' * 64

if (-not (Test-Path -LiteralPath $scriptPath)) {
    throw "Parse wrapper is missing: $scriptPath"
}

$invalidTypeOutput = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath `
    -OperationalRoot $operationalRoot -SourcePath 'missing.pdf' -SourceType 'wrong_type' `
    -ContentSha256 $contentSha256 2>&1
if ($LASTEXITCODE -eq 0) {
    throw 'Invalid source type was not rejected.'
}

$missingOutput = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath `
    -OperationalRoot $operationalRoot -SourcePath 'missing.pdf' -SourceType 'ordinary_pdf' `
    -ContentSha256 $contentSha256 2>&1
if ($LASTEXITCODE -eq 0 -or ($missingOutput | Out-String) -notmatch 'does not exist') {
    throw 'Missing source file was not rejected clearly.'
}

Write-Host 'PASS: parse wrapper rejects invalid types and missing files.'
exit 0
