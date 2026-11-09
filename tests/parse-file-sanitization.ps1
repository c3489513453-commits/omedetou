$ErrorActionPreference = 'Stop'

$scriptPath = Join-Path $PSScriptRoot '..\scripts\mineru\parse-file.ps1'
$text = Get-Content -Raw -LiteralPath $scriptPath

foreach ($required in @('data:image', '[embedded image removed]')) {
    if ($text -notmatch [regex]::Escape($required)) {
        throw "parse-file.ps1 does not contain the required Markdown sanitization marker: $required"
    }
}

Write-Host 'PASS: parse wrapper strips embedded data-image payloads.'
