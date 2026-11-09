param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path,
    [string]$OperationalRoot = $ProjectRoot,
    [string]$HostAddress = '127.0.0.1',
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'

$portInUse = $false
$client = [System.Net.Sockets.TcpClient]::new()
try {
    $connectTask = $client.ConnectAsync($HostAddress, $Port)
    $portInUse = $connectTask.Wait(750) -and $client.Connected
} catch {
    $portInUse = $false
} finally {
    $client.Dispose()
}

if ($portInUse) {
    Write-Error "$HostAddress`:$Port is already in use. The existing service was not changed."
    exit 1
}

$mineruKit = Join-Path $OperationalRoot '.venv\Scripts\mineru-kit.exe'
if (-not (Test-Path -LiteralPath $mineruKit)) {
    throw "MinerU is not installed: $mineruKit"
}

$env:MINERU_HOME = Join-Path $OperationalRoot 'data\mineru-home'
$env:MINERU_MODEL_SOURCE = 'modelscope'
$uploadDir = Join-Path $OperationalRoot 'data\mineru-uploads'
New-Item -ItemType Directory -Force -Path $env:MINERU_HOME, $uploadDir | Out-Null

Write-Host "Starting MinerU basic API at http://$HostAddress`:$Port"
Write-Host 'Press Ctrl+C to stop it.'
& $mineruKit api-server --host $HostAddress --port $Port --tier basic --upload-dir $uploadDir
exit $LASTEXITCODE
