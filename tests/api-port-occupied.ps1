$ErrorActionPreference = 'Continue'

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$scriptPath = Join-Path $projectRoot 'scripts\mineru\start-api.ps1'
$operationalRoot = if ((Split-Path -Leaf (Split-Path -Parent $projectRoot)) -eq '.worktrees') {
    Split-Path -Parent (Split-Path -Parent $projectRoot)
} else {
    $projectRoot
}

$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
$listener.Start()
try {
    $port = ([System.Net.IPEndPoint]$listener.LocalEndpoint).Port
    $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -OperationalRoot $operationalRoot -Port $port 2>&1
    $exitCode = $LASTEXITCODE
    $text = ($output | Out-String)
} finally {
    $listener.Stop()
}

if ($exitCode -eq 0) {
    throw "A second API start unexpectedly succeeded on occupied port $port."
}
if ($text -notmatch "127\.0\.0\.1:$port is" -or $text -notmatch 'ready in use') {
    throw "Occupied port did not produce the expected clear message.`n$text"
}

Write-Host 'PASS: occupied port is rejected before MinerU startup.'
