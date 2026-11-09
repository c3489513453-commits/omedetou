param(
    [Parameter(Mandatory = $true)]
    [string]$SourcePath,

    [Parameter(Mandatory = $true)]
    [ValidateSet('ordinary_pdf', 'scanned_pdf', 'mind_map_pdf')]
    [string]$SourceType,

    [ValidatePattern('^(all|[r0-9,-]+)$')]
    [string]$Pages = 'all',

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[0-9a-fA-F]{64}$')]
    [string]$ContentSha256,

    [ValidateSet('markdown', 'middle_json')]
    [string]$OutputFormat = 'markdown',

    [bool]$DisableImageAnalysis = $true,

    [ValidateSet('auto', 'huggingface', 'modelscope')]
    [string]$ModelSource = 'modelscope',

    [string]$ProjectRoot,
    [string]$OperationalRoot,
    [string]$OutputRoot
)

$ErrorActionPreference = 'Stop'

if (-not $ProjectRoot) {
    $ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
}
if (-not $OperationalRoot) {
    $OperationalRoot = $ProjectRoot
}
if (-not $OutputRoot) {
    $OutputRoot = $OperationalRoot
}

if (-not (Test-Path -LiteralPath $SourcePath -PathType Leaf)) {
    Write-Error "Source file does not exist: $SourcePath"
    exit 1
}

$source = (Resolve-Path -LiteralPath $SourcePath).Path
if ([System.IO.Path]::GetExtension($source).ToLowerInvariant() -ne '.pdf') {
    Write-Error "Only PDF files are supported in this validation milestone: $source"
    exit 1
}

$mineruKit = Join-Path $OperationalRoot '.venv\Scripts\mineru-kit.exe'
if (-not (Test-Path -LiteralPath $mineruKit)) {
    throw "MinerU is not installed: $mineruKit"
}

$env:MINERU_HOME = Join-Path $OperationalRoot 'data\mineru-home'
$env:MINERU_MODEL_SOURCE = $ModelSource
New-Item -ItemType Directory -Force -Path $env:MINERU_HOME | Out-Null

$stem = [System.IO.Path]::GetFileNameWithoutExtension($source)
$invalidChars = [regex]::Escape((-join [System.IO.Path]::GetInvalidFileNameChars()))
$safeStem = ($stem -replace "[$invalidChars]", '_').Trim().TrimEnd('.')
$hash = $ContentSha256.Substring(0, 8).ToLowerInvariant()

$outputDir = Join-Path $OutputRoot "output\mineru\$SourceType\$safeStem-$hash"
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

$ocrMode = if ($SourceType -eq 'scanned_pdf') { 'ocr' } else { 'auto' }
$stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
Write-Host "Parsing $source"
Write-Host "Source type: $SourceType; OCR mode: $ocrMode; pages: $Pages; tier: basic"

$parseArguments = @(
    'parse', $source,
    '--output', $outputDir,
    '--pages', $Pages,
    '--format', $OutputFormat,
    '--tier', 'basic',
    '--ocr-mode', $ocrMode
)
if ($DisableImageAnalysis) {
    $parseArguments += '--disable-image-analysis'
}

& $mineruKit @parseArguments
$exitCode = $LASTEXITCODE
$stopwatch.Stop()

if ($exitCode -ne 0) {
    Write-Error "MinerU parsing failed with exit code $exitCode after $([math]::Round($stopwatch.Elapsed.TotalSeconds, 1)) seconds"
    exit $exitCode
}

$outputs = Get-ChildItem -LiteralPath $outputDir -File -Recurse -ErrorAction SilentlyContinue
if (-not $outputs) {
    Write-Error "MinerU reported success but produced no files in $outputDir"
    exit 1
}

$embeddedImagePattern = '(?m)^!\[[^\]]*\]\(data:image/[^;]+;base64,[A-Za-z0-9+/=]+\)\s*$'
foreach ($markdown in ($outputs | Where-Object Extension -eq '.md')) {
    $content = Get-Content -Raw -LiteralPath $markdown.FullName -Encoding UTF8
    $sanitized = [regex]::Replace($content, $embeddedImagePattern, '[embedded image removed]')
    if ($sanitized -ne $content) {
        Set-Content -LiteralPath $markdown.FullName -Value $sanitized -Encoding UTF8 -NoNewline
    }
}

Write-Host "OUTPUT_DIR=$outputDir"
Write-Host "ELAPSED_SECONDS=$([math]::Round($stopwatch.Elapsed.TotalSeconds, 1))"
