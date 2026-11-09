$ErrorActionPreference = 'Stop'

$scriptPath = Join-Path $PSScriptRoot '..\scripts\mineru\parse-file.ps1'
$command = Get-Command $scriptPath

if (-not $command.Parameters.ContainsKey('Pages')) {
    throw 'parse-file.ps1 must expose a Pages parameter for representative-page validation.'
}
if (-not $command.Parameters.ContainsKey('DisableImageAnalysis')) {
    throw 'parse-file.ps1 must allow image analysis to be disabled for text-first grammar extraction.'
}
if (-not $command.Parameters.ContainsKey('ModelSource')) {
    throw 'parse-file.ps1 must expose the model source so regional download failures are recoverable.'
}
if (-not $command.Parameters.ContainsKey('ContentSha256')) {
    throw 'parse-file.ps1 must accept the source content SHA-256 supplied by the processing job.'
}
if (-not $command.Parameters.ContainsKey('OutputRoot')) {
    throw 'parse-file.ps1 must separate the MinerU runtime root from the per-job output root.'
}
if ($command.Parameters['OutputFormat'].Attributes.ValidValues -notcontains 'middle_json') {
    throw 'parse-file.ps1 must use MinerU 4.x format name middle_json.'
}

Write-Host 'PASS: parse-file.ps1 exposes page selection, content identity, text-first controls, and model source.'
